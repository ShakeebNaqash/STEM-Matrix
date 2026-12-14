"""Build textbook Q&A rows from a teacher and a retrieval function."""

from __future__ import annotations

import json
import math
import random
import re
from collections import Counter
from collections.abc import Callable
from pathlib import Path
from typing import TypedDict

from prompts import ABSTAIN_TEXT
from prompts import CHUNK_TOKEN_BUDGET
from prompts import DEFAULT_K
from prompts import Encode
from prompts import Passage
from prompts import number_passages
from prompts import training_row
from prompts import truncate_passages
from validate import abstain_problems
from validate import grounded_problems

SearchFn = Callable[[str], list[Passage]]

QUESTION_TYPES = ("definition", "formula", "conceptual", "procedural")

LENGTH_PROBE = (
    "The definition uses the cited passage. "
    "The formula in that passage is the one applied here. "
    "The reason follows from the same statement. "
    "The procedure uses that result on the given quantity. "
    "The conclusion stays inside those passages."
)

# Same style as the eval negatives, and none of those questions are reused.
NEGATIVE_QUESTIONS = (
    "What is the tension in the string of a conical pendulum?",
    "How do I draw a free-body diagram for a block on a rough incline?",
    "State the work-energy theorem for a single particle.",
    "What is the angular momentum of a particle about a chosen point?",
    "How does static friction differ from kinetic friction for a sliding crate?",
    "What is the mechanical advantage of a movable pulley?",
    "How do I resolve a weight into components parallel and perpendicular to a ramp?",
    "What is a primary key in a relational table?",
    "How do I balance the chemical equation for the formation of water from hydrogen and oxygen?",
    "What is the difference between a stack and a queue?",
    "State Mendel's law of segregation.",
    "What is the pH of a strong acid solution?",
    "How does a hash table look up a key?",
    "What is the capital of Portugal?",
    "Who wrote One Hundred Years of Solitude?",
    "How do I replace a flat bicycle tire?",
    "What year did the Berlin Wall fall?",
    "What is a three-point shot in basketball?",
    "How many players are on a cricket team during a match?",
    "What is the boiling point of ethanol at standard pressure?",
    "How do I knit a ribbed scarf?",
    "Who painted the ceiling of the Sistine Chapel?",
    "What is the offside rule in field hockey?",
    "What year was the first Olympic marathon held?",
)


class Section(TypedDict, total=False):
    book_id: str
    section_number: str
    section_title: str
    book: str
    excerpt: str
    split: str


def question_prompt(section: Section) -> str:
    title = f"{section.get('section_number', '')} {section.get('section_title', '')}".strip()
    return (
        "Write 6 to 8 questions an undergraduate might ask after reading this section.\n"
        "Use all four types: definition, formula, conceptual, procedural.\n"
        "A conceptual question asks why. A procedural question asks how.\n"
        "At least 40 percent of the questions must be paraphrases. "
        "A paraphrase does not copy a 5-word sequence from the section text.\n"
        "Return JSON only, with this shape:\n"
        '{"questions": [{"type": "definition", "paraphrase": false, "text": "..."}]}\n'
        "type is one of definition, formula, conceptual, procedural.\n\n"
        f"Book: {section.get('book', '')}\n"
        f"Section: {title}\n\n"
        "Section text:\n"
        f"{section.get('excerpt', '')}"
    )


def answer_prompt(question: str, passages: list[Passage]) -> str:
    return (
        "Answer the question in 2 to 5 sentences.\n"
        "Use only the passages below. Cite a supporting passage with its marker, such as [1].\n"
        "Every number, formula, and technical term in the answer must appear in a cited passage.\n"
        "Do not copy more than 12 consecutive words from the passages.\n"
        "Write mathematics in LaTeX.\n"
        "If the passages do not support an answer, reply with exactly this one word: INSUFFICIENT\n\n"
        f"Question: {question}\n\n"
        "Passages:\n"
        f"{number_passages(passages)}"
    )


