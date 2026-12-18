"""Practice questions generated and graded by the solver."""
from __future__ import annotations
import itertools, random
import sympy as sp
from .solvers import solve

_store: dict[str, dict] = {}
_ids = itertools.count(1)


def _nat_integral(rng):
    a, n, b = rng.randint(1, 4), rng.randint(1, 4), rng.randint(1, 4)
    expr = f"{a}*x^{n}"
    sol = solve("definite_integral", {"expr": expr, "lower": 0, "upper": b})
    coef = "" if a == 1 else str(a)
    power = "" if n == 1 else f"^{n}"
    prompt = f"Evaluate the definite integral of {coef}x{power} from 0 to {b}."
    return prompt, "definite_integral", sol.numeric


def _nat_force(rng):
    m, a = rng.choice([200, 500, 750, 1200]), rng.randint(1, 6)
    sol = solve("physics_force", {"mass": m, "mass_unit": "g", "acceleration": a})
    return f"What force in newtons accelerates a {m} g mass at {a} m/s^2?", "physics_force", sol.numeric


def _mcq_derivative(rng):
    n = rng.randint(2, 6)
    correct = f"{n}x^{n-1}" if n > 2 else "2x"
    wrong = {f"x^{n-1}", f"{n}x^{n}", f"{n-1}x^{n-1}", f"{n}x^{n+1}"} - {correct}
    opts = [correct] + rng.sample(sorted(wrong), 3)
    rng.shuffle(opts)
    letters = "abcd"
    return {"prompt": f"What is the derivative of $x^{{{n}}}$?",
            "options": [{"id": letters[i], "text": f"${o}$"} for i, o in enumerate(opts)],
            "answer": letters[opts.index(correct)], "solver": "derivative"}


def generate(types: list[str] | None, count: int = 5, seed: int | None = None) -> list[dict]:
    rng = random.Random(seed)
    types = [t for t in (types or ["nat", "mcq"]) if t in ("nat", "mcq")] or ["nat"]
    out = []
    for i in range(count):
        t = types[i % len(types)]
        qid = f"q{next(_ids)}"
        if t == "mcq":
            m = _mcq_derivative(rng)
            _store[qid] = {"type": "mcq", "answer": m["answer"], "expected": next(o["text"] for o in m["options"] if o["id"] == m["answer"])}
            out.append({"question_id": qid, "type": "mcq", "prompt": m["prompt"], "chapter": "Derivatives", "options": m["options"],
                        "solver_request": {"request_id": f"practice-{qid}", "solver": m["solver"]}})
        else:
            prompt, solver, expected = rng.choice([_nat_integral, _nat_force])(rng)
            _store[qid] = {"type": "nat", "answer": expected, "expected": expected}
            out.append({"question_id": qid, "type": "nat", "prompt": prompt, "chapter": "Integration" if solver != "physics_force" else "Dynamics",
                        "solver_request": {"request_id": f"practice-{qid}", "solver": solver}})
    return out


def grade(question_id: str, submitted) -> dict | None:
    q = _store.get(question_id)
    if q is None:
        return None
    if q["type"] == "mcq":
        ok = submitted == q["answer"]
        return {"correct": ok, "result": "correct" if ok else "incorrect", "expected": q["expected"], "expected_value": None,
                "submitted_value": None, "feedback": "Correct!" if ok else f"The correct choice was {q['answer']}.",
                "source_type": "solver"}
    try:
        v = float(submitted)
    except (TypeError, ValueError):
        return {"correct": False, "result": "incorrect", "expected": str(q["expected"]), "expected_value": q["expected"],
                "submitted_value": None, "feedback": "Enter a number.", "source_type": "solver"}
    ok = abs(v - q["expected"]) <= 1e-6 * max(1.0, abs(q["expected"]))
    return {"correct": ok, "result": "correct" if ok else "incorrect", "expected": f"{q['expected']:g}", "expected_value": q["expected"],
            "submitted_value": v, "feedback": "Correct!" if ok else f"Not quite. The solver computed {q['expected']:g}.",
            "source_type": "solver"}
