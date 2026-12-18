import json

import httpx

from app.orchestrator.model_client import NoModelConfigured
from app.orchestrator.model_client import OllamaModelClient
from app.orchestrator.model_client import build_model_client
from app.orchestrator.model_client import completion_flags
from app.orchestrator.model_client import model_is_configured
from prompts import DEFAULT_SYSTEM_PROMPT
from prompts import user_content


def _client(handler) -> OllamaModelClient:
    transport = httpx.MockTransport(handler)
    http = httpx.Client(transport=transport)
    return OllamaModelClient(
        host="http://ollama.test",
        model="stemmatrix",
        timeout=5,
        temperature=0.2,
        http=http,
    )


def test_solver_prompt_matches_training_and_feedback_is_appended():
    seen: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["body"] = json.loads(request.content.decode())
        return httpx.Response(200, json={"message": {"content": "Final answer: 9"}})

    question = "Evaluate the definite integral of x^2 from 0 to 3."
    feedback = "Your answer did not match the deterministic solver result (9)."
    text = _client(handler).answer_problem(question, feedback=feedback)
    body = seen["body"]
    assert isinstance(body, dict)
    assert text == "Final answer: 9"
    assert body["model"] == "stemmatrix"
    assert body["options"] == {"temperature": 0.2}
    messages = body["messages"]
    assert messages[0] == {"role": "system", "content": DEFAULT_SYSTEM_PROMPT}
    expected = user_content({"instruction": question, "input": ""})
    assert messages[1]["content"] == f"{expected}\n\n{feedback}"
    assert expected == question


def test_textbook_prompt_uses_the_context_block():
    seen: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["body"] = json.loads(request.content.decode())
        return httpx.Response(200, json={"message": {"content": "The line is x = 1 [1]."}})

    passage = "Determine the domain, range, and vertical asymptote."
    question = "What does the textbook say about a vertical asymptote?"
    _client(handler).complete(question, context=passage)
    body = seen["body"]
    assert isinstance(body, dict)
    assert body["messages"][1]["content"] == user_content({"instruction": question, "input": passage})


def test_unreachable_ollama_becomes_no_model_configured(monkeypatch):
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=request)

    client = _client(handler)
    assert client.reachable() is False

    monkeypatch.setenv("STEMMATRIX_MODEL", "ollama")
    monkeypatch.setenv("OLLAMA_HOST", "http://127.0.0.1:9")
    monkeypatch.setattr(OllamaModelClient, "reachable", lambda self: False)
    mode, built, note = build_model_client()
    assert mode == "ollama"
    assert isinstance(built, NoModelConfigured)
    assert model_is_configured(built) is False
    assert "not reachable" in note


def test_none_mode_leaves_the_client_unset(monkeypatch):
    monkeypatch.setenv("STEMMATRIX_MODEL", "none")
    mode, built, note = build_model_client()
    assert mode == "none"
    assert built is None
    assert note == "No model client configured"


def test_completion_flags_distinguish_solver_json_and_citations():
    raw = json.dumps(
        {
            "request_id": "smoke",
            "solver": "definite_integral",
            "expression": "x**2",
            "lower_bound": 0,
            "upper_bound": 3,
        }
    )
    assert completion_flags(raw) == (True, False)
    assert completion_flags("The power rule gives x^3/3 [1].") == (False, True)
    assert completion_flags("Final answer: 9") == (False, False)


def test_http_status_error_includes_status_and_body_prefix():
    body = "model runner crashed " + ("x" * 300)

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, text=body)

    try:
        _client(handler).complete("Integrate x squared from 0 to 3.")
    except RuntimeError as exc:
        message = str(exc)
    else:
        raise AssertionError("HTTP 500 should fail")
    assert message == f"Ollama request failed: HTTP 500 {body[:200]}"
    assert len(body[:200]) == 200


def test_empty_ollama_answer_raises():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"message": {"content": "  "}})

    try:
        _client(handler).answer_problem("Integrate x^2 from 0 to 3.")
    except RuntimeError as exc:
        assert "empty" in str(exc)
    else:
        raise AssertionError("empty answer should fail")
