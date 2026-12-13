"""Embedding models. Query time loads a directory on disk and does not call the hub."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import numpy as np

from app.retrieval.paths import BGE_NAME, BGE_QUERY_PREFIX, MINILM_NAME, models_dir
from app.retrieval.tokenize import tokenize


class HashEmbedder:
    """Deterministic stand-in used by tests. It never touches the network."""

    name = "hash"
    query_prefix = ""

    def __init__(self, dimension: int = 64) -> None:
        self.dimension = dimension

    def encode(self, texts: list[str], *, query: bool) -> np.ndarray:
        rows: list[np.ndarray] = []
        for text in texts:
            prepared = f"{self.query_prefix}{text}" if query and self.query_prefix else text
            vector = np.zeros(self.dimension, dtype=np.float32)
            for token in tokenize(prepared):
                digest = hashlib.sha1(token.encode("utf-8")).digest()
                slot = int.from_bytes(digest[:4], "little") % self.dimension
                sign = 1.0 if digest[4] % 2 == 0 else -1.0
                vector[slot] += sign
            norm = float(np.linalg.norm(vector))
            if norm > 0:
                vector /= norm
            rows.append(vector)
        if not rows:
            return np.zeros((0, self.dimension), dtype=np.float32)
        return np.vstack(rows)


class LocalEmbedder:
    """A sentence-transformers model saved under the local models directory."""

    def __init__(self, path: Path, name: str, query_prefix: str) -> None:
        self.path = path
        self.name = name
        self.query_prefix = query_prefix
        self._model: object | None = None

    @property
    def dimension(self) -> int:
        probe = self.encode(["dimension probe"], query=False)
        return int(probe.shape[1])

    def encode(self, texts: list[str], *, query: bool) -> np.ndarray:
        model = self._load()
        prepared = [f"{self.query_prefix}{text}" if query and self.query_prefix else text for text in texts]
        encoded = model.encode(
            prepared,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )
        return np.asarray(encoded, dtype=np.float32)

    def _load(self) -> object:
        if self._model is None:
            _force_offline()
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(str(self.path), local_files_only=True)
        return self._model


def active_model_record() -> dict[str, str]:
    record_path = models_dir() / "active.json"
    if not record_path.is_file():
        raise FileNotFoundError(
            "No local embedding model. Run `python -m app.retrieval.setup` once while online."
        )
    data = json.loads(record_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or "name" not in data:
        raise FileNotFoundError(f"{record_path} is missing the model name.")
    return {"name": str(data["name"]), "query_prefix": str(data.get("query_prefix", ""))}


def load_local_embedder() -> LocalEmbedder:
    record = active_model_record()
    path = models_dir() / record["name"]
    if not path.is_dir():
        raise FileNotFoundError(f"Model directory {path} is missing. Run python -m app.retrieval.setup.")
    return LocalEmbedder(path, record["name"], record["query_prefix"])


def known_model(name: str) -> tuple[str, str]:
    if name == BGE_NAME:
        return BGE_NAME, BGE_QUERY_PREFIX
    if name == MINILM_NAME:
        return MINILM_NAME, ""
    raise ValueError(f"Unknown embedding model {name}")


def _force_offline() -> None:
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    os.environ["HF_DATASETS_OFFLINE"] = "1"
