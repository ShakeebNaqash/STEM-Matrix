"""Download the embedding model once. Query time does not use this module."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from app.retrieval.paths import BGE_NAME, BGE_QUERY_PREFIX, MINILM_NAME, models_dir


def setup_model(destination: Path | None = None) -> Path:
    for key in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "HF_DATASETS_OFFLINE"):
        os.environ.pop(key, None)
    os.environ["HF_HUB_OFFLINE"] = "0"
    from sentence_transformers import SentenceTransformer

    root = destination or models_dir()
    root.mkdir(parents=True, exist_ok=True)
    name = BGE_NAME
    prefix = BGE_QUERY_PREFIX
    try:
        model = SentenceTransformer("BAAI/bge-small-en-v1.5")
    except Exception as error:
        print(f"Could not download {BGE_NAME} ({error}). Falling back to {MINILM_NAME}.", file=sys.stderr)
        name = MINILM_NAME
        prefix = ""
        model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
    saved = root / name
    model.save(str(saved))
    (root / "active.json").write_text(
        json.dumps({"name": name, "query_prefix": prefix}, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Saved {name} to {saved}")
    return saved


def main() -> int:
    setup_model()
    return 0


if __name__ == "__main__":
    sys.exit(main())
