"""Build one SolverRequest from copied question pieces.

Each operation has its own builder. The model only copies text. This module
parses that text and fills the solver fields. The backend does the maths.
"""
from __future__ import annotations

import ast
import math
import re
from collections.abc import Callable
from typing import Any

import sympy as sp

from app.inputs.notation import normalize_expression
from app.solvers.core_math import safe_expr
from app.solvers.question_map import _bound
from app.solvers.question_map import _derivative_order
from app.solvers.question_map import _matrix
from app.solvers.question_map import _parsed_expression

Builder = Callable[[str, dict[str, Any]], dict[str, object] | None]

_SELECT = frozenset({
    "larger", "largest", "biggest", "greatest", "greater", "bigger", "higher",
    "highest", "top", "maximum", "max", "dominant", "of the two",
})
_SMALLEST = frozenset({
    "smaller", "smallest", "minimum", "min", "least", "lower", "lowest",
})
_ALL_SELECT = frozenset({"all", "spectrum", "all eigenvalues"})
_LARGEST_WORD = re.compile(
    r"\b(?:larger|largest|biggest|greatest|greater|bigger|higher|highest|maximum|max|dominant|top)\b",
    re.I,
)
_SMALLEST_WORD = re.compile(
    r"\b(?:smaller|smallest|minimum|min|least|lower|lowest)\b",
    re.I,
)
_KIN_TARGETS = {
    "initial_velocity": "initial_velocity",
    "initial velocity": "initial_velocity",
    "initial speed": "initial_velocity",
    "final_velocity": "final_velocity",
    "final velocity": "final_velocity",
    "final speed": "final_velocity",
    "acceleration": "acceleration",
    "deceleration": "acceleration",
    "retardation": "acceleration",
    "time": "time",
    "displacement": "displacement",
    "distance": "displacement",
}
_GLUED_FUNCTION = re.compile(
    r"(?<![A-Za-z])([A-Za-z])(sin|cos|tan|sec|csc|cot|sinh|cosh|tanh|ln|log|exp|sqrt|abs)\s*\(",
    re.I,
)
def field(payload: dict[str, Any], name: str) -> str:
    value = payload.get(name)
    if value is None:
        return ""
    return str(value).strip()


def unglue_functions(expression: str) -> str:
    """Turn a copied product such as xsin(x) into x*sin(x) before parsing."""
    return _GLUED_FUNCTION.sub(r"\1*\2(", expression)


def parsed_expression(expression: str, variable: str | None = None):
    return _parsed_expression(unglue_functions(expression), variable)


def constant_expression(expression: str) -> sp.Expr:
    cleaned = unglue_functions(expression).strip().rstrip("?.")
    normalised = normalize_expression(cleaned, [])
    expr = safe_expr(normalised, [])
    if expr.free_symbols:
        raise ValueError("expression still has a variable")
    return expr


def copied_number(piece: str) -> float:
    match = re.search(r"[+-]?\d+(?:\.\d+)?", piece)
    if match is None:
        raise ValueError("missing number")
    number = float(match.group())
    if not math.isfinite(number):
        raise ValueError("number is not finite")
    return number


def infinity_piece(text: str) -> str | None:
    key = text.strip().lower().replace(" ", "")
    if key in {"oo", "+oo", "inf", "+inf", "infinity", "∞", "+∞"}:
        return "oo"
    if key in {"-oo", "-inf", "-infinity", "-∞"}:
        return "-oo"
    return None


def number_list(text: str) -> list[float]:
    parsed = ast.literal_eval(text)
    if not isinstance(parsed, list) or not parsed:
        raise ValueError("expected a list of numbers")
    numbers: list[float] = []
    for item in parsed:
        if isinstance(item, bool) or not isinstance(item, (int, float)):
            raise ValueError("list entries must be numbers")
        value = float(item)
        if not math.isfinite(value):
            raise ValueError("list entries must be finite")
        numbers.append(value)
    return numbers


def _named_expression(payload: dict[str, Any]):
    expression = field(payload, "expression")
    if not expression:
        raise ValueError("missing expression")
    named = field(payload, "variable") or None
    expr, variable = parsed_expression(expression, named)
    if named and named != variable:
        raise ValueError("variable does not match")
    return expr, variable


def _without_point(question: str, variable: str, point: str) -> str:
    if not variable or not point:
        return question
    pattern = re.compile(
        rf"\b(?:at|when|for)\s+{re.escape(variable)}\s*=\s*{re.escape(point)}\b",
        re.I,
    )
    return pattern.sub(" ", question)


