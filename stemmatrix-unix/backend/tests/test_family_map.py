import math

from app.solvers.dispatcher import SolverDispatcher
from app.solvers.domain_stem import interpret_question
from app.solvers.question_map import map_question, solver_text
from app.solvers.request_fallback import displayed_number, prepare_regex, request_from_pieces
from app.schemas.models import SolverRequest


def _shown(question: str) -> float:
    prepared = prepare_regex(question)
    assert prepared is not None, question
    response = SolverDispatcher().dispatch(prepared.request)
    shown = displayed_number(question, response)
    assert shown is not None, question
    return shown


def test_limit_questions_map_to_a_finite_number() -> None:
    cases = (
        ("What is the limit of sin(4*w)/w as w approaches 0?", 4.0),
        ("Find the limit of (3*q**2 + 1)/(q**2) as q goes to infinity.", 3.0),
        ("Evaluate the limit of (1 - cos(t))/t**2 as t approaches 0.", 0.5),
        ("Compute the limit of (z**2 - 16)/(z - 4) as z approaches 4.", 8.0),
    )
    for question, expected in cases:
        assert math.isclose(_shown(question), expected, rel_tol=1e-8, abs_tol=1e-12), question


def test_sum_questions_map_to_a_finite_number() -> None:
    cases = (
        ("What is the sum of k for k from 1 to 10?", 55.0),
        ("Find the sum of 2*n + 1 as n goes from 1 to 6.", 48.0),
        ("Compute the sum of m**2 for m from 1 to 4.", 30.0),
        ("Evaluate the sum of 3*j from j = 2 to j = 5.", 42.0),
    )
    for question, expected in cases:
        assert math.isclose(_shown(question), expected, rel_tol=1e-8, abs_tol=1e-12), question


def test_indefinite_integrals_map_and_do_not_invent_a_number() -> None:
    questions = (
        "What is the indefinite integral of 4*u?",
        "Find the antiderivative of 3*v**2.",
        "Compute the indefinite integral of cos(w).",
        "Evaluate the antiderivative of 2*z + 1.",
    )
    for question in questions:
        mapped = interpret_question(question)
        assert mapped.get("solver") == "indefinite_integral", question
        prepared = prepare_regex(question)
        assert prepared is not None, question
        response = SolverDispatcher().dispatch(prepared.request)
        assert displayed_number(question, response) is None, question
        assert solver_text(question, response) is not None, question


def test_improper_integrals_map_to_a_finite_number() -> None:
    cases = (
        ("What is the integral of 1/u**2 from 1 to infinity?", 1.0),
        ("Find the integral of exp(-t) from 0 to infinity.", 1.0),
        ("Compute the integral of 1/(1 + v**2) from -infinity to infinity.", math.pi),
        ("Evaluate the integral of 2*exp(-2*w) from 0 to infinity.", 1.0),
    )
    for question, expected in cases:
        assert math.isclose(_shown(question), expected, rel_tol=1e-8, abs_tol=1e-12), question


def test_derivative_questions_still_map() -> None:
    cases = (
        ("What is the derivative of 5*p**2 at p = 3?", 30.0),
        ("Find the derivative of r**3 when r = 2.", 12.0),
        ("Compute the derivative of 4*s + 1 at s = 7.", 4.0),
        ("Evaluate the derivative of t**2 + t at t = 5.", 11.0),
    )
    for question, expected in cases:
        assert math.isclose(_shown(question), expected, rel_tol=1e-8, abs_tol=1e-12), question


def test_kinematics_questions_map_to_a_finite_number() -> None:
    cases = (
        ("A cart starts at 2 m/s and accelerates at 3 m/s**2 for 4 s. What is the final velocity?", 14.0),
        ("A sled has initial velocity 0 m/s, acceleration 2 m/s**2, and time 5 s. Find the displacement.", 25.0),
        ("Initial velocity 4 m/s, final velocity 10 m/s, time 3 s. What is the acceleration?", 2.0),
        ("A runner goes from initial velocity 1 m/s to final velocity 7 m/s with acceleration 2 m/s**2. How long does this take?", 3.0),
    )
    for question, expected in cases:
        assert math.isclose(_shown(question), expected, rel_tol=1e-8, abs_tol=1e-12), question


def test_questions_that_must_not_map() -> None:
    questions = (
        "Describe the idea of a limit as n grows.",
        "What is a limit?",
        "What is the sum of two vectors in words?",
        "Explain the sum of a geometric series.",
        "What is an antiderivative?",
        "Describe an improper integral.",
        "What is the derivative of the curve and the line?",
        "A cart starts from rest. What is acceleration?",
        "Find the displacement.",
        "Integrate t**2 over [0, 1] and over [2, 3].",
    )
    for question in questions:
        mapped = interpret_question(question)
        assert mapped.get("status") == "needs_clarification" or mapped.get("solver") is None, question
        assert prepare_regex(question) is None, question


