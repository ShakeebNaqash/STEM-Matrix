import json
import socket
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.retrieval.embedders import HashEmbedder
from app.retrieval.index import build_index, clear_index_cache, load_index, search
from app.retrieval.paths import index_dir, models_dir
from app.retrieval.rrf import reciprocal_rank_fusion
from app.retrieval.tokenize import tokenize


def test_tokenizer_keeps_math_tokens_and_lowercases_prose() -> None:
    tokens = tokenize(r"Find \sin x and \nabla \cdot E using Equation 4.1")
    assert "\\sin" in tokens
    assert "\\nabla" in tokens
    assert "\\cdot" in tokens
    assert "4.1" in tokens
    assert "x" in tokens
    assert "find" in tokens
    assert "Find" not in tokens
    assert tokenize("The Derivative OF sine") == ["the", "derivative", "of", "sine"]


def test_rrf_adds_reciprocal_ranks() -> None:
    fused = reciprocal_rank_fusion({"bm25": ["d1", "d2", "d3"], "dense": ["d3", "d1"]}, k=60)
    scores = {doc_id: score for doc_id, score, _ranks in fused}
    assert scores["d1"] == pytest.approx(1 / 61 + 1 / 62)
    assert scores["d3"] == pytest.approx(1 / 61 + 1 / 63)
    assert scores["d2"] == pytest.approx(1 / 62)
    assert [doc_id for doc_id, _score, _ranks in fused] == ["d1", "d3", "d2"]
    assert fused[0][2] == {"bm25": 1, "dense": 2}
    assert fused[1][2] == {"bm25": 3, "dense": 1}
    assert fused[2][2] == {"bm25": 2}


def _row(chunk_id: str, book_id: str, subject: str, text: str, *, indexed: bool = True) -> dict[str, object]:
    return {
        "chunk_id": chunk_id,
        "book_id": book_id,
        "title": book_id,
        "subject": subject,
        "page": None,
        "text": text,
        "chapter_number": 1,
        "chapter_title": "Chapter",
        "section_number": "1.1",
        "section_title": "Section",
        "content_type": "prose",
        "anchor_url": "https://openstax.org/books/example",
        "parent_section_id": None,
        "part": None,
        "in_retrieval_index": indexed,
    }


def _write_chunks(path: Path) -> None:
    rows = [
        _row("math-1", "openstax-calculus-volume-1", "mathematics", r"The derivative of sine is \sin and the slope of the tangent line."),
        _row("phys-1", "openstax-university-physics-volume-2", "physics", "The electric field inside a conductor in electrostatic equilibrium vanishes."),
        _row("skip-1", "openstax-calculus-volume-1", "mathematics", "Exercise answer that must stay out of the index.", indexed=False),
    ]
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


def test_index_round_trip_and_filters(tmp_path: Path) -> None:
    chunks = tmp_path / "chunks.jsonl"
    _write_chunks(chunks)
    out = tmp_path / "index"
    build_index(chunks, out, HashEmbedder())
    clear_index_cache()
    loaded = load_index(out)
    assert len(loaded.chunks) == 2
    hits = search("derivative of sine", mode="bm25", k=2, directory=out)
    assert hits[0]["chunk_id"] == "math-1"
    assert hits[0]["book"] == "openstax-calculus-volume-1"
    assert hits[0]["section"] == "1.1"
    assert "text" in hits[0]
    reloaded = search("derivative of sine", mode="hybrid", k=2, index=load_index(out))
    assert reloaded[0]["chunk_id"] == "math-1"
    physics = search("electric field inside a conductor", mode="hybrid", k=2, subject="physics", directory=out)
    assert [hit["chunk_id"] for hit in physics] == ["phys-1"]
    math_only = search("electric field inside a conductor", mode="bm25", k=2, subject="math", directory=out)
    assert all(hit["book_id"] == "openstax-calculus-volume-1" for hit in math_only)
    assert all(hit["chunk_id"] != "skip-1" for hit in search("exercise answer", mode="bm25", k=5, directory=out))


