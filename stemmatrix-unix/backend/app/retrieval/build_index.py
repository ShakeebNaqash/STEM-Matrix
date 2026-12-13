"""Build the on-disk retrieval index.

From stemmatrix-unix/backend:

    python -m app.retrieval.setup
    python -m app.retrieval.build_index
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from app.retrieval.embedders import HashEmbedder, LocalEmbedder, load_local_embedder
from app.retrieval.index import build_index, index_nbytes
from app.retrieval.paths import BGE_QUERY_PREFIX, CHUNKS_PATH, index_dir


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build the BM25 and FAISS indexes")
    parser.add_argument("--chunks", type=Path, default=CHUNKS_PATH)
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--embedder", choices=("bge", "hash"), default="bge")
    parser.add_argument("--model", type=Path, default=None, help="Local model directory, instead of models/active.json")
    parser.add_argument("--title-prefix", action="store_true")
    args = parser.parse_args(argv)
    out = args.out or index_dir()
    if args.embedder == "hash":
        embedder: object = HashEmbedder()
    elif args.model is not None:
        prefix = BGE_QUERY_PREFIX if "bge" in args.model.name else ""
        embedder = LocalEmbedder(args.model, args.model.name, prefix)
    else:
        embedder = load_local_embedder()
    stored = build_index(args.chunks, out, embedder, title_prefix=args.title_prefix)
    print(f"Indexed {stored.config['indexed_chunks']} chunks with {stored.config['embedder']} at {out}")
    print(f"Index size: {index_nbytes(out)} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
