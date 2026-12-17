import math

from app.schemas.models import SolverRequest
from app.solvers.dispatcher import SolverDispatcher
from app.solvers.request_fallback import EXAMPLES, SYSTEM, displayed_number, pieces_are_copied, prepare_model, request_from_pieces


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
    for word in ("second", "smallest", "minimum", ""):
        refused = dict(payload)
        refused["select"] = word
        bare = "What is the eigenvalue of [[5, 0], [0, 2]]?" if word == "" else question
        if word and word not in bare:
            bare = f"What is the {word} eigenvalue of [[5, 0], [0, 2]]?"
        assert request_from_pieces(bare, refused) is None, word
