"""ChatML prompts shared by training and serving.

Solver rows and single-passage textbook rows use the same user text as
train_qlora.py. Several passages are numbered [1]..[k] inside that context.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import TypedDict


class Passage(TypedDict, total=False):
    chunk_id: str
    book_id: str
    book: str
    section: str
    section_title: str
    text: str
    gold: bool


class ChatMessage(TypedDict):
    role: str
    content: str


DEFAULT_SYSTEM_PROMPT = (
    "You are StemMatrix, a careful STEM tutor for engineering mathematics and "
    "physics. Solve problems step by step and give an exact final answer. "
    "When textbook context is provided, answer only from that context and cite "
    "the supporting passage as [1]. If the context is insufficient or the "
    "question is outside scope, say so instead of guessing."
)

ABSTAIN_TEXT = "The provided books do not cover this."
DEFAULT_K = 5
CHUNK_TOKEN_BUDGET = 300
Encode = Callable[[str], list]


def number_passages(passages: list[Passage]) -> str:
    blocks: list[str] = []
    for index, passage in enumerate(passages, start=1):
        book = str(passage.get("book") or passage.get("book_id") or "Textbook")
        section = str(passage.get("section") or "")
        title = str(passage.get("section_title") or "")
        heading = " ".join(part for part in (section, title) if part)
        label = f"{book} > {heading}" if heading else book
        blocks.append(f"[{index}] {label}\n{passage.get('text', '')}")
    return "\n\n".join(blocks)


def passage_input(passages: list[Passage]) -> str:
    """One passage stays raw, matching the trained textbook rows. More than one are numbered."""
    if not passages:
        return ""
    if len(passages) == 1:
        return str(passages[0].get("text") or "").strip()
    return number_passages(passages)


def user_content(row: dict[str, object]) -> str:
    question = str(row.get("instruction", "")).strip()
    context = str(row.get("input", "")).strip()
    if context:
        return f"Context:\n{context}\n\nQuestion:\n{question}"
    return question


def build_messages(
    question: str,
    passages: list[Passage],
    system: str | None = None,
) -> list[ChatMessage]:
    row = {"instruction": question, "input": passage_input(passages)}
    return [
        {"role": "system", "content": DEFAULT_SYSTEM_PROMPT if system is None else system},
        {"role": "user", "content": user_content(row)},
    ]


def render_chatml(messages: list[ChatMessage], add_generation_prompt: bool = False) -> str:
    """Qwen2.5 ChatML. Matches tokenizer.apply_chat_template when no tools are passed."""
    parts = [f"<|im_start|>{message['role']}\n{message['content']}<|im_end|>\n" for message in messages]
    text = "".join(parts)
    if add_generation_prompt:
        text += "<|im_start|>assistant\n"
    return text


def training_row(question: str, passages: list[Passage], answer: str) -> dict[str, object]:
    return {
        "instruction": question.strip(),
        "input": passage_input(passages),
        "output": answer.strip(),
        "source_chunk_ids": [str(passage.get("chunk_id")) for passage in passages if passage.get("chunk_id")],
    }


def prompt_from_row(row: dict[str, object]) -> str:
    messages: list[ChatMessage] = [
        {"role": "system", "content": DEFAULT_SYSTEM_PROMPT},
        {"role": "user", "content": user_content(row)},
    ]
    return render_chatml(messages, add_generation_prompt=True)


def render_prompt(question: str, passages: list[Passage]) -> str:
    return render_chatml(build_messages(question, passages), add_generation_prompt=True)


def render_example(row: dict[str, object]) -> str:
    messages: list[ChatMessage] = [
        {"role": "system", "content": DEFAULT_SYSTEM_PROMPT},
        {"role": "user", "content": user_content(row)},
        {"role": "assistant", "content": str(row.get("output") or "").strip()},
    ]
    return render_chatml(messages, add_generation_prompt=False)


def with_eos(completion: str, eos_token: str) -> str:
    if eos_token and not completion.endswith(eos_token):
        return completion + eos_token
    return completion


def math_delimiters_balanced(text: str) -> bool:
    display = False
    inline = False
    index = 0
    while index < len(text):
        if text.startswith("$$", index):
            if inline:
                return False
            display = not display
            index += 2
            continue
        if text[index] == "$":
            if not display:
                inline = not inline
            index += 1
            continue
        index += 1
    return not display and not inline


def _paragraphs(text: str) -> list[str]:
    return [part.strip() for part in re.split(r"\n\s*\n", text.strip()) if part.strip()]


def _sentences(paragraph: str) -> list[str]:
    sentences: list[str] = []
    start = 0
    index = 0
    display = False
    inline = False
    while index < len(paragraph):
        if paragraph.startswith("$$", index):
            if not inline:
                display = not display
            index += 2
            continue
        if paragraph[index] == "$" and not display:
            inline = not inline
            index += 1
            continue
        at_boundary = paragraph[index] in ".!?" and (index + 1 == len(paragraph) or paragraph[index + 1].isspace())
        if not display and not inline and at_boundary:
            sentences.append(paragraph[start : index + 1].strip())
            index += 1
            while index < len(paragraph) and paragraph[index].isspace():
                index += 1
            start = index
            continue
        index += 1
    tail = paragraph[start:].strip()
    if tail:
        sentences.append(tail)
    return [sentence for sentence in sentences if sentence]


def _finished(sentence: str) -> bool:
    stripped = sentence.rstrip()
    return bool(stripped) and stripped[-1] in ".!?"


def _join_paragraphs(parts: list[str]) -> str:
    return "\n\n".join(part for part in parts if part)


def truncate_text(text: str, encode: Encode, max_tokens: int = CHUNK_TOKEN_BUDGET) -> tuple[str, bool]:
    """Cut at a paragraph, or at a finished sentence, and keep math delimiters paired."""
    raw = text.strip()
    if not raw:
        return "", False

    def fits(candidate: str) -> bool:
        return bool(candidate) and len(encode(candidate)) <= max_tokens and math_delimiters_balanced(candidate)

    if fits(raw):
        return raw, False
    kept: list[str] = []
    for paragraph in _paragraphs(raw):
        if fits(_join_paragraphs(kept + [paragraph])):
            kept.append(paragraph)
            continue
        taken: list[str] = []
        for sentence in _sentences(paragraph):
            trial_parts = kept + [" ".join(taken + [sentence])]
            trial = _join_paragraphs(trial_parts)
            if not _finished(sentence):
                if fits(trial):
                    taken.append(sentence)
                break
            if fits(trial):
                taken.append(sentence)
                continue
            break
        if taken:
            kept.append(" ".join(taken))
        break
    result = _join_paragraphs(kept)
    if not result or not math_delimiters_balanced(result):
        return "", True
    return result, result != raw


def truncate_passages(
    passages: list[Passage],
    encode: Encode,
    max_tokens: int = CHUNK_TOKEN_BUDGET,
) -> tuple[list[Passage], int]:
    kept: list[Passage] = []
    truncated = 0
    for passage in passages:
        text, was_truncated = truncate_text(str(passage.get("text") or ""), encode, max_tokens)
        if was_truncated:
            truncated += 1
        if not text:
            continue
        item = dict(passage)
        item["text"] = text
        kept.append(item)
    return kept, truncated


def completion_label_mask(encode: Encode, prompt: str, completion: str, eos_token: str) -> tuple[list[int], list[int]]:
    """Match TRL's prompt-completion mask. Prompt labels are -100. Completion labels are the token ids, including EOS."""
    full_ids = [int(token) for token in encode(prompt + with_eos(completion, eos_token))]
    prompt_ids = [int(token) for token in encode(prompt)]
    prefix = 0
    for left, right in zip(prompt_ids, full_ids):
        if left != right:
            break
        prefix += 1
    labels = [-100] * prefix + full_ids[prefix:]
    return full_ids, labels


def examples_over_max_length(rows: list[dict[str, str]], encode: Encode, eos_token: str, max_length: int) -> list[tuple[int, int]]:
    over: list[tuple[int, int]] = []
    for index, row in enumerate(rows):
        prompt = prompt_from_row(row)
        count = len(encode(prompt + with_eos(str(row.get("output") or ""), eos_token)))
        if count > max_length:
            over.append((index, count))
    return over
