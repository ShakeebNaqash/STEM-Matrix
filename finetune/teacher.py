"""Teacher providers. Completions are cached by the sha256 of the prompt."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Literal, Never, Protocol

import yaml
from anthropic import Anthropic
from anthropic import AnthropicVertex

PRICES_PATH = Path(__file__).resolve().parent / "teacher_prices.yaml"


class Teacher(Protocol):
    def complete(self, prompt: str) -> str:
        """Return the teacher completion for one prompt."""


class DiskCache:
    def __init__(self, directory: Path, inner: Teacher) -> None:
        self.directory = directory
        self.inner = inner
        self.model = str(getattr(inner, "model", ""))
        self.input_tokens = 0
        self.output_tokens = 0
        self.live_calls = 0
        self.cached_calls = 0
        self.call_usage: list[dict[str, int]] = []

    def complete(self, prompt: str) -> str:
        key = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
        path = self.directory / f"{key}.json"
        if path.is_file():
            payload = json.loads(path.read_text(encoding="utf-8"))
            usage = payload.get("usage") if isinstance(payload.get("usage"), dict) else {}
            self._add_usage(usage)
            self.cached_calls += 1
            return str(payload["response"])
        response = self.inner.complete(prompt)
        usage = dict(getattr(self.inner, "last_usage", {"input_tokens": 0, "output_tokens": 0}))
        self._add_usage(usage)
        self.live_calls += 1
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps({"prompt_sha256": key, "response": response, "usage": usage}, ensure_ascii=False),
            encoding="utf-8",
        )
        return response

    def _add_usage(self, usage: dict[str, object]) -> None:
        item = {
            "input_tokens": int(usage.get("input_tokens") or 0),
            "output_tokens": int(usage.get("output_tokens") or 0),
        }
        self.input_tokens += item["input_tokens"]
        self.output_tokens += item["output_tokens"]
        self.call_usage.append(item)


def require_model() -> str:
    model = os.environ.get("STEM_TEACHER_MODEL", "").strip()
    if not model:
        raise RuntimeError("STEM_TEACHER_MODEL is not set. There is no default teacher model.")
    return model


def _usage_from_message(message: object) -> dict[str, int]:
    usage = getattr(message, "usage", None)
    return {
        "input_tokens": int(getattr(usage, "input_tokens", 0) or 0),
        "output_tokens": int(getattr(usage, "output_tokens", 0) or 0),
    }


def _message_text(message: object) -> str:
    content = getattr(message, "content", None)
    if not isinstance(content, list) or not content:
        raise RuntimeError("Teacher response did not include the completion text.")
    text = getattr(content[0], "text", None)
    if not isinstance(text, str) or not text.strip():
        raise RuntimeError("Teacher response did not include the completion text.")
    return text


class AnthropicTeacher:
    def __init__(self, api_key: str | None = None, model: str | None = None, max_tokens: int = 1200) -> None:
        self.api_key = api_key if api_key is not None else os.environ.get("ANTHROPIC_API_KEY", "")
        self.model = model if model is not None else require_model()
        self.max_tokens = max_tokens
        self.last_usage = {"input_tokens": 0, "output_tokens": 0}
        self._client: Anthropic | None = None

    def complete(self, prompt: str) -> str:
        if not self.api_key:
            raise RuntimeError("ANTHROPIC_API_KEY is not set.")
        if not self.model:
            raise RuntimeError("STEM_TEACHER_MODEL is not set. There is no default teacher model.")
        if self._client is None:
            self._client = Anthropic(api_key=self.api_key)
        message = self._client.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            messages=[{"role": "user", "content": prompt}],
        )
        self.last_usage = _usage_from_message(message)
        return _message_text(message)


class VertexClaudeTeacher:
    def __init__(
        self,
        project: str | None = None,
        location: str | None = None,
        model: str | None = None,
        access_token: str | None = None,
        max_tokens: int = 1200,
    ) -> None:
        self.project = project if project is not None else os.environ.get("VERTEX_PROJECT", "") or os.environ.get("ANTHROPIC_VERTEX_PROJECT_ID", "")
        self.location = location if location is not None else os.environ.get("VERTEX_LOCATION", "") or os.environ.get("CLOUD_ML_REGION", "")
        self.model = model if model is not None else require_model()
        token = access_token if access_token is not None else os.environ.get("VERTEX_ACCESS_TOKEN", "")
        self.access_token = token or None
        self.max_tokens = max_tokens
        self.last_usage = {"input_tokens": 0, "output_tokens": 0}
        self._client: AnthropicVertex | None = None

    def complete(self, prompt: str) -> str:
        if not self.project:
            raise RuntimeError("VERTEX_PROJECT is not set.")
        if not self.location:
            raise RuntimeError("VERTEX_LOCATION is not set.")
        if not self.model:
            raise RuntimeError("STEM_TEACHER_MODEL is not set. There is no default teacher model.")
        if self._client is None:
            self._client = AnthropicVertex(
                project_id=self.project,
                region=self.location,
                access_token=self.access_token,
            )
        message = self._client.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            messages=[{"role": "user", "content": prompt}],
        )
        self.last_usage = _usage_from_message(message)
        return _message_text(message)


def model_price(model: str, path: Path = PRICES_PATH) -> dict[str, object]:
    payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    models = payload.get("models") if isinstance(payload, dict) else None
    if not isinstance(models, dict):
        raise RuntimeError(f"{path} has no models table.")
    key = model if model in models else model.split("@", 1)[0]
    row = models.get(key)
    if not isinstance(row, dict) or "input_usd_per_million" not in row or "output_usd_per_million" not in row:
        raise RuntimeError(f"No price for {model} in {path}. Add input_usd_per_million and output_usd_per_million.")
    priced = dict(row)
    priced["model"] = model
    priced["price_key"] = key
    priced["source"] = payload.get("source", "")
    priced["source_date"] = payload.get("source_date", "")
    return priced


def estimate_cost(
    usages: list[dict[str, int]],
    model: str,
    sections_done: int,
    sections_full: int,
    path: Path = PRICES_PATH,
) -> dict[str, object]:
    price = model_price(model, path)
    scale = (sections_full / sections_done) if sections_done else 0.0
    long_at = int(price["long_prompt_tokens"]) if price.get("long_prompt_tokens") else 0
    dry_usd = 0.0
    input_tokens = 0
    output_tokens = 0
    for call in usages:
        n_in = int(call.get("input_tokens") or 0)
        n_out = int(call.get("output_tokens") or 0)
        input_tokens += n_in
        output_tokens += n_out
        if long_at and n_in > long_at:
            in_rate = float(price["long_input_usd_per_million"])
            out_rate = float(price["long_output_usd_per_million"])
        else:
            in_rate = float(price["input_usd_per_million"])
            out_rate = float(price["output_usd_per_million"])
        dry_usd += (n_in / 1_000_000) * in_rate + (n_out / 1_000_000) * out_rate
    return {
        "model": model,
        "price_key": price["price_key"],
        "input_usd_per_million": price["input_usd_per_million"],
        "output_usd_per_million": price["output_usd_per_million"],
        "dry_input_tokens": input_tokens,
        "dry_output_tokens": output_tokens,
        "full_input_tokens": round(input_tokens * scale),
        "full_output_tokens": round(output_tokens * scale),
        "dry_usd": dry_usd,
        "estimated_full_usd": dry_usd * scale,
        "source": price["source"],
        "source_date": price["source_date"],
    }


ProviderName = Literal["anthropic", "vertex"]


def teacher_from_env(cache_dir: Path) -> Teacher:
    raw = os.environ.get("STEM_TEACHER", "").strip()
    if raw != "anthropic" and raw != "vertex":
        raise ValueError("STEM_TEACHER must be anthropic or vertex.")
    provider: ProviderName = raw
    if provider == "anthropic":
        inner: Teacher = AnthropicTeacher()
    elif provider == "vertex":
        inner = VertexClaudeTeacher()
    else:
        unexpected: Never = provider
        raise ValueError(unexpected)
    return DiskCache(cache_dir, inner)
