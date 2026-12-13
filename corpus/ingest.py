"""Build section-aware chunks from OpenStax CNXML.

Run from the repository root:

    python -m corpus.ingest --book all --out corpus/processed/chunks.jsonl
    python -m corpus.ingest --book all --dry-run

Source choice: the OpenStax GitHub bundles
``openstax/osbooks-calculus-bundle`` and
``openstax/osbooks-university-physics-bundle``. Each section is a CNXML
module with MathML, which keeps equations. PDF text extraction drops them.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from corpus.chunking import pack_pieces, token_count
from corpus.cnxml_book import DroppedModule, read_book

PACKAGE = Path(__file__).resolve().parent
DEFAULT_MANIFEST = PACKAGE / "metadata" / "books.json"
DEFAULT_OUT = PACKAGE / "processed" / "chunks.jsonl"
RAW_ROOT = PACKAGE / "raw"

CONTENT_TYPES = {"prose", "definition", "theorem", "example", "formula", "exercise"}

RECORD_FIELDS = (
    "chunk_id",
    "book_id",
    "title",
    "short_title",
    "subject",
    "page",
    "chunk_index",
    "text",
    "source_url",
    "license",
    "license_url",
    "author",
    "edition",
    "chapter_number",
    "chapter_title",
    "section_number",
    "section_title",
    "content_type",
    "has_math",
    "anchor_url",
    "in_retrieval_index",
    "split",
    "part",
    "parent_section_id",
    "markers",
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Ingest OpenStax textbooks into chunks.jsonl")
    parser.add_argument("--book", required=True, help="A book id from books.json, or all")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--dry-run", action="store_true", help="Print stats and write nothing")
    args = parser.parse_args(argv)

    books = _load_books(args.manifest)
    selected = _select(books, args.book)
    records: list[dict[str, Any]] = []
    dropped: list[tuple[str, DroppedModule]] = []
    for book in selected:
        book_records, book_dropped = ingest_book(book)
        records.extend(book_records)
        dropped.extend((book["id"], item) for item in book_dropped)
    _print_report(records, dropped)
    if args.dry_run:
        print("Dry run: wrote nothing.")
        return 0
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(f"Wrote {len(records)} chunks to {args.out}")
    return 0


def ingest_book(book: dict[str, Any]) -> tuple[list[dict[str, Any]], list[DroppedModule]]:
    source = book.get("source")
    if not isinstance(source, dict):
        raise SystemExit(f"{book['id']} has no source object. Refusing to fall back to a PDF.")
    if source.get("type") != "openstax-cnxml":
        raise SystemExit(f"{book['id']} source type is {source.get('type')!r}, expected openstax-cnxml.")
    for key in ("repo", "collection", "slug"):
        if not source.get(key):
            raise SystemExit(f"{book['id']} source is missing {key}.")
    for key in ("license", "license_url", "author", "edition"):
        if not book.get(key):
            raise SystemExit(f"{book['id']} is missing {key}.")

    repo_name = source["repo"].rstrip("/").split("/")[-1]
    if repo_name.endswith(".git"):
        repo_name = repo_name[: -len(".git")]
    repo_dir = ensure_repo(source["repo"], RAW_ROOT / repo_name)
    sections, dropped = read_book(repo_dir, source["collection"], source["slug"])
    records: list[dict[str, Any]] = []
    for section in sections:
        packed = pack_pieces(section.pieces)
        parent_section_id = f"{book['id']}|{section.section_number}"
        for index, chunk in enumerate(packed):
            if chunk.kind not in CONTENT_TYPES:
                raise SystemExit(f"Unknown content type {chunk.kind}")
            records.append(
                {
                    "chunk_id": chunk_id(book["id"], section.section_number, index),
                    "book_id": book["id"],
                    "title": book["title"],
                    "short_title": book["short_title"],
                    "subject": book["subject"],
                    "page": None,
                    "chunk_index": index,
                    "text": chunk.text,
                    "source_url": book["source_url"],
                    "license": book["license"],
                    "license_url": book["license_url"],
                    "author": book["author"],
                    "edition": book["edition"],
                    "chapter_number": section.chapter_number,
                    "chapter_title": section.chapter_title,
                    "section_number": section.section_number,
                    "section_title": section.section_title,
                    "content_type": chunk.kind,
                    "has_math": "$" in chunk.text,
                    "anchor_url": section.anchor_url,
                    "in_retrieval_index": chunk.kind != "exercise",
                    "split": chunk.split,
                    "part": chunk.part,
                    "parent_section_id": parent_section_id if chunk.split else None,
                    "markers": chunk.markers,
                }
            )
    return records, dropped


def chunk_id(book_id: str, section_number: str, chunk_index: int) -> str:
    raw = f"{book_id}|{section_number}|{chunk_index}"
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]


def ensure_repo(repo_url: str, dest: Path) -> Path:
    if (dest / ".git").is_dir():
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    _git(
        ["git", "clone", "--depth", "1", "--filter=blob:none", "--sparse", repo_url, str(dest)],
    )
    _git(
        ["git", "sparse-checkout", "set", "--no-cone", "collections/*.xml", "modules/*/index.cnxml"],
        cwd=dest,
    )
    return dest


def _git(command: list[str], cwd: Path | None = None) -> None:
    try:
        subprocess.run(command, cwd=cwd, check=True)
    except FileNotFoundError as error:
        raise SystemExit("git is required to fetch the OpenStax CNXML sources.") from error
    except subprocess.CalledProcessError as error:
        raise SystemExit(f"Could not fetch the OpenStax source ({' '.join(command)}).") from error


def _load_books(path: Path) -> list[dict[str, Any]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise SystemExit(f"{path} must be a list of books.")
    return [book for book in data if isinstance(book, dict)]


def _select(books: list[dict[str, Any]], book_id: str) -> list[dict[str, Any]]:
    enabled = [book for book in books if book.get("enabled") is True]
    if book_id == "all":
        if not enabled:
            raise SystemExit("No enabled books in the manifest.")
        return enabled
    matches = [book for book in enabled if book.get("id") == book_id]
    if not matches:
        known = ", ".join(str(book.get("id")) for book in enabled)
        raise SystemExit(f"Unknown or disabled book {book_id}. Enabled books: {known}")
    return matches


def _print_report(records: list[dict[str, Any]], dropped: list[tuple[str, DroppedModule]]) -> None:
    by_book: dict[str, list[dict[str, Any]]] = {}
    for record in records:
        by_book.setdefault(record["book_id"], []).append(record)
    print(f"Chunks: {len(records)}")
    for book_id, rows in by_book.items():
        lengths = sorted(token_count(row["text"]) for row in rows)
        indexed = sorted(
            token_count(row["text"]) for row in rows if row.get("in_retrieval_index") is True
        )
        math_share = sum(1 for row in rows if row["has_math"]) / len(rows)
        split_rows = [row for row in rows if row.get("split") is True]
        split_groups = sum(1 for row in split_rows if row.get("part") == 0)
        under_60 = sum(1 for value in indexed if value < 60)
        print(
            f"  {book_id}: {len(rows)} chunks, "
            f"in_index {len(indexed)}, out_of_index {len(rows) - len(indexed)}, "
            f"tokens min {lengths[0]}, median {_percentile(lengths, 0.5)}, "
            f"p95 {_percentile(lengths, 0.95)}, max {lengths[-1]}, "
            f"has_math {math_share:.1%}, "
            f"split {split_groups} long blocks into {len(split_rows)} parts"
        )
        if indexed:
            print(
                f"    indexed tokens min {indexed[0]}, median {_percentile(indexed, 0.5)}, "
                f"p95 {_percentile(indexed, 0.95)}, max {indexed[-1]}, "
                f"under 60 tokens {under_60}"
            )
    if dropped:
        print(f"Dropped {len(dropped)} modules:")
        for book_id, item in dropped:
            print(f"  {book_id} {item.document} {item.title} ({item.reason})")
    else:
        print("Dropped modules: none")


def _percentile(sorted_values: list[int], fraction: float) -> int:
    if not sorted_values:
        return 0
    index = min(len(sorted_values) - 1, max(0, round((len(sorted_values) - 1) * fraction)))
    return sorted_values[index]


if __name__ == "__main__":
    sys.exit(main())