def parse_questions(raw: str) -> list[dict[str, object]] | None:
    text = raw.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    try:
        payload = json.loads(text)
    except json.JSONDecodeError:
        return None
    questions = payload.get("questions") if isinstance(payload, dict) else None
    if not isinstance(questions, list):
        return None
    return [item for item in questions if isinstance(item, dict)]


def question_batch_problems(questions: list[dict[str, object]]) -> list[str]:
    reasons: list[str] = []
    if len(questions) < 6 or len(questions) > 8:
        reasons.append("question_count")
        return reasons
    types: set[str] = set()
    paraphrases = 0
    for question in questions:
        kind = question.get("type")
        text = question.get("text")
        if kind not in QUESTION_TYPES:
            reasons.append("question_type")
        elif isinstance(kind, str):
            types.add(kind)
        if not isinstance(text, str) or not text.strip():
            reasons.append("question_text")
        if question.get("paraphrase") is True:
            paraphrases += 1
    needed = math.ceil(0.4 * len(questions))
    if paraphrases < needed:
        reasons.append("paraphrase_rate")
    if len(types) < len(QUESTION_TYPES):
        reasons.append("question_coverage")
    ordered: list[str] = []
    for reason in reasons:
        if reason not in ordered:
            ordered.append(reason)
    return ordered


def select_passages(
    hits: list[Passage],
    *,
    allowed: set[tuple[str, str]],
    source: tuple[str, str] | None,
    k: int,
) -> list[Passage]:
    chosen: list[Passage] = []
    for hit in hits:
        key = (str(hit.get("book_id") or ""), str(hit.get("section") or ""))
        if key not in allowed:
            continue
        passage: Passage = {
            "chunk_id": str(hit.get("chunk_id") or ""),
            "book_id": key[0],
            "book": str(hit.get("book") or ""),
            "section": key[1],
            "section_title": str(hit.get("section_title") or ""),
            "text": str(hit.get("text") or ""),
            "gold": source is not None and key == source,
        }
        chosen.append(passage)
        if len(chosen) == k:
            break
    return chosen


def _row(
    question: str,
    passages: list[Passage],
    answer: str,
    *,
    task_type: str,
    refusal_type: str | None = None,
    question_type: str | None,
    paraphrase: bool | None,
    book_id: str | None,
    section_number: str | None,
    section_title: str | None,
    split: str,
) -> dict[str, object]:
    fields: dict[str, object] = dict(training_row(question, passages, answer))
    fields.update(
        {
            "question": question,
            "task_type": task_type,
            "refusal_type": refusal_type,
            "question_type": question_type,
            "paraphrase": paraphrase,
            "book_id": book_id,
            "section_number": section_number,
            "section_title": section_title,
            "split": split,
            "_passages": passages,
            "passages": [
                {
                    "marker": index,
                    "chunk_id": passage.get("chunk_id"),
                    "gold": bool(passage.get("gold")),
                    "book_id": passage.get("book_id"),
                    "section": passage.get("section"),
                }
                for index, passage in enumerate(passages, start=1)
            ],
        }
    )
    return fields


def is_insufficient(answer: str) -> bool:
    token = answer.strip().strip("`").strip().rstrip(".").strip()
    return token.upper() == "INSUFFICIENT"


def extra_abstain_count(grounded: int, insufficient: int) -> int:
    """Add negatives and removed-gold rows until abstentions are about 17.5 percent, and stop at 20 percent."""
    if grounded <= 0:
        return 0
    target = int(round((0.175 / 0.825) * grounded - insufficient))
    cap = int((0.25 * grounded) - insufficient)
    return max(0, min(target, cap))


