"""FastAPI app implementing frontend/API_CONTRACT.md. Run: uvicorn app.api.main:app --port 8000"""
from __future__ import annotations
import json, time
from pathlib import Path
from typing import Any
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, ConfigDict, Field
from .. import pipeline, practice, seed
from ..solvers import SOLVER_NAMES

app = FastAPI(title="StemMatrix backend", version="0.1.0")
DATA = Path(__file__).resolve().parents[2] / "data"


class ChatHistoryTurn(BaseModel):
    role: str
    text: str


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    subject: str | None = None
    book_id: str | None = None
    history: list[ChatHistoryTurn] = []


class PracticeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    topic: str | None = None
    count: int = Field(default=5, ge=1, le=20)
    types: list[str] | None = None
    book_id: str | None = None
    chapter_id: str | None = None


class GradeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question_id: str
    submitted_value: float | None = None
    answer: str | list[str] | None = None


@app.get("/api/health")
def health():
    m = pipeline.model
    return {"status": "ok", "model_configured": m.configured, "model_mode": m.mode, "model_note": m.note, "solvers": SOLVER_NAMES}


@app.post("/api/chat")
def chat(req: ChatRequest):
    def stream():
        try:
            for event, data in pipeline.answer(req.question, req.subject, req.book_id):
                yield f"event: {event}\ndata: {json.dumps(data)}\n\n"
        except Exception:
            yield f"event: error\ndata: {json.dumps({'message': 'The answer was cut off. Ask again.'})}\n\n"
    return StreamingResponse(stream(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no"})


@app.get("/api/books")
def books():
    return pipeline.corpus.book_list()


@app.get("/api/sources/{chunk_id}")
def sources(chunk_id: str):
    s = pipeline.corpus.source(chunk_id)
    if not s:
        raise HTTPException(404, "Passage not found.")
    return s


@app.get("/api/flashcards")
def flashcards():
    out = []
    for i, (front, math, back, cid) in enumerate(seed.FLASHCARDS, 1):
        # The curated cards use seed chunk IDs. With a real corpus loaded those
        # IDs are absent, so fall back to the best matching real passage.
        p = pipeline.corpus.by_id.get(cid)
        if not p:
            hits = pipeline.corpus.search(front, 1)
            p = hits[0] if hits else None
        if not p:
            continue
        b = pipeline.corpus.books[p["book_id"]]
        card: dict[str, Any] = {"id": f"card_{i}", "subject": b["subject"], "book": b["title"], "chapter": p["chapter"],
                                "front": front, "back": back, "citation": pipeline.corpus.citation(p)}
        if math:
            card["front_math"] = math
        out.append(card)
    return out


@app.get("/api/practice/capabilities")
def capabilities():
    return {"types": ["mcq", "nat"], "filters": {"book": False, "chapter": False}}


@app.post("/api/practice")
def make_practice(req: PracticeRequest):
    return {"questions": practice.generate(req.types, req.count)}


@app.post("/api/practice/grade")
def grade(req: GradeRequest):
    submitted = req.submitted_value if req.submitted_value is not None else req.answer
    if submitted is None:
        raise HTTPException(422, "Provide submitted_value or answer.")
    result = practice.grade(req.question_id, submitted)
    if result is None:
        raise HTTPException(404, "Unknown question.")
    return result


@app.post("/api/feedback")
def feedback(body: dict):
    if "message_id" not in body or "vote" not in body:
        raise HTTPException(422, "message_id and vote are required.")
    DATA.mkdir(exist_ok=True)
    with (DATA / "feedback.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps({**body, "received_at": time.time()}) + "\n")
    return {"recorded": True}
