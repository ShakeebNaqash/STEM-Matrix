"""Merge generated rows and split them without passage leakage.

Rows produced from the same textbook chunk (same ``source_chunk_ids[0]``) are
kept together in a single split, so the validation set never sees a passage
that also appears in training. The split is stratified by ``task_type`` so both
splits keep solver, textbook and refusal examples.

Usage:
    python finetune/prepare_data.py \
        --inputs finetune/data/solver.jsonl finetune/data/textbook.jsonl \
        --output finetune/data/train.jsonl \
        --valid-output finetune/data/valid.jsonl \
        --valid-frac 0.1
"""
from __future__ import annotations

import argparse
import json
import random
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


def read_rows(paths: list[str]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for path_text in paths:
        path = Path(path_text)
        if not path.exists():
            raise FileNotFoundError(f"Dataset not found: {path}")
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rows.append(json.loads(line))
    return rows


def row_key(row: dict[str, Any]) -> tuple[str, str]:
    """Return (task_type, leakage_group)."""
    task_type = str(row.get("task_type") or "unknown")
    chunk_ids = row.get("source_chunk_ids") or []
    if chunk_ids:
        group = f"{task_type}|{row.get('book_id')}|{chunk_ids[0]}"
    else:
        group = f"{task_type}|{row.get('solver')}|{row.get('instruction')}"
    return task_type, group


def dedupe(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[tuple[str, str, str]] = set()
    out: list[dict[str, Any]] = []
    for row in rows:
        key = (
            str(row.get("instruction", "")).strip().lower(),
            str(row.get("input", "")).strip().lower(),
            str(row.get("output", "")).strip().lower(),
        )
        if key in seen:
            continue
        seen.add(key)
        out.append(row)
    return out


def split_rows(
    rows: list[dict[str, Any]], valid_frac: float, rng: random.Random
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        _, group = row_key(row)
        groups[group].append(row)

    by_task: dict[str, list[str]] = defaultdict(list)
    for group, group_rows in groups.items():
        by_task[str(group_rows[0].get("task_type") or "unknown")].append(group)

    valid_groups: set[str] = set()
    for task_type in sorted(by_task):
        keys = sorted(by_task[task_type])
        rng.shuffle(keys)
        task_total = sum(len(groups[key]) for key in keys)
        target = max(1, round(task_total * valid_frac)) if task_total > 1 else 0
        taken = 0
        taken_keys = 0
        for key in keys:
            if taken >= target or taken_keys >= len(keys) - 1:
                break
            valid_groups.add(key)
            taken += len(groups[key])
            taken_keys += 1

    train: list[dict[str, Any]] = []
    valid: list[dict[str, Any]] = []
    for group, group_rows in groups.items():
        (valid if group in valid_groups else train).extend(group_rows)

    rng.shuffle(train)
    rng.shuffle(valid)
    return train, valid


def describe(name: str, rows: list[dict[str, Any]]) -> str:
    counts = Counter(str(row.get("task_type") or "unknown") for row in rows)
    detail = ", ".join(f"{key}={value}" for key, value in sorted(counts.items()))
    return f"{name}: {len(rows)} rows ({detail})"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--inputs",
        nargs="+",
        default=[
            "finetune/data/solver.jsonl",
            "finetune/data/textbook.jsonl",
        ],
        help="JSONL files to merge",
    )
    parser.add_argument(
        "--input",
        default=None,
        help="Backwards-compatible single input file",
    )
    parser.add_argument("--output", default="finetune/data/train.jsonl")
    parser.add_argument("--valid-output", default="finetune/data/valid.jsonl")
    parser.add_argument("--valid-frac", type=float, default=0.1)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--no-dedupe",
        action="store_true",
        help="Keep duplicate (instruction, input, output) rows",
    )
    args = parser.parse_args()

    if not 0 < args.valid_frac < 1:
        raise SystemExit("--valid-frac must be between 0 and 1")

    inputs = [args.input] if args.input else args.inputs
    rows = read_rows(inputs)
    before = len(rows)
    if not args.no_dedupe:
        rows = dedupe(rows)
    print(f"Read {before} rows, kept {len(rows)} after de-duplication")

    rng = random.Random(args.seed)
    train, valid = split_rows(rows, args.valid_frac, rng)

    train_groups = {row_key(row)[1] for row in train}
    valid_groups = {row_key(row)[1] for row in valid}
    overlap = train_groups & valid_groups
    if overlap:
        raise SystemExit(f"Leakage detected in {len(overlap)} groups")

    for path_text, data in ((args.output, train), (args.valid_output, valid)):
        path = Path(path_text)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in data),
            encoding="utf-8",
        )

    print(describe("train", train))
    print(describe("valid", valid))
    print(f"Wrote {args.output} and {args.valid_output}")


if __name__ == "__main__":
    main()
