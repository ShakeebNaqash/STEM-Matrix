import json
import random

from generate_solver_data import _derivative
from generate_solver_data import _ideal_gas
from generate_solver_data import _integral
from generate_solver_data import _kinematics
from generate_solver_data import pieces_for
from generate_solver_data import refuse_text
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
