"""Streaming chat pipeline.

Events use the snake_case wire the frontend adapter reads. Mode strings stay
textbook_qa, problem_solving, and out_of_scope. Segment source_type is
textbook, solver, or model.
"""
from __future__ import annotations

import atexit
import json
import os
import re
import sys
import uuid
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any, Never

from app.orchestrator.estimate import ESTIMATE_LINE, ESTIMATE_NOTICE, EstimateModel, display_estimate
from app.orchestrator.model_client import ModelClient, model_is_configured
from app.orchestrator.router import QuestionRouter, looks_like_calculation
from app.orchestrator.self_healing import SelfHealingSolver
from app.schemas.models import QuestionMode, SolverRequest
from app.solvers.core_math import COMPLEX_EIGENVALUES
from app.solvers.domain_stem import interpret_question
from app.solvers.question_map import solver_text
from app.solvers.request_fallback import PreparedCalculation, RequestModel, prepare_model, prepare_regex, question_can_fallback

_FINETUNE = Path(__file__).resolve().parents[4] / "finetune"
if str(_FINETUNE) not in sys.path:
    sys.path.insert(0, str(_FINETUNE))

from prompts import estimate_tokens, fit_passages, passage_input

# Same sentence as finetune/generate_textbook_data.py OUT_OF_SCOPE_ANSWER.
OUT_OF_SCOPE_ANSWER = (
    "That is outside the subjects StemMatrix covers: engineering mathematics and physics."
)
NO_MODEL_TEXT = "No SLM client is configured. Inject a ModelClient to enable repair attempts."
EMPTY_ANSWER = "The answer did not come back, so there is no text."

_CITE = re.compile(r"\[(\d+)\]")
SearchFn = Callable[..., list[dict[str, object]]]
ChatEvent = tuple[str, dict[str, Any]]
REQUEST_MODEL_STATS = {"asked": 0, "accepted": 0, "rejected": 0}


def _print_request_model_stats() -> None:
    if os.environ.get("STEMMATRIX_REQUEST_STATS", "").strip() != "1":
        return
    asked = REQUEST_MODEL_STATS["asked"]
    if asked:
        print(
            "request_model "
            f"asked={asked} accepted={REQUEST_MODEL_STATS['accepted']} "
            f"rejected={REQUEST_MODEL_STATS['rejected']}",
            file=sys.stderr,
            flush=True,
        )


atexit.register(_print_request_model_stats)