def derivative_body(question: str, payload: dict[str, Any]) -> dict[str, object] | None:
    expression = field(payload, "expression")
    point = field(payload, "point")
    if not expression:
        return None
    if not point:
        expr, variable = _named_expression(payload)
        return {
            "request_id": "assisted",
            "solver": "differentiate",
            "expression": sp.sstr(expr),
            "variable": variable,
        }
    order = _derivative_order(question.lower())
    named = field(payload, "variable") or None
    if expression not in _without_point(question, named or "", point):
        return None
    expr, variable = parsed_expression(expression, named)
    if named and named != variable:
        return None
    deriv = sp.diff(expr, sp.Symbol(variable), order)
    return {
        "request_id": "assisted",
        "solver": "evaluate",
        "expression": sp.sstr(deriv),
        "variable": variable,
        "extra_params": {"substitutions": {variable: _bound(point)}},
    }


def _integral_solver(question: str, payload: dict[str, Any]) -> str:
    lowered = question.lower()
    if field(payload, "n"):
        if "simpson" in lowered:
            return "simpson_integral"
        if "trapezoid" in lowered:
            return "trapezoid_integral"
        raise ValueError("subinterval count needs a named rule")
    if "numerical" in lowered or "quadrature" in lowered:
        return "numerical_integral"
    return "definite_integral"


def integral_body(question: str, payload: dict[str, Any]) -> dict[str, object] | None:
    expression = field(payload, "expression")
    lower = field(payload, "lower")
    upper = field(payload, "upper")
    if not expression or not lower or not upper:
        return None
    expr, variable = _named_expression(payload)
    lower_inf = infinity_piece(lower)
    upper_inf = infinity_piece(upper)
    solver = _integral_solver(question, payload)
    if solver != "definite_integral" and (lower_inf is not None or upper_inf is not None):
        return None
    body: dict[str, object] = {
        "request_id": "assisted",
        "solver": solver,
        "expression": sp.sstr(expr),
        "variable": variable,
    }
    extra: dict[str, object] = {}
    if lower_inf is None:
        body["lower_bound"] = _bound(lower)
    else:
        extra["lower"] = lower_inf
    if upper_inf is None:
        body["upper_bound"] = _bound(upper)
    else:
        extra["upper"] = upper_inf
    if field(payload, "n"):
        extra["n"] = int(copied_number(field(payload, "n")))
    if extra:
        body["extra_params"] = extra
    return body


def indefinite_body(_question: str, payload: dict[str, Any]) -> dict[str, object] | None:
    expr, variable = _named_expression(payload)
    return {
        "request_id": "assisted",
        "solver": "indefinite_integral",
        "expression": sp.sstr(expr),
        "variable": variable,
    }


def limit_body(_question: str, payload: dict[str, Any]) -> dict[str, object] | None:
    expression = field(payload, "expression")
    point = field(payload, "point")
    if not expression or not point:
        return None
    expr, variable = _named_expression(payload)
    infinity = infinity_piece(point)
    direction = field(payload, "direction") or "+-"
    if direction not in {"+", "-", "+-"}:
        return None
    return {
        "request_id": "assisted",
        "solver": "limit",
        "expression": sp.sstr(expr),
        "variable": variable,
        "extra_params": {
            "point": infinity if infinity is not None else _bound(point),
            "direction": direction,
        },
    }


def sum_body(_question: str, payload: dict[str, Any]) -> dict[str, object] | None:
    start = field(payload, "start") or field(payload, "lower")
    stop = field(payload, "stop") or field(payload, "upper")
    if not start or not stop:
        return None
    expr, variable = _named_expression(payload)
    start_value = _bound(start)
    stop_value = _bound(stop)
    if not float(start_value).is_integer() or not float(stop_value).is_integer():
        return None
    return {
        "request_id": "assisted",
        "solver": "sequence_sum",
        "expression": sp.sstr(expr),
        "variable": variable,
        "extra_params": {"start": int(start_value), "stop": int(stop_value)},
    }


def taylor_body(_question: str, payload: dict[str, Any]) -> dict[str, object] | None:
    degree = field(payload, "degree")
    point = field(payload, "point") or "0"
    if not degree:
        return None
    expr, variable = _named_expression(payload)
    return {
        "request_id": "assisted",
        "solver": "taylor_series",
        "expression": sp.sstr(expr),
        "variable": variable,
        "degree": int(copied_number(degree)),
        "extra_params": {"point": _bound(point)},
    }


