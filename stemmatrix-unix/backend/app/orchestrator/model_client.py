"""Model-client contract, the scripted mock, and the local Ollama client.

Solver calls with no feedback send the question alone. That is the user text
finetune/prompts.user_content builds for a solver row. Textbook calls put the
passage in the same Context / Question block. The system text is
finetune/prompts.DEFAULT_SYSTEM_PROMPT. Ollama's Modelfile wraps those two
messages in ChatML.
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from typing import Mapping, Protocol, Sequence

import httpx
from pydantic import ValidationError

from app.schemas.models import SolverRequest

_FINETUNE = Path(__file__).resolve().parents[4] / "finetune"
if str(_FINETUNE) not in sys.path:
    sys.path.insert(0, str(_FINETUNE))

from prompts import DEFAULT_SYSTEM_PROMPT
from prompts import user_content

_CITATION = re.compile(r"\[\d+\]")
_PROBE_TIMEOUT_SECONDS = 2.0


class ModelClient(Protocol):
    def answer_problem(self, question: str, feedback: str | None = None) -> str:
        """Return a proposed numeric answer for a problem."""
        ...


class NoModelConfigured:
    """Explicit placeholder used when no model runtime is configured."""

    def answer_problem(self, question: str, feedback: str | None = None) -> str:
        raise RuntimeError(
            "No SLM client is configured. Inject a ModelClient to enable repair attempts."
        )


class ScriptedMockModelClient:
    """Deterministic mock for local demos and tests. It is not a language model.

    Each call returns the next configured answer.
    """

    def __init__(self, answers: Sequence[str] = ("9",)) -> None:
        if not answers:
            raise ValueError("At least one scripted mock answer is required")
        self._answers = list(answers)
        self._index = 0
        self.calls: list[dict[str, str | None]] = []

    def answer_problem(self, question: str, feedback: str | None = None) -> str:
        self.calls.append({"question": question, "feedback": feedback})
        if self._index >= len(self._answers):
            raise RuntimeError("Scripted mock has no more answers configured")
        answer = self._answers[self._index]
        self._index += 1
        return answer


def model_is_configured(client: ModelClient | None) -> bool:
    """NoModelConfigured is the explicit off switch, so it does not count as a live model."""
    return client is not None and not isinstance(client, NoModelConfigured)


def completion_flags(text: str) -> tuple[bool, bool]:
    """Return whether the text is a SolverRequest JSON document, and whether it cites [n]."""
    solver_json = False
    try:
        SolverRequest.model_validate_json(text)
        solver_json = True
    except (ValidationError, json.JSONDecodeError, ValueError):
        solver_json = False
    return solver_json, _CITATION.search(text) is not None


class OllamaModelClient:
    """Talks to a local Ollama server. The Modelfile supplies the ChatML template."""

    def __init__(
        self,
        *,
        host: str,
        model: str,
        timeout: float,
        temperature: float,
        num_predict: int | None = None,
        http: httpx.Client | None = None,
    ) -> None:
        self.host = host.rstrip("/")
        self.model = model
        self.timeout = timeout
        self.temperature = temperature
        self.num_predict = num_predict
        self._http = http if http is not None else httpx.Client(timeout=timeout)

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> OllamaModelClient:
        source = os.environ if env is None else env
        host = source.get("OLLAMA_HOST", "http://127.0.0.1:11434").strip().rstrip("/")
        model = source.get("OLLAMA_MODEL", "stemmatrix").strip() or "stemmatrix"
        timeout = _positive_float(source.get("OLLAMA_TIMEOUT", "60"), "OLLAMA_TIMEOUT")
        temperature = _finite_float(source.get("OLLAMA_TEMPERATURE", "0.2"), "OLLAMA_TEMPERATURE")
        if not host:
            raise ValueError("OLLAMA_HOST is empty")
        return cls(host=host, model=model, timeout=timeout, temperature=temperature)

    def reachable(self) -> bool:
        try:
            response = self._http.get(f"{self.host}/api/tags", timeout=_PROBE_TIMEOUT_SECONDS)
        except httpx.HTTPError:
            return False
        return response.status_code == 200

    def answer_problem(self, question: str, feedback: str | None = None) -> str:
        return self.complete(question, feedback=feedback)

    def complete(self, question: str, *, context: str = "", feedback: str | None = None) -> str:
        user = user_content({"instruction": question, "input": context})
        if feedback is not None and feedback.strip():
            user = f"{user}\n\n{feedback.strip()}"
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": DEFAULT_SYSTEM_PROMPT},
                {"role": "user", "content": user},
            ],
            "stream": False,
            "options": self._options(),
        }
        try:
            response = self._http.post(f"{self.host}/api/chat", json=payload, timeout=self.timeout)
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            body = exc.response.text[:200]
            raise RuntimeError(
                f"Ollama request failed: HTTP {exc.response.status_code} {body}"
            ) from exc
        except httpx.HTTPError as exc:
            raise RuntimeError(f"Ollama request failed: {exc.__class__.__name__}") from exc
        body = response.json()
        message = body.get("message") if isinstance(body, dict) else None
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str) or not content.strip():
            raise RuntimeError("Ollama returned an empty answer")
        return content.strip()

    def _options(self) -> dict[str, float | int]:
        options: dict[str, float | int] = {"temperature": self.temperature}
        if self.num_predict is not None:
            options["num_predict"] = self.num_predict
        return options


def build_model_client(env: Mapping[str, str] | None = None) -> tuple[str, ModelClient | None, str]:
    """Return the mode, the client, and the health note.

    STEMMATRIX_MODEL=none leaves the client unset. mock uses the scripted answers.
    ollama uses OllamaModelClient when /api/tags answers, and NoModelConfigured
    when it does not.
    """
    source = os.environ if env is None else env
    mode = source.get("STEMMATRIX_MODEL", "none").strip().lower()
    if mode in {"", "none"}:
        return "none", None, "No model client configured"
    if mode == "mock":
        raw_answers = source.get("STEMMATRIX_MOCK_ANSWERS", "9")
        scripted_answers = [answer.strip() for answer in raw_answers.split(",") if answer.strip()]
        if not scripted_answers:
            raise RuntimeError("STEMMATRIX_MOCK_ANSWERS must contain at least one answer")
        return "mock", ScriptedMockModelClient(scripted_answers), "Scripted mock only; not a real SLM"
    if mode == "ollama":
        client = OllamaModelClient.from_env(source)
        if client.reachable():
            return "ollama", client, f"Ollama model {client.model} at {client.host}"
        return (
            "ollama",
            NoModelConfigured(),
            "Ollama was requested but is not reachable. No model client is configured.",
        )
    raise RuntimeError("Unsupported STEMMATRIX_MODEL value. Use 'none', 'mock', or 'ollama'.")


def _positive_float(raw: str, name: str) -> float:
    try:
        value = float(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be a number") from exc
    if value <= 0:
        raise ValueError(f"{name} must be greater than 0")
    return value


def _finite_float(raw: str, name: str) -> float:
    try:
        value = float(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be a number") from exc
    if value != value or value in {float("inf"), float("-inf")}:
        raise ValueError(f"{name} must be finite")
    return value
