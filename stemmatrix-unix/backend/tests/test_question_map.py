import json
import math
from pathlib import Path

import pytest

from app.orchestrator.router import QuestionRouter
from app.schemas.models import SolverRequest, SolverResponse
from app.solvers.dispatcher import SolverDispatcher
from app.solvers.domain_stem import interpret_question
from app.solvers.question_map import map_question, question_reading, solver_text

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


def _shown_question(question: str) -> str:
    mapped = interpret_question(question)
    assert mapped.get("status") != "needs_clarification", question
    body = {key: value for key, value in mapped.items() if key != "confidence"}
    body["request_id"] = "shown"
    response = SolverDispatcher().dispatch(SolverRequest.model_validate(body))
    text = solver_text(question, response)
    assert text is not None, question
    return text


def test_plural_eigenvalue_with_of_the_two_picks_the_largest():
    question = "What is the bigger of the two eigenvalues of [[6, 0], [0, 1]]?"
    assert math.isclose(float(_shown_question(question)), 6.0, rel_tol=1e-8, abs_tol=1e-12)
    listed = map_question("What are the eigenvalues of [[6, 0], [0, 1]]?")
    assert listed is not None
    assert "extra_params" not in listed
    assert interpret_question("What is the eigenvalue of [[6, 0], [0, 1]]?")["status"] == "needs_clarification"
    assert interpret_question(
        "What is the maximum and minimum eigenvalue of [[6, 0], [0, 1]]?"
    )["status"] == "needs_clarification"


def test_higher_derivative_at_a_point_uses_evaluate():
    assert math.isclose(
        float(_shown_question("What is the third derivative of s**5 when s = 2?")),
        240.0,
        rel_tol=1e-8,
        abs_tol=1e-12,
    )
    assert math.isclose(
        float(_shown_question("Find the 4th derivative of w**4 for w = 1.")),
        24.0,
        rel_tol=1e-8,
        abs_tol=1e-12,
    )
    assert interpret_question("What is the third derivative of s**5?")["status"] == "needs_clarification"
    assert interpret_question("What is the partial derivative of s**2 at s = 1?")["status"] == "needs_clarification"


def test_when_and_for_read_the_evaluation_point():
    cases = (
        ("What is the derivative of t**3 when t = 2?", 12.0),
        ("What is the slope of y = t**2 for t = 4?", 8.0),
        ("What is the derivative of u**2 at u = 5?", 10.0),
    )
    for question, expected in cases:
        assert math.isclose(float(_shown_question(question)), expected, rel_tol=1e-8, abs_tol=1e-12)
    assert interpret_question("What is the derivative of t**2 at the corner?")["status"] == "needs_clarification"
    general = map_question("What is the derivative of t**2?")
    assert general is not None
    assert general["solver"] == "differentiate"
    assert "t" in str(general["expression"])


def test_rounding_phrases_use_the_requested_decimals():
    phrases = (
        "What is the integral of exp(t) from 0 to 1? Round to 3 decimal places.",
        "What is the integral of exp(t) from 0 to 1. Give it to 3 decimal places.",
        "What is the integral of exp(t) from 0 to 1. Give the value correct to 3 decimal places.",
        "What is the integral of exp(t) from 0 to 1. 3 d.p.",
        "What is the integral of exp(t) from 0 to 1. 3 dp",
    )
    for question in phrases:
        assert _shown_question(question) == "1.718"
    mapped = interpret_question("What is the integral of exp(t) from 0 to 1?")
    body = {key: value for key, value in mapped.items() if key != "confidence"}
    body["request_id"] = "round-conflict"
    response = SolverDispatcher().dispatch(SolverRequest.model_validate(body))
    with pytest.raises(ValueError, match="rounding requests disagree"):
        solver_text("Round to 2 decimal places and to 4 decimal places.", response)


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


