"""Flag evaluation questions that also appear in the fine-tuning files.

Usage:
    python eval/textbook/check_overlap.py --questions eval/textbook/questions.csv \
        --train finetune/data/train.jsonl finetune/data/valid.jsonl
Exit code 1 when at least one question overlaps, 0 otherwise.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

THRESHOLD = 0.8


def norm(text: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", (text or "").lower()))


def jaccard(a: set[str], b: set[str]) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


def main() -> None:
    parser = argparse.ArgumentParser(description="Check eval questions against training data.")
    parser.add_argument("--questions", type=Path, required=True)
    parser.add_argument("--train", type=Path, nargs="+", required=True)
    args = parser.parse_args()

    questions = [(r["id"], r["question"]) for r in csv.DictReader(args.questions.open(encoding="utf-8"))]
    rows = []
    for path in args.train:
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rows.append((path.name, json.loads(line)))

    flagged = []
    for qid, question in questions:
        nq = norm(question)
        tq = set(nq.split())
        for fname, row in rows:
            haystack = norm(" ".join(str(row.get(k, "")) for k in ("instruction", "input", "output")))
            sim = jaccard(tq, set(norm(str(row.get("instruction", ""))).split()))
            if (nq and nq in haystack) or sim >= THRESHOLD:
                flagged.append((qid, fname, "contained" if nq in haystack else f"similar ({sim:.2f})"))
                break

    print(f"Checked {len(questions)} questions against {len(rows)} training rows.")
    if flagged:
        print("Overlapping questions:")
        for qid, fname, why in flagged:
            print(f"  {qid}: {why} in {fname}")
        sys.exit(1)
    print("No overlap found.")


if __name__ == "__main__":
    main()
