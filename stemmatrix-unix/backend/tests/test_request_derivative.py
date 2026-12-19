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
