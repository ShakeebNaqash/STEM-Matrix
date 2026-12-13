"""Count chunks that still match the CNXML conversion bugs.

Run from the repository root:

    python -m corpus.scan_quality
    python -m corpus.scan_quality --path corpus/processed/chunks.jsonl
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

from corpus.chunking import token_count
from corpus.quality import pattern_hits

PACKAGE = Path(__file__).resolve().parent
DEFAULT_PATH = PACKAGE / "processed" / "chunks.jsonl"
SEED = 7


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Count chunks that match known bad patterns")
    parser.add_argument("--path", type=Path, default=DEFAULT_PATH)
    args = parser.parse_args(argv)
    if not args.path.is_file():
        print(f"No chunks file at {args.path}", file=sys.stderr)
        return 1
    rows = [json.loads(line) for line in args.path.read_text(encoding="utf-8").splitlines() if line.strip()]
    hits = pattern_hits(rows)
    picker = random.Random(SEED)
    print(f"Chunks: {len(rows)}")
    print(f"Random ids use seed {SEED}.")
    for name, chunk_ids in hits.items():
        print(f"{name}: {len(chunk_ids)}")
        sample = chunk_ids if len(chunk_ids) <= 10 else picker.sample(chunk_ids, 10)
        for chunk_id in sample:
            print(f"  {chunk_id}")
    by_book: dict[str, list[int]] = {}
    indexed_by_book: dict[str, list[int]] = {}
    for row in rows:
        book_id = str(row.get("book_id", ""))
        count = token_count(str(row["text"]))
        by_book.setdefault(book_id, []).append(count)
        if row.get("in_retrieval_index") is True:
            indexed_by_book.setdefault(book_id, []).append(count)
    for book_id, lengths in by_book.items():
        ordered = sorted(lengths)
        indexed = sorted(indexed_by_book.get(book_id, []))
        under_60 = sum(1 for value in indexed if value < 60)
        in_index = len(indexed)
        print(
            f"{book_id}: n {len(ordered)}, "
            f"min {ordered[0]}, median {_percentile(ordered, 0.5)}, "
            f"p95 {_percentile(ordered, 0.95)}, max {ordered[-1]}, "
            f"in_index {in_index}, out_of_index {len(ordered) - in_index}"
        )
        if indexed:
            print(
                f"  indexed tokens min {indexed[0]}, median {_percentile(indexed, 0.5)}, "
                f"p95 {_percentile(indexed, 0.95)}, max {indexed[-1]}, "
                f"under 60 tokens {under_60}"
            )
    return 0


def _percentile(sorted_values: list[int], fraction: float) -> int:
    if not sorted_values:
        return 0
    index = min(len(sorted_values) - 1, max(0, round((len(sorted_values) - 1) * fraction)))
    return sorted_values[index]


if __name__ == "__main__":
    sys.exit(main())