def assemble(
    sections: list[Section],
    *,
    teacher: object,
    search: SearchFn,
    k: int = DEFAULT_K,
    encode: Encode | None = None,
    max_tokens: int = CHUNK_TOKEN_BUDGET,
    seed: int = 23,
    negatives: tuple[str, ...] = NEGATIVE_QUESTIONS,
) -> tuple[list[dict[str, object]], dict[str, object]]:
    token_encode: Encode = encode if encode is not None else (lambda text: text.split())
    complete = getattr(teacher, "complete")
    rng = random.Random(seed)
    drops: Counter[str] = Counter()
    grounded_rows: list[dict[str, object]] = []
    insufficient_rows: list[dict[str, object]] = []
    reviews: list[dict[str, object]] = []
    truncated_chunks = 0
    in_corpus_answers = 0
    by_split: dict[str, set[tuple[str, str]]] = {"train": set(), "valid": set()}
    for section in sections:
        split = str(section.get("split") or "train")
        by_split.setdefault(split, set()).add((str(section["book_id"]), str(section["section_number"])))
    for section in sections:
        split = str(section.get("split") or "train")
        source = (str(section["book_id"]), str(section["section_number"]))
        allowed = by_split.get(split, set())
        batch = parse_questions(str(complete(question_prompt(section))))
        if batch is None:
            drops["question_json"] += 1
            drops["dropped_sections"] += 1
            continue
        problems = question_batch_problems(batch)
        if problems:
            for reason in problems:
                drops[reason] += 1
            drops["dropped_sections"] += 1
            continue
        for question in batch:
            text = str(question.get("text") or "").strip()
            kind = str(question.get("type") or "")
            hits = search(text)
            passages, truncated = truncate_passages(
                select_passages(hits, allowed=allowed, source=source, k=k),
                token_encode,
                max_tokens,
            )
            truncated_chunks += truncated
            if len(passages) < 1:
                drops["no_context"] += 1
                drops["dropped_answers"] += 1
                reviews.append(_review(text, "", passages, ["no_context"], "dropped", section, split))
                continue
            answer = str(complete(answer_prompt(text, passages))).strip()
            in_corpus_answers += 1
            if is_insufficient(answer):
                row = _row(
                    text,
                    passages,
                    ABSTAIN_TEXT,
                    task_type="refusal",
                    refusal_type="insufficient",
                    question_type=kind,
                    paraphrase=bool(question.get("paraphrase")),
                    book_id=source[0],
                    section_number=source[1],
                    section_title=str(section.get("section_title") or ""),
                    split=split,
                )
                insufficient_rows.append(row)
                reviews.append(_review(text, answer, passages, ["insufficient"], "abstain_insufficient", section, split))
                continue
            reasons = grounded_problems(answer, passages)
            if reasons:
                for reason in reasons:
                    drops[reason] += 1
                drops["dropped_answers"] += 1
                reviews.append(_review(text, answer, passages, reasons, "dropped", section, split))
                continue
            row = _row(
                text,
                passages,
                answer,
                task_type="textbook_qa",
                question_type=kind,
                paraphrase=bool(question.get("paraphrase")),
                book_id=source[0],
                section_number=source[1],
                section_title=str(section.get("section_title") or ""),
                split=split,
            )
            grounded_rows.append(row)
            reviews.append(_review(text, answer, passages, ["ok"], "grounded", section, split))
    target = extra_abstain_count(len(grounded_rows), len(insufficient_rows))
    removed_pool: list[dict[str, object]] = []
    for row in grounded_rows:
        passages = _passages_from_row(row)
        if not any(passage.get("gold") for passage in passages):
            continue
        kept = [passage for passage in passages if not passage.get("gold")]
        if not kept:
            continue
        removed_pool.append(
            _row(
                str(row["question"]),
                kept,
                ABSTAIN_TEXT,
                task_type="refusal",
                refusal_type="removed_gold",
                question_type=str(row.get("question_type") or "") or None,
                paraphrase=bool(row.get("paraphrase")),
                book_id=str(row.get("book_id") or "") or None,
                section_number=str(row.get("section_number") or "") or None,
                section_title=str(row.get("section_title") or "") or None,
                split=str(row["split"]),
            )
        )
    rng.shuffle(removed_pool)
    negative_rows = _negative_rows(negatives, by_split, search, k, token_encode, max_tokens, rng)
    negative_take = min(len(negative_rows), max(1, target // 2)) if target else 0
    removed_take = min(len(removed_pool), max(0, target - negative_take))
    if negative_take + removed_take < target:
        negative_take = min(len(negative_rows), target - removed_take)
    chosen = negative_rows[:negative_take] + removed_pool[:removed_take]
    for row in chosen:
        reviews.append(
            _review(
                str(row["question"]),
                str(row["output"]),
                _passages_from_row(row),
                ["ok"],
                str(row["task_type"]),
                {"book_id": row.get("book_id"), "section_number": row.get("section_number"), "section_title": row.get("section_title")},
                str(row["split"]),
            )
        )
    rows = grounded_rows + insufficient_rows + chosen
    report = _report(rows, drops, target)
    report["truncated_chunks"] = truncated_chunks
    report["in_corpus_answers"] = in_corpus_answers
    report["insufficient"] = len(insufficient_rows)
    report["insufficient_rate"] = (len(insufficient_rows) / in_corpus_answers) if in_corpus_answers else 0.0
    report["reviews"] = reviews
    return rows, report


def _passages_from_row(row: dict[str, object]) -> list[Passage]:
    stored = row.get("_passages")
    if isinstance(stored, list):
        return stored
    return []


def _review(
    question: str,
    teacher_answer: str,
    passages: list[Passage],
    validator: list[str],
    kept_as: str,
    section: dict[str, object],
    split: str,
) -> dict[str, object]:
    return {
        "question": question,
        "teacher_answer": teacher_answer,
        "validator": validator,
        "kept_as": kept_as,
        "split": split,
        "book_id": section.get("book_id"),
        "section_number": section.get("section_number"),
        "section_title": section.get("section_title"),
        "passages": [
            {
                "marker": index,
                "chunk_id": passage.get("chunk_id"),
                "gold": bool(passage.get("gold")),
                "section": passage.get("section"),
                "section_title": passage.get("section_title"),
                "text": passage.get("text"),
            }
            for index, passage in enumerate(passages, start=1)
        ],
    }


def _negative_rows(
    negatives: tuple[str, ...],
    by_split: dict[str, set[tuple[str, str]]],
    search: SearchFn,
    k: int,
    encode: Encode,
    max_tokens: int,
    rng: random.Random,
) -> list[dict[str, object]]:
    ordered = list(negatives)
    rng.shuffle(ordered)
    valid_count = len(ordered) // 10
    rows: list[dict[str, object]] = []
    for index, question in enumerate(ordered):
        split = "valid" if index < valid_count else "train"
        hits = search(question)
        passages, _truncated = truncate_passages(
            select_passages(hits, allowed=by_split.get(split, set()), source=None, k=k),
            encode,
            max_tokens,
        )
        if not passages:
            continue
        answer = ABSTAIN_TEXT
        if abstain_problems(answer, passages):
            continue
        rows.append(
            _row(
                question,
                passages,
                answer,
                task_type="refusal",
                refusal_type="negative",
                question_type=None,
                paraphrase=None,
                book_id=None,
                section_number=None,
                section_title=None,
                split=split,
            )
        )
    return rows


def _report(rows: list[dict[str, object]], drops: Counter[str], abstain_target: int) -> dict[str, object]:
    task_counts: Counter[str] = Counter(str(row.get("task_type")) for row in rows)
    type_counts: Counter[str] = Counter(
        str(row.get("question_type"))
        for row in rows
        if row.get("task_type") == "textbook_qa" or row.get("refusal_type") == "insufficient"
    )
    asked = [
        row
        for row in rows
        if row.get("task_type") == "textbook_qa" or row.get("refusal_type") == "insufficient"
    ]
    paraphrases = sum(1 for row in asked if row.get("paraphrase") is True)
    attempted = drops.get("dropped_answers", 0) + len(asked)
    drop_rate = (drops.get("dropped_answers", 0) / attempted) if attempted else 0.0
    abstain = sum(1 for row in rows if row.get("task_type") == "refusal")
    return {
        "kept": dict(task_counts),
        "question_types": dict(type_counts),
        "paraphrase_rate": (paraphrases / len(asked)) if asked else 0.0,
        "drops": dict(drops),
        "answer_drop_rate": drop_rate,
        "abstain_target": abstain_target,
        "abstain_fraction": (abstain / len(rows)) if rows else 0.0,
    }


def write_jsonl(path: object, rows: list[dict[str, object]]) -> None:
    destination = Path(str(path))
    destination.parent.mkdir(parents=True, exist_ok=True)
    public = [{key: value for key, value in row.items() if key != "_passages"} for row in rows]
    destination.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in public),
        encoding="utf-8",
    )


