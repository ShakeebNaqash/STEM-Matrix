import json

import pytest
from fastapi.testclient import TestClient

import app.api.main as main
from app.orchestrator.chat import OUT_OF_SCOPE_ANSWER, ChatPipeline
from app.orchestrator.model_client import OllamaModelClient, ScriptedMockModelClient
from app.orchestrator.router import QuestionRouter
from app.orchestrator.self_healing import SelfHealingSolver
from app.retrieval.index import load_index, search
from app.schemas.models import SolverRequest
from app.solvers.dispatcher import SolverDispatcher

FORCE = "Calculate the force for mass of 2 kg and acceleration of 3 m/s^2"
ASYMPTOTE = "What is a vertical asymptote?"

HIT = {
    "chunk_id": "calc-1",
    "book": "Calculus Volume 1",
    "book_id": "openstax-calculus-volume-1",
    "chapter": "Limits",
    "section": "2.2",
    "section_title": "The Limit Laws",
    "page": 12,
    "text": "A vertical asymptote is the line the function approaches.",
}


def _pipeline(answers: list[str], hits: list[dict[str, object]] | None = None, max_attempts: int = 2):
    calls: list[dict[str, object]] = []

    def search(query: str, **kwargs: object) -> list[dict[str, object]]:
        calls.append({"query": query, **kwargs})
        return list(hits or [])

    mock = ScriptedMockModelClient(answers)
    healer = SelfHealingSolver(SolverDispatcher(), model_client=mock, max_attempts=max_attempts)
    return ChatPipeline(QuestionRouter(), search, mock, healer), mock, calls


def _by_name(events: list[tuple[str, dict]], name: str) -> list[dict]:
    return [payload for event, payload in events if event == name]


def test_textbook_path_keeps_hybrid_settings_and_checks_citations() -> None:
    pipeline, mock, calls = _pipeline(["A vertical asymptote is the line the function approaches [1]."], [HIT])
    events = list(pipeline.events(ASYMPTOTE, book_id="openstax-calculus-volume-1", subject="Engineering mathematics"))
    assert [name for name, _ in events] == ["meta", "segment", "done"]
    assert calls[0]["mode"] == "hybrid"
    assert calls[0]["k"] == 5
    assert calls[0]["rerank"] is False
    assert "min_score" not in calls[0]
    assert calls[0]["subject"] == "mathematics"
    assert calls[0]["book_id"] == "openstax-calculus-volume-1"
    meta = events[0][1]
    assert meta["mode"] == "textbook_qa"
    assert meta["retrieval_note"] == "Retrieved 1 passages."
    segment = events[1][1]
    assert segment["source_type"] == "textbook"
    assert segment["citations"] == [{
        "book": "Calculus Volume 1",
        "chapter": "Limits",
        "section": "2.2",
        "page": 12,
        "chunk_id": "calc-1",
    }]
    assert mock.calls[0]["feedback"] is None


def test_textbook_citation_outside_the_retrieved_list_is_model() -> None:
    pipeline, _, _ = _pipeline(["See passage [2]."], [HIT])
    events = list(pipeline.events(ASYMPTOTE))
    segment = _by_name(events, "segment")[0]
    assert segment["source_type"] == "model"
    assert segment["citations"] == []


def test_textbook_answer_without_a_marker_is_model() -> None:
    pipeline, _, _ = _pipeline(["A vertical asymptote is a line."], [HIT])
    segment = _by_name(list(pipeline.events(ASYMPTOTE)), "segment")[0]
    assert segment["source_type"] == "model"
    assert segment["citations"] == []


def test_null_page_stays_textbook_and_keeps_the_chunk() -> None:
    hit = dict(HIT)
    hit["page"] = None
    pipeline, _, _ = _pipeline(["A vertical asymptote is the line the function approaches [1]."], [hit])
    segment = _by_name(list(pipeline.events(ASYMPTOTE)), "segment")[0]
    assert segment["source_type"] == "textbook"
    assert segment["citations"] == [{
        "book": "Calculus Volume 1",
        "chapter": "Limits",
        "section": "2.2",
        "page": None,
        "chunk_id": "calc-1",
    }]