class ChatPipeline:
    def __init__(
        self,
        router: QuestionRouter,
        search: SearchFn,
        model: ModelClient | None,
        healer: SelfHealingSolver,
        request_model: RequestModel | None = None,
        estimate_model: EstimateModel | None = None,
    ) -> None:
        self.router = router
        self.search = search
        self.model = model
        self.healer = healer
        self.request_model = request_model
        self.estimate_model = estimate_model

    def events(
        self,
        question: str,
        *,
        book_id: str | None = None,
        subject: str | None = None,
    ) -> Iterator[ChatEvent]:
        message_id = uuid.uuid4().hex
        route = self.router.route(question)
        mode: QuestionMode = route.mode
        if mode == "out_of_scope":
            yield from _out_of_scope(message_id)
            return
        prepared = self._calculation(question)
        if prepared is not None:
            yield from self._solve(message_id, question, prepared, mode)
            return
        if looks_like_calculation(question):
            if self.estimate_model is not None:
                yield from self._estimate(message_id, question, meta_sent=False)
                return
            yield from self._unmapped(message_id, question)
            return
        if mode == "textbook_qa" or mode == "problem_solving":
            yield from self._textbook(message_id, question, book_id=book_id, subject=subject)
            return
        unexpected: Never = mode
        raise RuntimeError(unexpected)

    def _calculation(self, question: str) -> PreparedCalculation | None:
        """Regex mapper first. The copy model runs only when that returns nothing."""
        prepared = prepare_regex(question)
        if prepared is not None:
            return prepared
        if self.request_model is None or not question_can_fallback(question):
            return None
        payload = self.request_model.ask(question)
        REQUEST_MODEL_STATS["asked"] += 1
        if payload is None:
            REQUEST_MODEL_STATS["rejected"] += 1
            return None
        prepared = prepare_model(question, payload)
        if prepared is None:
            REQUEST_MODEL_STATS["rejected"] += 1
            return None
        REQUEST_MODEL_STATS["accepted"] += 1
        return prepared

    def _textbook(
        self,
        message_id: str,
        question: str,
        *,
        book_id: str | None,
        subject: str | None,
    ) -> Iterator[ChatEvent]:
        try:
            hits = self.search(
                question,
                mode="hybrid",
                k=5,
                rerank=False,
                book_id=book_id,
                subject=_search_subject(subject),
            )
        except (FileNotFoundError, ValueError) as exc:
            yield _meta(message_id, "textbook_qa", retrieval_note=str(exc))
            yield _segment("seg-1", str(exc), "model", [])
            yield _done(None)
            return
        note = f"Retrieved {len(hits)} passages."
        try:
            fitted = fit_passages(question, _passages(hits), estimate_tokens)
            answer = self._ask(question, context=passage_input(fitted))
        except RuntimeError as exc:
            yield _meta(message_id, "textbook_qa", retrieval_note=note)
            yield _segment("seg-1", str(exc), "model", [])
            yield _done(None)
            return
        source_type, citations = _citation_check(answer, hits)
        yield _meta(message_id, "textbook_qa", retrieval_note=note)
        yield _segment("seg-1", _shown_text(answer), source_type, citations)
        yield _done(None)

    def _unmapped(self, message_id: str, question: str) -> Iterator[ChatEvent]:
        mapped = interpret_question(question)
        yield _meta(message_id, "problem_solving")
        yield (
            "clarification",
            {
                "message": str(mapped.get("message", "")),
                "supported_patterns": list(mapped.get("supported_patterns") or []),
            },
        )
        yield _done(None)

    def _estimate(self, message_id: str, question: str, *, meta_sent: bool) -> Iterator[ChatEvent]:
        """Base-model working for a problem-solving question with no solver result."""
        if not meta_sent:
            yield _meta(message_id, "problem_solving")
        model = self.estimate_model
        text = ""
        notice = str(getattr(model, "notice", "") or "")
        if model is not None:
            try:
                text = display_estimate(model.complete(question))
            except Exception:
                text = ""
        if not text:
            text = ESTIMATE_NOTICE
        if notice:
            if text.startswith(ESTIMATE_LINE):
                text = f"{ESTIMATE_LINE}\n{notice}{text[len(ESTIMATE_LINE):]}"
            else:
                text = f"{notice}\n\n{text}"
        yield _segment("seg-1", text, "model", [], unverified=True)
        yield _done(None)

    def _solve(
        self,
        message_id: str,
        question: str,
        prepared: PreparedCalculation,
        mode: QuestionMode,
    ) -> Iterator[ChatEvent]:
        yield _meta(message_id, "problem_solving")
        reasoning: str | None = None
        if model_is_configured(self.model):
            try:
                reasoning = self._ask(question, context="")
            except RuntimeError:
                reasoning = None
        request = prepared.request
        result = self.healer.solve(
            request,
            initial_model_answer=reasoning,
            question=question,
            trusted=prepared.source in {"regex", "model"},
        )
        if (
            result.status == "failed"
            and looks_like_calculation(question)
            and self.estimate_model is not None
        ):
            yield from self._estimate(message_id, question, meta_sent=True)
            return
        if result.status == "failed" and result.solver_result.error == COMPLEX_EIGENVALUES:
            yield (
                "clarification",
                {
                    "message": "These eigenvalues are complex, so I can't pick a single largest real value.",
                    "supported_patterns": ["the full list of eigenvalues"],
                },
            )
            yield _done(None)
            return
        for attempt in result.attempts:
            payload = attempt.model_dump()
            payload["solver"] = request.solver
            payload["params"] = _attempt_params(request)
            yield ("attempt", payload)
        last_model = result.attempts[-1].model_answer if result.attempts else reasoning
        exact = solver_text(question, result.solver_result) or result.solver_result.exact_result
        segment_id = 1
        if result.status == "verified" and exact:
            yield _segment(
                f"seg-{segment_id}",
                exact,
                "solver",
                [],
                interpretation=prepared.reading,
                request_source=prepared.source,
                numeric=False if result.solver_result.numeric_result is None else None,
            )
        elif result.status == "solver_result_unmatched" and exact:
            if isinstance(last_model, str) and last_model.strip():
                yield _segment(f"seg-{segment_id}", last_model, "model", [])
                segment_id += 1
            yield _segment(
                f"seg-{segment_id}",
                exact,
                "solver",
                [],
                interpretation=prepared.reading,
                request_source=prepared.source,
            )
        outcome: dict[str, Any] = {
            "status": result.status,
            "solver_result": result.solver_result.model_dump(mode="json"),
        }
        if result.note:
            outcome["note"] = result.note
        if segment_id == 1 and result.status == "failed":
            yield _segment("seg-1", EMPTY_ANSWER, "model", [])
        yield ("solver_result", outcome)
        yield _done(result.note)

    def _ask(self, question: str, *, context: str) -> str:
        if not model_is_configured(self.model) or self.model is None:
            raise RuntimeError(NO_MODEL_TEXT)
        complete = getattr(self.model, "complete", None)
        if complete is not None:
            return str(complete(question, context=context))
        return self.model.answer_problem(question)


