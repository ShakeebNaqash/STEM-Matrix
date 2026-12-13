"""Query the local index. This path does not download a model.

From stemmatrix-unix/backend:

    python -m app.retrieval.search "query" --mode hybrid --k 5
"""

from __future__ import annotations

import argparse
import json
import sys

from app.retrieval.index import search


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Search the textbook index")
    parser.add_argument("query")
    parser.add_argument("--mode", choices=("bm25", "dense", "hybrid"), default="hybrid")
    parser.add_argument("--k", type=int, default=5)
    parser.add_argument("--retriever-k", type=int, default=20)
    parser.add_argument("--book", default=None, help="book id")
    parser.add_argument("--subject", choices=("math", "physics"), default=None)
    parser.add_argument("--min-score", type=float, default=None)
    args = parser.parse_args(argv)
    hits = search(
        args.query,
        mode=args.mode,
        k=args.k,
        book_id=args.book,
        subject=args.subject,
        retriever_k=args.retriever_k,
        min_score=args.min_score,
    )
    for hit in hits:
        print(
            json.dumps(
                {
                    "chunk_id": hit["chunk_id"],
                    "score": hit["score"],
                    "low_confidence": hit["low_confidence"],
                    "ranks": hit["ranks"],
                    "book": hit["book"],
                    "chapter": hit["chapter"],
                    "section": hit["section"],
                    "section_title": hit["section_title"],
                    "content_type": hit["content_type"],
                },
                ensure_ascii=False,
            )
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