def test_single_passage_context_uses_the_training_format() -> None:
    class ContextModel:
        def __init__(self) -> None:
            self.context = ""

        def answer_problem(self, question: str, feedback: str | None = None) -> str:
            raise AssertionError("textbook context should use complete")

        def complete(self, question: str, context: str = "", feedback: str | None = None) -> str:
            self.context = context
            return "A vertical asymptote is the line the function approaches [1]."

    model = ContextModel()
    healer = SelfHealingSolver(SolverDispatcher(), model_client=None, max_attempts=1)
    pipeline = ChatPipeline(QuestionRouter(), lambda *args, **kwargs: [HIT], model, healer)
    segment = _by_name(list(pipeline.events(ASYMPTOTE)), "segment")[0]
    assert model.context == HIT["text"]
    assert segment["source_type"] == "textbook"


def test_out_of_scope_refuses_without_retrieval_or_the_model() -> None:
    pipeline, mock, calls = _pipeline(["9"])
    events = list(pipeline.events("Who won the football match?"))
    assert [name for name, _ in events] == ["meta", "segment", "done"]
    assert events[0][1]["mode"] == "out_of_scope"
    assert events[1][1]["source_type"] == "model"
    assert events[1][1]["text"] == OUT_OF_SCOPE_ANSWER
    assert events[1][1]["citations"] == []
    assert calls == []
    assert mock.calls == []


def test_problem_path_verifies_on_retry_and_feeds_the_solver_result_back() -> None:
    pipeline, mock, calls = _pipeline(["4", "6"])
    events = list(pipeline.events(FORCE))
    assert calls == []
    attempts = _by_name(events, "attempt")
    assert [item["matched"] for item in attempts] == [False, True]
    assert attempts[0]["model_answer"] == "4"
    assert attempts[1]["model_answer"] == "6"
    assert attempts[0]["solver"] == "physics_force"
    assert attempts[0]["solver_answer"] == "6.0"
    assert "6.0" in str(mock.calls[1]["feedback"])
    assert mock.calls[0]["feedback"] is None
    segments = _by_name(events, "segment")
    assert segments == [{
        "id": "seg-1",
        "text": "6",
        "source_type": "solver",
        "citations": [],
    }]
    assert _by_name(events, "solver_result")[0]["status"] == "verified"
    assert events[0][1]["mode"] == "problem_solving"


def test_problem_path_stops_when_attempts_are_used_up() -> None:
    pipeline, mock, _ = _pipeline(["1", "2"], max_attempts=1)
    events = list(pipeline.events(FORCE))
    attempts = _by_name(events, "attempt")
    assert [item["matched"] for item in attempts] == [False, False]
    assert len(mock.calls) == 2
    assert "6.0" in str(mock.calls[1]["feedback"])
    segments = _by_name(events, "segment")
    assert [item["source_type"] for item in segments] == ["model", "solver"]
    assert segments[0]["text"] == "2"
    assert segments[1]["text"] == "6"
    assert _by_name(events, "solver_result")[0]["status"] == "solver_result_unmatched"
    assert _by_name(events, "done")[0]["note"]


def test_problem_path_accepts_a_solver_request_from_the_model() -> None:
    request = SolverRequest(
        request_id="c",
        solver="definite_integral",
        expression="x**2",
        lower_bound=0,
        upper_bound=3,
    )
    pipeline, _, calls = _pipeline([request.model_dump_json(), "9"])
    events = list(pipeline.events("Integrate x**2 from 0 to 3"))
    assert calls == []
    attempts = _by_name(events, "attempt")
    assert attempts[-1]["matched"] is True
    assert attempts[-1]["solver"] == "definite_integral"
    assert attempts[-1]["params"]["expression"] == "x**2"
    assert _by_name(events, "segment")[-1]["source_type"] == "solver"
    assert _by_name(events, "segment")[-1]["text"] == "9"
    assert _by_name(events, "solver_result")[0]["status"] == "verified"


