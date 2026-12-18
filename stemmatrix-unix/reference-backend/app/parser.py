"""Rule-based question -> solver spec. Stand-in for the SLM's structured extraction."""
from __future__ import annotations
import re
from dataclasses import dataclass


@dataclass
class Spec:
    solver: str
    params: dict
    label: str


NUM = r"(\d+(?:\.\d+)?)"
PROBLEM_WORDS = re.compile(r"\b(integrate|integral|differentiate|derivative|eigenvalues?|inverse|solve|calculate|compute|how fast|how much force|evaluate)\b", re.I)
# Definitional questions often contain a solver keyword ("What is a derivative?").
# They should go to textbook Q&A, not to the "I could not map this" clarification.
CONCEPT_WORDS = re.compile(r"\b(what(?:'s| is| are)|define|definition of|explain|describe|state|meaning of|formula for|how (?:do|does|can)|why)\b", re.I)


def parse_problem(q: str) -> Spec | None:
    t = q.strip().rstrip("?.")
    m = re.match(rf"^(?:integrate|integral of|find the integral of|evaluate the integral of|∫)\s*(.+?)\s+from\s+(.+?)\s+to\s+(.+?)$", t, re.I)
    if m:
        return Spec("definite_integral", {"expr": m[1], "lower": m[2], "upper": m[3]}, "Definite integral")
    m = re.match(r"^(?:integrate|integral of|find the integral of)\s+(.+?)$", t, re.I)
    if m:
        return Spec("indefinite_integral", {"expr": m[1]}, "Indefinite integral")
    m = re.match(r"^(?:differentiate|derivative of|find the derivative of|d/dx of)\s+(.+?)$", t, re.I)
    if m:
        return Spec("derivative", {"expr": m[1]}, "Derivative")
    m = re.search(r"eigenvalues?\s+of\s*(\[\[.*\]\])", t, re.I)
    if m:
        return Spec("matrix_eigenvalues", {"matrix": m[1]}, "Eigenvalues")
    m = re.search(r"inverse\s+of\s*(\[\[.*\]\])", t, re.I)
    if m:
        return Spec("matrix_inverse", {"matrix": m[1]}, "Matrix inverse")
    m = re.match(r"^solve\s+(.+?)\s*=\s*(.+?)$", t, re.I)
    if m:
        return Spec("solve_equation", {"lhs": m[1], "rhs": m[2]}, "Equation")
    m = re.match(r"^solve\s+(.+?)$", t, re.I)
    if m:
        return Spec("solve_equation", {"lhs": m[1], "rhs": "0"}, "Equation")
    m = re.search(rf"force.*?{NUM}\s*(kg|g)\b.*?{NUM}\s*m/s\^?2", t, re.I)
    if m:
        return Spec("physics_force", {"mass": float(m[1]), "mass_unit": m[2].lower(), "acceleration": float(m[3])}, "Force (F = ma)")
    return None


def looks_like_problem(q: str) -> bool:
    if CONCEPT_WORDS.search(q):
        return False
    return bool(PROBLEM_WORDS.search(q))
