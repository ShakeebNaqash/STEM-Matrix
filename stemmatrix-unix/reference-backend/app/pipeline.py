"""Router + textbook QA + problem solving with the self-healing loop. Yields (event, data) pairs."""
from __future__ import annotations
import re
import uuid
from typing import Iterator
import sympy as sp
from . import parser
from .model import load_model
from .retrieval import Corpus
from .solvers import SolverError, agrees, solve

MAX_ATTEMPTS = 3
corpus = Corpus()
model = load_model()
TOPIC_QUERY = {"definite_integral": "fundamental theorem of calculus evaluate definite integral antiderivative",
               "indefinite_integral": "power rule integration antiderivative",
               "derivative": "derivative power rule"}
SUPPORTED = ["definite and indefinite integrals", "derivatives", "eigenvalues of a matrix", "inverse of a matrix",
             "explicit algebraic equations", "force from mass and acceleration"]


def _seg(text, source, citations=None, math=None):
    d = {"id": f"seg_{uuid.uuid4().hex[:8]}", "text": text, "source_type": source, "citations": citations or []}
    if math:
        d["display_math"] = math
    return d


def _show(sol, text):
    if text is None:
        return None
    if sol.kind == "scalar" and sol.numeric is not None:
        try:
            return f"${float(text.replace('$', '')):g}$"
        except ValueError:
            pass
    return f"${text.replace('$', '')}$"


def _short(text: str, limit: int = 900) -> str:
    """Collapse whitespace and trim a passage so it does not take over the answer."""
    cleaned = " ".join(text.split())
    if len(cleaned) <= limit:
        return cleaned
    cut = cleaned[: limit - 1].rsplit(" ", 1)[0].rstrip(",;:")
    return cut + "…"


def _echoes(text: str, passage: str, threshold: float = 0.72) -> bool:
    """True when the model just repeated the retrieved passage.

    Small models often copy the passage instead of paraphrasing it. Showing it
    twice (once as Model, once as Textbook) is noise; the copy is a quotation,
    so it belongs under the Textbook label with the passage's citation.
    """
    from difflib import SequenceMatcher
    a, b = " ".join(text.lower().split()), " ".join(passage.lower().split())
    if not a or not b:
        return False
    if a in b or b in a:
        return True
    # A reordered copy ("sentence B. sentence A.") still covers almost the same
    # vocabulary as the passage.
    wa = set(re.findall(r"[a-z0-9]+", a))
    wb = set(re.findall(r"[a-z0-9]+", b))
    if wa and len(a.split()) >= 0.6 * len(b.split()) and len(wa & wb) / len(wa) >= 0.9:
        return True
    return SequenceMatcher(None, a, b).ratio() >= threshold


CITATION_MARKER = re.compile(r"\[(\d+)\]")


def _cited(text: str, citations: list[dict]) -> tuple[str, list[dict]] | None:
    """Return cleaned text and the cited passages when every [n] marker is valid.

    The backend, not the model, decides the label. Text with no marker (or a
    marker that points at a passage that was never retrieved) stays Model; text
    whose markers all resolve to retrieved passages becomes Textbook.
    """
    numbers = {int(number) for number in CITATION_MARKER.findall(text)}
    if not numbers or any(number < 1 or number > len(citations) for number in numbers):
        return None
    cleaned = CITATION_MARKER.sub("", text).strip()
    cleaned = re.sub(r"\s+([.,;:!?])", r"\1", cleaned)
    if not cleaned:
        return None
    return cleaned, [citations[number - 1] for number in sorted(numbers)]


def _solver_sentence(status: str, checked: bool) -> str:
    if status == "solver_result_unmatched":
        return "The solver's result differs from the model's answer."
    if checked and status == "verified":
        return "The solver confirmed the model's answer."
    return "The solver computed this result."


def answer(question: str, subject: str | None = None, book_id: str | None = None) -> Iterator[tuple[str, dict]]:
    mid = f"msg_{uuid.uuid4().hex[:10]}"
    spec = parser.parse_problem(question)
    if spec is None and parser.looks_like_problem(question):
        yield "meta", {"message_id": mid, "mode": "problem_solving"}
        yield "clarification", {"message": "I could not safely map this wording to a supported calculation. Include the quantity, values and units.",
                                "supported_patterns": SUPPORTED}
        yield "done", {}
        return
    if spec:
        yield from _problem(mid, question, spec)
    elif corpus.in_scope(question):
        yield from _textbook(mid, question, subject, book_id)
    else:
        yield "meta", {"message_id": mid, "mode": "out_of_scope"}
        yield "segment", _seg("That is outside the subjects StemMatrix covers: engineering mathematics and physics.", "model")
        yield "done", {}


