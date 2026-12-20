import json
import random

from generate_solver_data import DROPPED_REFUSAL_TYPES
from generate_solver_data import MISSING_FUNCTION_CAP
from generate_solver_data import _derivative
from generate_solver_data import _ideal_gas
from generate_solver_data import _integral
from generate_solver_data import _kinematics
from solver_wording import frame_of
from generate_solver_data import pieces_for
from generate_solver_data import refusal_rows
from generate_solver_data import refuse_text
from solver_wording import DERIVATIVE_POINT
from solver_wording import DERIVATIVE_SYMBOLIC
from solver_wording import INTEGRAL
from solver_wording import KIN_ACCEL
from solver_wording import KIN_DISP
from solver_wording import KIN_FINAL
from solver_wording import MISSING_FUNCTION_FRAMES
from solver_wording import WORK
from prompts import REQUEST_SYSTEM_PROMPT
from prompts import system_prompt_for


def test_integral_pieces_copy_the_question_expression() -> None:
    question, request = _integral(random.Random(7))
    pieces = pieces_for(question, request)
    assert pieces["operation"] == "integral"
    assert pieces["expression"]
    assert pieces["expression"] in question
    assert "**" not in pieces["expression"] or "**" in question
    assert pieces["lower"] in question
    assert pieces["upper"] in question


def test_derivative_at_a_point_copies_the_original_function() -> None:
    rng = random.Random(3)
    question = ""
    request = None
    for _ in range(40):
        question, request = _derivative(rng)
        if " at " in question or " when " in question:
            break
    assert request is not None
    pieces = pieces_for(question, request)
    assert pieces["operation"] == "derivative"
    assert pieces["expression"] in question
    assert pieces["point"] in question
    assert request.expression is not None
    assert "diff" not in pieces["expression"]


def test_kinematics_and_ideal_gas_copy_their_numbers() -> None:
    question, request = _kinematics(random.Random(11))
    pieces = pieces_for(question, request)
    assert pieces["operation"] == "kinematics"
    assert pieces["initial_velocity"] in question
    gas_question, gas_request = _ideal_gas(random.Random(5))
    gas_pieces = pieces_for(gas_question, gas_request)
    assert gas_pieces["operation"] == "ideal_gas"
    assert gas_pieces["pressure"] in gas_question
    assert gas_pieces["temperature"] in gas_question


def test_refuse_rows_use_the_pieces_format() -> None:
    payload = json.loads(refuse_text())
    assert payload["operation"] == "refuse"
    assert payload["expression"] == ""
    row = {"task_type": "solver", "output": refuse_text()}
    assert system_prompt_for(row) == REQUEST_SYSTEM_PROMPT


def test_frame_lists_cover_the_required_counts() -> None:
    assert len(DERIVATIVE_SYMBOLIC) + len(DERIVATIVE_POINT) >= 25
    assert len(INTEGRAL) >= 25
    assert len(KIN_FINAL) + len(KIN_DISP) + len(KIN_ACCEL) >= 25
    assert len(WORK) >= 15
    assert len(MISSING_FUNCTION_FRAMES) >= 25


def test_frame_of_removes_copied_pieces() -> None:
    question = "Differentiate t^2 + 1 with respect to t."
    pieces = {
        "operation": "derivative",
        "expression": "t^2 + 1",
        "variable": "t",
    }
    assert frame_of(question, pieces) == "Differentiate {expression} with respect to {variable}."


def test_missing_function_refusals_are_capped_and_dropped_types_are_gone() -> None:
    rows = refusal_rows([], random.Random(4))
    missing = [row for row in rows if row.get("refusal_type") == "missing_function"]
    assert len(missing) <= MISSING_FUNCTION_CAP
    frames = {row["instruction"] for row in missing}
    assert len(frames) >= 25
    types = {row.get("refusal_type") for row in rows}
    assert types.isdisjoint(DROPPED_REFUSAL_TYPES)
    assert "missing_integrand" in types
    assert "divergent_integral" in types
