"""Deterministic solvers. The solver is the numerical authority."""
from __future__ import annotations
import ast
import re
from dataclasses import dataclass, field
from typing import Any
import sympy as sp
from sympy.parsing.sympy_parser import (convert_xor, implicit_multiplication_application,
                                        parse_expr, standard_transformations)

TRANS = standard_transformations + (implicit_multiplication_application, convert_xor)
LOCALS = {"pi": sp.pi, "e": sp.E, "sin": sp.sin, "cos": sp.cos, "tan": sp.tan, "exp": sp.exp,
          "ln": sp.log, "log": sp.log, "sqrt": sp.sqrt, "abs": sp.Abs, "asin": sp.asin,
          "acos": sp.acos, "atan": sp.atan, "sinh": sp.sinh, "cosh": sp.cosh, "tanh": sp.tanh}
SOLVER_NAMES = ["definite_integral", "indefinite_integral", "derivative", "solve_equation",
                "matrix_eigenvalues", "matrix_inverse", "physics_force"]


class SolverError(Exception):
    pass


def parse_math(text: str) -> sp.Expr:
    s = text.strip().rstrip("?.").replace("−", "-").replace("×", "*")
    s = re.sub(r"\s*\bd[xt]\b\s*$", "", s)
    if not s or not re.fullmatch(r"[0-9A-Za-z_+\-*/^().,\s]+", s) or "__" in s:
        raise SolverError(f"Invalid input: cannot read '{text}' as an expression")
    try:
        return parse_expr(s, local_dict=LOCALS, transformations=TRANS)
    except Exception as exc:
        raise SolverError(f"Invalid input: cannot read '{text}' as an expression") from exc


def _var(expr: sp.Expr, hint: str | None = None) -> sp.Symbol:
    if hint:
        return sp.Symbol(hint)
    syms = sorted(expr.free_symbols, key=lambda s: s.name)
    return syms[0] if syms else sp.Symbol("x")


@dataclass
class Solution:
    solver: str
    kind: str                      # scalar | expr | list | matrix
    exact: Any = None
    numeric: float | None = None
    result: Any = None             # JSON-ready, shape follows API_CONTRACT
    latex: str | None = None
    details: dict = field(default_factory=dict)
    message: str = ""
    params: dict = field(default_factory=dict)


def _num(v) -> float | None:
    try:
        c = complex(sp.N(v))
        return c.real if abs(c.imag) < 1e-12 else None
    except Exception:
        return None


def solve(solver: str, p: dict) -> Solution:
    try:
        return _solve(solver, p)
    except SolverError:
        raise
    except Exception as exc:
        raise SolverError(f"Invalid input: {exc}") from exc


def _matrix(text: Any) -> sp.Matrix:
    rows = ast.literal_eval(text) if isinstance(text, str) else text
    if not rows or not all(isinstance(r, (list, tuple)) and len(r) == len(rows[0]) for r in rows):
        raise SolverError("Invalid input: the matrix rows must have equal length")
    return sp.Matrix([[sp.nsimplify(v) for v in r] for r in rows])


def _solve(solver: str, p: dict) -> Solution:
    if solver == "definite_integral":
        expr = parse_math(p["expr"]); a = parse_math(str(p["lower"])); b = parse_math(str(p["upper"]))
        x = _var(expr, p.get("variable"))
        res = sp.integrate(expr, (x, a, b))
        if res.has(sp.Integral):
            res = sp.Integral(expr, (x, a, b)).evalf()
        n = _num(res)
        if n is None:
            raise SolverError("The integral does not have a real value")
        return Solution(solver, "scalar", res, n, n, sp.latex(res), {},
                        "The definite integral was evaluated symbolically.", p)
    if solver == "indefinite_integral":
        expr = parse_math(p["expr"]); x = _var(expr, p.get("variable"))
        res = sp.integrate(expr, x)
        if res.has(sp.Integral):
            raise SolverError("No closed-form antiderivative found")
        return Solution(solver, "expr", res, None, [str(res) + " + C"], sp.latex(res) + " + C",
                        {"variable": str(x)}, "Antiderivative found symbolically.", p)
    if solver == "derivative":
        expr = parse_math(p["expr"]); x = _var(expr, p.get("variable"))
        res = sp.diff(expr, x)
        return Solution(solver, "expr", res, None, [str(res)], sp.latex(res),
                        {"variable": str(x)}, "Derivative computed symbolically.", p)
    if solver == "solve_equation":
        lhs = parse_math(p["lhs"]); rhs = parse_math(str(p.get("rhs", "0")))
        x = _var(lhs - rhs, p.get("variable"))
        sols = sp.solve(sp.Eq(lhs, rhs), x)
        if not sols:
            raise SolverError("No solutions found")
        return Solution(solver, "list", sols, None, [str(s) for s in sols], None,
                        {"variable": str(x)}, "Solutions found with SymPy.", p)
    if solver in ("matrix_eigenvalues", "matrix_inverse"):
        m = _matrix(p["matrix"])
        if m.rows != m.cols:
            raise SolverError("Invalid input: the matrix must be square")
        if solver == "matrix_eigenvalues":
            vals = []
            for v, mult in m.eigenvals().items():
                c = complex(sp.N(v))
                vals += [{"real": round(c.real, 12) + 0.0, "imaginary": round(c.imag, 12) + 0.0}] * mult
            vals.sort(key=lambda d: (d["real"], d["imaginary"]), reverse=True)
            return Solution(solver, "list", None, None, vals, None, {}, "Eigenvalues are the roots of det(A - λI).", p)
        if m.det() == 0:
            raise SolverError("Singular matrix")
        inv = m.inv()
        return Solution(solver, "matrix", inv, None,
                        [[float(sp.N(v)) for v in inv.row(i)] for i in range(inv.rows)],
                        sp.latex(inv), {}, "The inverse satisfies A·A⁻¹ = I.", p)
    if solver == "physics_force":
        mass, unit = float(p["mass"]), p.get("mass_unit", "kg")
        acc = float(p["acceleration"])
        kg = mass / 1000 if unit == "g" else mass
        conv = [{"field": "mass", "from": f"{mass:g} {unit}", "to": f"{kg:g} kg"},
                {"field": "acceleration", "from": f"{acc:g} m/s^2", "to": f"{acc:g} m/s^2"}]
        f = kg * acc
        return Solution(solver, "scalar", sp.nsimplify(f), f, f, f"{f:g}\\,\\mathrm{{N}}",
                        {"unit": "N", "preflight": {"conversions": conv}},
                        "Force equals mass times acceleration.", p)
    raise SolverError(f"Unknown solver: {solver}")


def agrees(sol: Solution, model_answer: str | None) -> bool:
    """Does the model's final answer match the solver? Scalars and expressions only."""
    if model_answer is None:
        return False
    text = re.sub(r"\s*\+\s*C$", "", model_answer.replace("$", "").strip())
    try:
        m = parse_math(text)
    except SolverError:
        return False
    if sol.kind == "scalar":
        mv = _num(m)
        return mv is not None and sol.numeric is not None and abs(mv - sol.numeric) <= 1e-6 * max(1.0, abs(sol.numeric))
    if sol.kind == "expr":
        try:
            return sp.simplify(m - sol.exact) == 0
        except Exception:
            return False
    return False
