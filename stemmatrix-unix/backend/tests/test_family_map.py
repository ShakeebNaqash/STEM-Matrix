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
    pairs = (
        (
            "Find the volume of the solid under y = a from a = 0 to a = 2.",
            "What is the integral of a from 0 to 2?",
            2.0,
        ),
        (
            "Find the solid of revolution when y = b from b = 0 to b = 1 is spun about the b-axis.",
            "What is the integral of b from 0 to 1?",
            0.5,
        ),
        (
            "The region under y = c from c = 0 to c = 3 is revolved about the c-axis. Find the solid.",
            "What is the integral of c from 0 to 3?",
            4.5,
        ),
        (
            "The region under y = d from d = 0 to d = 2 is rotated about the d-axis. Find the solid.",
            "What is the integral of d from 0 to 2?",
            2.0,
        ),
        (
            "Find the area between y = s and y = s**2 from s = 0 to s = 1.",
            "What is the integral of s from 0 to 1?",
            0.5,
        ),
        (
            "Find the arc length of y = f**2 from f = 0 to f = 1.",
            "What is the integral of f**2 from 0 to 1?",
            1.0 / 3.0,
        ),
        (
            "Find the surface area when y = g from g = 0 to g = 2 is spun about the g-axis.",
            "What is the integral of g from 0 to 2?",
            2.0,
        ),
        (
            "What is the average value of h**2 from h = 0 to h = 3?",
            "What is the integral of h**2 from 0 to 3?",
            9.0,
        ),
        (
            "Find the work done by F(x) = 2*x from x = 0 to x = 4.",
            "What is the integral of 2*x from 0 to 4?",
            16.0,
        ),
        (
            "Find the centroid of the region under y = j from j = 0 to j = 2.",
            "What is the integral of j from 0 to 2?",
            2.0,
        ),
        (
            "Find the moment of the region under y = k from k = 0 to k = 1.",
            "What is the integral of k from 0 to 1?",
            0.5,
        ),
        (
            "Find the centre of mass of the region under y = m from m = 0 to m = 2.",
            "What is the integral of m from 0 to 2?",
            2.0,
        ),
        (
            "Find the center of mass of the region under y = n from n = 0 to n = 1.",
            "What is the integral of n from 0 to 1?",
            0.5,
        ),
        (
            "A tank holds 9 litres. How fast is the height changing?",
            "What is the derivative of t**2 at t = 2?",
            4.0,
        ),
        (
            "Water fills a cone. Find the rate at which the height of q(t) = t**2 changes at t = 3.",
            "What is the derivative of t**2 at t = 3?",
            6.0,
        ),
        (
            "A ladder slides. Use related rates to find how the length r(t) = t**2 changes at t = 2.",
            "What is the derivative of t**2 at t = 2?",
            4.0,
        ),
    )
    for blocked, plain, expected in pairs:
        assert interpret_question(blocked).get("status") == "needs_clarification", blocked
        assert prepare_regex(blocked) is None, blocked
        assert math.isclose(_shown(plain), expected, rel_tol=1e-8, abs_tol=1e-12), plain


def test_plain_how_fast_derivatives_map_and_related_rates_do_not() -> None:
    plain = (
        ("The function f(q) = q**2 + 3 describes a reading. How fast is it changing at q = 2?", 4.0),
        ("g(t) = 3*t**2. How fast is g changing at t = 4?", 24.0),
        ("y = 4*x**2. How quickly is y changing at x = 1?", 8.0),
        ("The signal is s(u) = u**3 - u. How quickly is it changing at u = 2?", 11.0),
    )
    blocked = (
        "A circle has radius 5 cm and the radius grows at 2 cm per second. How fast is the area changing?",
        "The volume of a sphere increases at 3 litres per second. How quickly is the radius changing when the radius is 4 cm?",
        "How fast is the height of the water changing?",
        "A ladder slides down a wall. How quickly is the top of the ladder falling?",
    )
    for question, expected in plain:
        assert math.isclose(_shown(question), expected, rel_tol=1e-8, abs_tol=1e-12), question
    for question in blocked:
        assert interpret_question(question).get("status") == "needs_clarification", question
        assert prepare_regex(question) is None, question
