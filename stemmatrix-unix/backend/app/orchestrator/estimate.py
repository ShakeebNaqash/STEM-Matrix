"""A plain base-model estimate for a problem the solver did not answer.

The prompt stays inside the shared 3396-token budget. The reply budget is 700
tokens. This client is not the fine-tuned tutor and does not use its system prompt.
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path
from typing import Mapping, Protocol

import httpx

_FINETUNE = Path(__file__).resolve().parents[4] / "finetune"
if str(_FINETUNE) not in sys.path:
    sys.path.insert(0, str(_FINETUNE))

from prompts import PROMPT_TOKEN_LIMIT
from prompts import estimate_tokens

DEFAULT_ESTIMATE_MODEL = "qwen2.5:3b"
FALLBACK_ESTIMATE_MODEL = "qwen2.5:1.5b"
REPLY_TOKEN_BUDGET = 700
ESTIMATE_LINE = (
    "Unverified estimate. The language model worked this out and no solver checked it. "
    "Treat the number as a guess."
)
ESTIMATE_NOTICE = "The estimate did not come back, so there is no number."
ESTIMATE_INSTRUCTION = 'Work the problem step by step and end with "Answer: <number>".'
_FINAL_ANSWER = re.compile(r"final answer\s*:", re.IGNORECASE)


class EstimateModel(Protocol):
    def complete(self, question: str) -> str:
        """Return the model's working, or raise when the call fails."""


def estimate_prompt(question: str) -> str:
    """The whole prompt. The question is shortened until the token count fits."""
    lead = f"{ESTIMATE_INSTRUCTION}\n\nQuestion:\n"
    words = question.strip().split()
    if len(estimate_tokens(lead + " ".join(words))) <= PROMPT_TOKEN_LIMIT:
        return lead + " ".join(words)
    lo = 0
    hi = len(words)
    best = 0
    while lo <= hi:
        mid = (lo + hi) // 2
        body = " ".join(words[:mid])
        if len(estimate_tokens(lead + body)) <= PROMPT_TOKEN_LIMIT:
            best = mid
            lo = mid + 1
        else:
            hi = mid - 1
    return lead + " ".join(words[:best])


def display_estimate(reply: str) -> str:
    """The fixed label plus the reply, without the verified-answer heading."""
    body = _FINAL_ANSWER.sub("Answer:", reply).strip()
    if not body:
        return ""
    return f"{ESTIMATE_LINE}\n\n{body}"


def _listed_models(host: str, timeout: float) -> list[str] | None:
    try:
        with httpx.Client(timeout=min(timeout, 2.0)) as client:
            response = client.get(f"{host.rstrip('/')}/api/tags")
            response.raise_for_status()
            payload = response.json()
    except (httpx.HTTPError, ValueError):
        return None
    models = payload.get("models") if isinstance(payload, dict) else None
    if not isinstance(models, list):
        return None
    names: list[str] = []
    for item in models:
        if isinstance(item, dict) and isinstance(item.get("name"), str):
            names.append(item["name"])
    return names


def _model_listed(names: list[str], wanted: str) -> bool:
    accepted = {wanted, f"{wanted}:latest"}
    return any(name in accepted for name in names)


class OllamaEstimateModel:
    """Local base model. STEMMATRIX_ESTIMATE_MODEL selects it, default qwen2.5:3b."""

    def __init__(
        self,
        model: str,
        host: str = "http://127.0.0.1:11434",
        timeout: float = 60.0,
        notice: str = "",
    ) -> None:
        self.model = model
        self.host = host.rstrip("/")
        self.timeout = timeout
        self.notice = notice

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> OllamaEstimateModel:
        source = os.environ if env is None else env
        model = source.get("STEMMATRIX_ESTIMATE_MODEL", DEFAULT_ESTIMATE_MODEL).strip() or DEFAULT_ESTIMATE_MODEL
        host = source.get("OLLAMA_HOST", "http://127.0.0.1:11434").strip() or "http://127.0.0.1:11434"
        return cls(model=model, host=host)

    def resolved(self) -> OllamaEstimateModel:
        """Use the requested model, or qwen2.5:1.5b when that model is not installed."""
        names = _listed_models(self.host, self.timeout)
        if names is None or _model_listed(names, self.model):
            return self
        notice = f"{self.model} is not installed. Estimates use {FALLBACK_ESTIMATE_MODEL}."
        return OllamaEstimateModel(
            model=FALLBACK_ESTIMATE_MODEL,
            host=self.host,
            timeout=self.timeout,
            notice=notice,
        )

    def complete(self, question: str) -> str:
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": estimate_prompt(question)}],
            "stream": False,
            "options": {"temperature": 0, "num_predict": REPLY_TOKEN_BUDGET},
        }
        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.post(f"{self.host}/api/chat", json=payload)
                response.raise_for_status()
        except httpx.HTTPError as exc:
            raise RuntimeError(f"Ollama estimate failed: {exc.__class__.__name__}") from exc
        body = response.json()
        message = body.get("message") if isinstance(body, dict) else None
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str) or not content.strip():
            raise RuntimeError("Ollama estimate returned an empty answer")
        return content.strip()