def write_attempt_review(path: object, reviews: list[dict[str, object]], summary: dict[str, object] | None = None) -> None:
    report = summary or {}
    drops = report.get("drops") if isinstance(report.get("drops"), dict) else {}
    in_corpus = int(report.get("in_corpus_answers") or 0)
    insufficient_count = int(report.get("insufficient") or 0)
    kept = report.get("kept") if isinstance(report.get("kept"), dict) else {}
    grounded = int(kept.get("textbook_qa") or 0) if isinstance(kept, dict) else 0
    dropped = int(drops.get("dropped_answers") or 0) if isinstance(drops, dict) else 0
    attempted = grounded + insufficient_count + dropped
    blocks: list[str] = ["# Teacher review", ""]
    blocks.append(f"Attempts listed: {len(reviews)}.")
    blocks.append(f"In-corpus teacher answers: {in_corpus}.")
    blocks.append(f"INSUFFICIENT: {insufficient_count}.")
    rate = report.get("insufficient_rate")
    blocks.append(f"INSUFFICIENT rate: {rate}.")
    blocks.append(f"Answer drop rate: {report.get('answer_drop_rate')}.")
    blocks.append("Drop rate by reason:")
    if isinstance(drops, dict):
        for reason, count in sorted(drops.items()):
            if reason == "dropped_answers" or reason == "dropped_sections":
                continue
            share = (int(count) / attempted) if attempted else 0.0
            blocks.append(f"- {reason}: {count} of {attempted}, rate {share}")
    blocks.append("")
    for index, item in enumerate(reviews, start=1):
        validator = ", ".join(str(reason) for reason in item.get("validator", []))
        blocks.append(f"## {index}. {item.get('question')}")
        blocks.append("")
        blocks.append(
            f"Section: {item.get('book_id')} {item.get('section_number')} {item.get('section_title')}. Split: {item.get('split')}."
        )
        blocks.append(f"Validator: {validator}. Kept as: {item.get('kept_as')}.")
        blocks.append("")
        blocks.append("Teacher answer:")
        blocks.append("")
        blocks.append(str(item.get("teacher_answer") or ""))
        blocks.append("")
        blocks.append("Passages:")
        blocks.append("")
        passages = item.get("passages")
        if isinstance(passages, list):
            for passage in passages:
                if not isinstance(passage, dict):
                    continue
                gold = " gold" if passage.get("gold") else ""
                blocks.append(
                    f"[{passage.get('marker')}] {passage.get('section')} {passage.get('section_title')}{gold}"
                )
                blocks.append("")
                blocks.append(str(passage.get("text") or ""))
                blocks.append("")
        blocks.append("")
    Path(str(path)).write_text("\n".join(blocks), encoding="utf-8")


