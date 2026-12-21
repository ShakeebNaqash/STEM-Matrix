import math

from app.solvers.dispatcher import SolverDispatcher
from app.solvers.question_map import solver_text
from app.solvers.request_fallback import displayed_number, request_from_pieces


def _payload(**overrides: str) -> dict[str, str]:
    body = {
        "operation": "kinematics",
        "target": "deceleration",
        "initial_velocity": "20",
        "final_velocity": "8",
        "acceleration": "",
        "time": "4",
        "displacement": "",
    }
    body.update(overrides)
    return body


def test_negative_acceleration_is_shown_as_deceleration_magnitude() -> None:
    question = (
        "A cart slows from initial velocity 20 m/s to final velocity 8 m/s in 4 s. "
        "What is the deceleration?"
    )
    request = request_from_pieces(question, _payload())
    assert request is not None
    assert request.extra_params.get("target") == "acceleration"
    response = SolverDispatcher().dispatch(request)
    assert response.numeric_result == -3.0
    assert solver_text(question, response) == "3"
    shown = displayed_number(question, response)
    assert shown is not None
    assert math.isclose(shown, 3.0, rel_tol=1e-8, abs_tol=1e-12)


def test_positive_acceleration_is_not_verified_as_deceleration() -> None:
    question = (
        "A cart goes from initial velocity 8 m/s to final velocity 20 m/s in 4 s. "
        "What is the deceleration?"
    )
    request = request_from_pieces(
        question,
        _payload(initial_velocity="8", final_velocity="20"),
    )
    assert request is not None
    response = SolverDispatcher().dispatch(request)
    assert response.numeric_result == 3.0
    assert solver_text(question, response) is None
    assert displayed_number(question, response) is None


def test_zero_acceleration_is_not_verified_as_deceleration() -> None:
    question = (
        "A cart keeps initial velocity 11 m/s and final velocity 11 m/s for 5 s. "
        "What is the retardation?"
    )
    request = request_from_pieces(
        question,
        _payload(
            target="retardation",
            initial_velocity="11",
            final_velocity="11",
            time="5",
        ),
    )
    assert request is not None
    response = SolverDispatcher().dispatch(request)
    assert response.numeric_result == 0.0
    assert solver_text(question, response) is None
    assert displayed_number(question, response) is None


def test_an_acceleration_question_still_shows_the_signed_value() -> None:
    question = (
        "A cart slows from initial velocity 20 m/s to final velocity 8 m/s in 4 s. "
        "What is the acceleration?"
    )
    request = request_from_pieces(question, _payload(target="acceleration"))
    assert request is not None
    response = SolverDispatcher().dispatch(request)
    shown = displayed_number(question, response)
    assert shown is not None
    assert math.isclose(shown, -3.0, rel_tol=1e-8, abs_tol=1e-12)