def test_largest_eigenvalue_is_numeric_and_the_list_is_kept():
    expected = {"p076": 5.0, "p082": 11.0}
    for problem_id, gold in expected.items():
        question = _ROWS[problem_id]["question"]
        mapped = interpret_question(question)
        assert mapped["extra_params"] == {"select": "largest"}
        body = {key: value for key, value in mapped.items() if key != "confidence"}
        body["request_id"] = problem_id
        response = SolverDispatcher().dispatch(SolverRequest.model_validate(body))
        assert response.status == "success"
        assert response.numeric_result is not None
        assert math.isclose(response.numeric_result, gold, rel_tol=1e-8, abs_tol=1e-12)
        assert isinstance(response.result, list)
        assert len(response.result) >= 2


def test_all_eigenvalues_keep_the_list_without_a_single_number():
    question = "Find the eigenvalues of the matrix [[4, 1], [2, 3]]."
    mapped = interpret_question(question)
    assert "extra_params" not in mapped
    body = {key: value for key, value in mapped.items() if key != "confidence"}
    body["request_id"] = "all-eigen"
    response = SolverDispatcher().dispatch(SolverRequest.model_validate(body))
    assert response.status == "success"
    assert response.numeric_result is None
    assert isinstance(response.result, list)
    assert len(response.result) == 2


def test_complex_eigenvalues_are_rejected():
    question = "What is the largest eigenvalue of the matrix [[0, -1], [1, 0]]?"
    mapped = interpret_question(question)
    body = {key: value for key, value in mapped.items() if key != "confidence"}
    body["request_id"] = "complex-eigen"
    response = SolverDispatcher().dispatch(SolverRequest.model_validate(body))
    assert response.status == "failed"
    assert response.error == "Eigenvalues are complex"


def test_solver_text_shows_at_most_12_significant_digits():
    noisy = SolverResponse(
        request_id="det",
        status="success",
        solver="matrix_determinant",
        exact_result="-1.0000000000000013",
        numeric_result=-1.0000000000000013,
    )
    assert solver_text("Find the determinant of [[2, 3], [1, 4]].", noisy) == "-1"
    assert noisy.numeric_result == -1.0000000000000013
    one = SolverResponse(
        request_id="one",
        status="success",
        solver="definite_integral",
        exact_result="1.00000000000000",
        numeric_result=1.00000000000000,
    )
    assert solver_text("Evaluate the integral of x from 0 to 1.", one) == "1"
    assert one.exact_result == "1.00000000000000"


def _integral_value(question: str) -> float:
    mapped = interpret_question(question)
    assert mapped.get("status") != "needs_clarification"
    body = {key: value for key, value in mapped.items() if key != "confidence"}
    body["request_id"] = "phrase"
    response = SolverDispatcher().dispatch(SolverRequest.model_validate(body))
    assert response.status == "success"
    assert response.numeric_result is not None
    return float(response.numeric_result)


def test_logs_powers_and_implicit_products():
    cases = (
        ("What is the derivative of ln(x**2 + 1) at x = 1?", 1.0),
        ("What is the rate of change of y = 2^t at t = 3?", 8 * math.log(2)),
        ("Find d/dx of sin(x) cos(2x) at x = 0.", 1.0),
        ("What is the integral of cos(2t) from 0 to pi/4?", 0.5),
        ("Integrate 3t^2 - 4t over [1, 3].", 10.0),
        ("What is the integral of ln(t) from 1 to e?", 1.0),
    )
    for question, expected in cases:
        mapped = interpret_question(question)
        assert mapped.get("status") != "needs_clarification", question
        body = {key: value for key, value in mapped.items() if key != "confidence"}
        body["request_id"] = "expr"
        response = SolverDispatcher().dispatch(SolverRequest.model_validate(body))
        assert response.status == "success", question
        assert response.numeric_result is not None
        assert math.isclose(response.numeric_result, expected, rel_tol=1e-8, abs_tol=1e-12), question
    assert interpret_question("What is the integral of cos(2t) + sin(2s) from 0 to 1?")["status"] == "needs_clarification"


