"""Build textbook Q&A rows for train_qlora.py.

    python finetune/build_qa.py --dry-run --sections 20
    python finetune/build_qa.py

The dry run measures truncation on 20 sections. Add --call-teacher to ask the teacher for those sections only.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

from transformers import AutoTokenizer

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "stemmatrix-unix" / "backend"
FINETUNE = ROOT / "finetune"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))
if str(FINETUNE) not in sys.path:
    sys.path.insert(0, str(FINETUNE))

from app.retrieval.index import load_index
from app.retrieval.index import search
from pipeline import LENGTH_PROBE
from pipeline import assemble
from pipeline import length_summary
from pipeline import select_passages
from pipeline import write_attempt_review
from pipeline import write_jsonl
from pipeline import write_review_sample
from prompts import CHUNK_TOKEN_BUDGET
from prompts import render_example
from prompts import training_row
from prompts import truncate_passages
from prompts import truncate_text
from splits import eligible_sections
from splits import load_generation_eval
from splits import load_retrieval_eval
from splits import load_sections
from splits import section_key
from splits import split_sections
from teacher import estimate_cost
from teacher import teacher_from_env

TOKENIZER_NAME = "Qwen/Qwen2.5-1.5B-Instruct"


def _fetch_factory(fetch_k: int):
    stored = load_index()

    def fetch(query: str) -> list[dict[str, object]]:
        return search(query, mode="hybrid", k=fetch_k, retriever_k=40, index=stored)

    return fetch


def _write_split_report(
    path: Path,
    train: list[dict[str, str]],
    valid: list[dict[str, str]],
    heldout: set[tuple[str, str]],
    retrieval: set[tuple[str, str]],
    seed: int,
) -> None:
    def pack(rows: list[dict[str, str]]) -> list[dict[str, str]]:
        return [
            {
                "book_id": row["book_id"],
                "section_number": row["section_number"],
                "section_title": row["section_title"],
            }
            for row in rows
        ]

    train_keys = {section_key(row) for row in train}
    valid_keys = {section_key(row) for row in valid}
    payload = {
        "seed": seed,
        "excluded": "generation_eval",
        "generation_eval_sections": len(heldout),
        "eligible_sections": len(train) + len(valid),
        "train_sections": len(train),
        "valid_sections": len(valid),
        "retrieval_eval_in_train": len(retrieval & train_keys),
        "retrieval_eval_in_valid": len(retrieval & valid_keys),
        "train": pack(train),
        "valid": pack(valid),
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _encode(tokenizer: object):
    encode = getattr(tokenizer, "encode")

    def run(text: str) -> list[int]:
        return list(encode(text, add_special_tokens=False))

    return run


def _prepare_excerpts(sections: list[dict[str, str]], encode) -> None:
    for section in sections:
        stored = section.get("chunk_texts")
        texts = stored if isinstance(stored, list) else [str(section.get("excerpt") or "")]
        parts: list[str] = []
        for text in texts:
            clipped, _truncated = truncate_text(str(text), encode, CHUNK_TOKEN_BUDGET)
            if clipped:
                parts.append(clipped)
        section["excerpt"] = "\n\n".join(parts)


def _measure(
    sections: list[dict[str, str]],
    universe: list[dict[str, str]],
    fetch,
    encode,
) -> dict[str, object]:
    by_split: dict[str, set[tuple[str, str]]] = {"train": set(), "valid": set()}
    for section in universe:
        by_split.setdefault(str(section.get("split")), set()).add(section_key(section))
    report: dict[str, object] = {}
    for k in (4, 5):
        lengths: list[int] = []
        retrieved = 0
        truncated = 0
        for section in sections:
            allowed = by_split.get(str(section.get("split")), set())
            query = str(section.get("section_title") or section["section_number"])
            selected = select_passages(fetch(query), allowed=allowed, source=section_key(section), k=k)
            retrieved += len(selected)
            kept, count = truncate_passages(selected, encode, CHUNK_TOKEN_BUDGET)
            truncated += count
            rendered = render_example(training_row(query, kept, LENGTH_PROBE))
            lengths.append(len(encode(rendered)))
        summary = length_summary(lengths)
        summary["retrieved_chunks"] = float(retrieved)
        summary["truncated_chunks"] = float(truncated)
        report[str(k)] = summary
    return report


def _guard_rows(rows: list[dict[str, object]], heldout: set[tuple[str, str]]) -> None:
    for row in rows:
        book = row.get("book_id")
        number = row.get("section_number")
        if book and number and (str(book), str(number)) in heldout:
            raise RuntimeError(f"generation_eval section leaked into a row: {book} {number}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Build textbook Q&A fine-tune rows")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--call-teacher", action="store_true")
    parser.add_argument("--sections", type=int, default=20)
    parser.add_argument("--k", type=int, default=5)
    parser.add_argument("--seed", type=int, default=23)
    parser.add_argument("--chunks", type=Path, default=ROOT / "corpus" / "processed" / "chunks.jsonl")
    parser.add_argument("--heldout", type=Path, default=ROOT / "eval" / "data" / "heldout_sections.json")
    args = parser.parse_args()
    if args.k < 3 or args.k > 5:
        raise SystemExit("--k must be 3, 4, or 5.")
    heldout = load_generation_eval(args.heldout)
    retrieval = load_retrieval_eval(args.heldout)
    sections = eligible_sections(load_sections(args.chunks), heldout)
    train, valid = split_sections(sections, seed=args.seed)
    for row in train:
        row["split"] = "train"
    for row in valid:
        row["split"] = "valid"
    data_dir = FINETUNE / "data"
    _write_split_report(data_dir / "split_report.json", train, valid, heldout, retrieval, args.seed)
    print(f"Eligible sections {len(sections)}. Train {len(train)}. Valid {len(valid)}. generation_eval excluded {len(heldout)}.")
    tokenizer = AutoTokenizer.from_pretrained(TOKENIZER_NAME)
    encode = _encode(tokenizer)
    if args.dry_run:
        preview_sections = (valid + train)[: args.sections]
        for row in preview_sections:
            if (row["book_id"], row["section_number"]) in heldout:
                raise SystemExit("Dry run included a generation_eval section.")
        _prepare_excerpts(preview_sections, encode)
        lengths = _measure(preview_sections, train + valid, _fetch_factory(12), encode)
        k5 = lengths["5"]
        longest = float(k5["max"]) if isinstance(k5, dict) else 0.0
        report = {
            "chunk_token_budget": CHUNK_TOKEN_BUDGET,
            "by_k": lengths,
            "max_seq_length": 2048 if longest <= 2048 else int(math.ceil(longest / 128.0) * 128),
            "note": "Each prompt uses the section title as the question and a five-sentence probe answer. Retrieved chunks are cut at 300 tokens on a paragraph or a finished sentence.",
        }
        (data_dir / "length_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(report, indent=2))
        if not args.call_teacher:
            print(f"Dry run on {len(preview_sections)} sections. No teacher call.")
            return 0
        teacher = teacher_from_env(data_dir / "teacher_cache")
        rows, built = assemble(
            preview_sections,
            teacher=teacher,
            search=_fetch_factory(12),
            k=args.k,
            encode=encode,
            seed=args.seed,
        )
        _guard_rows(rows, heldout)
        reviews = built.get("reviews")
        public = {key: value for key, value in built.items() if key != "reviews"}
        usages = getattr(teacher, "call_usage", [])
        cost = estimate_cost(
            usages if isinstance(usages, list) else [],
            str(getattr(teacher, "model", "")),
            len(preview_sections),
            len(sections),
        )
        public["cost"] = cost
        write_attempt_review(data_dir / "review_sample.md", reviews if isinstance(reviews, list) else [], public)
        public["teacher_calls"] = {
            "live": int(getattr(teacher, "live_calls", 0)),
            "cached": int(getattr(teacher, "cached_calls", 0)),
        }
        print(json.dumps(public, indent=2))
        print(f"Wrote {data_dir / 'review_sample.md'}")
        return 0
    stamped = train + valid
    _prepare_excerpts(stamped, encode)
    rows, report = assemble(
        stamped,
        teacher=teacher_from_env(data_dir / "teacher_cache"),
        search=_fetch_factory(12),
        k=args.k,
        encode=encode,
        seed=args.seed,
    )
    _guard_rows(rows, heldout)
    train_rows = [row for row in rows if row.get("split") == "train"]
    valid_rows = [row for row in rows if row.get("split") == "valid"]
    write_jsonl(data_dir / "train.jsonl", train_rows)
    write_jsonl(data_dir / "valid.jsonl", valid_rows)
    write_review_sample(rows, data_dir / "review_sample.md")
    print(json.dumps(report, indent=2))
    print(f"train {len(train_rows)} valid {len(valid_rows)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
