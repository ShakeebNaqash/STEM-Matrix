import pytest

from teacher import DiskCache
from teacher import estimate_cost
from teacher import model_price
from teacher import teacher_from_env


class Once:
    def __init__(self) -> None:
        self.calls = 0

    def complete(self, prompt: str) -> str:
        self.calls += 1
        return f"answer:{prompt}"


def test_cache_is_keyed_by_prompt(tmp_path):
    inner = Once()
    cached = DiskCache(tmp_path, inner)
    assert cached.complete("same prompt") == "answer:same prompt"
    assert cached.complete("same prompt") == "answer:same prompt"
    assert cached.complete("other prompt") == "answer:other prompt"
    assert inner.calls == 2
    files = list(tmp_path.glob("*.json"))
    assert len(files) == 2


def test_teacher_model_is_required(tmp_path, monkeypatch):
    monkeypatch.delenv("STEM_TEACHER_MODEL", raising=False)
    monkeypatch.setenv("STEM_TEACHER", "anthropic")
    with pytest.raises(RuntimeError, match="STEM_TEACHER_MODEL"):
        teacher_from_env(tmp_path)


def test_cost_uses_the_price_file_for_the_chosen_model():
    price = model_price("claude-sonnet-4-5@20250929")
    assert price["input_usd_per_million"] == 3
    assert price["output_usd_per_million"] == 15
    cost = estimate_cost(
        [{"input_tokens": 1_000_000, "output_tokens": 1_000_000}],
        "claude-sonnet-4-5",
        sections_done=20,
        sections_full=40,
    )
    assert cost["dry_usd"] == pytest.approx(18.0)
    assert cost["estimated_full_usd"] == pytest.approx(36.0)
    long = estimate_cost(
        [{"input_tokens": 100_001, "output_tokens": 0}],
        "claude-haiku-5-5",
        sections_done=1,
        sections_full=1,
    )
    assert long["dry_usd"] == pytest.approx(100_001 / 1_000_000 * 0.50)
    with pytest.raises(RuntimeError, match="No price"):
        model_price("not-a-model")