def test_integral_phrases_name_one_interval():
    assert math.isclose(_integral_value("Integrate 2*t over [1, 3]."), 8.0, rel_tol=1e-8, abs_tol=1e-12)
    assert math.isclose(
        _integral_value("Integrate t**2 over the interval [0, 2]."),
        8 / 3,
        rel_tol=1e-8,
        abs_tol=1e-12,
    )
    assert math.isclose(
        _integral_value("What is the integral of t**2 between t = 1 and t = 3?"),
        26 / 3,
        rel_tol=1e-8,
        abs_tol=1e-12,
    )
    assert math.isclose(
        _integral_value("Find the area under the curve y = t from t = 0 to t = 4."),
        8.0,
        rel_tol=1e-8,
        abs_tol=1e-12,
    )
    assert math.isclose(
        _integral_value("Find the area under the curve y = t between t = 1 and t = 3."),
        4.0,
        rel_tol=1e-8,
        abs_tol=1e-12,
    )
    assert math.isclose(
        _integral_value("What is the integral of t between t = 0 and t = 1? Round to 2 decimal places."),
        0.5,
        rel_tol=1e-8,
        abs_tol=1e-12,
    )
    assert interpret_question("Integrate t**2 over [0, 1] and over [2, 3].")["status"] == "needs_clarification"
    assert interpret_question("What is the integral of t between t = 0 and x = 1?")["status"] == "needs_clarification"


def test_det_and_largest_eigenvalue_synonyms():
    det = "Compute the det of [[6, 1], [2, 4]]."
    assert QuestionRouter().route(det).mode == "problem_solving"
    mapped = interpret_question(det)
    assert mapped.get("solver") == "matrix_determinant"
    body = {key: value for key, value in mapped.items() if key != "confidence"}
    body["request_id"] = "det-word"
    response = SolverDispatcher().dispatch(SolverRequest.model_validate(body))
    assert response.numeric_result is not None
    assert math.isclose(response.numeric_result, 22.0, rel_tol=1e-8, abs_tol=1e-12)
    for word in ("biggest", "greatest", "maximum", "dominant"):
        question = f"What is the {word} eigenvalue of [[5, 0], [0, 2]]?"
        mapped = interpret_question(question)
        assert mapped.get("extra_params") == {"select": "largest"}
        body = {key: value for key, value in mapped.items() if key != "confidence"}
        body["request_id"] = word
        response = SolverDispatcher().dispatch(SolverRequest.model_validate(body))
        assert response.numeric_result is not None
        assert math.isclose(response.numeric_result, 5.0, rel_tol=1e-8, abs_tol=1e-12)
    bars = "What is |A| for A = [[2, 1], [3, 5]]?"
    assert map_question(bars) is None
    assert QuestionRouter().route(bars).mode == "textbook_qa"
    both = "What is the maximum and minimum eigenvalue of [[5, 0], [0, 2]]?"
    assert interpret_question(both)["status"] == "needs_clarification"


def test_constant_expressions_work_as_integral_bounds():
    cases = (
        ("What is the integral of t**2 from 0 to pi?", math.pi ** 3 / 3),
        ("Find the integral of t from 0 to pi/4.", (math.pi / 4) ** 2 / 2),
        ("Evaluate the integral of sin(t) from 0 to 2*pi.", 0.0),
        ("What is the integral of t from 1 to e?", (math.e ** 2 - 1) / 2),
        ("What is the integral of t from 0 to sqrt(2)?", 1.0),
    )
    for question, expected in cases:
        mapped = interpret_question(question)
        assert mapped.get("status") != "needs_clarification"
        body = {key: value for key, value in mapped.items() if key != "confidence"}
        body["request_id"] = "bound"
        response = SolverDispatcher().dispatch(SolverRequest.model_validate(body))
        assert response.status == "success"
        assert response.numeric_result is not None
        assert math.isclose(response.numeric_result, expected, rel_tol=1e-8, abs_tol=1e-12)


def test_ambiguous_question_stays_unmapped():
    mapped = interpret_question("Find the derivative of the curve and the line.")
    assert mapped["status"] == "needs_clarification"
    two = interpret_question(
        "What is the larger eigenvalue of the matrix [[1, 2], [3, 4]] and [[0, 1], [1, 0]]?"
    )
    assert two["status"] == "needs_clarification"