def write_review_sample(rows: list[dict[str, object]], path: object, *, seed: int = 23, count: int = 40, abstain_count: int = 8) -> None:
    rng = random.Random(seed)
    abstain = [row for row in rows if row.get("task_type") == "refusal"]
    grounded = [row for row in rows if row.get("task_type") == "textbook_qa"]
    if len(abstain) < abstain_count or len(grounded) < count - abstain_count:
        raise ValueError(
            f"Need at least {abstain_count} abstain rows and {count - abstain_count} grounded rows for the review sample."
        )
    picked = rng.sample(abstain, abstain_count) + rng.sample(grounded, count - abstain_count)
    rng.shuffle(picked)
    blocks: list[str] = []
    for index, row in enumerate(picked, start=1):
        blocks.append(
            "\n".join(
                [
                    f"## Example {index}",
                    f"Task: {row.get('task_type')}. Refusal: {row.get('refusal_type')}. Type: {row.get('question_type')}. Split: {row.get('split')}.",
                    f"Section: {row.get('book_id')} {row.get('section_number')} {row.get('section_title') or ''}".strip(),
                    "",
                    "Question",
                    str(row.get("instruction") or ""),
                    "",
                    "Context",
                    str(row.get("input") or ""),
                    "",
                    "Answer",
                    str(row.get("output") or ""),
                    "",
                ]
            )
        )
    Path(str(path)).write_text("\n".join(blocks), encoding="utf-8")