def binomial_expansion_body(_question: str, payload: dict[str, Any]) -> dict[str, object] | None:
    degree = field(payload, "degree")
    if not degree:
        return None
    expr, variable = _named_expression(payload)
    return {
        "request_id": "assisted",
        "solver": "binomial_expansion",
        "expression": sp.sstr(expr),
        "variable": variable,
        "degree": int(copied_number(degree)),
    }


def evaluate_body(_question: str, payload: dict[str, Any]) -> dict[str, object] | None:
    expression = field(payload, "expression")
    if not expression:
        return None
    point = field(payload, "point")
    named = field(payload, "variable")
    if point:
        expr, variable = parsed_expression(expression, named or None)
        if named and named != variable:
            return None
        return {
            "request_id": "assisted",
            "solver": "evaluate",
            "expression": sp.sstr(expr),
            "variable": variable,
            "extra_params": {"substitutions": {variable: _bound(point)}},
        }
    try:
        expr = constant_expression(expression)
    except (TypeError, ValueError):
        expr, variable = parsed_expression(expression, named or None)
        if expr.free_symbols:
            return None
        return {
            "request_id": "assisted",
            "solver": "evaluate",
            "expression": sp.sstr(expr),
            "variable": variable,
        }
    return {
        "request_id": "assisted",
        "solver": "evaluate",
        "expression": sp.sstr(expr),
        "variable": "x",
    }


def _symbolic_body(solver: str, payload: dict[str, Any]) -> dict[str, object] | None:
    expr, variable = _named_expression(payload)
    return {
        "request_id": "assisted",
        "solver": solver,
        "expression": sp.sstr(expr),
        "variable": variable,
    }


def simplify_body(_question: str, payload: dict[str, Any]) -> dict[str, object] | None:
    return _symbolic_body("simplify", payload)


def expand_body(_question: str, payload: dict[str, Any]) -> dict[str, object] | None:
    return _symbolic_body("expand", payload)


def factor_body(_question: str, payload: dict[str, Any]) -> dict[str, object] | None:
    return _symbolic_body("factor", payload)


def polynomial_roots_body(_question: str, payload: dict[str, Any]) -> dict[str, object] | None:
    expression = field(payload, "expression")
    if expression.endswith("= 0") or expression.endswith("=0"):
        payload = dict(payload)
        payload["expression"] = expression.rsplit("=", 1)[0].strip()
    return _symbolic_body("polynomial_roots", payload)


def solve_equation_body(_question: str, payload: dict[str, Any]) -> dict[str, object] | None:
    expression = field(payload, "expression")
    if expression.count("=") != 1:
        return None
    left, right = expression.split("=", 1)
    named = field(payload, "variable") or None
    left_expr, variable = parsed_expression(left.strip(), named)
    if named and named != variable:
        return None
    right_text = right.strip()
    try:
        right_expr = constant_expression(right_text)
    except (TypeError, ValueError):
        right_expr, right_variable = parsed_expression(right_text, variable)
        if right_variable != variable:
            return None
    return {
        "request_id": "assisted",
        "solver": "solve_equation",
        "expression": f"{sp.sstr(left_expr)} = {sp.sstr(right_expr)}",
        "variable": variable,
    }


def kinematics_body(question: str, payload: dict[str, Any]) -> dict[str, object] | None:
    extra: dict[str, object] = {}
    for name in ("initial_velocity", "final_velocity", "acceleration", "time", "displacement"):
        piece = field(payload, name)
        if piece:
            extra[name] = copied_number(piece)
    target = field(payload, "target")
    if target:
        mapped = _KIN_TARGETS.get(target.lower())
        if mapped is None:
            return None
        extra["target"] = mapped
    elif "distance" in question.lower() or "displacement" in question.lower():
        extra["target"] = "displacement"
    elif "final velocity" in question.lower() or "final speed" in question.lower():
        extra["target"] = "final_velocity"
    elif (
        re.search(r"\b(?:acceleration|deceleration|retardation)\b", question, re.I)
        and "acceleration" not in extra
    ):
        extra["target"] = "acceleration"
    if len([name for name in extra if name != "target"]) < 3:
        return None
    return {
        "request_id": "assisted",
        "solver": "physics_kinematics",
        "extra_params": extra,
    }


