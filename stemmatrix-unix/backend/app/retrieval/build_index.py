"""Build the on-disk retrieval index.

From stemmatrix-unix/backend:

    python -m app.retrieval.setup
    python -m app.retrieval.build_index
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from app.retrieval.embedders import HashEmbedder, load_local_embedder
from app.retrieval.index import build_index, index_nbytes
from app.retrieval.paths import CHUNKS_PATH, index_dir


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build the BM25 and FAISS indexes")
    parser.add_argument("--chunks", type=Path, default=CHUNKS_PATH)
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--embedder", choices=("bge", "hash"), default="bge")
    args = parser.parse_args(argv)
    out = args.out or index_dir()
    if args.embedder == "hash":
        embedder: object = HashEmbedder()
    else:
        embedder = load_local_embedder()
    stored = build_index(args.chunks, out, embedder)
    print(f"Indexed {stored.config['indexed_chunks']} chunks with {stored.config['embedder']} at {out}")
    print(f"Index size: {index_nbytes(out)} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
