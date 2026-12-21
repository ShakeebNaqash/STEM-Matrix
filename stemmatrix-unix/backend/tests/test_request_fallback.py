import math

from app.schemas.models import SolverRequest
from app.solvers.dispatcher import SolverDispatcher
from app.solvers.request_fallback import (
    EXAMPLES,
    FAMILY_SYSTEM,
    SYSTEM,
    displayed_number,
    needs_family_retry,
    pieces_are_copied,
    prepare_model,
    question_can_fallback,
    request_from_pieces,
    request_examples,
    request_messages,
    request_style,
)


def _payload(**overrides: str) -> dict[str, str]:
    body = {
        "operation": "derivative",
        "expression": "p**2",
        "variable": "p",
        "lower": "",
        "upper": "",
        "point": "3",
        "matrix": "",
        "rounding": "",
        "select": "",
    }
    body.update(overrides)
    return body


def test_the_prompt_copies_the_right_hand_side_and_does_not_rewrite_powers() -> None:
    assert "copy only the text after the '='" in SYSTEM
    assert "v(t)" in SYSTEM
    assert "Never rewrite a power or a multiplication" in SYSTEM
    assert "operation is derivative, integral, determinant, eigenvalue, or refuse." in SYSTEM
    assert "Also allowed: limit, sum, indefinite_integral, kinematics." in SYSTEM
    assert "limit: take the limit of an expression" in FAMILY_SYSTEM
    assert all("start" not in reply for _sample, reply in EXAMPLES)
    assert needs_family_retry(
        "What is the limit of (1 - cos(t))/t**2 as t approaches 0?",
        {"operation": "limit", "expression": "(1 - cos(t))/t**2", "point": ""},
    )
    assert not needs_family_retry(
        "How steep is the curve y = b^2 + 1/b at b = 1?",
        {"operation": "derivative", "expression": "b^2 + 1/b", "point": "1"},
    )
    sample, reply = EXAMPLES[2]
    assert "h(w) = w^2 + 1" in sample
    assert '"expression":"w^2 + 1"' in reply
    assert "h(w)" not in reply


def test_a_copied_assignment_uses_only_the_right_hand_side() -> None:
    question = "Given h(s) = s**2, what is the derivative when s = 4?"
    request = request_from_pieces(question, _payload(expression="h(s) = s**2", variable="s", point="4"))
    assert isinstance(request, SolverRequest)
    shown = displayed_number(question, SolverDispatcher().dispatch(request))
    assert shown is not None
    assert math.isclose(shown, 8.0, rel_tol=1e-8, abs_tol=1e-12)
    prepared = prepare_model(question, _payload(expression="h(s) = s**2", variable="s", point="4"))
    assert prepared is not None
    assert prepared.reading == "derivative of s**2 at s = 4"
    assert prepared.source == "model"


def test_a_trailing_question_mark_is_not_part_of_the_copied_expression() -> None:
    question = "What is the derivative of s**2? Give the value at s = 3."
    request = request_from_pieces(question, _payload(expression="s**2?", variable="s", point="3"))
    assert request is not None
    shown = displayed_number(question, SolverDispatcher().dispatch(request))
    assert shown is not None
    assert math.isclose(shown, 6.0, rel_tol=1e-8, abs_tol=1e-12)


def test_a_copied_name_without_the_formula_is_refused() -> None:
    question = "The velocity is v(t) = 4*t + 1. Differentiate it at t = 2."
    assert request_from_pieces(question, _payload(expression="v(t)", variable="t", point="2")) is None
    copied = request_from_pieces(question, _payload(expression="4*t + 1", variable="t", point="2"))
    assert copied is not None
    shown = displayed_number(question, SolverDispatcher().dispatch(copied))
    assert shown is not None
    assert math.isclose(shown, 4.0, rel_tol=1e-8, abs_tol=1e-12)


def test_a_rewritten_power_is_still_refused() -> None:
    question = "What is the derivative of b^2 at b = 3?"
    assert pieces_are_copied(question, _payload(expression="b**2", variable="b", point="3")) is False


def test_copied_row_text_is_a_matrix() -> None:
    question = "Find the determinant of the matrix with rows [3, 0], [1, 2]."
    payload = _payload(
        operation="determinant",
        expression="",
        variable="",
        point="",
        matrix="rows [3, 0], [1, 2]",
    )
    request = request_from_pieces(question, payload)
    assert request is not None
    shown = displayed_number(question, SolverDispatcher().dispatch(request))
    assert shown is not None
    assert math.isclose(shown, 6.0, rel_tol=1e-8, abs_tol=1e-12)


