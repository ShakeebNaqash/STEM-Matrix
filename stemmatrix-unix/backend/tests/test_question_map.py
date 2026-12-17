import json
import math
from pathlib import Path

from app.orchestrator.router import QuestionRouter
from app.schemas.models import SolverRequest
from app.solvers.dispatcher import SolverDispatcher
from app.solvers.domain_stem import interpret_question
from app.solvers.question_map import solver_text

_PROBLEMS = Path(__file__).resolve().parents[3] / "eval" / "data" / "problems.jsonl"
_ROWS = {
    row["id"]: row
    for row in (json.loads(line) for line in _PROBLEMS.read_text(encoding="utf-8").splitlines() if line.strip())
}


def _shown(problem_id: str) -> float:
    question = _ROWS[problem_id]["question"]
    mapped = interpret_question(question)
    assert mapped.get("status") != "needs_clarification"
    body = {key: value for key, value in mapped.items() if key != "confidence"}
    body["request_id"] = problem_id
    response = SolverDispatcher().dispatch(SolverRequest.model_validate(body))
    text = solver_text(question, response)
    assert text is not None
    return float(text)


def _matches(problem_id: str) -> None:
    assert math.isclose(_shown(problem_id), float(_ROWS[problem_id]["answer"]), rel_tol=1e-8, abs_tol=1e-12)
    assert QuestionRouter().route(_ROWS[problem_id]["question"]).mode == "problem_solving"


def test_derivative_questions_from_the_problem_file():
    for problem_id in ("p001", "p002", "p003", "p004", "p007", "p009", "p010"):
        _matches(problem_id)


def test_integral_questions_from_the_problem_file():
    for problem_id in ("p012", "p014", "p017", "p015", "p018", "p035"):
        _matches(problem_id)


def test_determinant_and_eigenvalue_questions_from_the_problem_file():
    for problem_id in ("p075", "p076", "p082"):
        _matches(problem_id)


def test_ambiguous_question_stays_unmapped():
    mapped = interpret_question("Find the derivative of the curve and the line.")
    assert mapped["status"] == "needs_clarification"
    two = interpret_question(
        "What is the larger eigenvalue of the matrix [[1, 2], [3, 4]] and [[0, 1], [1, 0]]?"
    )
    assert two["status"] == "needs_clarification"


def test_router_skips_a_slope_question_the_mapper_cannot_read():
    question = _ROWS["p036"]["question"]
    assert QuestionRouter().route(question).mode == "textbook_qa"
    assert interpret_question(question)["status"] == "needs_clarification"
