import math

from app.solvers.dispatcher import SolverDispatcher
from app.solvers.request_fallback import displayed_number, request_from_pieces


def _shown(question: str, payload: dict[str, str]) -> float:
    request = request_from_pieces(question, payload)
    assert request is not None, question
    shown = displayed_number(question, SolverDispatcher().dispatch(request))
    assert shown is not None, question
    return shown


def _built(question: str, payload: dict[str, str]):
    request = request_from_pieces(question, payload)
    assert request is not None, question
    response = SolverDispatcher().dispatch(request)
    assert response.status == "success", response.error
    return request, response


def test_taylor_series_builds_from_copied_pieces() -> None:
    question = "Write the Taylor polynomial of exp(2*q) about q = 0 through degree 3."
    payload = {
        "operation": "taylor_series",
        "expression": "exp(2*q)",
        "variable": "q",
        "point": "0",
        "degree": "3",
    }
    request, _response = _built(question, payload)
    assert request.solver == "taylor_series"
    invented = dict(payload)
    invented["degree"] = "8"
    assert request_from_pieces(question, invented) is None


def test_binomial_expansion_builds_from_copied_pieces() -> None:
    question = "Expand (2*k + 5)^4 with the binomial theorem."
    payload = {
        "operation": "binomial_expansion",
        "expression": "(2*k + 5)",
        "variable": "k",
        "degree": "4",
    }
    request, _response = _built(question, payload)
    assert request.degree == 4
    invented = dict(payload)
    invented["expression"] = "(2*k + 9)"
    assert request_from_pieces(question, invented) is None


def test_evaluate_reads_a_constant_expression() -> None:
    question = "What is the value of 5^3 - 7?"
    payload = {"operation": "evaluate", "expression": "5^3 - 7"}
    shown = _shown(question, payload)
    assert math.isclose(shown, 118.0, rel_tol=1e-8, abs_tol=1e-12)
    invented = dict(payload)
    invented["expression"] = "5^3 - 1"
    assert request_from_pieces(question, invented) is None


def test_simplify_expand_and_factor_build_symbolic_requests() -> None:
    cases = (
        ("simplify", "Simplify 4*m + 2*m - m.", "4*m + 2*m - m", "m"),
        ("expand", "Expand (n + 3)*(n - 1).", "(n + 3)*(n - 1)", "n"),
        ("factor", "Factor t^2 - 9.", "t^2 - 9", "t"),
    )
    for operation, question, expression, variable in cases:
        payload = {"operation": operation, "expression": expression, "variable": variable}
        request, _response = _built(question, payload)
        assert request.solver == operation
        invented = dict(payload)
        invented["expression"] = expression.replace(variable, "z")
        assert request_from_pieces(question, invented) is None


def test_solve_equation_and_polynomial_roots_build() -> None:
    equation = "Solve 3*y - 6 = 9 for y."
    equation_payload = {
        "operation": "solve_equation",
        "expression": "3*y - 6 = 9",
        "variable": "y",
    }
    request, response = _built(equation, equation_payload)
    assert request.solver == "solve_equation"
    assert response.result == ["5"]
    invented = dict(equation_payload)
    invented["expression"] = "3*y - 6 = 1"
    assert request_from_pieces(equation, invented) is None

    roots = "Find the roots of (w - 4)*(w + 1)."
    roots_payload = {
        "operation": "polynomial_roots",
        "expression": "(w - 4)*(w + 1)",
        "variable": "w",
    }
    request, response = _built(roots, roots_payload)
    assert request.solver == "polynomial_roots"
    invented_roots = dict(roots_payload)
    invented_roots["expression"] = "(w - 8)*(w + 1)"
    assert request_from_pieces(roots, invented_roots) is None


def test_matrix_inverse_transpose_multiply_and_linear_system_build() -> None:
    inverse_q = "Invert the matrix [[2, 0], [0, 4]]."
    inverse_payload = {"operation": "matrix_inverse", "matrix": "[[2, 0], [0, 4]]"}
    request, _response = _built(inverse_q, inverse_payload)
    assert request.solver == "matrix_inverse"
    invented = dict(inverse_payload)
    invented["matrix"] = "[[2, 0], [0, 5]]"
    assert request_from_pieces(inverse_q, invented) is None

    transpose_q = "Transpose [[1, 7], [3, 2]]."
    transpose_payload = {"operation": "matrix_transpose", "matrix": "[[1, 7], [3, 2]]"}
    request, _response = _built(transpose_q, transpose_payload)
    assert request.solver == "matrix_transpose"
    invented_t = dict(transpose_payload)
    invented_t["matrix"] = "[[1, 8], [3, 2]]"
    assert request_from_pieces(transpose_q, invented_t) is None

    multiply_q = "Multiply [[1, 2], [0, 1]] by [[3, 0], [4, 1]]."
    multiply_payload = {
        "operation": "matrix_multiply",
        "matrix": "[[1, 2], [0, 1]]",
        "matrix_b": "[[3, 0], [4, 1]]",
    }
    request, _response = _built(multiply_q, multiply_payload)
    assert request.solver == "matrix_multiply"
    invented_m = dict(multiply_payload)
    invented_m["matrix_b"] = "[[3, 0], [4, 2]]"
    assert request_from_pieces(multiply_q, invented_m) is None

    system_q = "Solve [[2, 1], [0, 3]] [x, y] = [5, 6]."
    system_payload = {
        "operation": "solve_linear_system",
        "matrix": "[[2, 1], [0, 3]]",
        "rhs": "[5, 6]",
    }
    request, _response = _built(system_q, system_payload)
    assert request.solver == "solve_linear_system"
    invented_s = dict(system_payload)
    invented_s["rhs"] = "[5, 9]"
    assert request_from_pieces(system_q, invented_s) is None


def test_numerical_integral_rules_use_the_named_solver() -> None:
    trap_q = "Use the trapezoidal rule with n = 20 subintervals to approximate the integral of u^2 from 0 to 1."
    trap_payload = {
        "operation": "integral",
        "expression": "u^2",
        "variable": "u",
        "lower": "0",
        "upper": "1",
        "n": "20",
    }
    request = request_from_pieces(trap_q, trap_payload)
    assert request is not None
    assert request.solver == "trapezoid_integral"
    shown = displayed_number(trap_q, SolverDispatcher().dispatch(request))
    assert shown is not None
    invented = dict(trap_payload)
    invented["n"] = "40"
    assert request_from_pieces(trap_q, invented) is None

    simpson_q = "Apply Simpson's rule with n = 10 subintervals to the integral of cos(v) from 0 to 1."
    simpson_payload = {
        "operation": "integral",
        "expression": "cos(v)",
        "variable": "v",
        "lower": "0",
        "upper": "1",
        "n": "10",
    }
    request = request_from_pieces(simpson_q, simpson_payload)
    assert request is not None
    assert request.solver == "simpson_integral"


def test_a_glued_product_still_parses_for_a_derivative_value() -> None:
    question = "Find d/dx of xsin(x) at x = 0."
    payload = {
        "operation": "derivative",
        "expression": "xsin(x)",
        "variable": "x",
        "point": "0",
    }
    shown = _shown(question, payload)
    assert math.isclose(shown, 0.0, rel_tol=1e-8, abs_tol=1e-12)
    invented = dict(payload)
    invented["expression"] = "xcos(x)"
    assert request_from_pieces(question, invented) is None