def _textbook(mid, question, subject, book_id):
    hits = corpus.search(question, 3, book_id, subject)
    if not hits or not corpus.confident(hits[0], query=question):
        yield "meta", {"message_id": mid, "mode": "textbook_qa",
                       "retrieval_note": "Nothing relevant was found in the loaded textbooks."}
        # The books did not cover this, so the model may answer, but only with
        # the Model label so nobody mistakes it for a sourced statement.
        explained = model.explain(question, []) if model.configured else None
        if explained:
            yield "segment", _seg(explained, "model")
        else:
            yield "segment", _seg("I could not find this in the textbooks, so I will not state it as sourced. Try rephrasing, or pick a different book.", "model")
        yield "done", {}
        return
    yield "meta", {"message_id": mid, "mode": "textbook_qa"}
    citations = [corpus.citation(h) for h in hits]
    passages = [corpus.extract(question, hit, 2) for hit in hits]
    # Let the SLM turn the retrieved passages into a short answer. If it is
    # unavailable or fails, fall back to the extractive passages.
    explained = model.explain(question, passages) if model.configured else None
    grounded = _cited(explained, citations) if explained else None
    if grounded:
        text, used = grounded
        yield "segment", _seg(text, "textbook", used)
    elif explained:
        # The model wrote the answer but did not tie it to a retrieved passage,
        # so it is Model text. Show the passage beside it as the source - unless
        # the model simply repeated the passage, in which case it is a quote.
        if _echoes(explained, passages[0]):
            # The model tried to quote the passage (often only part of it, or
            # without its equations). Show the canonical extracted passage so
            # the textbook label always carries the full, readable text.
            yield "segment", _seg(_short(passages[0]), "textbook", [citations[0]])
        else:
            yield "segment", _seg(explained, "model")
            yield "segment", _seg(_short(passages[0]), "textbook", [citations[0]])
    else:
        yield "segment", _seg(_short(passages[0]), "textbook", [citations[0]])
    yield "done", {}


def _problem(mid, question, spec):
    yield "meta", {"message_id": mid, "mode": "problem_solving"}
    try:
        sol = solve(spec.solver, spec.params)
    except SolverError as exc:
        yield "segment", _seg("The solver could not work this out: " + str(exc), "solver")
        yield "solver_result", {"status": "failed", "solver_result": {"request_id": mid, "status": "failed", "solver": spec.solver, "error": str(exc)}}
        yield "done", {}
        return
    citations = []
    topic = TOPIC_QUERY.get(spec.solver)
    hit = (corpus.search(topic, 1) or [None])[0] if topic else None
    if hit and corpus.confident(hit, 2.5):
        # Only surface a formula passage when it is short enough to read. A
        # whole "Key Terms" page should not masquerade as the answer.
        excerpt = _short(corpus.extract(topic, hit, 1), 300)
        if not excerpt.endswith("…"):
            citations = [corpus.citation(hit)]
            yield "segment", _seg(excerpt, "textbook", citations)
    status, note, feedback = "verified", None, None
    model_answer = None
    checked = model.configured and sol.kind in ("scalar", "expr")
    if checked:
        matched = False
        for n in range(1, MAX_ATTEMPTS + 1):
            ans = model.answer(question, sol, n, feedback)
            matched = agrees(sol, ans)
            feedback = None if matched else f"Your answer {ans!r} does not match the solver's {sol.latex}. Recheck the steps."
            yield "attempt", {"attempt": n, "model_answer": _show(sol, ans), "solver_answer": f"${sol.latex}$", "matched": matched,
                              "feedback": feedback, "solver": "SymPy", "params": {k: v for k, v in sol.params.items() if isinstance(v, (str, int, float))}}
            if ans is not None:
                model_answer = ans
            if matched:
                break
        if model_answer is not None:
            yield "segment", _seg(f"The model answered {_show(sol, model_answer)}.", "model")
        if not matched:
            status, note = "solver_result_unmatched", "The model's answer didn't match. Showing the solver's result."
    if not model.configured:
        note = "No model is running, so this is the solver's result without a model check."
    result = {"request_id": mid, "status": "success", "solver": spec.solver, "numeric_result": sol.numeric, "result": sol.result,
              "details": sol.details, "verification": {"passed": status == "verified", "message": sol.message}, "error": None}
    if sol.kind == "scalar":
        result["exact_result"] = str(sol.exact)
    # Put the solver's own answer in the main thread, not only in the side
    # panel, so the verified result is visible next to the model's answer.
    yield "segment", _seg(_solver_sentence(status, checked), "solver", citations,
                          math=sol.latex if sol.kind in ("scalar", "expr") else None)
    payload = {"status": status, "solver_result": result}
    if note:
        payload["note"] = note
    yield "solver_result", payload
    yield "done", {}
