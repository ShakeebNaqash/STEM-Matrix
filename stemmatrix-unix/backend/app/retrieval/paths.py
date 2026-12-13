"""Locations for the corpus, the local embedding model, and the on-disk index."""

from __future__ import annotations

import os
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[2]
REPO_ROOT = BACKEND_ROOT.parents[1]
CHUNKS_PATH = REPO_ROOT / "corpus" / "processed" / "chunks.jsonl"
MODELS_DIR = BACKEND_ROOT / "models"
INDEX_DIR = BACKEND_ROOT / "var" / "retrieval"

BGE_NAME = "bge-small-en-v1.5"
MINILM_NAME = "all-MiniLM-L6-v2"
BGE_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


def index_dir() -> Path:
    override = os.environ.get("STEMMATRIX_INDEX_DIR", "").strip()
    if override:
        return Path(override)
    return INDEX_DIR


def models_dir() -> Path:
    override = os.environ.get("STEMMATRIX_MODELS_DIR", "").strip()
    if override:
        return Path(override)
    return MODELS_DIR
