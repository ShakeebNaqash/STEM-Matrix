"""Model clients. STEMMATRIX_MODEL = none (default) | mock | ollama."""
from __future__ import annotations
import json, os, re, urllib.request
from .solvers import Solution


class NoModel:
    mode, note = "none", "No model client configured"
    configured = False
    def answer(self, question, sol: Solution, attempt: int, feedback: str | None): return None
    def explain(self, question: str, passages: list[str]) -> str | None: return None


class MockModel:
    """Scripted stand-in. Answers with the solver value; with STEMMATRIX_MOCK_ERRORS=1 the first draft is wrong
    so the self-healing loop can be demonstrated. NOT a real model."""
    mode, note, configured = "mock", "Scripted stand-in model", True
    def answer(self, question, sol, attempt, feedback):
        if sol.numeric is not None:
            v = sol.numeric
            if os.getenv("STEMMATRIX_MOCK_ERRORS") == "1" and attempt == 1:
                v = v * 3 if v else 1.0
            return f"${v:g}$"
        if sol.exact is not None:
            import sympy as sp
            e = sol.exact
            if os.getenv("STEMMATRIX_MOCK_ERRORS") == "1" and attempt == 1:
                e = e + 1
            return str(e)
        return None
    def explain(self, question, passages):
        # The scripted model has no language ability; the extractive answer is
        # clearer and keeps the demo focused on the solver and retrieval paths.
        return None


class OllamaModel:
    mode, configured = "ollama", True
    def __init__(self):
        self.url = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
        self.name = os.getenv("OLLAMA_MODEL", "stemmatrix")
        self.note = f"Ollama model '{self.name}'"
    def _post(self, path, body, timeout=60):
        req = urllib.request.Request(self.url + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read())
    def reachable(self) -> bool:
        try:
            urllib.request.urlopen(self.url + "/api/tags", timeout=0.7).read(); return True
        except Exception:
            return False
    def _chat(self, system, user, num_predict=64):
        reply = self._post(
            "/api/chat",
            {
                "model": self.name,
                "stream": False,
                "options": {"temperature": 0, "top_p": 0.9, "num_predict": num_predict},
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
            },
            timeout=90,
        )
        return (reply.get("message", {}).get("content") or "").strip()

    def answer(self, question, sol, attempt, feedback):
        system = "You are an exact math engine. Reply with only the final answer, no explanation and no words."
        user = f"Problem: {question}\n"
        if feedback:
            user += f"Your previous answer was marked wrong. {feedback}\nSolve it again.\n"
        user += "Final answer:"
        try:
            text = self._chat(system, user, num_predict=48)
        except Exception:
            return None
        if not text:
            return None
        last_line = text.strip().splitlines()[-1].strip()
        cleaned = re.sub(r"^(answer|final answer)\s*[:=]\s*", "", last_line, flags=re.I).strip()
        return cleaned or None

    def explain(self, question, passages):
        """Write a short answer grounded in the retrieved passages.

        Only the best passage is supplied: small models latch onto the first
        sentence of any extra passage (a chapter introduction, say) and ignore
        the actual definition. When retrieval finds nothing, the prompt
        switches to general STEM knowledge. The caller labels that reply as
        Model so it is never mistaken for a sourced textbook statement.
        """
        if passages:
            context = passages[0]
            definitional = re.search(r"\b(what(?:'s| is| are)|define|definition|meaning of)\b", question, re.I)
            wants_example = re.search(r"\b(example|illustrat|e\.g\.)\b", question, re.I)
            if wants_example:
                task = ("In three sentences: define the concept in one sentence, then give one simple concrete "
                        "example that starts with 'For example'.")
            elif definitional:
                task = ("Write two clear sentences that explain the concept in simple terms.")
            else:
                task = "In two sentences, answer the question directly and concretely."
            system = (
                "You are StemMatrix, an offline STEM tutor. Answer using only the supplied passage. "
                + task + " Do not copy the passage word for word and do not mention these instructions."
            )
            user = f"Passage: {context}\n\nQuestion: {question}"
        else:
            system = (
                "You are StemMatrix, an offline STEM tutor. No textbook passage was retrieved. "
                "Answer the question in two concise sentences from general STEM knowledge. "
                "Do not invent citations."
            )
            user = f"Question: {question}"
        try:
            text = self._chat(system, user, num_predict=160)
        except Exception:
            return None
        if not text:
            return None
        # A small model sometimes parrots the instruction instead of answering.
        if re.search(r"\b(in two sentences|do not quote|do not copy|first state the|clarifying detail|"
                     r"these instructions|supplied passage)\b", text, re.I):
            return None
        return text


def load_model():
    choice = os.getenv("STEMMATRIX_MODEL", "none").lower()
    if choice == "mock":
        return MockModel()
    if choice == "ollama":
        m = OllamaModel()
        if m.reachable():
            return m
        n = NoModel(); n.note = "Ollama is not reachable; running without a model"; return n
    return NoModel()
