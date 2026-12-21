from prompts import DEFAULT_SYSTEM_PROMPT
from prompts import REQUEST_SYSTEM_PROMPT
from prompts import build_messages
from prompts import MODEL_CONTEXT_TOKENS
from prompts import PROMPT_TOKEN_LIMIT
from prompts import system_prompt_for
from prompts import fit_passages
from prompts import completion_label_mask
from prompts import examples_over_max_length
from prompts import math_delimiters_balanced
from prompts import prompt_from_row
from prompts import render_chatml
from prompts import render_example
from prompts import render_prompt
from prompts import training_fields
from prompts import training_row
from prompts import truncate_text
from prompts import user_content


def test_solver_and_single_passage_match_the_trained_user_text():
    solver = {"instruction": "Find the speed of a wave.", "input": "", "output": "Use v = f lambda."}
    assert user_content(solver) == "Find the speed of a wave."
    passage = "Calculus is the mathematics that describes changes in functions."
    textbook = {"instruction": "What does the textbook say about Calculus?", "input": passage}
    assert user_content(textbook) == f"Context:\n{passage}\n\nQuestion:\nWhat does the textbook say about Calculus?"


def test_messages_number_several_passages_and_leave_one_passage_raw():
    passages = [
        {
            "chunk_id": "a",
            "book_id": "calc",
            "book": "Calculus",
            "section": "2.2",
            "section_title": "The Limit of a Function",
            "text": "A limit describes the value a function approaches.",
        },
        {
            "chunk_id": "b",
            "book_id": "calc",
            "book": "Calculus",
            "section": "2.3",
            "section_title": "The Limit Laws",
            "text": "The sum law adds the two limits.",
        },
    ]
    question = "What does a limit describe?"
    answer = "A limit describes the value a function approaches [1]."
    row = training_row(question, passages, answer)
    assert row["instruction"] == question
    assert row["source_chunk_ids"] == ["a", "b"]
    assert row["input"].index("[1]") < row["input"].index("[2]")
    assert user_content(row).startswith("Context:\n[1]")
    messages = build_messages(question, passages)
    assert [message["role"] for message in messages] == ["system", "user"]
    assert messages[1]["content"] == user_content(row)
    single = training_row(question, passages[:1], answer)
    assert single["input"] == passages[0]["text"]
    assert "[1]" not in str(single["input"])
    rendered = render_example(row)
    assert render_prompt(question, passages) + answer + "<|im_end|>\n" == rendered
    assert prompt_from_row(row) + answer + "<|im_end|>\n" == rendered
    assert rendered.startswith("<|im_start|>system\n")
    assert "<|im_start|>assistant\n" in rendered


def test_render_chatml_matches_qwen_when_the_tokenizer_loads():
    transformers = __import__("importlib").import_module("transformers")
    try:
        tokenizer = transformers.AutoTokenizer.from_pretrained("Qwen/Qwen2.5-1.5B-Instruct")
    except Exception:
        return
    cases = [
        build_messages("Find the speed of a wave.", []),
        build_messages(
            "What does a limit describe?",
            [{"text": "A limit describes the value a function approaches."}],
        ),
        build_messages(
            "What does a limit describe?",
            [
                {"book": "Calculus", "section": "2.2", "section_title": "Limits", "text": "A limit approaches."},
                {"book": "Calculus", "section": "2.3", "section_title": "Laws", "text": "The sum law adds limits."},
            ],
        ),
    ]
    for messages in cases:
        assert render_chatml(messages, add_generation_prompt=True) == tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True
        )
        full = messages + [{"role": "assistant", "content": "The answer is 3 [1]."}]
        assert render_chatml(full, add_generation_prompt=False) == tokenizer.apply_chat_template(
            full, tokenize=False, add_generation_prompt=False
        )


def _words(text: str) -> list[str]:
    return text.split()


