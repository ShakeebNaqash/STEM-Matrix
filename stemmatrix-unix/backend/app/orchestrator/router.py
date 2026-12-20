import re
from app.schemas.models import RouteResponse

_CONCEPTUAL = re.compile(
    r"\b(?:explain|define|definition|state|describe|compare|why)\b",
    re.IGNORECASE,
)
_QUANTITY = re.compile(
    r"\b(?:calculate|find|compute|evaluate|determine|solve|"
    r"integrate|differentiate|"
    r"how much|how many|how far|how long|how fast|"
    r"what is the value|what is the|give the)\b",
    re.IGNORECASE,
)
_NUMBER = re.compile(r"\d")
_WHAT_ASK = re.compile(r"\bwhat\s+is\b|\bwhat\s+does\b|\bwhat\s+[a-z]+\b", re.IGNORECASE)
_WHAT_CONCEPT = re.compile(r"\bwhat\s+is\s+(?:a|an)\b", re.IGNORECASE)
_EQUATION = re.compile(r"=")
_EXPRESSION = re.compile(
    r"(?:\b[a-zA-Z]\s*(?:\*\*|\^)\s*\d)|(?:\b(?:sin|cos|tan|ln|log|sqrt)\s*\()|(?:\bd[a-z]/d[a-z]\b)",
    re.IGNORECASE,
)


def looks_like_calculation(question: str) -> bool:
    """True only when the question asks for a quantity and shows the maths.

    A conceptual cue wins, so a definition that happens to contain a number
    stays off the estimate path. Anything unclear returns False.
    """
    text = question.strip()
    if not text:
        return False
    if _CONCEPTUAL.search(text):
        return False
    has_math = bool(_NUMBER.search(text) or _EQUATION.search(text) or _EXPRESSION.search(text))
    if not has_math:
        return False
    if _QUANTITY.search(text) is not None:
        return True
    return bool(_NUMBER.search(text) and _WHAT_ASK.search(text) and not _WHAT_CONCEPT.search(text))


class QuestionRouter:
    """Small transparent baseline router; replace/refine during evaluation."""
    OUT_OF_SCOPE_HINTS = ("football", "cricket score", "weather today", "celebrity gossip")
    SOLVER_HINTS = (
        "integrate", "integral", "differentiate", "derivative", "eigenvalue",
        "eigenvalues", "matrix determinant", "calculate", "solve the equation",
        "determinant", "rate of change", "area under", "its velocity", "changing at",
        "slope of the tangent line to", "second derivative",
    )
    _MAPPED_CUE = re.compile(r"[a-z]'\s*\(|d[a-z]/d[a-z]|d/d[a-z]|\bdet\b|\bslope\b")

    def route(self, question: str) -> RouteResponse:
        normalized = question.lower().strip()
        if any(hint in normalized for hint in self.OUT_OF_SCOPE_HINTS):
            return RouteResponse(mode="out_of_scope", reason="Question appears outside the supported STEM scope")
        if any(hint in normalized for hint in self.SOLVER_HINTS) or self._MAPPED_CUE.search(normalized):
            return RouteResponse(mode="problem_solving", reason="Question contains a supported calculation cue")
        # This is a baseline assumption, not semantic understanding. A future
        # classifier/model should improve ambiguous and unsupported cases.
        return RouteResponse(mode="textbook_qa", reason="Default route for conceptual or formula questions")