def test_a_circle_slope_asks_for_clarification():
    question = _ROWS["p036"]["question"]
    assert QuestionRouter().route(question).mode == "problem_solving"
    assert interpret_question(question)["status"] == "needs_clarification"


def test_slope_rate_and_derivative_operator_at_a_point():
    cases = (
        ("What is the slope of y = t**2 at t = 3?", 6.0),
        ("What is the rate of change of s = t**2 at t = 4?", 8.0),
        ("Compute d/dt of t**3 at t = 2.", 12.0),
        ("What is the slope of the tangent line to y = t**2 at t = 5?", 10.0),
    )
    for question, expected in cases:
        assert QuestionRouter().route(question).mode == "problem_solving"
        mapped = interpret_question(question)
        assert mapped.get("status") != "needs_clarification"
        body = {key: value for key, value in mapped.items() if key != "confidence"}
        body["request_id"] = "slope"
        response = SolverDispatcher().dispatch(SolverRequest.model_validate(body))
        assert response.numeric_result is not None
        assert math.isclose(response.numeric_result, expected, rel_tol=1e-8, abs_tol=1e-12)
    assert interpret_question("What is the slope of y = t**2?")["status"] == "needs_clarification"
    assert interpret_question("Differentiate t**2 and also integrate it from 0 to 1.")["status"] == "needs_clarification"


def test_an_assignment_uses_the_right_hand_side_and_ignores_trailing_punctuation():
    pointed = "Find dy/dx for y = x**2 when x = 3."
    assert question_reading(pointed) == "derivative of x**2 at x = 3"
    assert math.isclose(float(_shown_question(pointed)), 6.0, rel_tol=1e-8, abs_tol=1e-12)
    primed = "What is g'(1) when g(x) = x^2 + x?"
    assert question_reading(primed) == "derivative of x**2 + x at x = 1"
    assert math.isclose(float(_shown_question(primed)), 3.0, rel_tol=1e-8, abs_tol=1e-12)
    stopped = "What is the derivative of y = w**2."
    assert question_reading(stopped) == "derivative of w**2"
    assert map_question(stopped)["expression"] == "w**2"


def test_a_matrix_written_as_rows_must_be_square_and_numeric():
    determinant = "Find the determinant of the matrix with rows [2, 0], [1, 4]."
    assert question_reading(determinant) == "determinant of [[2, 0], [1, 4]]"
    assert math.isclose(float(_shown_question(determinant)), 8.0, rel_tol=1e-8, abs_tol=1e-12)
    eigenvalue = "What is the greater eigenvalue of the matrix with rows [6, 0], [0, 1]?"
    assert question_reading(eigenvalue) == "largest eigenvalue of [[6, 0], [0, 1]]"
    assert math.isclose(float(_shown_question(eigenvalue)), 6.0, rel_tol=1e-8, abs_tol=1e-12)
    with pytest.raises(ValueError, match="matrix must be square"):
        map_question("Find the determinant of the matrix with rows [1, 2, 3], [4, 5, 6].")
    with pytest.raises(ValueError, match="matrix rows differ"):
        map_question("Find the determinant of the matrix with rows [1, 2, 3], [4, 5].")
    with pytest.raises(ValueError, match="matrix could not be parsed"):
        map_question("Find the determinant of the matrix with rows [1, a], [0, 2].")


def test_largest_eigenvalue_words_include_the_extra_superlatives():
    words = ("greater", "bigger", "higher", "top", "maximum", "max", "dominant")
    for word in words:
        question = f"What is the {word} eigenvalue of [[4, 0], [0, 1]]?"
        assert math.isclose(float(_shown_question(question)), 4.0, rel_tol=1e-8, abs_tol=1e-12), word
    refused = (
        "What is the second eigenvalue of [[4, 0], [0, 1]]?",
        "What is the smallest eigenvalue of [[4, 0], [0, 1]]?",
        "What is the minimum eigenvalue of [[4, 0], [0, 1]]?",
        "What is the eigenvalue of [[4, 0], [0, 1]]?",
    )
    for question in refused:
        assert interpret_question(question)["status"] == "needs_clarification", question
