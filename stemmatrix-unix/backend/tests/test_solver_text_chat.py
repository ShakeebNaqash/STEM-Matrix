from app.orchestrator.chat import ChatPipeline
from app.orchestrator.router import QuestionRouter
from app.orchestrator.self_healing import SelfHealingSolver, usable_solver_text
from app.schemas.models import SolverRequest
from app.solvers.dispatcher import SolverDispatcher
from app.solvers.question_map import solver_text


class RecordingRequestModel:
    def __init__(self, payload: dict[str, str]) -> None:
        self.payload = payload
        self.questions: list[str] = []

    def ask(self, question: str) -> dict[str, str] | None:
        self.questions.append(question)
        return dict(self.payload)


def _pipeline(payload: dict[str, str]) -> ChatPipeline:
    return ChatPipeline(
        QuestionRouter(),
        lambda *_args, **_kwargs: [],
        None,
        SelfHealingSolver(SolverDispatcher(), model_client=None, max_attempts=0),
        request_model=RecordingRequestModel(payload),
    )


def _segments(question: str, payload: dict[str, str]) -> list[dict]:
    events = list(_pipeline(payload).events(question))
    return [body for name, body in events if name == "segment"]


def test_chat_shows_an_expression_result_without_model_prose() -> None:
    question = "Differentiate g(w) = 2*w**3 - w with respect to w."
    payload = {
        "operation": "derivative",
        "expression": "2*w**3 - w",
        "variable": "w",
        "lower": "",
        "upper": "",
        "point": "",
        "matrix": "",
        "rounding": "",
        "select": "",
    }
    segments = _segments(question, payload)
    assert len(segments) == 1
    assert segments[0]["source_type"] == "solver"
    assert "6*w**2" in segments[0]["text"]
    assert segments[0]["interpretation"]
    assert segments[0]["numeric"] is False
    assert all(item["source_type"] != "model" for item in segments)


def test_chat_shows_a_list_of_roots() -> None:
    question = "What are the roots of the polynomial p**2 - 7*p + 10?"
    payload = {
        "operation": "polynomial_roots",
        "expression": "p**2 - 7*p + 10",
        "variable": "p",
        "lower": "",
        "upper": "",
        "point": "",
        "matrix": "",
        "rounding": "",
        "select": "",
    }
    segments = _segments(question, payload)
    assert len(segments) == 1
    assert segments[0]["source_type"] == "solver"
    assert "2" in segments[0]["text"] and "5" in segments[0]["text"]
    assert segments[0]["numeric"] is False


def test_chat_shows_a_matrix_result() -> None:
    question = "Find the inverse of [[4, 1], [2, 3]]."
    payload = {
        "operation": "matrix_inverse",
        "expression": "",
        "variable": "",
        "lower": "",
        "upper": "",
        "point": "",
        "matrix": "[[4, 1], [2, 3]]",
        "rounding": "",
        "select": "",
    }
    segments = _segments(question, payload)
    assert len(segments) == 1
    assert segments[0]["source_type"] == "solver"
    assert "[" in segments[0]["text"]
    assert segments[0]["numeric"] is False


def test_untrusted_non_number_result_still_fails() -> None:
    request = SolverRequest(
        request_id="diff-1",
        solver="differentiate",
        expression="2*w**3 - w",
        variable="w",
    )
    result = SelfHealingSolver(SolverDispatcher()).solve(
        request,
        question="Differentiate g(w) = 2*w**3 - w with respect to w.",
    )
    assert result.status == "failed"


def test_trusted_non_number_result_is_verified() -> None:
    question = "Differentiate g(w) = 2*w**3 - w with respect to w."
    request = SolverRequest(
        request_id="diff-2",
        solver="differentiate",
        expression="2*w**3 - w",
        variable="w",
    )
    result = SelfHealingSolver(SolverDispatcher()).solve(request, question=question, trusted=True)
    assert result.status == "verified"
    assert result.attempts == []
    assert solver_text(question, result.solver_result) is not None


def test_a_number_still_uses_the_match_check() -> None:
    request = SolverRequest(
        request_id="int-1",
        solver="definite_integral",
        expression="x**2",
        lower_bound=0,
        upper_bound=3,
    )
    matched = SelfHealingSolver(SolverDispatcher()).solve(request, initial_model_answer="9", trusted=True)
    unmatched = SelfHealingSolver(SolverDispatcher(), max_attempts=0).solve(
        request,
        initial_model_answer="12",
        trusted=True,
    )
    assert matched.status == "verified"
    assert unmatched.status == "solver_result_unmatched"


def test_long_or_error_like_solver_text_is_refused() -> None:
    assert usable_solver_text("6*w**2 - 1") is True
    assert usable_solver_text("x" * 2001) is False
    assert usable_solver_text("Traceback: solver error") is False
    assert usable_solver_text("Invalid input: expression could not be parsed") is False