def determinant_body(_question: str, payload: dict[str, Any]) -> dict[str, object] | None:
    return _square_matrix_body("matrix_determinant", payload)


def _eigen_choice(question: str, chosen: str) -> str | None:
    """Pick largest, smallest, or all. None means the selection is unclear."""
    if chosen:
        if chosen in _SELECT:
            return "largest"
        if chosen in _SMALLEST:
            return "smallest"
        if chosen in _ALL_SELECT:
            return "all"
        return None
    wants_largest = _LARGEST_WORD.search(question) is not None
    wants_smallest = _SMALLEST_WORD.search(question) is not None
    if wants_largest and wants_smallest:
        return None
    if wants_largest:
        return "largest"
    if wants_smallest:
        return "smallest"
    return "all"


def eigenvalue_body(question: str, payload: dict[str, Any]) -> dict[str, object] | None:
    body = _square_matrix_body("matrix_eigenvalues", payload)
    if body is None:
        return None
    choice = _eigen_choice(question, field(payload, "select").lower())
    if choice is None:
        return None
    if choice == "largest" or choice == "smallest":
        body["extra_params"] = {"select": choice}
        return body
    if choice == "all":
        return body
    unreachable: str = choice
    raise RuntimeError(unreachable)


def matrix_inverse_body(_question: str, payload: dict[str, Any]) -> dict[str, object] | None:
    return _square_matrix_body("matrix_inverse", payload)


def matrix_transpose_body(_question: str, payload: dict[str, Any]) -> dict[str, object] | None:
    matrix = field(payload, "matrix")
    if not matrix:
        return None
    return {
        "request_id": "assisted",
        "solver": "matrix_transpose",
        "matrix": _matrix(matrix),
    }


def matrix_multiply_body(_question: str, payload: dict[str, Any]) -> dict[str, object] | None:
    left = field(payload, "matrix")
    right = field(payload, "matrix_b")
    if not left or not right:
        return None
    return {
        "request_id": "assisted",
        "solver": "matrix_multiply",
        "matrix": _matrix(left),
        "extra_params": {"matrix_b": _matrix(right)},
    }


def solve_linear_system_body(_question: str, payload: dict[str, Any]) -> dict[str, object] | None:
    matrix = field(payload, "matrix")
    rhs = field(payload, "rhs")
    if not matrix or not rhs:
        return None
    return {
        "request_id": "assisted",
        "solver": "solve_linear_system",
        "matrix": _matrix(matrix),
        "vector": number_list(rhs),
    }


def _required_numbers(payload: dict[str, Any], names: tuple[str, ...]) -> dict[str, float] | None:
    extra: dict[str, float] = {}
    for name in names:
        piece = field(payload, name)
        if not piece:
            return None
        extra[name] = copied_number(piece)
    return extra


def _optional_numbers(payload: dict[str, Any], names: tuple[str, ...]) -> dict[str, float]:
    extra: dict[str, float] = {}
    for name in names:
        piece = field(payload, name)
        if piece:
            extra[name] = copied_number(piece)
    return extra


def _physics_body(solver: str, payload: dict[str, Any], names: tuple[str, ...]) -> dict[str, object] | None:
    extra = _required_numbers(payload, names)
    if extra is None:
        return None
    return {
        "request_id": "assisted",
        "solver": solver,
        "extra_params": extra,
    }


def momentum_body(_question: str, payload: dict[str, Any]) -> dict[str, object] | None:
    return _physics_body("physics_momentum", payload, ("mass", "velocity"))


def potential_energy_body(_question: str, payload: dict[str, Any]) -> dict[str, object] | None:
    return _physics_body("physics_potential_energy", payload, ("mass", "height"))


def pressure_body(_question: str, payload: dict[str, Any]) -> dict[str, object] | None:
    return _physics_body("physics_pressure", payload, ("force", "area"))


def ideal_gas_body(_question: str, payload: dict[str, Any]) -> dict[str, object] | None:
    return _physics_body("physics_ideal_gas", payload, ("pressure", "volume", "moles", "temperature"))


def heat_energy_body(_question: str, payload: dict[str, Any]) -> dict[str, object] | None:
    return _physics_body("physics_heat_energy", payload, ("mass", "specific_heat", "temperature_change"))


def physics_density_body(_question: str, payload: dict[str, Any]) -> dict[str, object] | None:
    return _physics_body("physics_density", payload, ("mass", "volume"))


