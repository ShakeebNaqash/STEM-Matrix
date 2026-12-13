"""Local cross-encoder. Query time loads a saved model and does not call the hub."""

from __future__ import annotations

import os
from pathlib import Path

from sentence_transformers import CrossEncoder

from app.retrieval.paths import models_dir

RERANKER_NAME = "bge-reranker-base"
_MODEL: object | None = None


def reranker_dir() -> Path:
    return models_dir() / RERANKER_NAME


def rerank_scores(query: str, passages: list[str]) -> list[float]:
    if not passages:
        return []
    model = _load()
    pairs = [(query, passage) for passage in passages]
    scores = model.predict(pairs, show_progress_bar=False)
    return [float(score) for score in scores]


def _load() -> object:
    global _MODEL
    if _MODEL is None:
        os.environ["HF_HUB_OFFLINE"] = "1"
        os.environ["TRANSFORMERS_OFFLINE"] = "1"
        os.environ["HF_DATASETS_OFFLINE"] = "1"
        path = reranker_dir()
        if not path.is_dir():
            raise FileNotFoundError(f"No reranker at {path}. Download BAAI/bge-reranker-base into that directory.")
        _MODEL = CrossEncoder(str(path), local_files_only=True)
    return _MODEL