def test_complex_eigenvalues_ask_for_clarification() -> None:
    pipeline, _, calls = _pipeline(["maybe 4"])
    question = "What is the largest eigenvalue of the matrix [[0, -1], [1, 0]]?"
    events = list(pipeline.events(question))
    assert calls == []
    assert _by_name(events, "attempt") == []
    assert _by_name(events, "segment") == []
    clarification = _by_name(events, "clarification")[0]
    assert clarification["message"] == "These eigenvalues are complex, so I can't pick a single largest real value."
    assert "solver" not in [item["source_type"] for item in _by_name(events, "segment")]


def test_unmapped_problem_asks_for_clarification_without_the_model_text() -> None:
    pipeline, _, calls = _pipeline(["maybe 4"])
    events = list(pipeline.events("Calculate the eigenvalue of a matrix"))
    assert calls == []
    assert _by_name(events, "attempt") == []
    assert _by_name(events, "segment") == []
    clarification = _by_name(events, "clarification")[0]
    assert clarification["message"]
    assert clarification["supported_patterns"]
    assert "maybe 4" not in str(events)


def test_failed_solver_shows_the_failure_and_not_the_model_number() -> None:
    pipeline, _, calls = _pipeline(["Final answer: 0"])
    events = list(pipeline.events("What is the integral of 1/t from -2 to 2?"))
    assert calls == []
    assert _by_name(events, "segment") == []
    outcome = _by_name(events, "solver_result")[0]
    assert outcome["status"] == "failed"
    assert outcome["note"] == "Solver did not produce a usable result; it is not labelled verified."
    assert "Final answer: 0" not in str(events)
    assert _by_name(events, "done")[0]["note"] == outcome["note"]


def test_chat_route_streams_the_textbook_events(monkeypatch: pytest.MonkeyPatch) -> None:
    pipeline, _, _ = _pipeline(["A vertical asymptote is the line the function approaches [1]."], [HIT])
    monkeypatch.setattr(main, "chat_pipeline", pipeline)
    response = TestClient(main.app).post(
        "/api/chat",
        json={
            "question": ASYMPTOTE,
            "subject": "Physics",
            "book_id": None,
            "history": [],
        },
    )
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    events = _parse_sse(response.text)
    assert [name for name, _ in events] == ["meta", "segment", "done"]
    assert events[1][1]["source_type"] == "textbook"
    assert events[1][1]["citations"][0]["page"] == 12


def test_chat_route_refuses_out_of_scope() -> None:
    response = TestClient(main.app).post("/api/chat", json={"question": "What is the football score today?"})
    assert response.status_code == 200
    events = _parse_sse(response.text)
    assert events[0][1]["mode"] == "out_of_scope"
    assert events[1][1]["text"] == OUT_OF_SCOPE_ANSWER
    assert events[1][1]["source_type"] == "model"


def test_live_model_chat_skips_when_unavailable() -> None:
    client = OllamaModelClient.from_env()
    if not client.reachable():
        pytest.skip("No real model is available")
    try:
        load_index()
    except FileNotFoundError:
        pytest.skip("Retrieval index is not available")
    pipeline = ChatPipeline(
        QuestionRouter(),
        search,
        client,
        SelfHealingSolver(SolverDispatcher(), model_client=client, max_attempts=1),
    )
    events = list(pipeline.events(ASYMPTOTE))
    assert events[0][0] == "meta"
    assert events[0][1]["mode"] == "textbook_qa"
    assert str(events[0][1]["retrieval_note"]).startswith("Retrieved ")
    assert events[-1][0] == "done"
    segments = [payload for name, payload in events if name == "segment"]
    assert len(segments) == 1
    text = segments[0]["text"].strip()
    assert text
    assert "No SLM client is configured" not in text
    assert not text.startswith("Ollama")
    assert segments[0]["source_type"] in {"textbook", "model"}


def _parse_sse(text: str) -> list[tuple[str, dict]]:
    events: list[tuple[str, dict]] = []
    for block in text.split("\n\n"):
        if not block.strip():
            continue
        name = ""
        data = ""
        for line in block.splitlines():
            if line.startswith("event:"):
                name = line.split(":", 1)[1].strip()
            elif line.startswith("data:"):
                data = line.split(":", 1)[1].strip()
        events.append((name, json.loads(data)))
    return events
