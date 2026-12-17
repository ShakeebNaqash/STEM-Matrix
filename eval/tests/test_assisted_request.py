import math

from assisted_request import displayed_number, pieces_are_copied, request_from_pieces
from app.schemas.models import SolverRequest
from app.solvers.dispatcher import SolverDispatcher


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


def test_a_letter_taken_only_from_the_point_is_refused() -> None:
    question = "Find the derivative at q = 4."
    assert request_from_pieces(question, _payload(expression="q", variable="q", point="4")) is None
    stated = "What is the derivative of q at q = 4?"
    request = request_from_pieces(stated, _payload(expression="q", variable="q", point="4"))
    assert request is not None
    shown = displayed_number(stated, SolverDispatcher().dispatch(request))
    assert shown is not None
    assert math.isclose(shown, 1.0, rel_tol=1e-8, abs_tol=1e-12)


def test_a_rewritten_expression_is_refused() -> None:
    question = "What is the derivative of p^2 at p = 3?"
    assert pieces_are_copied(question, _payload()) is False
    assert request_from_pieces(question, _payload()) is None


def test_copied_pieces_become_a_finite_solver_number() -> None:
    question = "What is the derivative of p**2 at p = 3?"
    request = request_from_pieces(question, _payload())
    assert isinstance(request, SolverRequest)
    shown = displayed_number(question, SolverDispatcher().dispatch(request))
    assert shown is not None
    assert math.isclose(shown, 6.0, rel_tol=1e-8, abs_tol=1e-12)


def test_an_eigenvalue_without_a_copied_choice_is_refused() -> None:
    question = "Find the eigenvalue of [[9, 0], [0, 4]]."
    payload = _payload(operation="eigenvalue", expression="", variable="", point="", matrix="[[9, 0], [0, 4]]")
    assert request_from_pieces(question, payload) is None


def test_a_copied_largest_eigenvalue_is_a_finite_number() -> None:
    question = "What is the largest eigenvalue of [[9, 0], [0, 4]]?"
    payload = _payload(
        operation="eigenvalue",
        expression="",
        variable="",
        point="",
        matrix="[[9, 0], [0, 4]]",
        select="largest",
    )
    request = request_from_pieces(question, payload)
    assert request is not None
    shown = displayed_number(question, SolverDispatcher().dispatch(request))
    assert shown is not None
    assert math.isclose(shown, 9.0, rel_tol=1e-8, abs_tol=1e-12)
