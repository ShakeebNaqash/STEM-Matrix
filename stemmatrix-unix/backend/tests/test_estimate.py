from app.orchestrator.estimate import (
    ESTIMATE_INSTRUCTION,
    ESTIMATE_LINE,
    FALLBACK_ESTIMATE_MODEL,
    OllamaEstimateModel,
    REPLY_TOKEN_BUDGET,
    display_estimate,
    estimate_prompt,
)
from prompts import PROMPT_TOKEN_LIMIT, estimate_tokens


def test_the_estimate_prompt_is_plain_and_stays_inside_the_budget() -> None:
    question = "A rod of length " + " ".join(f"piece{index}" for index in range(8000))
    prompt = estimate_prompt(question)
    assert prompt.startswith(ESTIMATE_INSTRUCTION)
    assert "brief working" in ESTIMATE_INSTRUCTION
    assert 'end with "Answer: <number>".' in prompt
    assert "Final answer:" not in prompt
    assert REPLY_TOKEN_BUDGET == 700
    assert len(estimate_tokens(prompt)) <= PROMPT_TOKEN_LIMIT
    assert len(estimate_tokens(question)) > PROMPT_TOKEN_LIMIT


def test_the_estimate_model_reads_its_name_from_the_environment() -> None:
    model = OllamaEstimateModel.from_env({"STEMMATRIX_ESTIMATE_MODEL": "qwen2.5:1.5b", "OLLAMA_HOST": "http://127.0.0.1:11434"})
    assert model.model == "qwen2.5:1.5b"
    assert model.host == "http://127.0.0.1:11434"
    blank = OllamaEstimateModel.from_env({})
    assert blank.model == "qwen2.5:3b"
    assert blank.notice == ""


def test_a_missing_estimate_model_falls_back_to_1_5b(monkeypatch) -> None:
    monkeypatch.setattr(
        "app.orchestrator.estimate._listed_models",
        lambda host, timeout: ["qwen2.5:1.5b"],
    )
    chosen = OllamaEstimateModel.from_env({}).resolved()
    assert chosen.model == FALLBACK_ESTIMATE_MODEL
    assert "qwen2.5:3b is not installed" in chosen.notice
    kept = OllamaEstimateModel.from_env({"STEMMATRIX_ESTIMATE_MODEL": "qwen2.5:1.5b"}).resolved()
    assert kept.model == "qwen2.5:1.5b"
    assert kept.notice == ""


def test_the_estimate_keeps_the_label_and_stops_at_the_answer_line() -> None:
    shown = display_estimate("Add the two lengths.\nFinal answer: 9\nThen I checked the units.")
    assert shown.startswith(ESTIMATE_LINE)
    assert shown.endswith("Answer: 9")
    assert "Then I checked the units." not in shown
    assert "Final answer:" not in shown
    kept = display_estimate("The sample value is about 1.581.\nAnswer: 1.581")
    assert kept.endswith("Answer: 1.581")
    unfinished = display_estimate("Working still going.\nAnswer:")
    assert unfinished.endswith("Answer:")