def test_query_does_not_open_a_socket(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    chunks = tmp_path / "chunks.jsonl"
    _write_chunks(chunks)
    out = tmp_path / "index"
    build_index(chunks, out, HashEmbedder())

    def explode(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("query path opened a socket")

    monkeypatch.setattr(socket, "socket", explode)
    monkeypatch.setattr(socket, "create_connection", explode)
    hits = search("electric field conductor", mode="hybrid", k=1, subject="physics", directory=out)
    assert hits[0]["chunk_id"] == "phys-1"


def test_saved_model_query_makes_no_network_calls() -> None:
    model = models_dir() / "bge-small-en-v1.5"
    if not model.is_dir() or not (index_dir() / "index.faiss").is_file():
        pytest.skip("local embedding model has not been downloaded")
    script = """
import os
import socket

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["HF_DATASETS_OFFLINE"] = "1"

def explode(*_args, **_kwargs):
    raise AssertionError("query path opened a socket")

socket.getaddrinfo = explode
socket.create_connection = explode
socket.socket.connect = explode
socket.socket.connect_ex = explode

from app.retrieval.index import clear_index_cache, search
clear_index_cache()
hits = search("What is a vertical asymptote?", mode="dense", k=1)
assert hits[0]["section"] == "2.2"
"""
    completed = subprocess.run([sys.executable, "-c", script], check=False, capture_output=True, text=True)
    assert completed.returncode == 0, completed.stderr


def test_retrieve_routes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    chunks = tmp_path / "chunks.jsonl"
    _write_chunks(chunks)
    out = tmp_path / "index"
    build_index(chunks, out, HashEmbedder())
    monkeypatch.setenv("STEMMATRIX_INDEX_DIR", str(out))
    clear_index_cache()
    from app.api.main import app

    client = TestClient(app)
    books = client.get("/api/books")
    assert books.status_code == 200
    assert {item["book_id"] for item in books.json()["books"]} == {
        "openstax-calculus-volume-1",
        "openstax-university-physics-volume-2",
    }
    missing = client.get("/api/sources/skip-1")
    assert missing.status_code == 404
    found = client.get("/api/sources/phys-1")
    assert found.status_code == 200
    assert found.json()["section_title"] == "Section"
    calculus = next(item for item in books.json()["books"] if item["book_id"] == "openstax-calculus-volume-1")
    assert calculus["title"] == "Calculus Volume 1"
    assert calculus["short_title"] == "Calculus Vol 1"
    assert calculus["chapters"] == [{"id": "1", "title": "Chapter"}]
    retrieved = client.post("/api/retrieve", json={"query": "derivative of sine", "k": 1, "mode": "bm25", "subject": "math"})
    assert retrieved.status_code == 200
    body = retrieved.json()
    assert body["hits"][0]["chunk_id"] == "math-1"
    assert body["hits"][0]["ranks"]["bm25"] == 1


def test_chat_rejects_an_unknown_book_id(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    chunks = tmp_path / "chunks.jsonl"
    _write_chunks(chunks)
    out = tmp_path / "index"
    build_index(chunks, out, HashEmbedder())
    monkeypatch.setenv("STEMMATRIX_INDEX_DIR", str(out))
    clear_index_cache()
    from app.api.main import app, chat_pipeline

    calls: list[str | None] = []

    def events(question: str, *, book_id: str | None = None, subject: str | None = None):
        del question, subject
        calls.append(book_id)
        yield ("done", {})

    monkeypatch.setattr(chat_pipeline, "events", events)
    client = TestClient(app)
    rejected = client.post("/api/chat", json={"question": "What is a vertical asymptote?", "book_id": "calc-1"})
    assert rejected.status_code == 200
    assert rejected.headers["content-type"].startswith("text/event-stream")
    assert "event: error" in rejected.text
    assert "Unknown book id: calc-1." in rejected.text
    assert calls == []
    accepted = client.post(
        "/api/chat",
        json={"question": "What is a vertical asymptote?", "book_id": "openstax-calculus-volume-1"},
    )
    assert calls == ["openstax-calculus-volume-1"]
    assert "Unknown book id" not in accepted.text
