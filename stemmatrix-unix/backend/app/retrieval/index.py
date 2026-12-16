"""Build, load, and query the BM25 + FAISS index."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Literal, Never

import faiss
import numpy as np
from rank_bm25 import BM25Okapi

from app.retrieval.embedders import HashEmbedder, LocalEmbedder, load_local_embedder
from app.retrieval.paths import REPO_ROOT, index_dir, models_dir
from app.retrieval.rerank import rerank_scores
from app.retrieval.rrf import reciprocal_rank_fusion
from app.retrieval.tokenize import tokenize

Mode = Literal["bm25", "dense", "hybrid"]
RRF_K = 60
# Combined 100 positives and 50 negatives, fresh split seed 91.
# low_confidence when the top-1 dense cosine is below this value.
# The fit half overlaps: lowest positive 0.658, highest negative 0.721.
# Report half: 2 of 50 positives rejected, 1 of 25 negatives accepted.
DEFAULT_DENSE_COSINE_MIN = 0.7210830450057983

_CACHE: dict[str, "StoredIndex"] = {}


class StoredIndex:
    def __init__(self, directory: Path, chunks: list[dict[str, object]], tokens: list[list[str]], faiss_index: object, config: dict[str, object]) -> None:
        self.directory = directory
        self.chunks = chunks
        self.tokens = tokens
        self.faiss_index = faiss_index
        self.config = config
        self.embedder: object | None = None


def clear_index_cache() -> None:
    _CACHE.clear()


def build_index(
    chunks_path: Path,
    out_dir: Path,
    embedder: HashEmbedder | object,
    *,
    title_prefix: bool = False,
) -> StoredIndex:
    rows = _indexed_rows(chunks_path)
    if not rows:
        raise SystemExit(f"No in_retrieval_index chunks in {chunks_path}")
    indexed_texts = [_index_text(row, title_prefix) for row in rows]
    texts = indexed_texts
    tokens = [tokenize(text) for text in indexed_texts]
    vectors = np.ascontiguousarray(embedder.encode(texts, query=False), dtype=np.float32)
    if vectors.ndim != 2 or vectors.shape[0] != len(rows):
        raise SystemExit("Embedder returned an unexpected matrix")
    faiss.normalize_L2(vectors)
    dense = faiss.IndexFlatIP(vectors.shape[1])
    dense.add(vectors)
    out_dir.mkdir(parents=True, exist_ok=True)
    name = str(getattr(embedder, "name", "unknown"))
    config: dict[str, object] = {
        "embedder": name,
        "query_prefix": str(getattr(embedder, "query_prefix", "")),
        "dimension": int(vectors.shape[1]),
        "rrf_k": RRF_K,
        "indexed_chunks": len(rows),
        "title_prefix": title_prefix,
        "low_confidence": {
            "gate": "dense_cosine",
            "dense_cosine": DEFAULT_DENSE_COSINE_MIN,
            "hybrid": None,
            "bm25": None,
            "dense": None,
        },
    }
    (out_dir / "config.json").write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    (out_dir / "tokens.json").write_text(json.dumps(tokens), encoding="utf-8")
    with (out_dir / "chunks.jsonl").open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    faiss.write_index(dense, str(out_dir / "index.faiss"))
    clear_index_cache()
    return StoredIndex(out_dir, rows, tokens, dense, config)


def load_index(directory: Path | None = None) -> StoredIndex:
    directory = (directory or index_dir()).resolve()
    key = str(directory)
    cached = _CACHE.get(key)
    if cached is not None:
        return cached
    config_path = directory / "config.json"
    if not config_path.is_file():
        raise FileNotFoundError(f"No retrieval index at {directory}. Run python -m app.retrieval.build_index.")
    config = json.loads(config_path.read_text(encoding="utf-8"))
    chunks = [json.loads(line) for line in (directory / "chunks.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    tokens = json.loads((directory / "tokens.json").read_text(encoding="utf-8"))
    dense = faiss.read_index(str(directory / "index.faiss"))
    stored = StoredIndex(directory, chunks, tokens, dense, config)
    _CACHE[key] = stored
    return stored


def search(
    query: str,
    *,
    mode: Mode = "hybrid",
    k: int = 5,
    book_id: str | None = None,
    subject: str | None = None,
    retriever_k: int = 20,
    min_score: float | None = None,
    directory: Path | None = None,
    index: StoredIndex | None = None,
    dense_weight: float = 1.0,
    rerank: bool = False,
) -> list[dict[str, object]]:
    stored = index or load_index(directory)
    subject_name = _canonical_subject(subject)
    allowed = [position for position, row in enumerate(stored.chunks) if _keeps(row, book_id, subject_name)]
    pool = max(k, retriever_k)
    query_tokens = tokenize(query)
    bm25_ranked: list[tuple[int, float]] = []
    dense_ranked: list[tuple[int, float]] = []
    if mode == "bm25" or mode == "hybrid":
        bm25_ranked = _bm25(stored, allowed, query_tokens, pool)
    if mode == "dense" or mode == "hybrid":
        dense_ranked = _dense(stored, allowed, query, pool)
    if mode == "bm25":
        chosen = [(position, score, {"bm25": rank}) for rank, (position, score) in enumerate(bm25_ranked, start=1)]
    elif mode == "dense":
        chosen = [(position, score, {"dense": rank}) for rank, (position, score) in enumerate(dense_ranked, start=1)]
    elif mode == "hybrid":
        fused = reciprocal_rank_fusion(
            {
                "bm25": [_chunk_id(stored, position) for position, _score in bm25_ranked],
                "dense": [_chunk_id(stored, position) for position, _score in dense_ranked],
            },
            k=int(stored.config.get("rrf_k", RRF_K)),
            weights={"bm25": 1.0, "dense": dense_weight},
        )
        by_id = {str(stored.chunks[position]["chunk_id"]): position for position in allowed}
        chosen = [(by_id[doc_id], score, rank_map) for doc_id, score, rank_map in fused if doc_id in by_id]
    else:
        unexpected: Never = mode
        raise ValueError(unexpected)
    if rerank and chosen:
        chosen = _rerank(stored, query, chosen)
    dense_by_position = {position: score for position, score in dense_ranked}
    threshold = _threshold(stored, min_score)
    gate = _gate_name(stored)
    if chosen and (dense_ranked or threshold is not None):
        top_dense = _top_dense_score(stored, chosen, dense_by_position, query)
    else:
        top_dense = None
    gate_score = float(chosen[0][1]) if chosen and rerank and gate == "reranker" else top_dense
    low_confidence = threshold is not None and gate_score is not None and gate_score < threshold
    hits: list[dict[str, object]] = []
    for position, score, rank_map in chosen[:k]:
        hits.append(
            _hit(
                stored.chunks[position],
                score,
                rank_map,
                low_confidence=low_confidence,
                dense_score=dense_by_position.get(position, top_dense if position == chosen[0][0] else None),
            )
        )
    return hits


def list_books(index: StoredIndex | None = None, directory: Path | None = None) -> list[dict[str, object]]:
    stored = index or load_index(directory)
    catalog = _metadata_books()
    counts: dict[str, dict[str, object]] = {}
    chapters: dict[str, dict[str, tuple[int, str, str]]] = {}
    for row in stored.chunks:
        book_id = str(row["book_id"])
        entry = counts.get(book_id)
        if entry is None:
            meta = catalog.get(book_id, {})
            counts[book_id] = {
                "book_id": book_id,
                "title": meta.get("title") or str(row.get("title") or book_id),
                "short_title": meta.get("short_title") or str(row.get("short_title") or ""),
                "subject": meta.get("subject") or str(row.get("subject") or ""),
                "indexed_chunks": 1,
            }
            chapters[book_id] = {}
        else:
            entry["indexed_chunks"] = int(entry["indexed_chunks"]) + 1
        chapter_title = str(row.get("chapter_title") or "").strip()
        if not chapter_title:
            continue
        number = row.get("chapter_number")
        if isinstance(number, int) and not isinstance(number, bool):
            chapter_id = str(number)
            sort_key = number
        else:
            chapter_id = chapter_title
            sort_key = 10**9
        chapters[book_id].setdefault(chapter_id, (sort_key, chapter_id, chapter_title))
    books: list[dict[str, object]] = []
    for book_id in sorted(counts):
        entry = counts[book_id]
        entry["chapters"] = [
            {"id": chapter_id, "title": title}
            for _sort_key, chapter_id, title in sorted(chapters[book_id].values())
        ]
        books.append(entry)
    return books


def get_chunk(chunk_id: str, index: StoredIndex | None = None, directory: Path | None = None) -> dict[str, object] | None:
    stored = index or load_index(directory)
    for row in stored.chunks:
        if str(row.get("chunk_id")) == chunk_id:
            return _passage(row)
    return None


def index_nbytes(directory: Path | None = None) -> int:
    directory = (directory or index_dir()).resolve()
    total = 0
    for path in directory.iterdir():
        if path.is_file():
            total += path.stat().st_size
    return total


def _index_text(row: dict[str, object], title_prefix: bool) -> str:
    text = str(row.get("text", ""))
    if not title_prefix:
        return text
    book = str(row.get("title") or row.get("book_id") or "")
    chapter = str(row.get("chapter_title") or "")
    section = str(row.get("section_title") or "")
    return f"{book} > {chapter} > {section}\n{text}"


def _rerank(
    stored: StoredIndex,
    query: str,
    chosen: list[tuple[int, float, dict[str, int]]],
) -> list[tuple[int, float, dict[str, int]]]:
    head_n = min(20, len(chosen))
    head = chosen[:head_n]
    passages = [str(stored.chunks[position]["text"]) for position, _score, _ranks in head]
    scores = rerank_scores(query, passages)
    order = sorted(range(len(head)), key=lambda slot: (-scores[slot], slot))
    reranked = [(head[slot][0], float(scores[slot]), head[slot][2]) for slot in order]
    return reranked + chosen[head_n:]


def _top_dense_score(
    stored: StoredIndex,
    chosen: list[tuple[int, float, dict[str, int]]],
    dense_by_position: dict[int, float],
    query: str,
) -> float:
    top = chosen[0][0]
    cached = dense_by_position.get(top)
    if cached is not None:
        return cached
    return _cosine(stored, top, query)


def _cosine(stored: StoredIndex, position: int, query: str) -> float:
    embedder = _embedder(stored)
    vector = np.ascontiguousarray(embedder.encode([query], query=True), dtype=np.float32)
    faiss.normalize_L2(vector)
    row = np.asarray(stored.faiss_index.reconstruct(position), dtype=np.float32)
    return float(row @ vector[0])


def _metadata_books() -> dict[str, dict[str, str]]:
    path = REPO_ROOT / "corpus" / "metadata" / "books.json"
    if not path.is_file():
        return {}
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        return {}
    catalog: dict[str, dict[str, str]] = {}
    for item in raw:
        if not isinstance(item, dict):
            continue
        book_id = item.get("id")
        if not isinstance(book_id, str) or not book_id.strip():
            continue
        catalog[book_id] = {
            "title": str(item.get("title") or ""),
            "short_title": str(item.get("short_title") or ""),
            "subject": str(item.get("subject") or ""),
        }
    return catalog


def _indexed_rows(path: Path) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if row.get("in_retrieval_index") is True:
            rows.append(row)
    return rows


def _bm25(stored: StoredIndex, allowed: list[int], query_tokens: list[str], pool: int) -> list[tuple[int, float]]:
    if not allowed or not query_tokens:
        return []
    model = BM25Okapi([stored.tokens[position] for position in allowed])
    scores = model.get_scores(query_tokens)
    order = sorted(range(len(allowed)), key=lambda slot: (-float(scores[slot]), allowed[slot]))
    return [(allowed[slot], float(scores[slot])) for slot in order[:pool]]


def _dense(stored: StoredIndex, allowed: list[int], query: str, pool: int) -> list[tuple[int, float]]:
    if not allowed:
        return []
    embedder = _embedder(stored)
    vector = np.ascontiguousarray(embedder.encode([query], query=True), dtype=np.float32)
    faiss.normalize_L2(vector)
    dense = stored.faiss_index
    if len(allowed) == len(stored.chunks):
        scores, ids = dense.search(vector, min(pool, len(stored.chunks)))
        ranked: list[tuple[int, float]] = []
        for score, position in zip(scores[0], ids[0]):
            if int(position) < 0:
                continue
            ranked.append((int(position), float(score)))
        return ranked
    matrix = np.vstack([dense.reconstruct(position) for position in allowed]).astype(np.float32)
    scores = matrix @ vector[0]
    order = sorted(range(len(allowed)), key=lambda slot: (-float(scores[slot]), allowed[slot]))
    return [(allowed[slot], float(scores[slot])) for slot in order[:pool]]


def _embedder(stored: StoredIndex) -> HashEmbedder | object:
    if stored.embedder is not None:
        return stored.embedder
    name = str(stored.config.get("embedder", ""))
    if name == "hash":
        stored.embedder = HashEmbedder(int(stored.config["dimension"]))
    else:
        path = models_dir() / name
        if not path.is_dir():
            stored.embedder = load_local_embedder()
        else:
            stored.embedder = LocalEmbedder(path, name, str(stored.config.get("query_prefix", "")))
    return stored.embedder


def _gate_name(stored: StoredIndex) -> str:
    raw = stored.config.get("low_confidence", {})
    if isinstance(raw, dict) and raw.get("gate"):
        return str(raw["gate"])
    return "dense_cosine"


def _chunk_id(stored: StoredIndex, position: int) -> str:
    return str(stored.chunks[position]["chunk_id"])


def _keeps(row: dict[str, object], book_id: str | None, subject: str | None) -> bool:
    if book_id is not None and str(row.get("book_id")) != book_id:
        return False
    if subject is not None and str(row.get("subject")) != subject:
        return False
    return True


def _canonical_subject(subject: str | None) -> str | None:
    if subject is None:
        return None
    lowered = subject.strip().lower()
    if lowered == "math":
        return "mathematics"
    if lowered in {"mathematics", "physics"}:
        return lowered
    raise ValueError("subject must be math or physics")


def _threshold(stored: StoredIndex, override: float | None) -> float | None:
    if override is not None:
        return override
    raw = stored.config.get("low_confidence", {})
    if not isinstance(raw, dict):
        return None
    gate = str(raw.get("gate") or "dense_cosine")
    value = raw.get(gate)
    if value is None:
        return None
    return float(value)


def _hit(
    row: dict[str, object],
    score: float,
    ranks: dict[str, int],
    *,
    low_confidence: bool,
    dense_score: float | None,
) -> dict[str, object]:
    passage = _passage(row)
    passage["score"] = score
    passage["dense_score"] = dense_score
    passage["ranks"] = {"bm25": ranks.get("bm25"), "dense": ranks.get("dense")}
    passage["low_confidence"] = low_confidence
    return passage


def _passage(row: dict[str, object]) -> dict[str, object]:
    return {
        "chunk_id": row.get("chunk_id"),
        "book": row.get("title"),
        "book_id": row.get("book_id"),
        "chapter": row.get("chapter_title"),
        "chapter_number": row.get("chapter_number"),
        "section": row.get("section_number"),
        "section_title": row.get("section_title"),
        "content_type": row.get("content_type"),
        "anchor_url": row.get("anchor_url"),
        "parent_section_id": row.get("parent_section_id"),
        "part": row.get("part"),
        "page": row.get("page"),
        "text": row.get("text"),
        "subject": row.get("subject"),
    }
