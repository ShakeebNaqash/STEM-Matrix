"""ChatML prompts shared by training and serving.

Solver rows and single-passage textbook rows use the same user text as
train_qlora.py. Several passages are numbered [1]..[k] inside that context.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import TypedDict

from request_prompt import REQUEST_SYSTEM_PROMPT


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


def system_prompt_for(row: dict[str, object], default: str | None = None) -> str:
    """Solver and pieces-refusal rows train with the request prompt."""
    task = str(row.get("task_type") or "")
    output = str(row.get("output") or "").strip()
    if task == "solver" or output.startswith('{"operation":'):
        return REQUEST_SYSTEM_PROMPT
    return DEFAULT_SYSTEM_PROMPT if default is None else default

ABSTAIN_TEXT = "The provided books do not cover this."
DEFAULT_K = 5
CHUNK_TOKEN_BUDGET = 300
MODEL_CONTEXT_TOKENS = 4096
# The context holds the prompt and the reply. Leave at least 700 tokens for the reply.
PROMPT_TOKEN_LIMIT = MODEL_CONTEXT_TOKENS - 700
Encode = Callable[[str], list]


def estimate_tokens(text: str) -> list[int]:
    """A count that stays above the Qwen token count seen on these prompts.

    The failed calls were about three characters per token. Counting one token
    per two characters leaves room for denser math.
    """
    if not text:
        return []
    return [0] * max(len(text) // 2, len(text.split()))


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


def fit_passages(
    question: str,
    passages: list[Passage],
    encode: Encode,
    context_limit: int = PROMPT_TOKEN_LIMIT,
) -> list[Passage]:
    """Keep the highest-ranked passages whose full prompt stays under the context."""
    limit = context_limit if context_limit < MODEL_CONTEXT_TOKENS else MODEL_CONTEXT_TOKENS - 1
    chosen: list[Passage] = []
    for passage in passages:
        trial = chosen + [passage]
        if _prompt_fits(question, trial, encode, limit):
            chosen = trial
            continue
        trimmed = _trim_passage(question, chosen, passage, encode, limit)
        if trimmed is not None:
            chosen.append(trimmed)
        break
    return chosen


def _prompt_fits(question: str, passages: list[Passage], encode: Encode, limit: int) -> bool:
    return len(encode(render_prompt(question, passages))) <= limit


def _trim_passage(
    question: str,
    chosen: list[Passage],
    passage: Passage,
    encode: Encode,
    limit: int,
) -> Passage | None:
    text = str(passage.get("text") or "")
    if not text.strip():
        return None
    lo = 1
    hi = max(1, len(encode(text)))
    best: str | None = None
    while lo <= hi:
        mid = (lo + hi) // 2
        shortened = _prefix_within(text, encode, mid)
        if not shortened:
            lo = mid + 1
            continue
        trial = chosen + [_with_text(passage, shortened)]
        if _prompt_fits(question, trial, encode, limit):
            best = shortened
            lo = mid + 1
        else:
            hi = mid - 1
    if best is None:
        return None
    return _with_text(passage, best)


def _prefix_within(text: str, encode: Encode, max_tokens: int) -> str:
    shortened, _was_truncated = truncate_text(text, encode, max_tokens)
    if shortened:
        return shortened
    kept: list[str] = []
    for word in text.split():
        trial = " ".join(kept + [word])
        if len(encode(trial)) > max_tokens or not math_delimiters_balanced(trial):
            break
        kept.append(word)
    return " ".join(kept)


def _with_text(passage: Passage, text: str) -> Passage:
    item = dict(passage)
    item["text"] = text
    return item


def passage_input(passages: list[Passage]) -> str:
    """One passage stays raw, matching the trained textbook rows. More than one are numbered."""
    if not passages:
        return ""
    if len(passages) == 1:
        return str(passages[0].get("text") or "").strip()
    return number_passages(passages)


TRAINING_FIELDS = ("instruction", "input", "output", "task_type")


def training_fields(row: dict[str, object]) -> dict[str, object]:
    """Keep only the fields used by training prompts and labels.

    Solver rows also carry a ``frame`` key for split bookkeeping. Metadata like
    that must never leak into the prompt or the completion.
    """
    return {key: row[key] for key in TRAINING_FIELDS if key in row}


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