def length_summary(counts: list[int]) -> dict[str, float]:
    if not counts:
        return {"n": 0, "min": 0, "p50": 0, "p95": 0, "max": 0}
    ordered = sorted(counts)

    def pick(fraction: float) -> float:
        if len(ordered) == 1:
            return float(ordered[0])
        rank = (len(ordered) - 1) * fraction
        low = int(rank)
        high = min(low + 1, len(ordered) - 1)
        weight = rank - low
        return ordered[low] * (1 - weight) + ordered[high] * weight

    return {
        "n": float(len(ordered)),
        "min": float(ordered[0]),
        "p50": pick(0.50),
        "p95": pick(0.95),
        "max": float(ordered[-1]),
    }


def clip_passages(passages: list[Passage], chars: int | None) -> list[Passage]:
    if chars is None:
        return passages
    clipped: list[Passage] = []
    for passage in passages:
        item = dict(passage)
        item["text"] = str(passage.get("text") or "")[:chars]
        clipped.append(item)
    return clipped


def choose_serving_budget(
    tokens_by_setting: dict[tuple[int, int | None], list[int]],
    limit: int = 1500,
) -> dict[str, object]:
    """Largest k, then the longest chunk cap, whose p95 is within the limit."""
    ranked = sorted(
        tokens_by_setting,
        key=lambda item: (item[0], item[1] is None, item[1] or 0),
        reverse=True,
    )
    chosen = ranked[-1] if ranked else (3, 400)
    for setting in ranked:
        if length_summary(tokens_by_setting[setting])["p95"] <= limit:
            chosen = setting
            break
    summary = length_summary(tokens_by_setting.get(chosen, []))
    return {
        "k": chosen[0],
        "chunk_chars": chosen[1],
        "summary": summary,
        "p95": summary["p95"],
        "fits": summary["p95"] <= limit if summary["n"] else False,
        "limit": limit,
    }


def recommend_context(tokens_by_k: dict[int, list[int]], limit: int = 1500) -> dict[str, object]:
    summaries = {str(k): length_summary(counts) for k, counts in sorted(tokens_by_k.items())}
    chosen_k = min(tokens_by_k) if tokens_by_k else 3
    for k in sorted(tokens_by_k):
        if length_summary(tokens_by_k[k])["p95"] <= limit:
            chosen_k = k
    p95 = summaries.get(str(chosen_k), {}).get("p95", 0)
    if not isinstance(p95, float):
        p95 = 0.0
    rounded = int(math.ceil(p95 / 128.0) * 128) if p95 else 512
    rounded = max(512, min(4096, rounded))
    return {
        "by_k": summaries,
        "k": chosen_k,
        "token_limit": limit,
        "p95": p95,
        "max_seq_length": rounded,
        "fits": bool(p95) and p95 <= limit,
    }