def encode_sse(event: str, data: dict[str, Any]) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def _out_of_scope(message_id: str) -> Iterator[ChatEvent]:
    yield _meta(message_id, "out_of_scope")
    yield _segment("seg-1", OUT_OF_SCOPE_ANSWER, "model", [])
    yield _done(None)


def _meta(message_id: str, mode: QuestionMode, *, retrieval_note: str | None = None) -> ChatEvent:
    payload: dict[str, Any] = {"message_id": message_id, "mode": mode}
    if retrieval_note is not None:
        payload["retrieval_note"] = retrieval_note
    return ("meta", payload)


def _segment(
    segment_id: str,
    text: str,
    source_type: str,
    citations: list[dict[str, Any]],
    *,
    interpretation: str | None = None,
    request_source: str | None = None,
    unverified: bool = False,
    numeric: bool | None = None,
) -> ChatEvent:
    payload: dict[str, Any] = {
        "id": segment_id,
        "text": _shown_text(text),
        "source_type": source_type,
        "citations": citations,
    }
    if interpretation:
        payload["interpretation"] = interpretation
    if request_source:
        payload["request_source"] = request_source
    if unverified:
        payload["unverified"] = True
    if numeric is not None:
        payload["numeric"] = numeric
    return ("segment", payload)


def _shown_text(text: str) -> str:
    if text.strip():
        return text
    return EMPTY_ANSWER


def _done(note: str | None) -> ChatEvent:
    if note:
        return ("done", {"note": note})
    return ("done", {})


def _search_subject(subject: str | None) -> str | None:
    if subject is None:
        return None
    lowered = subject.strip().lower()
    if lowered in {"math", "mathematics", "engineering mathematics"}:
        return "mathematics"
    if lowered == "physics":
        return "physics"
    return None


def _passages(hits: list[dict[str, object]]) -> list[dict[str, str]]:
    passages: list[dict[str, str]] = []
    for hit in hits:
        section = str(hit.get("section") or "")
        title = str(hit.get("section_title") or "")
        passages.append(
            {
                "book": str(hit.get("book") or hit.get("book_id") or ""),
                "section": section,
                "section_title": title,
                "text": str(hit.get("text") or ""),
            }
        )
    return passages


def _citation_check(answer: str, hits: list[dict[str, object]]) -> tuple[str, list[dict[str, Any]]]:
    """Map [n] onto the retrieved list. A marker past that list drops the label to model.

    page is null when the chunk has no page. The citation still carries the chunk id.
    """
    numbers = [int(match) for match in _CITE.findall(answer)]
    if not numbers:
        return "model", []
    citations: list[dict[str, Any]] = []
    seen: set[int] = set()
    for number in numbers:
        index = number - 1
        if index < 0 or index >= len(hits):
            return "model", []
        hit = hits[index]
        chunk_id = hit.get("chunk_id")
        if not isinstance(chunk_id, str) or not chunk_id.strip():
            return "model", []
        if number in seen:
            continue
        seen.add(number)
        page = hit.get("page")
        citations.append(
            {
                "book": str(hit.get("book") or ""),
                "chapter": str(hit.get("chapter") or ""),
                "section": str(hit.get("section") or hit.get("section_title") or ""),
                "page": page if isinstance(page, int) and not isinstance(page, bool) else None,
                "chunk_id": chunk_id,
            }
        )
    return "textbook", citations


def _attempt_params(request: SolverRequest) -> dict[str, str | int | float | bool]:
    params: dict[str, str | int | float | bool] = {}
    if request.expression:
        params["expression"] = request.expression
    if request.lower_bound is not None:
        params["lower_bound"] = request.lower_bound
    if request.upper_bound is not None:
        params["upper_bound"] = request.upper_bound
    for key, value in request.extra_params.items():
        if isinstance(value, bool) or isinstance(value, (str, int, float)):
            params[key] = value
    return params
