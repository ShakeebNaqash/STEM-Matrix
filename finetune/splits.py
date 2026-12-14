"""Section splits for textbook Q&A. Examples stay with their section."""

from __future__ import annotations

import json
import random
from pathlib import Path


def load_generation_eval(path: Path) -> set[tuple[str, str]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    items = payload.get("generation_eval")
    if items is None:
        items = payload.get("sections", [])
    return {(str(item["book_id"]), str(item["section_number"])) for item in items}


def load_retrieval_eval(path: Path) -> set[tuple[str, str]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    items = payload.get("retrieval_eval", [])
    return {(str(item["book_id"]), str(item["section_number"])) for item in items}


def load_sections(chunks_path: Path) -> list[dict[str, str]]:
    grouped: dict[tuple[str, str], dict[str, str]] = {}
    texts: dict[tuple[str, str], list[tuple[int, str]]] = {}
    for line in chunks_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if not row.get("in_retrieval_index"):
            continue
        key = (str(row["book_id"]), str(row["section_number"]))
        grouped[key] = {
            "book_id": key[0],
            "section_number": key[1],
            "section_title": str(row.get("section_title") or ""),
            "book": str(row.get("title") or row.get("short_title") or key[0]),
        }
        texts.setdefault(key, []).append((int(row.get("chunk_index") or 0), str(row.get("text") or "")))
    sections: list[dict[str, str]] = []
    for key, section in grouped.items():
        ordered = [text for _index, text in sorted(texts[key])]
        section["chunk_texts"] = ordered
        section["excerpt"] = "\n\n".join(ordered)
        sections.append(section)
    sections.sort(key=lambda item: (item["book_id"], _section_sort(item["section_number"])))
    return sections


def _section_sort(number: str) -> tuple[int, ...]:
    parts: list[int] = []
    for piece in number.split("."):
        if piece.isdigit():
            parts.append(int(piece))
        else:
            parts.append(0)
    return tuple(parts)


def eligible_sections(sections: list[dict[str, str]], heldout: set[tuple[str, str]]) -> list[dict[str, str]]:
    return [section for section in sections if (section["book_id"], section["section_number"]) not in heldout]


def split_sections(
    sections: list[dict[str, str]],
    *,
    seed: int = 23,
    valid_fraction: float = 0.1,
) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    ordered = list(sections)
    random.Random(seed).shuffle(ordered)
    if len(ordered) < 2:
        return ordered, []
    count = int(len(ordered) * valid_fraction)
    if count < 1:
        count = 1
    valid = ordered[:count]
    train = ordered[count:]
    return train, valid


def section_key(section: dict[str, str]) -> tuple[str, str]:
    return (section["book_id"], section["section_number"])