def test_truncation_keeps_math_balanced_and_stops_at_a_sentence():
    text = "Done.\n\nThe formula $a + b$ is here. " + ("tail " * 40)
    result, truncated = truncate_text(text, _words, max_tokens=12)
    assert truncated
    assert math_delimiters_balanced(result)
    assert result.count("$") % 2 == 0
    assert "tail" not in result
    assert result.rstrip()[-1] in ".!?"


def test_truncation_does_not_slice_an_unfinished_heading():
    text = "Done.\n\n" + ("word " * 80)
    result, truncated = truncate_text(text, _words, max_tokens=10)
    assert result == "Done."
    assert truncated
    assert math_delimiters_balanced(result)


def test_truncation_drops_a_formula_that_does_not_fit():
    text = "$$a + b + c + d + e + f + g$$ continues past the budget."
    result, truncated = truncate_text(text, _words, max_tokens=3)
    assert result == ""
    assert truncated
    assert math_delimiters_balanced(result)


def test_long_retrieval_stays_under_the_context_limit():
    sentence = "The retrieved passage explains the limit laws in plain language."
    passages = [
        {
            "book": "Calculus",
            "section": str(index),
            "section_title": "Limits",
            "text": " ".join([sentence] * 400),
        }
        for index in range(1, 6)
    ]
    question = "What do the limit laws say?"
    assert MODEL_CONTEXT_TOKENS - PROMPT_TOKEN_LIMIT >= 700
    assert len(_words(render_prompt(question, passages))) >= MODEL_CONTEXT_TOKENS
    fitted = fit_passages(question, passages, _words)
    rendered = render_prompt(question, fitted)
    assert len(_words(rendered)) <= PROMPT_TOKEN_LIMIT
    assert len(_words(rendered)) <= MODEL_CONTEXT_TOKENS - 700
    assert fitted
    joined = " ".join(str(item.get("text") or "") for item in fitted)
    original = " ".join(str(item["text"]) for item in passages)
    assert len(joined) < len(original)


def test_label_mask_trains_on_the_response_only():
    row = training_row("What is a limit?", [], "A limit is the approached value.")
    prompt = prompt_from_row(row)

    def encode(text: str) -> list[int]:
        return [ord(character) for character in text]

    ids, labels = completion_label_mask(encode, prompt, row["output"], "<eos>")
    assert labels[: len(prompt)] == [-100] * len(prompt)
    assert -100 not in labels[len(prompt) :]
    assert ids[len(prompt) :] == [ord(character) for character in row["output"] + "<eos>"]


def test_training_fields_ignore_solver_frame_metadata():
    row = {
        "instruction": "Differentiate q^2.",
        "input": "",
        "output": '{"operation":"derivative"}',
        "task_type": "solver",
        "frame": "Differentiate {expression}.",
        "source_chunk_ids": [],
    }
    fields = training_fields(row)
    assert set(fields) == {"instruction", "input", "output", "task_type"}
    assert "frame" not in fields
    assert system_prompt_for(fields) == REQUEST_SYSTEM_PROMPT
    assert user_content(fields) == "Differentiate q^2."


def test_solver_rows_use_the_request_system_prompt():
    solver = {"task_type": "solver", "instruction": "Differentiate q^2.", "output": '{"operation":"derivative"}'}
    textbook = {"task_type": "textbook_qa", "instruction": "What is a limit?", "output": "A limit is a value."}
    assert system_prompt_for(solver) == REQUEST_SYSTEM_PROMPT
    assert system_prompt_for(textbook) == DEFAULT_SYSTEM_PROMPT
    messages = build_messages("Differentiate q^2.", [])
    assert messages[0]["content"] == DEFAULT_SYSTEM_PROMPT


def test_over_length_examples_are_reported():
    row = training_row("What is a limit?", [], "Short.")
    over = examples_over_max_length([row], _words, "", max_length=3)
    assert over
    under = examples_over_max_length([row], lambda text: [1], "", max_length=5)
    assert under == []
