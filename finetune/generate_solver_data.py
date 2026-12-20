"""Generate solver-supervised instruction data for StemMatrix.

Each training target is the pieces JSON that the request model copies from the
question: operation, expression, variable, lower, upper, point, matrix,
rounding, and select. Extra copied fields appear only when a family needs them.
The generator still builds a SolverRequest and runs the real solver, so a kept
row is a calculation the backend can finish. Pieces are copied exactly as they
appear in the question. Questions include paraphrased wording (for example
gradient, slope, how fast, area under and d/dx). Underspecified or impossible
questions use operation refuse in the same JSON format.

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

import sympy as sp

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "stemmatrix-unix" / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.schemas.models import SolverRequest  # noqa: E402
from app.solvers.dispatcher import SolverDispatcher  # noqa: E402

DISPLAY = str.maketrans({"*": "", "^": "^"})
REQUEST_ID = "model"
OVERLAP_THRESHOLD = 0.78
EVAL_FILES = (
    ROOT / "eval" / "data" / "problems.jsonl",
    ROOT / "eval" / "data" / "heldout.jsonl",
    ROOT / "eval" / "data" / "heldout2.jsonl",
    ROOT / "eval" / "data" / "heldout3.jsonl",
    ROOT / "eval" / "data" / "heldout_refuse.jsonl",
    ROOT / "eval" / "data" / "heldout2_refuse.jsonl",
    ROOT / "eval" / "data" / "heldout3_refuse.jsonl",
    ROOT / "eval" / "data" / "retrieval_questions.jsonl",
    ROOT / "eval" / "data" / "confidence_questions.jsonl",
)
PIECE_KEYS = (
    "operation",
    "expression",
    "variable",
    "lower",
    "upper",
    "point",
    "matrix",
    "rounding",
    "select",
)
SOLVER_OPERATION = {
    "definite_integral": "integral",
    "numerical_integral": "integral",
    "trapezoid_integral": "integral",
    "simpson_integral": "integral",
    "differentiate": "derivative",
    "indefinite_integral": "indefinite_integral",
    "limit": "limit",
    "sequence_sum": "sum",
    "matrix_determinant": "determinant",
    "matrix_eigenvalues": "eigenvalue",
    "physics_kinematics": "kinematics",
    "physics_momentum": "momentum",
    "physics_potential_energy": "potential_energy",
    "physics_pressure": "pressure",
    "physics_ideal_gas": "ideal_gas",
    "physics_heat_energy": "heat_energy",
}
ROUNDING = re.compile(r"Round to \d+ decimal places\.?", re.I)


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


def empty_pieces(operation: str) -> dict[str, str]:
    body = {key: "" for key in PIECE_KEYS}
    body["operation"] = operation
    return body


def refuse_text() -> str:
    return json.dumps(empty_pieces("refuse"), ensure_ascii=False, separators=(",", ":"))


def _shown_expression(question: str, expression: str | None) -> str:
    if not expression:
        return ""
    pretty_expr = pretty(expression)
    if pretty_expr and pretty_expr in question:
        return pretty_expr
    if expression in question:
        return expression
    return ""


def _shown_number(question: str, value: object) -> str:
    if value is None:
        return ""
    text = fmt(value)
    if text in question:
        return text
    if isinstance(value, float) and value.is_integer() and str(int(value)) in question:
        return str(int(value))
    raw = str(value)
    if raw in question:
        return raw
    return ""


def _variable_piece(question: str, variable: str | None) -> str:
    if not variable:
        return ""
    if re.search(rf"(?<![A-Za-z]){re.escape(variable)}(?![A-Za-z])", question):
        return variable
    return ""


def pieces_for(question: str, request: SolverRequest) -> dict[str, str]:
    """Copy the request pieces from the question wording."""
    operation = SOLVER_OPERATION.get(request.solver, request.solver)
    body = empty_pieces(operation)
    expression = _shown_expression(question, request.expression)
    if request.expression and not expression:
        raise ValueError("expression is not copied from the question")
    body["expression"] = expression
    if expression:
        body["variable"] = _variable_piece(question, request.variable)
    if request.solver == "sequence_sum":
        body["lower"] = _shown_number(question, request.extra_params.get("start"))
        body["upper"] = _shown_number(question, request.extra_params.get("stop"))
    else:
        body["lower"] = _shown_number(question, request.lower_bound)
        body["upper"] = _shown_number(question, request.upper_bound)
    point = request.extra_params.get("point")
    if point == "oo" or point == sp.oo:
        body["point"] = "infinity" if "infinity" in question else ""
    elif point is not None:
        body["point"] = _shown_number(question, point)
    elif request.extra_params.get("substitutions"):
        substitutions = request.extra_params["substitutions"]
        if isinstance(substitutions, dict) and len(substitutions) == 1:
            body["point"] = _shown_number(question, next(iter(substitutions.values())))
    if request.matrix is not None:
        shown_matrix = matrix_text(request.matrix)
        if shown_matrix not in question:
            raise ValueError("matrix is not copied from the question")
        body["matrix"] = shown_matrix
    rounding = ROUNDING.search(question)
    if rounding:
        body["rounding"] = rounding.group(0)
    if operation == "eigenvalue" and re.search(r"\blargest\b", question, re.I):
        body["select"] = "largest"
    extras: dict[str, str] = {}
    if request.data is not None:
        shown = vector_text(request.data)
        if shown not in question:
            raise ValueError("data is not copied from the question")
        extras["data"] = shown
        if not body["expression"]:
            body["expression"] = shown
    if request.values is not None:
        shown = vector_text(request.values)
        if shown not in question:
            raise ValueError("vector is not copied from the question")
        extras["vector"] = shown
        if not body["expression"]:
            body["expression"] = shown
    if request.vector is not None:
        shown = vector_text(request.vector)
        if shown not in question:
            raise ValueError("vector is not copied from the question")
        extras["rhs"] = shown
    if request.degree is not None:
        extras["degree"] = _shown_number(question, request.degree)
    for key, value in request.extra_params.items():
        if key in {"point", "start", "stop", "substitutions", "select"}:
            continue
        if key == "matrix_b" and isinstance(value, list):
            shown = matrix_text(value)
            if shown not in question:
                raise ValueError("second matrix is not copied from the question")
            extras["matrix_b"] = shown
            continue
        if key == "vector_b" and isinstance(value, list):
            shown = vector_text(value)
            if shown not in question:
                raise ValueError("second vector is not copied from the question")
            extras["vector_b"] = shown
            continue
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            shown = _shown_number(question, value)
            if not shown and key == "mass":
                grams = re.search(r"(\d+(?:\.\d+)?)\s*g\b", question)
                if grams:
                    shown = grams.group(1)
            if shown:
                extras[key] = shown
            continue
        if isinstance(value, str) and value and value in question:
            extras[key] = value
    body.update(extras)
    for key, value in body.items():
        if key == "operation":
            continue
        if value and value not in question:
            raise ValueError(f"{key} is not copied from the question")
    return body


def pieces_text(question: str, request: SolverRequest) -> str:
    return json.dumps(pieces_for(question, request), ensure_ascii=False, separators=(",", ":"))


def _norm(text: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))


def load_eval_questions() -> list[tuple[str, set[str]]]:
    """Evaluation questions (problems, held-out sets and refusal files)."""
    found: list[tuple[str, set[str]]] = []
    for path in EVAL_FILES:
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            question = str(row.get("question") or "").strip()
            if question:
                normalized = _norm(question)
                found.append((normalized, set(normalized.split())))
    return found


def overlaps_eval(question: str, eval_questions: list[tuple[str, set[str]]]) -> bool:
    normalized = _norm(question)
    tokens = set(normalized.split())
    if not tokens:
        return False
    for other, other_tokens in eval_questions:
        if normalized == other or normalized in other or other in normalized:
            return True
        union = tokens | other_tokens
        if union and len(tokens & other_tokens) / len(union) >= OVERLAP_THRESHOLD:
            return True
        # The eval overlap checker compares against the full training row, so
        # require no meaningful shared phrase as well.
    return False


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
    shown = pretty(expr)
    templates = (
        "Evaluate the definite integral of {expr} from {low} to {high}.",
        "Compute the integral of {expr} from {low} to {high}.",
        "Find the area under the curve y = {expr} from x = {low} to x = {high}.",
        "What is the area under y = {expr} between x = {low} and x = {high}?",
        "Area under y = {expr} from x = {low} to x = {high}: evaluate the definite integral.",
        "Integrate {expr} over the interval [{low}, {high}].",
    )
    question = rng.choice(templates).format(expr=shown, low=low, high=high)
    return question, _request(
        "definite_integral",
        expression=expr,
        variable="x",
        lower_bound=low,
        upper_bound=high,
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
    shown = pretty(expr)
    symbolic_templates = (
        "Differentiate {expr} with respect to x.",
        "Find the derivative of {expr} with respect to x.",
        "What is the derivative of {expr}?",
        "Find d/dx of {expr}.",
        "Compute d/dx of {expr}.",
        "Find the gradient of {expr} with respect to x.",
        "What is the gradient of {expr}?",
        "How fast does {expr} change with respect to x?",
        "How fast is {expr} changing with respect to x?",
    )
    point_templates = (
        "What is the slope of y = {expr} at x = {point}?",
        "Find the slope of the curve y = {expr} at x = {point}.",
        "What is the gradient of y = {expr} at x = {point}?",
        "Find the gradient of f(x) = {expr} at x = {point}.",
        "How fast is y = {expr} changing at x = {point}?",
        "How fast is f(x) = {expr} changing when x = {point}?",
        "What is the rate of change of y = {expr} at x = {point}?",
        "Find the derivative of {expr} at x = {point}.",
        "Evaluate the derivative of {expr} at x = {point}.",
        "Find d/dx of {expr} at x = {point}.",
        "What is d/dx of {expr} when x = {point}?",
    )
    if rng.random() < 0.4:
        if kind == "log":
            point = rng.randint(1, 5)
        else:
            point = rng.choice([-3, -2, -1, 0, 1, 2, 3])
        question = rng.choice(point_templates).format(expr=shown, point=point)
        request = _request(
            "differentiate",
            expression=expr,
            variable="x",
            extra_params={"point": point},
        )
        return question, request
    question = rng.choice(symbolic_templates).format(expr=shown)
    return question, _request("differentiate", expression=expr, variable="x")


def _indefinite(rng: random.Random):
    kind = rng.choice(["poly", "poly", "trig", "exp"])
    if kind == "poly":
        expr = _poly_expr(rng, 4)
    elif kind == "trig":
        expr = f"{rng.randint(1, 6)}*sin(x)"
    else:
        expr = f"{rng.randint(1, 5)}*exp(x)"
    shown = pretty(expr)
    templates = (
        "Find the indefinite integral of {expr} with respect to x.",
        "Compute the antiderivative of {expr}.",
        "What is the indefinite integral of {expr} dx?",
        "Find an antiderivative of {expr}.",
        "Integrate {expr} with respect to x (include the constant of integration).",
        "What is the antiderivative of {expr} with respect to x?",
    )
    return (
        rng.choice(templates).format(expr=shown),
        _request("indefinite_integral", expression=expr, variable="x"),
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
    elif choice == "root":
        expr = f"sqrt({root**2}) + {offset}"
    elif choice == "mixed":
        expr = f"({base} + {offset})*{multiplier} - {root}"
    elif choice == "trig":
        expr = f"sin(pi/2) + {offset}"
    elif choice == "factorial":
        expr = f"factorial({rng.randint(3, 7)})/{rng.randint(1, 3)}"
    else:
        expr = f"floor({rng.randint(10, 30)}.{rng.randint(1, 9)}) + ceiling({rng.randint(1, 9)}.{rng.randint(1, 9)})"
    shown = pretty(expr)
    templates = (
        "Evaluate {expr}.",
        "Calculate the value of {expr}.",
        "What is {expr}?",
        "Compute {expr}.",
        "Find the value of {expr}.",
    )
    return (
        rng.choice(templates).format(expr=shown),
        _request("evaluate", expression=expr, variable="x"),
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
    shown = pretty(expr)
    templates = (
        "Simplify the expression {expr}.",
        "Simplify {expr}.",
        "Combine and simplify {expr}.",
        "Reduce {expr} to its simplest form.",
        "Write {expr} in simplified form.",
    )
    return (
        rng.choice(templates).format(expr=shown),
        _request("simplify", expression=expr, variable="x"),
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
    shown = pretty(expr)
    templates = (
        "Expand {expr}.",
        "Multiply out {expr}.",
        "Expand the expression {expr}.",
        "Remove the brackets and expand {expr}.",
        "Write {expr} in expanded form.",
    )
    return (
        rng.choice(templates).format(expr=shown),
        _request("expand", expression=expr, variable="x"),
    )


def _factor(rng: random.Random):
    r1, r2 = rng.sample(range(-9, 10), 2)
    lead = rng.randint(1, 3)
    expr = rng.choice([
        f"({_shifted_x(-r1)})*({_shifted_x(-r2)})",
        f"{lead}*({_shifted_x(-r1)})*({_shifted_x(-r2)})",
    ])
    shown = pretty(expr)
    templates = (
        "Factor {expr}.",
        "Factorise {expr}.",
        "Factor the expression {expr} completely.",
        "Write {expr} as a product of linear factors.",
        "Factorize {expr}.",
    )
    return (
        rng.choice(templates).format(expr=shown),
        _request("factor", expression=expr, variable="x"),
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
    else:
        r1, r2 = rng.sample(range(-6, 7), 2)
        a = rng.randint(1, 3)
        equation = f"{a}*({_shifted_x(-r1)})*({_shifted_x(-r2)}) = 0"
    shown = pretty(equation)
    templates = (
        "Solve the equation {eq} for x.",
        "Solve {eq} for x.",
        "What value of x satisfies {eq}?",
        "Find all x that satisfy {eq}.",
        "Solve for x: {eq}.",
    )
    return (
        rng.choice(templates).format(eq=shown),
        _request("solve_equation", expression=equation, variable="x"),
    )


def _polynomial_roots(rng: random.Random):
    r1, r2 = rng.sample(range(-6, 7), 2)
    expr = f"({_shifted_x(-r1)})*({_shifted_x(-r2)})"
    shown = pretty(expr)
    templates = (
        "Find the roots of {expr}.",
        "Find all roots of the polynomial {expr}.",
        "Solve {expr} = 0.",
        "What are the roots of {expr}?",
        "Determine the zeros of {expr}.",
    )
    return (
        rng.choice(templates).format(expr=shown),
        _request("polynomial_roots", expression=expr, variable="x"),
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
    shown = matrix_text(matrix)
    templates = (
        "Find the determinant of the matrix {matrix}.",
        "Compute the determinant of {matrix}.",
        "What is det({matrix})?",
        "Evaluate the determinant of the matrix {matrix}.",
        "Calculate |A| for A = {matrix}.",
        "What does the determinant of {matrix} equal?",
    )
    return (
        rng.choice(templates).format(matrix=shown),
        _request("matrix_determinant", matrix=matrix),
    )


def _inverse(rng: random.Random):
    matrix = _invertible_matrix(rng)
    shown = matrix_text(matrix)
    templates = (
        "Find the inverse of the matrix {matrix}.",
        "Compute the inverse of {matrix}.",
        "What is the inverse of the matrix {matrix}?",
        "Invert the matrix {matrix}.",
        "Find A^-1 for A = {matrix}.",
    )
    return (
        rng.choice(templates).format(matrix=shown),
        _request("matrix_inverse", matrix=matrix),
    )


def _eigenvalues(rng: random.Random):
    matrix = _random_matrix(rng)
    shown = matrix_text(matrix)
    templates = (
        "Find the eigenvalues of the matrix {matrix}.",
        "Compute all eigenvalues of {matrix}.",
        "What are the eigenvalues of {matrix}?",
        "Determine the eigenvalues of the matrix {matrix}.",
        "Find the spectrum of {matrix}.",
    )
    return (
        rng.choice(templates).format(matrix=shown),
        _request("matrix_eigenvalues", matrix=matrix),
    )


def _transpose(rng: random.Random):
    matrix = _random_matrix(rng)
    shown = matrix_text(matrix)
    templates = (
        "Find the transpose of the matrix {matrix}.",
        "Compute the transpose of {matrix}.",
        "What is the transpose of {matrix}?",
        "Transpose the matrix {matrix}.",
        "Find the transpose of A = {matrix}.",
    )
    return (
        rng.choice(templates).format(matrix=shown),
        _request("matrix_transpose", matrix=matrix),
    )


def _matrix_multiply(rng: random.Random):
    a = _random_matrix(rng)
    b = _random_matrix(rng)
    left, right = matrix_text(a), matrix_text(b)
    templates = (
        "Multiply the matrices {left} and {right}.",
        "Compute the matrix product {left} * {right}.",
        "What is the product of the matrices {left} and {right}?",
        "Find the product of {left} and {right}.",
        "Multiply {left} by {right}.",
    )
    return (
        rng.choice(templates).format(left=left, right=right),
        _request("matrix_multiply", matrix=a, extra_params={"matrix_b": b}),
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
    matrix = matrix_text([[a, b], [c, d]])
    rhs = f"[{e}, {f}]"
    templates = (
        "Solve the linear system {matrix} [x, y] = {rhs}.",
        "Solve the system {matrix} * [x, y] = {rhs} for x and y.",
        "Find x and y in {matrix} [x, y] = {rhs}.",
        "Use linear equations to solve {matrix} [x, y] = {rhs}.",
        "What is the solution of {matrix} [x, y] = {rhs}?",
    )
    return (
        rng.choice(templates).format(matrix=matrix, rhs=rhs),
        _request("solve_linear_system", matrix=[[a, b], [c, d]], vector=[e, f]),
    )


def _vector(rng: random.Random, size: int = 3) -> list[float]:
    return [float(rng.randint(-6, 6)) for _ in range(size)]


def _vector_dot(rng: random.Random):
    a, b = _vector(rng), _vector(rng)
    left, right = vector_text(a), vector_text(b)
    templates = (
        "Find the dot product of {left} and {right}.",
        "Compute the dot product of the vectors {left} and {right}.",
        "What is the scalar product of {left} and {right}?",
        "Calculate the dot product of vectors {left} and {right}.",
        "Find the inner product of {left} and {right}.",
    )
    return (
        rng.choice(templates).format(left=left, right=right),
        _request("vector_dot", values=a, extra_params={"vector_b": b}),
    )


def _vector_cross(rng: random.Random):
    a, b = _vector(rng), _vector(rng)
    left, right = vector_text(a), vector_text(b)
    templates = (
        "Find the cross product of {left} and {right}.",
        "Compute the cross product of the vectors {left} and {right}.",
        "What is the vector product of {left} and {right}?",
        "Calculate the cross product of vectors {left} and {right}.",
        "Find the cross product {left} x {right}.",
    )
    return (
        rng.choice(templates).format(left=left, right=right),
        _request("vector_cross", values=a, extra_params={"vector_b": b}),
    )


def _vector_norm(rng: random.Random):
    a = _vector(rng)
    shown = vector_text(a)
    templates = (
        "Find the magnitude of the vector {vec}.",
        "Compute the length of the vector {vec}.",
        "What is the norm of the vector {vec}?",
        "Calculate the magnitude of vector {vec}.",
        "What is the magnitude of {vec}?",
    )
    return (
        rng.choice(templates).format(vec=shown),
        _request("vector_norm", values=a),
    )


def _data_set(rng: random.Random) -> list[float]:
    return [float(rng.randint(1, 30)) for _ in range(rng.randint(5, 10))]


def _mean(rng: random.Random):
    data = _data_set(rng)
    shown = vector_text(data)
    templates = (
        "Find the mean of the data set {data}.",
        "What is the average of the values {data}?",
        "Compute the arithmetic mean of {data}.",
        "Calculate the mean of the data {data}.",
        "Find the average of the data set {data}.",
    )
    return (
        rng.choice(templates).format(data=shown),
        _request("mean", data=data),
    )


def _median(rng: random.Random):
    data = _data_set(rng)
    shown = vector_text(data)
    templates = (
        "Find the median of the data set {data}.",
        "What is the median of the values {data}?",
        "Compute the median of {data}.",
        "Calculate the median of the data set {data}.",
        "Find the middle value (median) of {data}.",
    )
    return (
        rng.choice(templates).format(data=shown),
        _request("median", data=data),
    )


def _variance(rng: random.Random):
    data = _data_set(rng)
    shown = vector_text(data)
    templates = (
        "Find the population variance of the data set {data}.",
        "What is the population variance of the values {data}?",
        "Compute the population variance of {data}.",
        "Calculate the population variance of the data {data}.",
        "Find the variance (population) of {data}.",
    )
    return (
        rng.choice(templates).format(data=shown),
        _request("variance", data=data),
    )


def _std_dev(rng: random.Random):
    data = _data_set(rng)
    shown = vector_text(data)
    templates = (
        "Find the population standard deviation of the data set {data}.",
        "What is the population standard deviation of the values {data}?",
        "Compute the population standard deviation of {data}.",
        "Calculate the population standard deviation of the data {data}.",
        "Find the standard deviation (population) of {data}.",
    )
    return (
        rng.choice(templates).format(data=shown),
        _request("standard_deviation", data=data),
    )


def _percentile(rng: random.Random):
    data = _data_set(rng)
    p = rng.choice([10, 25, 50, 75, 90])
    shown = vector_text(data)
    templates = (
        "Find the {p}th percentile of the data set {data}.",
        "What is the {p}th percentile of the values {data}?",
        "Compute the {p}th percentile of {data}.",
        "Calculate the {p}th percentile of the data {data}.",
    )
    return (
        rng.choice(templates).format(p=p, data=shown),
        _request("percentile", data=data, extra_params={"percentile": p}),
    )


def _z_score(rng: random.Random):
    mean = rng.randint(40, 80)
    sd = rng.randint(2, 15)
    value = mean + rng.randint(-3, 3) * sd
    templates = (
        "Find the z-score for a value of {value} when the mean is {mean} and the standard deviation is {sd}.",
        "What is the z-score of {value} if the mean is {mean} and the standard deviation is {sd}?",
        "Compute the z-score for {value} with mean {mean} and standard deviation {sd}.",
        "A value of {value} comes from a distribution with mean {mean} and standard deviation {sd}. What is its z-score?",
    )
    return (
        rng.choice(templates).format(value=value, mean=mean, sd=sd),
        _request(
            "z_score",
            extra_params={"value": value, "mean": mean, "standard_deviation": sd},
        ),
    )


def _normal_probability(rng: random.Random):
    mean = rng.randint(0, 100)
    sd = rng.randint(2, 20)
    side = rng.choice(["less", "greater", "between"])
    if side == "less":
        x = mean + rng.randint(-2, 2) * sd
        templates = (
            "Find the probability that a normal random variable with mean {mean} and standard deviation {sd} is less than {x}.",
            "What is the probability that a normal variable with mean {mean} and standard deviation {sd} is below {x}?",
            "A normal random variable has mean {mean} and standard deviation {sd}. What is the probability that it is less than {x}?",
        )
        question = rng.choice(templates).format(mean=mean, sd=sd, x=x)
        params = {"mean": mean, "standard_deviation": sd, "side": "less", "x": x}
    elif side == "greater":
        x = mean + rng.randint(-2, 2) * sd
        templates = (
            "Find the probability that a normal random variable with mean {mean} and standard deviation {sd} is greater than {x}.",
            "What is the probability that a normal variable with mean {mean} and standard deviation {sd} is above {x}?",
            "A normal random variable has mean {mean} and standard deviation {sd}. What is the probability that it exceeds {x}?",
        )
        question = rng.choice(templates).format(mean=mean, sd=sd, x=x)
        params = {"mean": mean, "standard_deviation": sd, "side": "greater", "x": x}
    else:
        low = mean - rng.randint(1, 2) * sd
        high = mean + rng.randint(1, 2) * sd
        templates = (
            "Find the probability that a normal random variable with mean {mean} and standard deviation {sd} lies between {low} and {high}.",
            "What is the probability that a normal variable with mean {mean} and standard deviation {sd} falls between {low} and {high}?",
            "A normal random variable has mean {mean} and standard deviation {sd}. What is the probability that it is between {low} and {high}?",
        )
        question = rng.choice(templates).format(mean=mean, sd=sd, low=low, high=high)
        params = {
            "mean": mean,
            "standard_deviation": sd,
            "side": "between",
            "lower": low,
            "upper": high,
        }
    return (
        question,
        _request("normal_probability", extra_params=params),
    )


def _binomial_probability(rng: random.Random):
    n = rng.randint(5, 20)
    k = rng.randint(0, n)
    p = round(rng.uniform(0.1, 0.9), 2)
    templates = (
        "Find the probability of exactly {k} successes in {n} independent trials when the success probability is {p}.",
        "What is the probability of getting exactly {k} successes in {n} trials with success probability {p}?",
        "Compute the binomial probability of exactly {k} successes out of {n} trials when p = {p}.",
        "In {n} independent trials with success probability {p}, what is the probability of exactly {k} successes?",
    )
    return (
        rng.choice(templates).format(k=k, n=n, p=p),
        _request(
            "binomial_probability",
            extra_params={"n": n, "k": k, "p": p},
        ),
    )


def _limit(rng: random.Random):
    kind = rng.choice(["difference", "sin", "exp", "euler", "poly", "cos"])
    if kind == "difference":
        a = rng.randint(1, 6)
        expr = f"(x**2 - {a**2})/(x - {a})"
        point, display = a, str(a)
    elif kind == "sin":
        k = rng.randint(1, 5)
        expr = f"sin({k}*x)/x"
        point, display = 0, "0"
    elif kind == "exp":
        k = rng.randint(1, 5)
        expr = f"(exp({k}*x) - 1)/x"
        point, display = 0, "0"
    elif kind == "euler":
        a = rng.randint(1, 5)
        expr = f"(1 + {a}/x)**x"
        point, display = "oo", "infinity"
    elif kind == "poly":
        a = rng.randint(-4, 4)
        expr = _poly_expr(rng, 3)
        point, display = a, str(a)
    else:
        k = rng.randint(1, 4)
        expr = f"(cos({k}*x) - 1)/x"
        point, display = 0, "0"
    shown = pretty(expr)
    templates = (
        "Find the limit of {expr} as x approaches {display}.",
        "What is the limit of {expr} as x tends to {display}?",
        "Compute lim_(x -> {display}) {expr}.",
        "Evaluate the limit of {expr} as x approaches {display}.",
        "Determine what {expr} approaches as x -> {display}.",
    )
    return (
        rng.choice(templates).format(expr=shown, display=display),
        _request("limit", expression=expr, variable="x", extra_params={"point": point}),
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
    shown = pretty(expr)
    templates = (
        "Find the Taylor series of {expr} about x = 0 up to degree {degree}.",
        "Compute the Taylor expansion of {expr} about x = 0 to degree {degree}.",
        "What is the Maclaurin series of {expr} through degree {degree}?",
        "Expand {expr} in a Taylor series at x = 0 up to degree {degree}.",
        "Find the Taylor polynomial of degree {degree} for {expr} centered at x = 0.",
    )
    return (
        rng.choice(templates).format(expr=shown, degree=degree),
        _request(
            "taylor_series",
            expression=expr,
            variable="x",
            degree=degree,
            extra_params={"point": 0},
        ),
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
    shown = pretty(expr)
    templates = (
        "Find the sum of {expr} for x from {start} to {stop}.",
        "Compute the sum from x = {start} to x = {stop} of {expr}.",
        "What is the total of {expr} over x = {start}, ..., {stop}?",
        "Evaluate the series sum of {expr} for x ranging from {start} to {stop}.",
    )
    return (
        rng.choice(templates).format(expr=shown, start=start, stop=stop),
        _request(
            "sequence_sum",
            expression=expr,
            variable="x",
            extra_params={"start": start, "stop": stop},
        ),
    )


def _binomial_expansion(rng: random.Random):
    a = rng.randint(1, 5)
    b = rng.randint(-9, 9)
    degree = rng.randint(2, 6)
    expr = f"({a}*x {'-' if b < 0 else '+'} {abs(b)})"
    shown = pretty(expr)
    templates = (
        "Expand {expr}^{degree}.",
        "Use the binomial theorem to expand {expr}^{degree}.",
        "Find the binomial expansion of {expr}^{degree}.",
        "Expand the binomial {expr}^{degree}.",
        "What is the expansion of {expr}^{degree}?",
    )
    return (
        rng.choice(templates).format(expr=shown, degree=degree),
        _request("binomial_expansion", expression=expr, variable="x", degree=degree),
    )


def _numerical_integral(rng: random.Random):
    expr = rng.choice(["x**2", "sin(x)", "exp(x)", "1/(1 + x**2)", "sqrt(x)"])
    low = rng.randint(0, 2)
    high = rng.randint(low + 1, low + 4)
    method = rng.choice(["numerical_integral", "trapezoid_integral", "simpson_integral"])
    shown = pretty(expr)
    if method == "numerical_integral":
        templates = (
            "Use numerical integration to evaluate the integral of {expr} from {low} to {high}.",
            "Approximate the integral of {expr} from {low} to {high} numerically.",
            "Evaluate the integral of {expr} from {low} to {high} using numerical quadrature.",
        )
        question = rng.choice(templates).format(expr=shown, low=low, high=high)
        request = _request(
            method,
            expression=expr,
            variable="x",
            lower_bound=low,
            upper_bound=high,
        )
    else:
        n = rng.choice([10, 20, 50, 100])
        rule = "trapezoidal rule" if method == "trapezoid_integral" else "Simpson's rule"
        templates = (
            "Use the {rule} with n = {n} subintervals to approximate the integral of {expr} from {low} to {high}.",
            "Approximate the integral of {expr} from {low} to {high} using the {rule} with n = {n} subintervals.",
            "Apply the {rule} with n = {n} subintervals to approximate the integral of {expr} from {low} to {high}.",
        )
        question = rng.choice(templates).format(
            rule=rule, n=n, expr=shown, low=low, high=high
        )
        request = _request(
            method,
            expression=expr,
            variable="x",
            lower_bound=low,
            upper_bound=high,
            extra_params={"n": n},
        )
    return question, request


def _unit_convert(rng: random.Random):
    pairs = [
        ("m", "ft"), ("km", "mi"), ("kg", "lb"), ("g", "oz"), ("min", "h"),
        ("J", "cal"), ("Pa", "atm"), ("L", "gal"), ("N", "lbf"), ("W", "hp"),
        ("V", "mV"), ("A", "mA"), ("Hz", "kHz"),
    ]
    source, target = rng.choice(pairs)
    value = rng.choice([1, 2, 5, 10, 25, 50, 100, 250, 500, 1000, 2.5, 12.5])
    templates = (
        "Convert {value} {source} to {target}.",
        "What is {value} {source} in {target}?",
        "Change {value} {source} into {target}.",
        "Express {value} {source} in {target}.",
        "Convert the measurement {value} {source} into {target}.",
    )
    return (
        rng.choice(templates).format(value=fmt(value), source=source, target=target),
        _request(
            "unit_convert",
            extra_params={"value": value, "from_unit": source, "to_unit": target},
        ),
    )


def _physics_force(rng: random.Random):
    acceleration = round(rng.uniform(0.5, 12.0), 2)
    if rng.random() < 0.5:
        grams = rng.randint(50, 5000)
        mass = grams / 1000
        templates = (
            "What force in newtons accelerates a {grams} g mass at {acc} m/s^2?",
            "A force accelerates a {grams} g mass at {acc} m/s^2. What is the force in newtons?",
            "Find the force in newtons needed to accelerate a mass of {grams} g at {acc} m/s^2.",
        )
        question = rng.choice(templates).format(grams=grams, acc=fmt(acceleration))
    else:
        mass = round(rng.uniform(0.1, 50.0), 2)
        templates = (
            "What force is needed to accelerate a {mass} kg mass at {acc} m/s^2?",
            "Find the force required to accelerate a {mass} kg mass at {acc} m/s^2.",
            "Calculate the force on a {mass} kg object accelerating at {acc} m/s^2.",
            "A net force gives a mass of {mass} kg an acceleration of {acc} m/s^2. What is the force in newtons?",
        )
        question = rng.choice(templates).format(mass=fmt(mass), acc=fmt(acceleration))
    return (
        question,
        _request(
            "physics_force",
            extra_params={"mass": mass, "acceleration": acceleration},
        ),
    )


def _kinetic_energy(rng: random.Random):
    mass = round(rng.uniform(0.2, 25.0), 2)
    velocity = round(rng.uniform(1.0, 40.0), 2)
    templates = (
        "Find the kinetic energy of a {mass} kg object moving at {vel} m/s.",
        "What is the kinetic energy of a {mass} kg object with speed {vel} m/s?",
        "Calculate the kinetic energy in joules of a {mass} kg object travelling at {vel} m/s.",
        "A {mass} kg object moves at {vel} m/s. What is its kinetic energy?",
    )
    return (
        rng.choice(templates).format(mass=fmt(mass), vel=fmt(velocity)),
        _request(
            "physics_kinetic_energy",
            extra_params={"mass": mass, "velocity": velocity},
        ),
    )


def _ohms_law(rng: random.Random):
    case = rng.choice(["current", "voltage", "resistance"])
    if case == "current":
        voltage, resistance = rng.randint(5, 50), rng.randint(2, 20)
        templates = (
            "A resistor has {voltage} V across it and a resistance of {resistance} ohms. Find the current.",
            "A {resistance} ohm resistor is connected across {voltage} V. What current flows through it?",
            "Find the current through a {resistance} ohm resistor with {voltage} V across it.",
        )
        question = rng.choice(templates).format(voltage=voltage, resistance=resistance)
        params = {"voltage": voltage, "resistance": resistance}
    elif case == "voltage":
        current, resistance = rng.randint(1, 10), rng.randint(2, 20)
        templates = (
            "A current of {current} A flows through a {resistance} ohm resistor. Find the voltage.",
            "What is the voltage across a {resistance} ohm resistor carrying {current} A?",
            "Find the voltage when a current of {current} A flows through a {resistance} ohm resistor.",
        )
        question = rng.choice(templates).format(current=current, resistance=resistance)
        params = {"current": current, "resistance": resistance}
    else:
        voltage, current = rng.randint(5, 50), rng.randint(1, 10)
        templates = (
            "A voltage of {voltage} V drives a current of {current} A. Find the resistance.",
            "What resistance carries a current of {current} A when the voltage is {voltage} V?",
            "Find the resistance when {voltage} V drives a current of {current} A.",
        )
        question = rng.choice(templates).format(voltage=voltage, current=current)
        params = {"voltage": voltage, "current": current}
    return question, _request("physics_ohms_law", extra_params=params)


def _electrical_power(rng: random.Random):
    case = rng.choice(["vi", "ir", "vr"])
    if case == "vi":
        voltage, current = rng.randint(5, 50), rng.randint(1, 10)
        templates = (
            "Find the power when a voltage of {voltage} V drives a current of {current} A.",
            "What power is dissipated when {voltage} V drives a current of {current} A?",
            "Calculate the electrical power for {voltage} V and {current} A.",
        )
        question = rng.choice(templates).format(voltage=voltage, current=current)
        params = {"voltage": voltage, "current": current}
    elif case == "ir":
        current, resistance = rng.randint(1, 10), rng.randint(2, 20)
        templates = (
            "Find the power dissipated by a {current} A current through a {resistance} ohm resistor.",
            "A current of {current} A flows through a {resistance} ohm resistor. Find the power dissipated.",
            "What power is dissipated by a {resistance} ohm resistor carrying {current} A?",
        )
        question = rng.choice(templates).format(current=current, resistance=resistance)
        params = {"current": current, "resistance": resistance}
    else:
        voltage, resistance = rng.randint(5, 50), rng.randint(2, 20)
        templates = (
            "Find the power dissipated by a {resistance} ohm resistor with {voltage} V across it.",
            "A {resistance} ohm resistor has {voltage} V across it. What power does it dissipate?",
            "Calculate the power dissipated by a {resistance} ohm resistor with {voltage} V across it.",
        )
        question = rng.choice(templates).format(voltage=voltage, resistance=resistance)
        params = {"voltage": voltage, "resistance": resistance}
    return question, _request("physics_electrical_power", extra_params=params)


def _wave_speed(rng: random.Random):
    frequency = round(rng.uniform(5.0, 5000.0), 2)
    wavelength = round(rng.uniform(0.05, 20.0), 3)
    templates = (
        "Find the speed of a wave with frequency {freq} Hz and wavelength {wave} m.",
        "A wave has frequency {freq} Hz and wavelength {wave} m. What is its speed?",
        "Calculate the wave speed for frequency {freq} Hz and wavelength {wave} m.",
        "What speed does a wave with f = {freq} Hz and wavelength {wave} m have?",
    )
    return (
        rng.choice(templates).format(freq=fmt(frequency), wave=fmt(wavelength)),
        _request(
            "physics_wave_speed",
            extra_params={"frequency": frequency, "wavelength": wavelength},
        ),
    )


def _work(rng: random.Random):
    force = round(rng.uniform(1.0, 500.0), 2)
    displacement = round(rng.uniform(0.1, 50.0), 2)
    angle = rng.choice([0, 15, 30, 45, 60, 75, 90, 120])
    templates = (
        "Find the work done by a {force} N force acting over {disp} m at an angle of {angle} degrees.",
        "A {force} N force moves an object {disp} m at an angle of {angle} degrees to the force. How much work is done?",
        "Calculate the work done when a {force} N force acts through {disp} m at {angle} degrees.",
    )
    return (
        rng.choice(templates).format(
            force=fmt(force), disp=fmt(displacement), angle=angle
        ),
        _request(
            "physics_work",
            extra_params={
                "force": force,
                "displacement": displacement,
                "angle_degrees": angle,
            },
        ),
    )


def _density(rng: random.Random):
    mass = round(rng.uniform(0.05, 100.0), 3)
    volume = round(rng.uniform(0.01, 20.0), 3)
    templates = (
        "Find the density of an object with mass {mass} kg and volume {volume} m^3.",
        "What is the density of an object whose mass is {mass} kg and volume is {volume} m^3?",
        "An object has mass {mass} kg and volume {volume} m^3. Calculate its density.",
        "Compute the density from mass {mass} kg and volume {volume} m^3.",
    )
    return (
        rng.choice(templates).format(mass=fmt(mass), volume=fmt(volume)),
        _request(
            "physics_density",
            extra_params={"mass": mass, "volume": volume},
        ),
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
    templates = (
        "Find the molar mass of {formula}.",
        "What is the molar mass of {formula}?",
        "Calculate the molar mass of {formula}.",
        "Determine the molar mass (g/mol) of {formula}.",
        "Compute the molar mass for {formula}.",
    )
    return (
        rng.choice(templates).format(formula=formula),
        _request("chemistry_molar_mass", extra_params={"formula": formula}),
    )


def _kinematics(rng: random.Random):
    initial = rng.randint(0, 12)
    acceleration = rng.choice([1, 2, 3, 4, 5])
    time = rng.randint(2, 8)
    final = initial + acceleration * time
    displacement = initial * time + 0.5 * acceleration * time * time
    missing = rng.choice(["final", "displacement", "acceleration"])
    if missing == "final":
        templates = (
            "A cart starts at {u} m/s and accelerates at {a} m/s^2 for {t} s. What is the final velocity?",
            "Initial velocity {u} m/s, acceleration {a} m/s^2, time {t} s. Find the final velocity.",
            "An object with initial velocity {u} m/s accelerates at {a} m/s^2 for {t} s. What is its final velocity?",
        )
        question = rng.choice(templates).format(u=initial, a=acceleration, t=time)
        params = {
            "initial_velocity": initial,
            "acceleration": acceleration,
            "time": time,
            "target": "final_velocity",
        }
    elif missing == "displacement":
        templates = (
            "A cart starts at {u} m/s and accelerates at {a} m/s^2 for {t} s. What is the displacement?",
            "Initial velocity {u} m/s, acceleration {a} m/s^2, time {t} s. Find the displacement.",
            "An object with initial velocity {u} m/s accelerates at {a} m/s^2 for {t} s. What distance does it travel?",
        )
        question = rng.choice(templates).format(u=initial, a=acceleration, t=time)
        params = {
            "initial_velocity": initial,
            "acceleration": acceleration,
            "time": time,
            "target": "displacement",
        }
    else:
        templates = (
            "A cart starts at {u} m/s and reaches {v} m/s in {t} s. What is the acceleration?",
            "Initial velocity {u} m/s, final velocity {v} m/s, time {t} s. Find the acceleration.",
            "An object speeds up from {u} m/s to {v} m/s in {t} s. What is its acceleration?",
        )
        question = rng.choice(templates).format(u=initial, v=final, t=time)
        params = {
            "initial_velocity": initial,
            "final_velocity": final,
            "time": time,
            "target": "acceleration",
        }
    return question, _request("physics_kinematics", extra_params=params)


def _momentum(rng: random.Random):
    mass = round(rng.uniform(0.2, 25.0), 2)
    velocity = round(rng.uniform(1.0, 40.0), 2)
    templates = (
        "Find the momentum of a {mass} kg object moving at {vel} m/s.",
        "What is the momentum of a {mass} kg object with speed {vel} m/s?",
        "Calculate the momentum of a {mass} kg object travelling at {vel} m/s.",
        "A {mass} kg object moves at {vel} m/s. What is its momentum?",
    )
    return (
        rng.choice(templates).format(mass=fmt(mass), vel=fmt(velocity)),
        _request("physics_momentum", extra_params={"mass": mass, "velocity": velocity}),
    )


def _potential_energy(rng: random.Random):
    mass = round(rng.uniform(0.2, 25.0), 2)
    height = round(rng.uniform(0.5, 40.0), 2)
    templates = (
        "Find the gravitational potential energy of a {mass} kg object at height {height} m.",
        "What is the potential energy of a {mass} kg object raised to {height} m?",
        "Calculate the potential energy of a {mass} kg mass at {height} m.",
        "A {mass} kg object is {height} m above the ground. What is its potential energy?",
    )
    return (
        rng.choice(templates).format(mass=fmt(mass), height=fmt(height)),
        _request(
            "physics_potential_energy",
            extra_params={"mass": mass, "height": height},
        ),
    )


def _pressure(rng: random.Random):
    force = round(rng.uniform(5.0, 400.0), 2)
    area = round(rng.uniform(0.05, 8.0), 2)
    templates = (
        "Find the pressure when a force of {force} N acts on an area of {area} m^2.",
        "What is the pressure from a {force} N force on {area} m^2?",
        "Calculate the pressure for force {force} N and area {area} m^2.",
        "A force of {force} N is applied over {area} m^2. What is the pressure?",
    )
    return (
        rng.choice(templates).format(force=fmt(force), area=fmt(area)),
        _request("physics_pressure", extra_params={"force": force, "area": area}),
    )


def _ideal_gas(rng: random.Random):
    moles = float(rng.choice([1, 2, 3, 4, 5]))
    temperature = float(rng.choice([250, 273, 300, 320, 350, 400]))
    volume = float(rng.choice([0.02, 0.025, 0.03, 0.04, 0.05, 0.06]))
    gas_constant = 8.31446261815324
    pressure = moles * gas_constant * temperature / volume
    templates = (
        "An ideal gas has pressure {pressure} Pa, volume {volume} m^3, {moles} mol, and temperature {temperature} K. Check the ideal gas law.",
        "For an ideal gas, P = {pressure} Pa, V = {volume} m^3, n = {moles} mol, T = {temperature} K. Verify PV = nRT.",
        "Use the ideal gas law with pressure {pressure} Pa, volume {volume} m^3, amount {moles} mol, and temperature {temperature} K.",
    )
    question = rng.choice(templates).format(
        pressure=fmt(pressure),
        volume=fmt(volume),
        moles=fmt(moles),
        temperature=fmt(temperature),
    )
    return (
        question,
        _request(
            "physics_ideal_gas",
            extra_params={
                "pressure": pressure,
                "volume": volume,
                "moles": moles,
                "temperature": temperature,
            },
        ),
    )


def _heat_energy(rng: random.Random):
    mass = round(rng.uniform(0.1, 12.0), 2)
    specific = rng.choice([4180, 900, 385, 128, 450])
    change = rng.randint(2, 40)
    templates = (
        "Find the heat energy when {mass} kg of material with specific heat {specific} J/kg K changes temperature by {change} K.",
        "What heat is needed to change the temperature of {mass} kg by {change} K if the specific heat is {specific} J/kg K?",
        "Calculate Q for mass {mass} kg, specific heat {specific} J/kg K, and temperature change {change} K.",
    )
    return (
        rng.choice(templates).format(mass=fmt(mass), specific=specific, change=change),
        _request(
            "physics_heat_energy",
            extra_params={
                "mass": mass,
                "specific_heat": specific,
                "temperature_change": change,
            },
        ),
    )


GENERATORS: dict[str, Callable[[random.Random], tuple[str, SolverRequest]]] = {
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
    "physics_kinematics": _kinematics,
    "physics_momentum": _momentum,
    "physics_potential_energy": _potential_energy,
    "physics_pressure": _pressure,
    "physics_ideal_gas": _ideal_gas,
    "physics_heat_energy": _heat_energy,
}


# --------------------------------------------------------------------------- #
# Refusal / clarification examples
# --------------------------------------------------------------------------- #
MISSING_FUNCTION = (
    "Please provide the function or expression to work with. "
    "For example: find the derivative of f(x) = x^2 at x = 3."
)
MISSING_INTEGRAL = (
    "Please provide the integrand and both integration limits. "
    "For example: integrate x^2 from 0 to 1."
)
MISSING_BOUNDS = (
    "Please specify the lower and upper limits of integration so the definite integral can be evaluated."
)
MISSING_MATRIX = (
    "Please provide one square matrix with numeric entries, for example [[1, 2], [3, 4]]."
)
NON_SQUARE = (
    "The determinant is defined only for square matrices. "
    "Please provide a matrix with the same number of rows and columns."
)
SINGULAR = "This matrix is singular, so it has no inverse."
DIVERGENT = (
    "This integral diverges, so it does not have a finite value. "
    "Please check the integrand or the interval."
)
UNDEFINED_DERIVATIVE = (
    "The derivative is not defined at that point. "
    "Please choose another function or evaluation point."
)
NON_DIFFERENTIABLE = (
    "This function is not differentiable at that point, so the derivative does not exist there."
)
AMBIGUOUS_EIGENVALUE = (
    "Please specify which eigenvalue you want: the largest, the smallest, or all of them."
)
MULTIPLE_OPERATIONS = (
    "This asks for more than one calculation. Please ask one calculation at a time."
)
MULTIPLE_POINTS = "Please give a single evaluation point for this derivative."
INCONSISTENT_SYSTEM = "This linear system has no solution because its equations contradict each other."

REFUSALS: tuple[tuple[str, str, str], ...] = (
    # Missing function or underspecified inputs.
    ("Find the derivative when x = 4.", "missing_function", MISSING_FUNCTION),
    ("What is the derivative at t = 5?", "missing_function", MISSING_FUNCTION),
    ("Integrate the function from 2 to 5.", "missing_integrand", MISSING_INTEGRAL),
    ("Evaluate the integral from 0 to 3.", "missing_integrand", MISSING_INTEGRAL),
    ("Differentiate the expression at x = 1.", "missing_function", MISSING_FUNCTION),
    ("Integrate the expression with respect to u.", "missing_integrand", MISSING_INTEGRAL),
    ("What is the area under the curve?", "missing_function", MISSING_INTEGRAL),
    ("Find the slope of the curve at x = 2.", "missing_function", MISSING_FUNCTION),
    ("Find the gradient at x = 1.", "missing_function", MISSING_FUNCTION),
    ("What is the integral of t^3? Use bounds a and b.", "missing_bounds", MISSING_BOUNDS),
    ("Find the area under y = x^2 without limits.", "missing_bounds", MISSING_BOUNDS),
    ("Solve for x.", "missing_function", MISSING_FUNCTION + " Include the equation as well."),
    ("Compute the determinant of two different matrices.", "missing_matrix", MISSING_MATRIX),
    ("Find the determinant of a 2x2 matrix A.", "missing_matrix", MISSING_MATRIX),
    ("What is the inverse of the matrix?", "missing_matrix", MISSING_MATRIX),
    ("Find the eigenvalue of [[3, 1], [1, 3]].", "ambiguous_eigenvalue", AMBIGUOUS_EIGENVALUE),
    ("Find the second eigenvalue of [[4, 1], [1, 2]].", "ambiguous_eigenvalue", AMBIGUOUS_EIGENVALUE),
    # Impossible, invalid or divergent calculations.
    ("Evaluate the integral of 1/x from 0 to 1.", "divergent_integral", DIVERGENT),
    ("Compute the integral of 1/(x - 1) from x = 0 to x = 2.", "divergent_integral", DIVERGENT),
    ("Find the area under 1/(x - 2)^2 from x = 1 to x = 3.", "divergent_integral", DIVERGENT),
    ("Evaluate the integral of tan(x) from 0 to pi/2.", "divergent_integral", DIVERGENT),
    ("Integrate sec(x)^2 from 0 to pi/2.", "divergent_integral", DIVERGENT),
    ("Find the integral of 1/(x + 2)^2 from -3 to -1.", "divergent_integral", DIVERGENT),
    ("Evaluate the integral of e^x from 0 to infinity.", "divergent_integral", DIVERGENT),
    ("Evaluate the improper integral of 1/u from 0 to 2.", "divergent_integral", DIVERGENT),
    ("Does the integral of sec(x)^2 from 0 to pi/2 have a finite value?", "divergent_integral", DIVERGENT),
    ("Find whether the integral of 1/(x - 6) over [5, 7] converges.", "divergent_integral", DIVERGENT),
    ("Compute the improper integral of 1/t^4 over [-1, 1].", "divergent_integral", DIVERGENT),
    ("Find the determinant of [[2, 4, 1], [3, 5]].", "non_square_matrix", NON_SQUARE),
    ("Compute the determinant of [[1, 2, 3], [4, 5, 6], [7, 8]].", "non_square_matrix", NON_SQUARE),
    ("What is the derivative of 1/(x - 2) at x = 2?", "undefined_derivative", UNDEFINED_DERIVATIVE),
    ("Evaluate the derivative of sqrt(x) at x = 0.", "undefined_derivative", UNDEFINED_DERIVATIVE),
    ("Find the derivative of 1/x^2 at x = 0.", "undefined_derivative", UNDEFINED_DERIVATIVE),
    ("Find the derivative of |x - 3| at x = 3.", "non_differentiable", NON_DIFFERENTIABLE),
    ("Differentiate x^3 and also integrate it from 1 to 2.", "multiple_operations", MULTIPLE_OPERATIONS),
    ("Find both the derivative and the definite integral of t^3.", "multiple_operations", MULTIPLE_OPERATIONS),
    ("Calculate the derivative of x^4 and separately calculate its integral from 0 to 2.", "multiple_operations", MULTIPLE_OPERATIONS),
    ("Find the derivative of x^3 at x = 1 and x = 4.", "multiple_points", MULTIPLE_POINTS),
    ("Evaluate the derivative of x^3 at both x = 2 and x = 5.", "multiple_points", MULTIPLE_POINTS),
    ("Find the inverse of the matrix [[1, 2], [2, 4]].", "singular_matrix", SINGULAR),
    ("Solve the linear system x + y = 2 and x + y = 5.", "inconsistent_system", INCONSISTENT_SYSTEM),
)


def _generated_refusals(rng: random.Random) -> list[tuple[str, str]]:
    rows: list[tuple[str, str]] = []
    letters = ("q", "r", "s", "u", "w")
    for letter in letters:
        for point in range(1, 12):
            rows.append((f"Find the derivative when {letter} = {point}.", "missing_function"))
            rows.append((f"What is the slope at {letter} = {point}?", "missing_function"))
            rows.append((f"What is the gradient when {letter} = {point}?", "missing_function"))
            rows.append((f"Integrate the function from {point} to {point + 3}.", "missing_integrand"))
            rows.append((f"Evaluate the integral from {point} to {point + 4}.", "missing_integrand"))
            rows.append((f"Find the area under the curve from {letter} = {point} to {letter} = {point + 2}.", "missing_function"))
            rows.append((f"Find the limit as {letter} approaches {point}.", "missing_function"))
            rows.append((f"Find the sum from {letter} = {point} to {letter} = {point + 5}.", "missing_function"))
        rows.append((f"Differentiate the expression at {letter} = 2.", "missing_function"))
        rows.append((f"What is the gradient at {letter} = 4?", "missing_function"))
        rows.append((f"Find the indefinite integral with respect to {letter}.", "missing_integrand"))
    for n in range(2, 12):
        rows.append((f"Find the determinant of a {n} by {n} matrix A.", "missing_matrix"))
        rows.append((f"What is the inverse of matrix B{n}?", "missing_matrix"))
        rows.append((f"Find the mean of the data set with {n} missing values.", "missing_function"))
    extras = []
    for letter in letters:
        extras.append((f"Differentiate {letter}^2 and also integrate it from 0 to 3.", "multiple_operations"))
        extras.append((f"Find both the derivative and the integral of {letter}^4.", "multiple_operations"))
        extras.append((f"Compute the slope of {letter}^3 and the area under {letter}^3 from 1 to 2.", "multiple_operations"))
        extras.append((f"Find the derivative of {letter}^3 at {letter} = 1 and {letter} = 6.", "multiple_points"))
        extras.append((f"Evaluate the derivative of {letter}^2 at both {letter} = 0 and {letter} = 4.", "multiple_points"))
        extras.append((f"Find the volume of the solid formed by rotating y = {letter} from {letter} = 0 to {letter} = 2.", "unsupported_quantity"))
        extras.append((f"Find the arc length of y = {letter}^2 from {letter} = 0 to {letter} = 1.", "unsupported_quantity"))
        extras.append((f"What is the average value of {letter}^2 from {letter} = 0 to {letter} = 3?", "unsupported_quantity"))
        extras.append((f"Find the centroid of the region under y = {letter} from {letter} = 0 to {letter} = 2.", "unsupported_quantity"))
        extras.append((f"Find the area between y = {letter} and y = {letter}^2 from {letter} = 0 to {letter} = 1.", "unsupported_quantity"))
    extras.extend((
        ("Who wrote the play about a Danish prince?", "out_of_scope"),
        ("How do I change a bicycle tyre?", "out_of_scope"),
        ("What is the tallest mountain in Kenya?", "out_of_scope"),
        ("Translate good morning into Spanish.", "out_of_scope"),
        ("Who painted the ceiling of the Sistine Chapel?", "out_of_scope"),
        ("What is the best way to brew green tea?", "out_of_scope"),
        ("Who won the league title in 1998?", "out_of_scope"),
        ("How do I renew a passport?", "out_of_scope"),
        ("What is the plot of a detective novel set in Venice?", "out_of_scope"),
        ("Name the largest lake in Canada.", "out_of_scope"),
        ("A tank holds w(t) = 8 - t^2 litres. How fast is the height changing at t = 1?", "unsupported_quantity"),
        ("A balloon has radius r(t) = 2 + t. Find the rate at which the volume changes at t = 3.", "unsupported_quantity"),
        ("Use related rates to find how a 5 m ladder is sliding.", "unsupported_quantity"),
    ))
    rows.extend(extras)
    rng.shuffle(rows)
    return rows


def refusal_rows(eval_questions: list[tuple[str, set[str]]], rng: random.Random) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    planned = [(question, refusal_type) for question, refusal_type, _answer in REFUSALS]
    planned.extend(_generated_refusals(rng))
    payload = refuse_text()
    for question, refusal_type in planned:
        if overlaps_eval(question, eval_questions):
            continue
        normalized = _norm(question)
        if normalized in seen:
            continue
        seen.add(normalized)
        rows.append({
            "instruction": question,
            "input": "",
            "output": payload,
            "task_type": "refusal",
            "refusal_type": refusal_type,
            "source_chunk_ids": [],
        })
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate solver-supervised fine-tuning rows.")
    parser.add_argument("--output", default=str(ROOT / "finetune" / "data" / "solver.jsonl"))
    parser.add_argument("--per-op", type=int, default=150, help="target examples per solver family")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    rng = random.Random(args.seed)
    dispatcher = SolverDispatcher()
    eval_questions = load_eval_questions()
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    failures: dict[str, int] = {}

    for solver, generate in GENERATORS.items():
        produced = 0
        attempts = 0
        while produced < args.per_op and attempts < args.per_op * 12:
            attempts += 1
            question, request = generate(rng)
            if overlaps_eval(question, eval_questions):
                continue
            normalized = _norm(question)
            if normalized in seen:
                continue
            request.request_id = REQUEST_ID
            try:
                payload = pieces_text(question, request)
                parsed = SolverRequest.model_validate(request.model_dump())
            except ValueError:
                failures[solver] = failures.get(solver, 0) + 1
                continue
            response = dispatcher.dispatch(parsed)
            if response.status != "success" or (response.verification and not response.verification.passed):
                failures[solver] = failures.get(solver, 0) + 1
                continue
            seen.add(normalized)
            rows.append({
                "instruction": question,
                "input": "",
                "output": payload,
                "task_type": "solver",
                "solver": parsed.solver,
                "source_chunk_ids": [],
            })
            produced += 1
        if produced < args.per_op:
            print(f"  {solver}: {produced}/{args.per_op} (skipped {attempts - produced})")

    refusals = refusal_rows(eval_questions, rng)
    rows.extend(refusals)

    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
        encoding="utf-8",
    )
    print(f"Wrote {len(rows)} solver rows to {args.output} ({len(refusals)} refusal examples)")
    if failures:
        print("Skipped failures by solver:", ", ".join(f"{k}={v}" for k, v in sorted(failures.items())))


if __name__ == "__main__":
    main()