def physics_force_body(question: str, payload: dict[str, Any]) -> dict[str, object] | None:
    extra = _required_numbers(payload, ("mass", "acceleration"))
    if extra is None:
        return None
    mass_piece = field(payload, "mass")
    if re.search(rf"{re.escape(mass_piece)}\s*g\b", question):
        extra["mass"] = extra["mass"] / 1000.0
    return {
        "request_id": "assisted",
        "solver": "physics_force",
        "extra_params": extra,
    }


def physics_kinetic_energy_body(_question: str, payload: dict[str, Any]) -> dict[str, object] | None:
    return _physics_body("physics_kinetic_energy", payload, ("mass", "velocity"))


def physics_wave_speed_body(_question: str, payload: dict[str, Any]) -> dict[str, object] | None:
    return _physics_body("physics_wave_speed", payload, ("frequency", "wavelength"))


def physics_work_body(_question: str, payload: dict[str, Any]) -> dict[str, object] | None:
    return _physics_body("physics_work", payload, ("force", "displacement", "angle_degrees"))


def physics_electrical_power_body(_question: str, payload: dict[str, Any]) -> dict[str, object] | None:
    extra = _optional_numbers(payload, ("voltage", "current", "resistance"))
    if len(extra) < 2:
        return None
    return {
        "request_id": "assisted",
        "solver": "physics_electrical_power",
        "extra_params": extra,
    }


def physics_ohms_law_body(_question: str, payload: dict[str, Any]) -> dict[str, object] | None:
    extra = _optional_numbers(payload, ("voltage", "current", "resistance"))
    if len(extra) != 2:
        return None
    return {
        "request_id": "assisted",
        "solver": "physics_ohms_law",
        "extra_params": extra,
    }


def _data_body(solver: str, payload: dict[str, Any]) -> dict[str, object] | None:
    data = field(payload, "data") or field(payload, "expression")
    if not data:
        return None
    return {
        "request_id": "assisted",
        "solver": solver,
        "data": number_list(data),
    }


def mean_body(_question: str, payload: dict[str, Any]) -> dict[str, object] | None:
    return _data_body("mean", payload)


def median_body(_question: str, payload: dict[str, Any]) -> dict[str, object] | None:
    return _data_body("median", payload)


def variance_body(_question: str, payload: dict[str, Any]) -> dict[str, object] | None:
    return _data_body("variance", payload)


def standard_deviation_body(_question: str, payload: dict[str, Any]) -> dict[str, object] | None:
    return _data_body("standard_deviation", payload)


def percentile_body(_question: str, payload: dict[str, Any]) -> dict[str, object] | None:
    body = _data_body("percentile", payload)
    percentile = field(payload, "percentile")
    if body is None or not percentile:
        return None
    body["extra_params"] = {"percentile": copied_number(percentile)}
    return body


def z_score_body(_question: str, payload: dict[str, Any]) -> dict[str, object] | None:
    extra = _required_numbers(payload, ("value", "mean", "standard_deviation"))
    if extra is None:
        return None
    return {"request_id": "assisted", "solver": "z_score", "extra_params": extra}


def _normal_side(question: str, payload: dict[str, Any]) -> str | None:
    copied = field(payload, "side").lower()
    if copied in {"less", "greater", "between"}:
        return copied
    if field(payload, "lower") and field(payload, "upper"):
        return "between"
    lowered = question.lower()
    if re.search(r"\b(?:below|less than)\b", lowered):
        return "less"
    if re.search(r"\b(?:above|greater than|exceeds)\b", lowered):
        return "greater"
    return None


def normal_probability_body(question: str, payload: dict[str, Any]) -> dict[str, object] | None:
    extra_numbers = _required_numbers(payload, ("mean", "standard_deviation"))
    if extra_numbers is None:
        return None
    side = _normal_side(question, payload)
    if side is None:
        return None
    extra: dict[str, object] = dict(extra_numbers)
    extra["side"] = side
    if side == "between":
        bounds = _required_numbers(payload, ("lower", "upper"))
        if bounds is None:
            return None
        extra.update(bounds)
    else:
        point = field(payload, "x")
        if not point:
            return None
        extra["x"] = copied_number(point)
    return {"request_id": "assisted", "solver": "normal_probability", "extra_params": extra}