def test_copied_limit_sum_and_kinematics_pieces_stay_verbatim() -> None:
    limit_q = "What is the limit of sin(4*w)/w as w approaches 0?"
    limit_payload = {
        "operation": "limit",
        "expression": "sin(4*w)/w",
        "variable": "w",
        "point": "0",
    }
    request = request_from_pieces(limit_q, limit_payload)
    assert isinstance(request, SolverRequest)
    shown = displayed_number(limit_q, SolverDispatcher().dispatch(request))
    assert shown is not None
    assert math.isclose(shown, 4.0, rel_tol=1e-8, abs_tol=1e-12)
    rewritten = dict(limit_payload)
    rewritten["expression"] = "sin(4*w)/w + 0"
    assert request_from_pieces(limit_q, rewritten) is None

    sum_q = "Find the sum of 2*n + 1 for n from 1 to 5."
    sum_payload = {
        "operation": "sum",
        "expression": "2*n + 1",
        "variable": "n",
        "start": "1",
        "stop": "5",
    }
    summed = request_from_pieces(sum_q, sum_payload)
    assert summed is not None
    shown_sum = displayed_number(sum_q, SolverDispatcher().dispatch(summed))
    assert shown_sum is not None
    assert math.isclose(shown_sum, 35.0, rel_tol=1e-8, abs_tol=1e-12)

    kin_q = "A cart starts at 2 m/s and accelerates at 3 m/s**2 for 4 s. What is the final velocity?"
    kin_payload = {
        "operation": "kinematics",
        "target": "final velocity",
        "initial_velocity": "2",
        "acceleration": "3",
        "time": "4",
    }
    kin = request_from_pieces(kin_q, kin_payload)
    assert kin is not None
    shown_kin = displayed_number(kin_q, SolverDispatcher().dispatch(kin))
    assert shown_kin is not None
    assert math.isclose(shown_kin, 14.0, rel_tol=1e-8, abs_tol=1e-12)
    invented = dict(kin_payload)
    invented["acceleration"] = "9"
    assert request_from_pieces(kin_q, invented) is None


def test_a_plain_integral_still_maps_and_a_rotated_volume_does_not() -> None:
    plain = "What is the integral of q from 1 to 4?"
    assert math.isclose(_shown(plain), 7.5, rel_tol=1e-8, abs_tol=1e-12)
    volume = "The area under y = q from q = 1 to q = 4 is rotated about the q-axis. What is the volume?"
    assert interpret_question(volume).get("status") == "needs_clarification"
    assert prepare_regex(volume) is None
    payload = {
        "operation": "integral",
        "expression": "q",
        "variable": "q",
        "lower": "1",
        "upper": "4",
        "point": "",
        "matrix": "",
        "rounding": "",
        "select": "",
    }
    assert request_from_pieces(volume, payload) is None
    region = "The region under y = sqrt(w) from w = 1 to w = 9 is revolved about the w-axis. Find the volume."
    region_payload = dict(payload)
    region_payload.update({"expression": "sqrt(w)", "variable": "w", "lower": "1", "upper": "9"})
    assert request_from_pieces(region, region_payload) is None
    arc = "Find the arc length of y = q from q = 0 to q = 3."
    assert request_from_pieces(arc, {**payload, "lower": "0", "upper": "3"}) is None


def test_wrapper_cues_refuse_mapping_and_plain_questions_still_map() -> None:
    blocked = (
        "The region under y = r from r = 0 to r = 2 is rotated about the r-axis. Find the volume of revolution.",
        "Find the area between y = s and y = s**2 from s = 0 to s = 1.",
        "Find the arc length of y = t**2 from t = 0 to t = 1.",
        "What is the average value of u**2 from u = 0 to u = 3?",
        "Find the work done by F(x) = 2*x from x = 0 to x = 4.",
        "Find the centroid of the region under y = v from v = 0 to v = 2.",
        "Find the moment of the region under y = w from w = 0 to w = 1.",
        "A tank holds h(t) = 9 - t**2 litres. How fast is the height changing at t = 2?",
    )
    plain = (
        ("What is the integral of r from 0 to 2?", 2.0),
        ("What is the integral of s from 0 to 1?", 0.5),
        ("What is the integral of t**2 from 0 to 1?", 1.0 / 3.0),
        ("What is the integral of u**2 from 0 to 3?", 9.0),
        ("What is the integral of 2*x from 0 to 4?", 16.0),
        ("What is the integral of v from 0 to 2?", 2.0),
        ("What is the integral of w from 0 to 1?", 0.5),
        ("What is the derivative of t**2 at t = 2?", 4.0),
    )
    for question in blocked:
        assert interpret_question(question).get("status") == "needs_clarification", question
        assert prepare_regex(question) is None, question
    for question, expected in plain:
        assert math.isclose(_shown(question), expected, rel_tol=1e-8, abs_tol=1e-12), question
