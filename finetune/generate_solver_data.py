"""Generate solver-supervised instruction data for StemMatrix.

Every example is produced by running the real deterministic solver, so the
final answer in the training target is exact. The generator covers the solver
families that are most useful for the chat pipeline: calculus, linear algebra,
statistics, numerical methods and domain physics/chemistry.

Usage:
    python finetune/generate_solver_data.py --per-op 150

Output defaults to finetune/data/solver.jsonl.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import re
import sys
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "stemmatrix-unix" / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.schemas.models import SolverRequest  # noqa: E402
from app.solvers.dispatcher import SolverDispatcher  # noqa: E402

DISPLAY = str.maketrans({"*": "", "^": "^"})


# --------------------------------------------------------------------------- #
# Formatting helpers
# --------------------------------------------------------------------------- #
def fmt(value: Any) -> str:
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, float):
        if not math.isfinite(value):
            return str(value)
        if abs(value - round(value)) < 1e-9:
            return str(int(round(value)))
        return f"{value:.6g}"
    if isinstance(value, complex):
        return f"{value.real:g}{value.imag:+g}i"
    return str(value)


def pretty(expression: str) -> str:
    text = expression.replace("**", "^")
    text = re.sub(r"(?<=[0-9)])\*(?=[a-zA-Z(])", " ", text)
    text = text.replace("*", "")
    text = re.sub(r"(?<![\w.])1\s+(?=[a-zA-Z(])", "", text)
    text = re.sub(r"(?<![\w.])1(?=[a-zA-Z(])", "", text)
    return re.sub(r"\s+", " ", text).strip()


def matrix_text(matrix: list[list[float]]) -> str:
    return "[" + ", ".join("[" + ", ".join(fmt(v) for v in row) + "]" for row in matrix) + "]"


def vector_text(vector: list[float]) -> str:
    return "[" + ", ".join(fmt(v) for v in vector) + "]"


def eigenvalues_text(values: list[dict[str, float]]) -> str:
    parts = []
    for item in values:
        real, imag = item["real"], item["imaginary"]
        if abs(imag) < 1e-12:
            parts.append(fmt(real))
        else:
            parts.append(f"{fmt(real)} {'+' if imag >= 0 else '-'} {fmt(abs(imag))}i")
    return ", ".join(parts)


def format_answer(response, solver: str) -> str | None:
    result = response.result
    if solver == "unit_convert" and isinstance(result, dict):
        return f"{fmt(result['value'])} {result['unit']}".strip()
    if solver == "physics_ohms_law" and isinstance(result, dict):
        unit = {"voltage": "V", "current": "A", "resistance": "Ω"}[result["quantity"]]
        return f"{fmt(result['value'])} {unit}"
    if solver == "physics_kinematics" and isinstance(result, dict):
        return f"{fmt(result['value'])}"
    if solver == "chemistry_molar_mass" and isinstance(result, dict):
        return f"{fmt(result['molar_mass_g_mol'])} g/mol"
    if solver in {"solve_equation", "polynomial_roots"} and isinstance(result, list):
        if not result:
            return None
        return " or ".join(f"x = {value}" for value in result)
    if solver == "solve_system" and isinstance(result, list):
        return "; ".join(", ".join(f"{k} = {v}" for k, v in item.items()) for item in result)
    if solver == "solve_linear_system" and isinstance(result, list):
        names = ["x", "y", "z", "w"]
        return ", ".join(f"{names[i]} = {fmt(value)}" for i, value in enumerate(result))
    if solver == "matrix_eigenvalues" and isinstance(result, list):
        return eigenvalues_text(result)
    if solver in {"matrix_inverse", "matrix_transpose", "matrix_add", "matrix_multiply"} and isinstance(result, list):
        return matrix_text(result)
    if solver == "vector_cross" and isinstance(result, list):
        return vector_text(result)
    if solver == "mode" and isinstance(result, list):
        return vector_text(result)

    if response.numeric_result is not None:
        text = fmt(response.numeric_result)
        unit = response.details.get("unit") if isinstance(response.details, dict) else None
        return f"{text} {unit}".strip() if unit else text
    if response.exact_result is not None:
        return str(response.exact_result)
    if isinstance(result, list) and result and isinstance(result[0], list):
        return matrix_text(result)
    if isinstance(result, (int, float)) and not isinstance(result, bool):
        return fmt(float(result))
    if isinstance(result, list):
        return ", ".join(fmt(value) for value in result)
    if result is not None:
        return str(result)
    return None


# --------------------------------------------------------------------------- #
# Scenario generators
# --------------------------------------------------------------------------- #
def _request(solver: str, **kwargs) -> SolverRequest:
    return SolverRequest(request_id="generated", solver=solver, **kwargs)


def _poly_expr(
    rng: random.Random, max_degree: int = 4, max_coeff: int = 7
) -> str:
    """Build a random polynomial with signed integer coefficients."""
    parts: list[str] = []
    for power in range(max_degree, -1, -1):
        coeff = rng.randint(-max_coeff, max_coeff)
        if coeff == 0:
            continue
        if power == 0:
            body = str(abs(coeff))
        elif power == 1:
            body = "x"
        else:
            body = f"x**{power}"
        if power and abs(coeff) != 1:
            body = f"{abs(coeff)}*{body}"
        if not parts:
            parts.append(("-" if coeff < 0 else "") + body)
        else:
            parts.append(f" {'-' if coeff < 0 else '+'} {body}")
    return "".join(parts) or "0"


def _integral(rng: random.Random):
    kind = rng.choice(["poly", "poly", "trig", "exp", "mixed"])
    if kind == "poly":
        expr = _poly_expr(rng, 4)
    elif kind == "trig":
        a = rng.randint(1, 6)
        b = rng.randint(1, 4)
        expr = f"{a}*sin({b}*x)"
    elif kind == "exp":
        a = rng.randint(1, 5)
        expr = f"{a}*exp({rng.randint(1, 3)}*x)"
    else:
        expr = f"{_poly_expr(rng, 2)} + {rng.randint(1, 4)}*cos(x)"
    low = rng.randint(-3, 2)
    high = rng.randint(low + 1, low + 5)
    return (
        f"Evaluate the definite integral of {pretty(expr)} from {low} to {high}.",
        _request("definite_integral", expression=expr, variable="x", lower_bound=low, upper_bound=high),
        "Find an antiderivative, then evaluate it at the upper and lower limits.",
    )


def _derivative(rng: random.Random):
    kind = rng.choice(["poly", "poly", "mixed", "trig", "exp", "log", "product"])
    if kind == "poly":
        expr = _poly_expr(rng, 5)
    elif kind == "mixed":
        expr = f"{_poly_expr(rng, 3)} + {rng.randint(1, 5)}*sin(x)"
    elif kind == "trig":
        a = rng.randint(1, 6)
        expr = f"{a}*cos({rng.randint(1, 5)}*x)"
    elif kind == "exp":
        expr = f"{rng.randint(1, 5)}*exp({rng.randint(1, 4)}*x)"
    elif kind == "log":
        expr = f"log({rng.randint(1, 5)}*x + {rng.randint(1, 9)})"
    else:
        expr = f"x*sin({rng.randint(1, 4)}*x)"
    return (
        f"Differentiate {pretty(expr)} with respect to x.",
        _request("differentiate", expression=expr, variable="x"),
        "Apply the derivative rules term by term.",
    )


def _indefinite(rng: random.Random):
    kind = rng.choice(["poly", "poly", "trig", "exp"])
    if kind == "poly":
        expr = _poly_expr(rng, 4)
    elif kind == "trig":
        expr = f"{rng.randint(1, 6)}*sin(x)"
    else:
        expr = f"{rng.randint(1, 5)}*exp(x)"
    return (
        f"Find the indefinite integral of {pretty(expr)} with respect to x.",
        _request("indefinite_integral", expression=expr, variable="x"),
        "Find an antiderivative and add the constant of integration.",
    )


def _evaluate(rng: random.Random):
    base = rng.randint(2, 12)
    exponent = rng.randint(2, 5)
    offset = rng.randint(1, 20)
    multiplier = rng.randint(2, 9)
    root = rng.randint(2, 15)
    choice = rng.choice(["power", "root", "mixed", "trig", "factorial", "floor"])
    if choice == "power":
        expr = f"{base}**{exponent} + {offset}"
        question = f"Evaluate {base}^{exponent} + {offset}."
    elif choice == "root":
        expr = f"sqrt({root**2}) + {offset}"
        question = f"Evaluate sqrt({root**2}) + {offset}."
    elif choice == "mixed":
        expr = f"({base} + {offset})*{multiplier} - {root}"
        question = f"Evaluate ({base} + {offset})*{multiplier} - {root}."
    elif choice == "trig":
        expr = f"sin(pi/2) + {offset}"
        question = f"Evaluate sin(pi/2) + {offset}."
    elif choice == "factorial":
        expr = f"factorial({rng.randint(3, 7)})/{rng.randint(1, 3)}"
        question = f"Evaluate {pretty(expr)}."
    else:
        expr = f"floor({rng.randint(10, 30)}.{rng.randint(1, 9)}) + ceiling({rng.randint(1, 9)}.{rng.randint(1, 9)})"
        question = f"Evaluate {pretty(expr)}."
    return (
        question,
        _request("evaluate", expression=expr, variable="x"),
        "Evaluate the expression using the standard order of operations.",
    )


def _simplify(rng: random.Random):
    a, b, c, d = (rng.randint(1, 9) for _ in range(4))
    expr = rng.choice([
        f"{a}*x + {b}*x - {c}*x",
        f"({a}*x + {b}) + ({c}*x + {d})",
        f"({a}*x + {b}) - ({c}*x - {d})",
        f"(x + {a})*(x + {b}) - x**2",
        f"sin(x)**2 + cos(x)**2 + {a}",
        f"({a}*x**2 + {b}*x)/(x)",
    ])
    return (
        f"Simplify the expression {pretty(expr)}.",
        _request("simplify", expression=expr, variable="x"),
        "Combine like terms and apply the relevant algebraic identities.",
    )


def _shifted_x(value: int) -> str:
    return f"x - {abs(value)}" if value < 0 else f"x + {value}"


def _expand(rng: random.Random):
    a = rng.randint(-6, 6)
    b = rng.randint(-6, 6)
    power = rng.randint(2, 5)
    expr = rng.choice([
        f"({_shifted_x(a)})**{power}",
        f"({rng.randint(1, 4)}*x {'-' if a < 0 else '+'} {abs(a)})**{power}",
        f"({_shifted_x(a)})*({_shifted_x(b)})",
        f"({rng.randint(1, 3)}*x {'-' if a < 0 else '+'} {abs(a)})*({rng.randint(1, 3)}*x {'-' if b < 0 else '+'} {abs(b)})",
    ])
    return (
        f"Expand {pretty(expr)}.",
        _request("expand", expression=expr, variable="x"),
        "Multiply the factors and collect like terms.",
    )


def _factor(rng: random.Random):
    r1, r2 = rng.sample(range(-9, 10), 2)
    lead = rng.randint(1, 3)
    expr = rng.choice([
        f"({_shifted_x(-r1)})*({_shifted_x(-r2)})",
        f"{lead}*({_shifted_x(-r1)})*({_shifted_x(-r2)})",
    ])
    return (
        f"Factor {pretty(expr)}.",
        _request("factor", expression=expr, variable="x"),
        "Find factors whose product gives the original expression.",
    )


def _solve_equation(rng: random.Random):
    kind = rng.choice(["linear", "quadratic"])
    if kind == "linear":
        a = rng.randint(2, 9)
        x0 = rng.randint(-6, 6)
        b = rng.randint(-10, 10)
        rhs = a * x0 + b
        b_term = f"- {abs(b)}" if b < 0 else f"+ {b}"
        equation = f"{a}*x {b_term} = {rhs}"
        explanation = "Move the constant term to the other side, then divide by the coefficient of x."
    else:
        r1, r2 = rng.sample(range(-6, 7), 2)
        a = rng.randint(1, 3)
        equation = f"{a}*({_shifted_x(-r1)})*({_shifted_x(-r2)}) = 0"
        explanation = "Set each factor equal to zero and solve for x."
    return (
        f"Solve the equation {pretty(equation)} for x.",
        _request("solve_equation", expression=equation, variable="x"),
        explanation,
    )


def _polynomial_roots(rng: random.Random):
    r1, r2 = rng.sample(range(-6, 7), 2)
    expr = f"({_shifted_x(-r1)})*({_shifted_x(-r2)})"
    return (
        f"Find the roots of {pretty(expr)}.",
        _request("polynomial_roots", expression=expr, variable="x"),
        "Set the polynomial equal to zero and solve each factor.",
    )


def _random_matrix(rng: random.Random, size: int = 2) -> list[list[float]]:
    return [[float(rng.randint(-5, 5)) for _ in range(size)] for _ in range(size)]


def _invertible_matrix(rng: random.Random) -> list[list[float]]:
    while True:
        matrix = _random_matrix(rng)
        determinant = matrix[0][0] * matrix[1][1] - matrix[0][1] * matrix[1][0]
        if abs(determinant) > 0.5:
            return matrix


def _determinant(rng: random.Random):
    size = rng.choice([2, 2, 3])
    matrix = _random_matrix(rng, size)
    return (
        f"Find the determinant of the matrix {matrix_text(matrix)}.",
        _request("matrix_determinant", matrix=matrix),
        "Expand the determinant and simplify.",
    )


def _inverse(rng: random.Random):
    matrix = _invertible_matrix(rng)
    return (
        f"Find the inverse of the matrix {matrix_text(matrix)}.",
        _request("matrix_inverse", matrix=matrix),
        "Compute the inverse and check that the product with the original matrix is the identity.",
    )


def _eigenvalues(rng: random.Random):
    matrix = _random_matrix(rng)
    return (
        f"Find the eigenvalues of the matrix {matrix_text(matrix)}.",
        _request("matrix_eigenvalues", matrix=matrix),
        "Solve the characteristic equation det(A - lambda I) = 0.",
    )


def _transpose(rng: random.Random):
    matrix = _random_matrix(rng)
    return (
        f"Find the transpose of the matrix {matrix_text(matrix)}.",
        _request("matrix_transpose", matrix=matrix),
        "Swap the rows and columns.",
    )


def _matrix_multiply(rng: random.Random):
    a = _random_matrix(rng)
    b = _random_matrix(rng)
    return (
        f"Multiply the matrices {matrix_text(a)} and {matrix_text(b)}.",
        _request("matrix_multiply", matrix=a, extra_params={"matrix_b": b}),
        "Take the dot product of each row of the first matrix with each column of the second.",
    )


def _linear_system(rng: random.Random):
    while True:
        a, b, c, d = (rng.randint(-4, 4) for _ in range(4))
        determinant = a * d - b * c
        if determinant:
            break
    x0, y0 = rng.randint(-5, 5), rng.randint(-5, 5)
    e = a * x0 + b * y0
    f = c * x0 + d * y0
    return (
        f"Solve the linear system {matrix_text([[a, b], [c, d]])} [x, y] = [{e}, {f}].",
        _request("solve_linear_system", matrix=[[a, b], [c, d]], vector=[e, f]),
        "Use elimination or substitution to solve for x and y.",
    )


def _vector(rng: random.Random, size: int = 3) -> list[float]:
    return [float(rng.randint(-6, 6)) for _ in range(size)]


def _vector_dot(rng: random.Random):
    a, b = _vector(rng), _vector(rng)
    return (
        f"Find the dot product of {vector_text(a)} and {vector_text(b)}.",
        _request("vector_dot", values=a, extra_params={"vector_b": b}),
        "Multiply corresponding components and add the products.",
    )


def _vector_cross(rng: random.Random):
    a, b = _vector(rng), _vector(rng)
    return (
        f"Find the cross product of {vector_text(a)} and {vector_text(b)}.",
        _request("vector_cross", values=a, extra_params={"vector_b": b}),
        "Use the determinant formula for the cross product.",
    )


def _vector_norm(rng: random.Random):
    a = _vector(rng)
    return (
        f"Find the magnitude of the vector {vector_text(a)}.",
        _request("vector_norm", values=a),
        "Take the square root of the sum of the squared components.",
    )


def _data_set(rng: random.Random) -> list[float]:
    return [float(rng.randint(1, 30)) for _ in range(rng.randint(5, 10))]


def _mean(rng: random.Random):
    data = _data_set(rng)
    return (
        f"Find the mean of the data set {vector_text(data)}.",
        _request("mean", data=data),
        "Add the values and divide by the number of observations.",
    )


def _median(rng: random.Random):
    data = _data_set(rng)
    return (
        f"Find the median of the data set {vector_text(data)}.",
        _request("median", data=data),
        "Sort the values and take the middle value (or the average of the two middle values).",
    )


def _variance(rng: random.Random):
    data = _data_set(rng)
    return (
        f"Find the population variance of the data set {vector_text(data)}.",
        _request("variance", data=data),
        "Average the squared deviations from the mean.",
    )


def _std_dev(rng: random.Random):
    data = _data_set(rng)
    return (
        f"Find the population standard deviation of the data set {vector_text(data)}.",
        _request("standard_deviation", data=data),
        "Take the square root of the population variance.",
    )


def _percentile(rng: random.Random):
    data = _data_set(rng)
    p = rng.choice([10, 25, 50, 75, 90])
    return (
        f"Find the {p}th percentile of the data set {vector_text(data)}.",
        _request("percentile", data=data, extra_params={"percentile": p}),
        "Sort the data and locate the requested percentile position.",
    )


def _z_score(rng: random.Random):
    mean = rng.randint(40, 80)
    sd = rng.randint(2, 15)
    value = mean + rng.randint(-3, 3) * sd
    return (
        f"Find the z-score for a value of {value} when the mean is {mean} and the standard deviation is {sd}.",
        _request("z_score", extra_params={"value": value, "mean": mean, "standard_deviation": sd}),
        "Use z = (value - mean) / standard deviation.",
    )


def _normal_probability(rng: random.Random):
    mean = rng.randint(0, 100)
    sd = rng.randint(2, 20)
    side = rng.choice(["less", "greater", "between"])
    if side == "less":
        x = mean + rng.randint(-2, 2) * sd
        question = f"Find the probability that a normal random variable with mean {mean} and standard deviation {sd} is less than {x}."
        params = {"mean": mean, "standard_deviation": sd, "side": "less", "x": x}
    elif side == "greater":
        x = mean + rng.randint(-2, 2) * sd
        question = f"Find the probability that a normal random variable with mean {mean} and standard deviation {sd} is greater than {x}."
        params = {"mean": mean, "standard_deviation": sd, "side": "greater", "x": x}
    else:
        low = mean - rng.randint(1, 2) * sd
        high = mean + rng.randint(1, 2) * sd
        question = f"Find the probability that a normal random variable with mean {mean} and standard deviation {sd} lies between {low} and {high}."
        params = {"mean": mean, "standard_deviation": sd, "side": "between", "lower": low, "upper": high}
    return (
        question,
        _request("normal_probability", extra_params=params),
        "Standardise the value and use the normal distribution.",
    )


def _binomial_probability(rng: random.Random):
    n = rng.randint(5, 20)
    k = rng.randint(0, n)
    p = round(rng.uniform(0.1, 0.9), 2)
    return (
        f"Find the probability of exactly {k} successes in {n} independent trials when the success probability is {p}.",
        _request("binomial_probability", extra_params={"n": n, "k": k, "p": p}),
        "Use the binomial probability formula C(n,k) p^k (1-p)^(n-k).",
    )


def _limit(rng: random.Random):
    kind = rng.choice(["difference", "sin", "exp", "euler", "poly", "cos"])
    if kind == "difference":
        a = rng.randint(1, 6)
        expr = f"(x**2 - {a**2})/(x - {a})"
        point, display = a, str(a)
        explanation = "Factor the numerator as a difference of squares and cancel."
    elif kind == "sin":
        k = rng.randint(1, 5)
        expr = f"sin({k}*x)/x"
        point, display = 0, "0"
        explanation = "Use the standard limit sin(u)/u -> 1."
    elif kind == "exp":
        k = rng.randint(1, 5)
        expr = f"(exp({k}*x) - 1)/x"
        point, display = 0, "0"
        explanation = "Use the standard limit (exp(u) - 1)/u -> 1."
    elif kind == "euler":
        a = rng.randint(1, 5)
        expr = f"(1 + {a}/x)**x"
        point, display = "oo", "infinity"
        explanation = "Recognise the limit definition of exp(a)."
    elif kind == "poly":
        a = rng.randint(-4, 4)
        expr = _poly_expr(rng, 3)
        point, display = a, str(a)
        explanation = "Substitute the limiting value into the polynomial."
    else:
        k = rng.randint(1, 4)
        expr = f"(cos({k}*x) - 1)/x"
        point, display = 0, "0"
        explanation = "Use the standard limit (cos(u) - 1)/u -> 0."
    return (
        f"Find the limit of {pretty(expr)} as x approaches {display}.",
        _request("limit", expression=expr, variable="x", extra_params={"point": point}),
        explanation,
    )


def _taylor(rng: random.Random):
    kind = rng.choice(["exp", "sin", "cos", "log", "geometric", "root"])
    a = rng.randint(1, 4)
    if kind == "exp":
        expr = f"exp({a}*x)"
    elif kind == "sin":
        expr = f"sin({a}*x)"
    elif kind == "cos":
        expr = f"cos({a}*x)"
    elif kind == "log":
        expr = f"log(1 + {a}*x)"
    elif kind == "geometric":
        expr = f"1/(1 - {a}*x)"
    else:
        expr = f"sqrt(1 + {a}*x)"
    degree = rng.randint(3, 7)
    return (
        f"Find the Taylor series of {pretty(expr)} about x = 0 up to degree {degree}.",
        _request("taylor_series", expression=expr, variable="x", degree=degree, extra_params={"point": 0}),
        "Compute the derivatives at the expansion point and assemble the Taylor polynomial.",
    )


def _sequence_sum(rng: random.Random):
    kind = rng.choice(["linear", "quadratic", "cubic", "geometric"])
    if kind == "linear":
        a = rng.randint(1, 9)
        b = rng.randint(-5, 5)
        expr = f"{a}*x {'-' if b < 0 else '+'} {abs(b)}"
    elif kind == "quadratic":
        expr = f"{rng.randint(1, 5)}*x**2 {'-' if rng.random() < 0.5 else '+'} {rng.randint(1, 9)}*x"
    elif kind == "cubic":
        expr = f"x**3 + {rng.randint(1, 5)}*x"
    else:
        expr = f"{rng.randint(2, 4)}**x"
    start = 1
    stop = rng.randint(8, 40)
    return (
        f"Find the sum of {pretty(expr)} for x from {start} to {stop}.",
        _request("sequence_sum", expression=expr, variable="x", extra_params={"start": start, "stop": stop}),
        "Apply the summation formulas and evaluate from the lower to the upper limit.",
    )


def _binomial_expansion(rng: random.Random):
    a = rng.randint(1, 5)
    b = rng.randint(-9, 9)
    degree = rng.randint(2, 6)
    expr = f"({a}*x {'-' if b < 0 else '+'} {abs(b)})"
    return (
        f"Expand {pretty(expr)}^{degree}.",
        _request("binomial_expansion", expression=expr, variable="x", degree=degree),
        "Use the binomial theorem or repeated multiplication.",
    )


def _numerical_integral(rng: random.Random):
    expr = rng.choice(["x**2", "sin(x)", "exp(x)", "1/(1 + x**2)", "sqrt(x)"])
    low = rng.randint(0, 2)
    high = rng.randint(low + 1, low + 4)
    method = rng.choice(["numerical_integral", "trapezoid_integral", "simpson_integral"])
    if method == "numerical_integral":
        question = f"Use numerical integration to evaluate the integral of {pretty(expr)} from {low} to {high}."
        request = _request(method, expression=expr, variable="x", lower_bound=low, upper_bound=high)
        explanation = "Apply adaptive numerical quadrature."
    else:
        n = rng.choice([10, 20, 50, 100])
        rule = "trapezoidal rule" if method == "trapezoid_integral" else "Simpson's rule"
        question = f"Use the {rule} with n = {n} subintervals to approximate the integral of {pretty(expr)} from {low} to {high}."
        request = _request(method, expression=expr, variable="x", lower_bound=low, upper_bound=high, extra_params={"n": n})
        explanation = f"Apply the composite {rule}."
    return question, request, explanation


def _unit_convert(rng: random.Random):
    pairs = [
        ("m", "ft"), ("km", "mi"), ("kg", "lb"), ("g", "oz"), ("min", "h"),
        ("J", "cal"), ("Pa", "atm"), ("L", "gal"), ("N", "lbf"), ("W", "hp"),
        ("V", "mV"), ("A", "mA"), ("Hz", "kHz"),
    ]
    source, target = rng.choice(pairs)
    value = rng.choice([1, 2, 5, 10, 25, 50, 100, 250, 500, 1000, 2.5, 12.5])
    return (
        f"Convert {fmt(value)} {source} to {target}.",
        _request("unit_convert", extra_params={"value": value, "from_unit": source, "to_unit": target}),
        "Multiply by the appropriate conversion factor.",
    )


def _physics_force(rng: random.Random):
    acceleration = round(rng.uniform(0.5, 12.0), 2)
    if rng.random() < 0.5:
        grams = rng.randint(50, 5000)
        mass = grams / 1000
        question = f"What force in newtons accelerates a {grams} g mass at {fmt(acceleration)} m/s^2?"
    else:
        mass = round(rng.uniform(0.1, 50.0), 2)
        question = f"What force is needed to accelerate a {fmt(mass)} kg mass at {fmt(acceleration)} m/s^2?"
    return (
        question,
        _request("physics_force", extra_params={"mass": mass, "acceleration": acceleration}),
        "Use Newton's second law, F = m a.",
    )


def _kinetic_energy(rng: random.Random):
    mass = round(rng.uniform(0.2, 25.0), 2)
    velocity = round(rng.uniform(1.0, 40.0), 2)
    return (
        f"Find the kinetic energy of a {fmt(mass)} kg object moving at {fmt(velocity)} m/s.",
        _request("physics_kinetic_energy", extra_params={"mass": mass, "velocity": velocity}),
        "Use KE = 0.5 m v^2.",
    )


def _ohms_law(rng: random.Random):
    case = rng.choice(["current", "voltage", "resistance"])
    if case == "current":
        voltage, resistance = rng.randint(5, 50), rng.randint(2, 20)
        question = f"A resistor has {voltage} V across it and a resistance of {resistance} ohms. Find the current."
        params = {"voltage": voltage, "resistance": resistance}
    elif case == "voltage":
        current, resistance = rng.randint(1, 10), rng.randint(2, 20)
        question = f"A current of {current} A flows through a {resistance} ohm resistor. Find the voltage."
        params = {"current": current, "resistance": resistance}
    else:
        voltage, current = rng.randint(5, 50), rng.randint(1, 10)
        question = f"A voltage of {voltage} V drives a current of {current} A. Find the resistance."
        params = {"voltage": voltage, "current": current}
    return question, _request("physics_ohms_law", extra_params=params), "Use Ohm's law, V = I R."


def _electrical_power(rng: random.Random):
    case = rng.choice(["vi", "ir", "vr"])
    if case == "vi":
        voltage, current = rng.randint(5, 50), rng.randint(1, 10)
        question = f"Find the power when a voltage of {voltage} V drives a current of {current} A."
        params = {"voltage": voltage, "current": current}
    elif case == "ir":
        current, resistance = rng.randint(1, 10), rng.randint(2, 20)
        question = f"Find the power dissipated by a {current} A current through a {resistance} ohm resistor."
        params = {"current": current, "resistance": resistance}
    else:
        voltage, resistance = rng.randint(5, 50), rng.randint(2, 20)
        question = f"Find the power dissipated by a {resistance} ohm resistor with {voltage} V across it."
        params = {"voltage": voltage, "resistance": resistance}
    return question, _request("physics_electrical_power", extra_params=params), "Use P = V I, P = I^2 R, or P = V^2 / R."


def _wave_speed(rng: random.Random):
    frequency = round(rng.uniform(5.0, 5000.0), 2)
    wavelength = round(rng.uniform(0.05, 20.0), 3)
    return (
        f"Find the speed of a wave with frequency {fmt(frequency)} Hz and wavelength {fmt(wavelength)} m.",
        _request("physics_wave_speed", extra_params={"frequency": frequency, "wavelength": wavelength}),
        "Use v = f lambda.",
    )


def _work(rng: random.Random):
    force = round(rng.uniform(1.0, 500.0), 2)
    displacement = round(rng.uniform(0.1, 50.0), 2)
    angle = rng.choice([0, 15, 30, 45, 60, 75, 90, 120])
    return (
        f"Find the work done by a {fmt(force)} N force acting over {fmt(displacement)} m at an angle of {angle} degrees.",
        _request("physics_work", extra_params={"force": force, "displacement": displacement, "angle_degrees": angle}),
        "Use W = F s cos(theta).",
    )


def _density(rng: random.Random):
    mass = round(rng.uniform(0.05, 100.0), 3)
    volume = round(rng.uniform(0.01, 20.0), 3)
    return (
        f"Find the density of an object with mass {fmt(mass)} kg and volume {fmt(volume)} m^3.",
        _request("physics_density", extra_params={"mass": mass, "volume": volume}),
        "Use density = mass / volume.",
    )


def _molar_mass(rng: random.Random):
    formula = rng.choice([
        "H2O", "CO2", "NaCl", "H2SO4", "C6H12O6", "CaCO3", "Fe2O3",
        "CuSO4.5H2O", "CH4", "NH3", "HCl", "NaOH", "KMnO4", "H2O2",
        "C2H5OH", "MgO", "Al2O3", "SO2", "NO2", "KCl", "NaHCO3",
        "Ca(OH)2", "ZnSO4", "AgNO3", "BaCl2", "C3H8", "C4H10", "O3",
        "HNO3", "H3PO4", "CH3COOH", "C2H6", "C2H4", "C2H2", "C6H6",
        "Na2CO3", "Na2SO4", "K2CO3", "KNO3", "NH4Cl", "NH4NO3",
        "FeSO4", "FeCl3", "FeCl2", "CuO", "Cu2O", "CuCl2", "ZnO",
        "AgCl", "Ag2O", "BaSO4", "Ba(OH)2", "CaCl2", "CaO", "CaSO4",
        "MgCl2", "Mg(OH)2", "AlCl3", "Al(OH)3", "SiO2", "P2O5",
        "SO3", "NO", "N2O", "Na2O", "K2O", "KOH", "LiOH", "LiCl",
        "NaBr", "KBr", "KI", "NaI", "PbO", "PbO2", "Pb(NO3)2",
        "SnO2", "MnO2", "Cr2O3", "NiO", "CoCl2", "HgO", "HgS",
        "CCl4", "CHCl3", "C2H5Cl", "C3H6O", "C4H8O2", "C9H8O4",
    ])
    return (
        f"Find the molar mass of {formula}.",
        _request("chemistry_molar_mass", extra_params={"formula": formula}),
        "Add the standard atomic masses of all atoms in the formula.",
    )


GENERATORS: dict[str, Callable[[random.Random], tuple[str, SolverRequest, str]]] = {
    "definite_integral": _integral,
    "differentiate": _derivative,
    "indefinite_integral": _indefinite,
    "evaluate": _evaluate,
    "simplify": _simplify,
    "expand": _expand,
    "factor": _factor,
    "solve_equation": _solve_equation,
    "polynomial_roots": _polynomial_roots,
    "matrix_determinant": _determinant,
    "matrix_inverse": _inverse,
    "matrix_eigenvalues": _eigenvalues,
    "matrix_transpose": _transpose,
    "matrix_multiply": _matrix_multiply,
    "solve_linear_system": _linear_system,
    "vector_dot": _vector_dot,
    "vector_cross": _vector_cross,
    "vector_norm": _vector_norm,
    "mean": _mean,
    "median": _median,
    "variance": _variance,
    "standard_deviation": _std_dev,
    "percentile": _percentile,
    "z_score": _z_score,
    "normal_probability": _normal_probability,
    "binomial_probability": _binomial_probability,
    "limit": _limit,
    "taylor_series": _taylor,
    "sequence_sum": _sequence_sum,
    "binomial_expansion": _binomial_expansion,
    "numerical_integral": _numerical_integral,
    "unit_convert": _unit_convert,
    "physics_force": _physics_force,
    "physics_kinetic_energy": _kinetic_energy,
    "physics_ohms_law": _ohms_law,
    "physics_electrical_power": _electrical_power,
    "physics_wave_speed": _wave_speed,
    "physics_work": _work,
    "physics_density": _density,
    "chemistry_molar_mass": _molar_mass,
}


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate solver-supervised fine-tuning rows.")
    parser.add_argument("--output", default=str(ROOT / "finetune" / "data" / "solver.jsonl"))
    parser.add_argument("--per-op", type=int, default=150, help="target examples per solver family")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    rng = random.Random(args.seed)
    dispatcher = SolverDispatcher()
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    failures: dict[str, int] = {}

    for solver, generate in GENERATORS.items():
        produced = 0
        attempts = 0
        while produced < args.per_op and attempts < args.per_op * 8:
            attempts += 1
            question, request, explanation = generate(rng)
            request.request_id = f"{solver}-{attempts}"
            response = dispatcher.dispatch(request)
            if response.status != "success" or (response.verification and not response.verification.passed):
                failures[solver] = failures.get(solver, 0) + 1
                continue
            answer = format_answer(response, solver)
            if not answer:
                failures[solver] = failures.get(solver, 0) + 1
                continue
            if solver == "indefinite_integral" and "+ C" not in answer:
                answer += " + C"
            key = f"{question}|{answer}"
            if key in seen:
                continue
            seen.add(key)
            rows.append({
                "instruction": question,
                "input": "",
                "output": f"{explanation} Final answer: {answer}",
                "task_type": "solver",
                "solver": solver,
                "source_chunk_ids": [],
            })
            produced += 1
        if produced < args.per_op:
            print(f"  {solver}: {produced}/{args.per_op} (skipped {attempts - produced})")

    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
    print(f"Wrote {len(rows)} solver rows to {args.output}")
    if failures:
        print("Skipped failures by solver:", ", ".join(f"{k}={v}" for k, v in sorted(failures.items())))


if __name__ == "__main__":
    main()
