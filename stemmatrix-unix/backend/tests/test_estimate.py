from app.orchestrator.estimate import (
    ESTIMATE_INSTRUCTION,
    OllamaEstimateModel,
    estimate_prompt,
)
from prompts import PROMPT_TOKEN_LIMIT, estimate_tokens


def test_the_estimate_prompt_is_plain_and_stays_inside_the_budget() -> None:
    question = "A rod of length " + " ".join(f"piece{index}" for index in range(8000))
    prompt = estimate_prompt(question)
    assert prompt.startswith(ESTIMATE_INSTRUCTION)
    assert 'end with "Answer: <number>".' in prompt
    assert "Final answer:" not in prompt
    assert len(estimate_tokens(prompt)) <= PROMPT_TOKEN_LIMIT
    assert len(estimate_tokens(question)) > PROMPT_TOKEN_LIMIT


def test_the_estimate_model_reads_its_name_from_the_environment() -> None:
    model = OllamaEstimateModel.from_env({"STEMMATRIX_ESTIMATE_MODEL": "qwen2.5:1.5b", "OLLAMA_HOST": "http://127.0.0.1:11434"})
    assert model.model == "qwen2.5:1.5b"
    assert model.host == "http://127.0.0.1:11434"
    blank = OllamaEstimateModel.from_env({})
    assert blank.model == "qwen2.5:1.5b"