def binomial_probability_body(_question: str, payload: dict[str, Any]) -> dict[str, object] | None:
    n = field(payload, "n")
    k = field(payload, "k")
    p = field(payload, "p")
    if not n or not k or not p:
        return None
    return {
        "request_id": "assisted",
        "solver": "binomial_probability",
        "extra_params": {
            "n": int(copied_number(n)),
            "k": int(copied_number(k)),
            "p": copied_number(p),
        },
    }


def vector_dot_body(_question: str, payload: dict[str, Any]) -> dict[str, object] | None:
    left = field(payload, "vector") or field(payload, "expression")
    right = field(payload, "vector_b")
    if not left or not right:
        return None
    return {
        "request_id": "assisted",
        "solver": "vector_dot",
        "values": number_list(left),
        "extra_params": {"vector_b": number_list(right)},
    }


def vector_cross_body(_question: str, payload: dict[str, Any]) -> dict[str, object] | None:
    left = field(payload, "vector") or field(payload, "expression")
    right = field(payload, "vector_b")
    if not left or not right:
        return None
    return {
        "request_id": "assisted",
        "solver": "vector_cross",
        "values": number_list(left),
        "extra_params": {"vector_b": number_list(right)},
    }


def vector_norm_body(_question: str, payload: dict[str, Any]) -> dict[str, object] | None:
    vector = field(payload, "vector") or field(payload, "expression")
    if not vector:
        return None
    return {
        "request_id": "assisted",
        "solver": "vector_norm",
        "values": number_list(vector),
    }


def chemistry_molar_mass_body(_question: str, payload: dict[str, Any]) -> dict[str, object] | None:
    formula = field(payload, "formula")
    if not formula:
        return None
    return {
        "request_id": "assisted",
        "solver": "chemistry_molar_mass",
        "extra_params": {"formula": formula},
    }


def unit_convert_body(_question: str, payload: dict[str, Any]) -> dict[str, object] | None:
    value = field(payload, "value")
    source = field(payload, "from_unit")
    target = field(payload, "to_unit")
    if not value or not source or not target:
        return None
    return {
        "request_id": "assisted",
        "solver": "unit_convert",
        "extra_params": {
            "value": copied_number(value),
            "from_unit": source,
            "to_unit": target,
        },
    }


def _square_matrix_body(solver: str, payload: dict[str, Any]) -> dict[str, object] | None:
    matrix = field(payload, "matrix")
    if not matrix:
        return None
    return {
        "request_id": "assisted",
        "solver": solver,
        "matrix": _matrix(matrix),
    }


BUILDERS: dict[str, Builder] = {
    "derivative": derivative_body,
    "integral": integral_body,
    "indefinite_integral": indefinite_body,
    "limit": limit_body,
    "sum": sum_body,
    "taylor_series": taylor_body,
    "binomial_expansion": binomial_expansion_body,
    "evaluate": evaluate_body,
    "simplify": simplify_body,
    "expand": expand_body,
    "factor": factor_body,
    "polynomial_roots": polynomial_roots_body,
    "solve_equation": solve_equation_body,
    "kinematics": kinematics_body,
    "determinant": determinant_body,
    "eigenvalue": eigenvalue_body,
    "matrix_inverse": matrix_inverse_body,
    "matrix_transpose": matrix_transpose_body,
    "matrix_multiply": matrix_multiply_body,
    "solve_linear_system": solve_linear_system_body,
    "momentum": momentum_body,
    "potential_energy": potential_energy_body,
    "pressure": pressure_body,
    "ideal_gas": ideal_gas_body,
    "heat_energy": heat_energy_body,
    "physics_density": physics_density_body,
    "physics_force": physics_force_body,
    "physics_kinetic_energy": physics_kinetic_energy_body,
    "physics_wave_speed": physics_wave_speed_body,
    "physics_work": physics_work_body,
    "physics_electrical_power": physics_electrical_power_body,
    "physics_ohms_law": physics_ohms_law_body,
    "mean": mean_body,
    "median": median_body,
    "variance": variance_body,
    "standard_deviation": standard_deviation_body,
    "percentile": percentile_body,
    "z_score": z_score_body,
    "normal_probability": normal_probability_body,
    "binomial_probability": binomial_probability_body,
    "vector_dot": vector_dot_body,
    "vector_cross": vector_cross_body,
    "vector_norm": vector_norm_body,
    "chemistry_molar_mass": chemistry_molar_mass_body,
    "unit_convert": unit_convert_body,
}