def test_extra_largest_words_are_accepted_and_the_refused_words_stay_refused() -> None:
    question = "What is the bigger eigenvalue of [[5, 0], [0, 2]]?"
    payload = _payload(
        operation="eigenvalue",
        expression="",
        variable="",
        point="",
        matrix="[[5, 0], [0, 2]]",
        select="bigger",
    )
    request = request_from_pieces(question, payload)
    assert request is not None
    shown = displayed_number(question, SolverDispatcher().dispatch(request))
    assert shown is not None
    assert math.isclose(shown, 5.0, rel_tol=1e-8, abs_tol=1e-12)
    second = dict(payload)
    second["select"] = "second"
    assert request_from_pieces("What is the second eigenvalue of [[5, 0], [0, 2]]?", second) is None


def test_fallback_runs_only_when_the_question_names_a_solver_family() -> None:
    allowed = (
        "What is the derivative of n**2 at n = 6?",
        "How steep is the graph of r**2 at r = 5?",
        "Find the integral of 3*u from 0 to 2.",
        "What is the limit of sin(5*w)/w as w approaches 0?",
        "Compute the sum of 4*k for k from 1 to 3.",
        "Find the determinant of [[2, 0], [1, 3]].",
        "What is the largest eigenvalue of [[6, 0], [0, 1]]?",
        "A cart starts at 4 m/s and accelerates at 2 m/s**2 for 3 s. What is the final velocity?",
        "A particle has position p(t) = 5*t**2 - t. Find its speed at t = 2.",
    )
    skipped = (
        "Find the arc length of y = t**2 from t = 0 to t = 2.",
        "A tank holds 40 litres. How many litres remain after 3 hours?",
        "An open box is made from a 10 cm by 10 cm sheet. What is the maximum volume?",
        "What is a vertical asymptote?",
    )
    for question in allowed:
        assert question_can_fallback(question) is True, question
    for question in skipped:
        assert question_can_fallback(question) is False, question


def test_a_sum_can_use_copied_lower_and_upper_bounds() -> None:
    question = "Add 4*j + 1 as j runs from 2 to 4."
    payload = {
        "operation": "sum",
        "expression": "4*j + 1",
        "variable": "j",
        "lower": "2",
        "upper": "4",
        "point": "",
        "matrix": "",
        "rounding": "",
        "select": "",
    }
    request = request_from_pieces(question, payload)
    assert request is not None
    shown = displayed_number(question, SolverDispatcher().dispatch(request))
    assert shown is not None
    assert math.isclose(shown, 39.0, rel_tol=1e-8, abs_tol=1e-12)


def test_a_derivative_reading_without_a_point_does_not_crash() -> None:
    question = "Differentiate c**2."
    prepared = prepare_model(question, _payload(expression="c**2", variable="c", point=""))
    assert prepared is not None
    assert prepared.reading == "derivative of c**2"


def test_tuned_style_sends_the_question_without_fewshot_examples(monkeypatch) -> None:
    question = "Differentiate 7*z with respect to z."
    monkeypatch.delenv("STEMMATRIX_REQUEST_STYLE", raising=False)
    assert request_style() == "fewshot"
    fewshot = request_messages(question)
    assert fewshot[0] == {"role": "system", "content": SYSTEM}
    assert len(fewshot) == 2 + 2 * len(EXAMPLES)
    monkeypatch.setenv("STEMMATRIX_REQUEST_STYLE", "tuned")
    assert request_style() == "tuned"
    assert request_examples() == ()
    tuned = request_messages(question, SYSTEM, request_examples())
    assert tuned == [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": question},
    ]


def test_copied_implicit_products_stay_verbatim() -> None:
    question = "How steep is the curve y = b^2 + 1/b at b = 1?"
    rewritten = _payload(expression="b**2 + 1/b", variable="b", point="1")
    assert pieces_are_copied(question, rewritten) is False
    copied = request_from_pieces(question, _payload(expression="b^2 + 1/b", variable="b", point="1"))
    assert copied is not None
    shown = displayed_number(question, SolverDispatcher().dispatch(copied))
    assert shown is not None
    assert math.isclose(shown, 1.0, rel_tol=1e-8, abs_tol=1e-12)
