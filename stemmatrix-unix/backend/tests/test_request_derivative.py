from app.solvers.domain_stem import interpret_question
from app.solvers.question_map import asks_other_quantity
from app.solvers.request_fallback import prepare_regex
from app.solvers.request_fallback import request_from_pieces


def test_a_derivative_without_a_point_builds_differentiate() -> None:
    question = "Differentiate 5*r**2 - r with respect to r."
    payload = {
        "operation": "derivative",
        "expression": "5*r**2 - r",
        "variable": "r",
        "point": "",
    }
    request = request_from_pieces(question, payload)
    assert request is not None
    assert request.solver == "differentiate"
    assert request.expression == "5*r**2 - r"
    invented = dict(payload)
    invented["expression"] = "5*r**2 - 2*r"
    assert request_from_pieces(question, invented) is None


def test_how_fast_with_a_plain_function_and_a_point_maps() -> None:
    question = "The reading is f(k) = k**2 + 1. How fast is f changing at k = 3?"
    payload = {
        "operation": "derivative",
        "expression": "k**2 + 1",
        "variable": "k",
        "point": "3",
    }
    request = request_from_pieces(question, payload)
    assert request is not None
    assert request.solver == "evaluate"


def test_a_related_rates_question_does_not_map() -> None:
    question = "A tank drains. Use related rates to find how the height h(t) = 9 - t changes at t = 2."
    payload = {
        "operation": "derivative",
        "expression": "9 - t",
        "variable": "t",
        "point": "2",
    }
    assert request_from_pieces(question, payload) is None


def test_how_fast_with_respect_to_a_variable_builds_differentiate() -> None:
    question = "How fast does 4*m**3 - m change with respect to m?"
    payload = {
        "operation": "derivative",
        "expression": "4*m**3 - m",
        "variable": "m",
        "point": "",
    }
    request = request_from_pieces(question, payload)
    assert request is not None
    assert request.solver == "differentiate"
    assert request.expression == "4*m**3 - m"


def test_how_fast_without_a_plain_function_does_not_map() -> None:
    question = "How fast is the shadow changing with respect to time?"
    assert asks_other_quantity(question) is True
    payload = {
        "operation": "derivative",
        "expression": "",
        "variable": "t",
        "point": "",
    }
    assert request_from_pieces(question, payload) is None


def test_how_fast_with_a_stated_rate_does_not_map() -> None:
    question = "Water enters at 2 cm per second. How fast does 4*m**3 - m change with respect to m?"
    payload = {
        "operation": "derivative",
        "expression": "4*m**3 - m",
        "variable": "m",
        "point": "",
    }
    assert request_from_pieces(question, payload) is None


def test_how_fast_with_a_volume_relationship_does_not_map() -> None:
    question = "The volume is v(m) = 4*m**3 - m. How fast is the volume changing with respect to m?"
    payload = {
        "operation": "derivative",
        "expression": "4*m**3 - m",
        "variable": "m",
        "point": "",
    }
    assert request_from_pieces(question, payload) is None


def test_plain_how_fast_travel_does_not_map_to_differentiate() -> None:
    question = "How fast does a tram travel through the north tunnel?"
    prepared = prepare_regex(question)
    assert prepared is None or prepared.request.solver != "differentiate"
    mapped = interpret_question(question)
    assert mapped.get("solver") != "differentiate"
