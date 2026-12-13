"""Pack section blocks into retrieval chunks.

Paragraphs are the unit. A display equation stays with the paragraph before
it and the paragraph after it. An example or theorem that runs past the cap
splits at the Solution line or between paragraphs, never inside an equation.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

TARGET_MIN = 200
TARGET_MAX = 900
HARD_CAP = 900

_BROKEN_REF = re.compile(
    r"\b(?:as shown in|shown in|refer to)\s*[.,;]",
    re.IGNORECASE,
)


@dataclass
class Piece:
    kind: str
    text: str
    atomic: bool
    leads: bool = False
    part: int | None = None
    part_count: int | None = None
    heading: bool = False


@dataclass
class PackedChunk:
    kind: str
    text: str
    tokens: int
    split: bool = False
    part: int | None = None
    markers: list[str] = field(default_factory=list)


def token_count(text: str) -> int:
    """Count words and symbols. This is the unit the size targets use."""
    return len(re.findall(r"[A-Za-z0-9]+|[^\sA-Za-z0-9]", text))


def tidy(text: str) -> str:
    text = text.replace("\u00a0", " ").replace("\u2212", "-")
    for char in ("\u2061", "\u2062", "\u2063", "\u2064"):
        text = text.replace(char, "")
    text = _BROKEN_REF.sub("", text)
    text = _normalize_abbreviations(text)
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r" +([.,;:])", r"\1", text)
    paragraphs = []
    for paragraph in text.split("\n\n"):
        cleaned = paragraph.strip()
        if cleaned:
            paragraphs.append(cleaned)
    return "\n\n".join(paragraphs)


def strip_boilerplate(text: str) -> str:
    kept: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.lower() == "access for free at openstax.org":
            continue
        if re.fullmatch(r"\d{1,4}", stripped):
            continue
        kept.append(line)
    cleaned = "\n".join(kept)
    cleaned = re.sub(r"access for free at openstax\.org", "", cleaned, flags=re.I)
    return tidy(cleaned)


def explode_display_math(pieces: list[Piece]) -> list[Piece]:
    """Pull display math out of prose so it can stay with its paragraphs."""
    output: list[Piece] = []
    for piece in pieces:
        if piece.kind != "prose" or "$$" not in piece.text:
            output.append(piece)
            continue
        parts = re.split(r"(\$\$[\s\S]*?\$\$)", piece.text)
        for part in parts:
            stripped = part.strip()
            if not stripped:
                continue
            if stripped.startswith("$$"):
                output.append(Piece("formula", stripped, False))
            else:
                output.append(Piece("prose", stripped, False, leads=piece.leads))
    return output


def attach_formulas(pieces: list[Piece]) -> list[Piece]:
    """Keep each display equation with the paragraph before it and after it."""
    output: list[Piece] = []
    index = 0
    while index < len(pieces):
        piece = pieces[index]
        if piece.kind != "formula":
            output.append(piece)
            index += 1
            continue
        formulas: list[str] = []
        while index < len(pieces) and pieces[index].kind == "formula":
            formulas.append(pieces[index].text.strip())
            index += 1
        before = ""
        if output and output[-1].kind == "prose" and not output[-1].atomic:
            before, rest = _take_last_paragraph(output[-1].text)
            if rest:
                output[-1] = Piece("prose", rest, False, leads=output[-1].leads)
            else:
                output.pop()
        after = ""
        if index < len(pieces) and pieces[index].kind == "prose" and not pieces[index].atomic:
            after, rest = _take_first_paragraph(pieces[index].text)
            if rest:
                pieces[index] = Piece("prose", rest, False, leads=pieces[index].leads)
            else:
                index += 1
        text = tidy("\n\n".join(part for part in [before, *formulas, after] if part))
        kind = "formula" if not before and not after else "prose"
        output.append(Piece(kind, text, True))
    return output


def _stays_with_exercises(pieces: list[Piece], index: int) -> bool:
    """A short heading between problems stays in the exercise chunk."""
    cursor = index
    while cursor < len(pieces):
        item = pieces[cursor]
        if item.kind == "exercise":
            return True
        if len(item.text) >= 50 or item.kind in {"example", "theorem", "definition", "formula"}:
            return False
        cursor += 1
    return True


def pack_pieces(pieces: list[Piece]) -> list[PackedChunk]:
    prepared = attach_formulas(explode_display_math(pieces))
    expanded: list[Piece] = []
    for piece in prepared:
        for part in _split_instruction(piece):
            expanded.extend(_expand(part))

    bins: list[list[Piece]] = []
    current: list[Piece] = []
    current_tokens = 0

    def flush() -> None:
        nonlocal current, current_tokens
        if current:
            bins.append(current)
            current = []
            current_tokens = 0

    def push(piece: Piece, count: int) -> None:
        nonlocal current_tokens
        current.append(piece)
        current_tokens += count

    for index, piece in enumerate(expanded):
        if piece.kind == "definition":
            flush()
            bins.append([piece])
            continue
        if piece.part_count:
            flush()
            bins.append([piece])
            continue
        if piece.leads and current:
            flush()
        elif current and _opens_instructions(piece.text):
            flush()
        elif piece.kind == "exercise" and current and any(item.kind != "exercise" for item in current):
            flush()
        elif (
            piece.kind != "exercise"
            and current
            and all(item.kind == "exercise" for item in current)
            and not _stays_with_exercises(expanded, index)
        ):
            flush()
        count = token_count(piece.text)
        if current and current_tokens + count > TARGET_MAX and current_tokens >= TARGET_MIN:
            flush()
        elif current and current_tokens + count > HARD_CAP:
            flush()
        push(piece, count)
        if current_tokens >= TARGET_MAX:
            flush()
    flush()

    packed = [_finish(bin_pieces) for bin_pieces in _pull_headings_forward(bins) if bin_pieces]
    return _absorb_tiny(_merge_short(packed))


_INSTRUCTION_WORDS = (
    r"(?:exercises|exercise|problems|problem|functions|function|graphs|graph|equations|equation|piecewise)"
)
_INSTRUCTION = re.compile(
    rf"(?:^|\n)[ \t]*((?:For|In) the following {_INSTRUCTION_WORDS}\b)"
    rf"|(?<=[.!?])\$?[ \t]+((?:For|In) the following (?:exercises|exercise|problems|problem|functions|function|equations|equation|piecewise)\b)"
    rf"|(?<=\[[A-Za-z]\])[ \t]+((?:For|In) the following (?:exercises|exercise|problems|problem|functions|function|equations|equation|piecewise)\b)",
    re.IGNORECASE | re.MULTILINE,
)
_PARAGRAPH_INSTRUCTION = re.compile(
    r"the following (?:exercises|problems|functions|graphs|piecewise)\b",
    re.IGNORECASE,
)


def _instruction_starts(text: str) -> list[int]:
    starts: list[int] = []
    for match in _INSTRUCTION.finditer(text):
        group = next(index for index in (1, 2, 3) if match.group(index))
        starts.append(match.start(group))
    if "\nExercise" in text:
        for match in _PARAGRAPH_INSTRUCTION.finditer(text):
            paragraph = text.rfind("\n\n", 0, match.start())
            if paragraph < 0:
                continue
            cut = paragraph + 2
            if any(cut <= start <= match.start() for start in starts):
                continue
            starts.append(cut)
    starts.sort()
    return starts


def _opens_instructions(text: str) -> bool:
    stripped = text.lstrip()
    if not stripped:
        return False
    if _instruction_starts(stripped)[:1] == [0]:
        return True
    first = stripped.split("\n\n", 1)[0]
    if first.startswith(("Exercise", "Solution", "Example", "Checkpoint")):
        return False
    return _PARAGRAPH_INSTRUCTION.search(first) is not None


def _split_instruction(piece: Piece) -> list[Piece]:
    if piece.kind != "exercise" and len(piece.text) < 80 and _opens_instructions(piece.text):
        piece = Piece("exercise", piece.text, False, leads=True)
    starts = _instruction_starts(piece.text)
    if not starts:
        return [piece]
    parts: list[Piece] = []
    if starts[0] > 0:
        before = piece.text[: starts[0]].strip()
        if before:
            parts.append(Piece(piece.kind, before, piece.atomic, leads=piece.leads, heading=piece.heading))
    for index, start in enumerate(starts):
        end = starts[index + 1] if index + 1 < len(starts) else len(piece.text)
        segment = piece.text[start:end].strip()
        if segment:
            parts.append(Piece("exercise", segment, False, leads=True))
    return parts or [piece]


def _expand(piece: Piece) -> list[Piece]:
    if token_count(piece.text) <= TARGET_MAX:
        return [piece]
    if piece.kind in {"example", "theorem", "exercise"}:
        parts = _split_long_block(piece.text)
        if len(parts) <= 1:
            marked = _mark_if_oversize(piece)
            return marked
        return [
            Piece(piece.kind, part, True, part=index, part_count=len(parts))
            for index, part in enumerate(parts)
        ]
    blocks = _math_safe_parts(piece.text)
    refined: list[str] = []
    for block in blocks:
        refined.extend(_break_block(block))
    pieces_out = _pieces_from_blocks(piece, refined)
    marked: list[Piece] = []
    for item in pieces_out:
        marked.extend(_mark_if_oversize(item))
    return marked


def _break_block(block: str) -> list[str]:
    if token_count(block) <= TARGET_MAX:
        return [block]
    lines = _lines_outside_display(block)
    if len(lines) > 1:
        return _bin_blocks(lines)
    sentences = _sentences_outside_math(block)
    if len(sentences) > 1:
        return _bin_blocks(sentences)
    return [block]


def _pieces_from_blocks(piece: Piece, blocks: list[str]) -> list[Piece]:
    if len(blocks) <= 1:
        return [piece]
    return [
        Piece(piece.kind, block, False, leads=piece.leads and index == 0)
        for index, block in enumerate(blocks)
    ]


def _mark_if_oversize(piece: Piece) -> list[Piece]:
    if token_count(piece.text) >= 1500:
        return [Piece(piece.kind, piece.text, piece.atomic, part=0, part_count=1)]
    return [piece]


def _lines_outside_display(text: str) -> list[str]:
    lines: list[str] = []
    for chunk in re.split(r"(\$\$[\s\S]*?\$\$)", text):
        if chunk.startswith("$$"):
            stripped = chunk.strip()
            if stripped:
                lines.append(stripped)
            continue
        for line in chunk.split("\n"):
            stripped = line.strip()
            if stripped:
                lines.append(stripped)
    return lines


def _sentences_outside_math(text: str) -> list[str]:
    """Last resort for one paragraph that is over the cap. Does not cut an equation."""
    parts: list[str] = []
    buffer: list[str] = []
    mode: str | None = None
    index = 0
    while index < len(text):
        if mode is None and text.startswith("$$", index):
            buffer.append("$$")
            index += 2
            mode = "$$"
            continue
        if mode == "$$" and text.startswith("$$", index):
            buffer.append("$$")
            index += 2
            mode = None
            continue
        if mode is None and text[index] == "$" and not text.startswith("\\$", index):
            buffer.append("$")
            index += 1
            mode = "$"
            continue
        if mode == "$" and text[index] == "$":
            buffer.append("$")
            index += 1
            mode = None
            continue
        char = text[index]
        buffer.append(char)
        index += 1
        if mode is None and char in ".!?" and (index == len(text) or text[index].isspace()):
            sentence = "".join(buffer).strip()
            if sentence:
                parts.append(sentence)
            buffer = []
    tail = "".join(buffer).strip()
    if tail:
        parts.append(tail)
    return parts


def _split_long_block(text: str) -> list[str]:
    """Split at Solution, then between paragraphs. Leave equations whole."""
    blocks = _math_safe_parts(text)
    if len(blocks) <= 1:
        return [text.strip()] if text.strip() else []
    groups: list[list[str]] = [[]]
    for block in blocks:
        if _is_solution(block) and groups[-1]:
            groups.append([])
        groups[-1].append(block)
    parts: list[str] = []
    for group in groups:
        parts.extend(_bin_blocks(group))
    return [part for part in parts if part.strip()]


def _is_solution(block: str) -> bool:
    stripped = block.strip()
    return stripped == "Solution" or stripped.startswith("Solution\n") or stripped.startswith("Solution ")


def _is_heading_line(block: str) -> bool:
    """A subsection title is one short line and has no sentence end."""
    if "\n" in block or "$" in block or len(block) > 120:
        return False
    if block.endswith((".", "?", "!")):
        return False
    if block in {"Solution", "Exercise", "Checkpoint", "Hint", "Strategy", "Significance"}:
        return False
    return True


def _bin_blocks(blocks: list[str]) -> list[str]:
    bins: list[str] = []
    current: list[str] = []
    count = 0
    for block in blocks:
        count_block = token_count(block)
        if current and count + count_block > TARGET_MAX:
            if len(current) > 1 and _is_heading_line(current[-1]):
                heading = current.pop()
                bins.append("\n\n".join(current))
                current = [heading, block]
                count = token_count(heading) + count_block
                continue
            bins.append("\n\n".join(current))
            current = [block]
            count = count_block
            continue
        current.append(block)
        count += count_block
    if current:
        bins.append("\n\n".join(current))
    return bins


def _pull_headings_forward(bins: list[list[Piece]]) -> list[list[Piece]]:
    """A heading is the start of the next chunk, never the end of this one."""
    fixed: list[list[Piece]] = []
    carry: Piece | None = None
    for bin_pieces in bins:
        pieces = list(bin_pieces)
        if carry is not None:
            pieces = [carry, *pieces]
            carry = None
        if pieces and pieces[-1].heading:
            carry = pieces[-1]
            pieces = pieces[:-1]
        if pieces:
            fixed.append(pieces)
    return fixed


def _math_safe_parts(text: str) -> list[str]:
    parts: list[str] = []
    for chunk in re.split(r"(\$\$[\s\S]*?\$\$)", text):
        if chunk.startswith("$$"):
            stripped = chunk.strip()
            if stripped:
                parts.append(stripped)
            continue
        for paragraph in chunk.split("\n\n"):
            stripped = paragraph.strip()
            if stripped:
                parts.append(stripped)
    return parts


def _take_last_paragraph(text: str) -> tuple[str, str]:
    parts = [part.strip() for part in text.split("\n\n") if part.strip()]
    if not parts:
        return "", ""
    return parts[-1], "\n\n".join(parts[:-1])


def _take_first_paragraph(text: str) -> tuple[str, str]:
    parts = [part.strip() for part in text.split("\n\n") if part.strip()]
    if not parts:
        return "", ""
    return parts[0], "\n\n".join(parts[1:])


def _strip_trailing_markers(text: str) -> tuple[str, list[str]]:
    """Drop a [T] or [BT] left on its own at the end of an exercise chunk."""
    found: list[str] = []
    paragraphs = [part.strip() for part in text.split("\n\n") if part.strip()]
    while paragraphs and re.fullmatch(r"\[(BT|T)\]", paragraphs[-1]):
        found.append(paragraphs[-1][1:-1])
        paragraphs.pop()
    if paragraphs:
        cleaned = re.sub(r"(?:\n|\s)+\[(BT|T)\]\s*$", "", paragraphs[-1]).strip()
        if cleaned != paragraphs[-1]:
            found.extend(re.findall(r"\[(BT|T)\]", paragraphs[-1][len(cleaned) :]))
            if cleaned:
                paragraphs[-1] = cleaned
            else:
                paragraphs.pop()
    return "\n\n".join(paragraphs), found


def _finish(pieces: list[Piece]) -> PackedChunk:
    text = tidy("\n\n".join(piece.text.strip() for piece in pieces if piece.text.strip()))
    text = strip_boilerplate(text)
    text, markers = _strip_trailing_markers(text)
    text = tidy(text)
    marked = [piece for piece in pieces if piece.part_count]
    part = marked[0].part if marked else None
    return PackedChunk(classify(pieces, text), text, token_count(text), bool(marked), part, markers)


def classify(pieces: list[Piece], text: str | None = None) -> str:
    if text is None:
        text = "\n\n".join(piece.text for piece in pieces)
    kinds = {piece.kind for piece in pieces}
    if "exercise" in kinds:
        return "exercise"
    for kind in ("example", "theorem", "definition"):
        if kind in kinds:
            return kind
    if _formula_chunk(text, pieces):
        return "formula"
    return "prose"


def _formula_chunk(text: str, pieces: list[Piece]) -> bool:
    if text.lstrip().startswith("Key Equations"):
        return True
    if any(piece.kind == "formula" and piece.text.lstrip().startswith("Key Equations") for piece in pieces):
        return True
    prose = re.sub(r"\$\$[\s\S]*?\$\$|\$[^$]*\$", " ", text)
    prose_words = re.findall(r"[A-Za-z]{2,}", prose)
    math_tokens = token_count(text) - token_count(prose)
    total = token_count(text)
    if total == 0:
        return False
    return math_tokens * 2 >= total and len(prose_words) < 40


def _merge_short(chunks: list[PackedChunk]) -> list[PackedChunk]:
    """Join undersized neighbors. Do not pull an exercise instruction backward."""
    if not chunks:
        return []
    merged: list[PackedChunk] = []
    for chunk in chunks:
        if chunk.tokens == 0 or not chunk.text.strip():
            continue
        if not merged:
            merged.append(chunk)
            continue
        if _label_only(chunk.text):
            previous = merged[-1]
            text = tidy(previous.text + "\n\n" + chunk.text)
            merged[-1] = PackedChunk(
                previous.kind,
                text,
                token_count(text),
                previous.split,
                previous.part,
                previous.markers + chunk.markers,
            )
            continue
        previous = merged[-1]
        combined = token_count(previous.text + "\n\n" + chunk.text)
        if _can_merge(previous, chunk, combined):
            text = tidy(previous.text + "\n\n" + chunk.text)
            kind = classify(
                [Piece(previous.kind, previous.text, True), Piece(chunk.kind, chunk.text, True)],
                text,
            )
            merged[-1] = PackedChunk(
                kind,
                text,
                token_count(text),
                False,
                None,
                previous.markers + chunk.markers,
            )
            continue
        merged.append(chunk)
    return [
        chunk
        for chunk in merged
        if chunk.text.strip()
        and (len(chunk.text) >= 50 or chunk.kind in {"exercise", "definition"} or chunk.split)
    ]


def _label_only(text: str) -> bool:
    words = re.findall(r"[A-Za-z]+", text)
    labels = {"checkpoint", "exercise", "solution", "hint", "problems", "summary", "conceptual", "questions"}
    return bool(words) and all(word.lower() in labels for word in words)


_EXERCISE_LEAD = re.compile(
    r"^(?:chapter review|problems\b|for (?:the|each) following|"
    r"(?:find|solve|use|determine|graph|calculate|evaluate|prove|compute|sketch|approximate)\b)",
    re.IGNORECASE,
)


def _leads_exercises(text: str) -> bool:
    head = text.lstrip()
    if _EXERCISE_LEAD.match(head):
        return True
    return _opens_instructions(text)


def _join_chunks(previous: PackedChunk, chunk: PackedChunk, *, unsplit: bool) -> PackedChunk:
    text = tidy(previous.text + "\n\n" + chunk.text)
    kind = classify(
        [Piece(previous.kind, previous.text, True), Piece(chunk.kind, chunk.text, True)],
        text,
    )
    split = False if unsplit else previous.split or chunk.split
    part = None if unsplit else previous.part if previous.split else chunk.part
    return PackedChunk(kind, text, token_count(text), split, part, previous.markers + chunk.markers)


def _is_tiny(chunk: PackedChunk) -> bool:
    if chunk.kind == "definition" or chunk.tokens >= 40:
        return False
    if chunk.split and chunk.part != 0:
        return False
    return True


def _absorb_tiny(chunks: list[PackedChunk]) -> list[PackedChunk]:
    """Fold a chunk under 40 tokens into a neighbor. Drop a bare heading."""
    output: list[PackedChunk] = []
    pending: PackedChunk | None = None
    for chunk in chunks:
        if pending is not None:
            unsplit = bool(pending.split and pending.part == 0 and chunk.part == 1)
            forward = unsplit or not output or (
                chunk.kind == "exercise" and pending.kind != "exercise" and _leads_exercises(pending.text)
            )
            blocks_prose = pending.kind == "exercise" and bool(output) and output[-1].kind != "exercise"
            if forward:
                chunk = _join_chunks(pending, chunk, unsplit=unsplit)
            elif output and not blocks_prose:
                output[-1] = _join_chunks(output[-1], pending, unsplit=False)
            else:
                output.append(pending)
            pending = None
        if not chunk.text.strip() or _label_only(chunk.text):
            continue
        if _is_tiny(chunk):
            pending = chunk
            continue
        output.append(chunk)
    if pending is not None:
        blocks_prose = pending.kind == "exercise" and bool(output) and output[-1].kind != "exercise"
        if output and not blocks_prose:
            output[-1] = _join_chunks(output[-1], pending, unsplit=False)
        elif pending.text.strip() and not _label_only(pending.text):
            output.append(pending)
    return output


def _can_merge(previous: PackedChunk, chunk: PackedChunk, combined: int) -> bool:
    if previous.split or chunk.split:
        return False
    if previous.kind == "definition" or chunk.kind == "definition":
        return False
    if previous.kind == "exercise" and chunk.kind != "exercise":
        return False
    if chunk.kind == "exercise" and previous.kind != "exercise":
        return False
    if _opens_instructions(chunk.text):
        return False
    if len(chunk.text) < 50 and previous.kind == "exercise" and chunk.kind == "exercise":
        return True
    short_pair = previous.tokens < TARGET_MIN and chunk.tokens < TARGET_MIN
    tiny = len(chunk.text) < 50 or len(previous.text) < 50
    tail = chunk.tokens < 80 and combined <= TARGET_MAX
    return ((short_pair or tiny) and combined <= HARD_CAP) or tail


def _normalize_abbreviations(text: str) -> str:
    """Keep unit abbreviations and clause commas from looking like a missing link."""
    text = text.replace("\\text{in.}", "\\text{in}")
    text = re.sub(r"(?<=[\d$])\s+in\.(?![A-Za-z])", " inches", text)
    text = re.sub(r"(?<=\d)-in\.(?![A-Za-z])", "-inch", text)
    text = re.sub(r"(\$\s*)-in\.", r"\1-inch", text)
    text = text.replace("this in,", "this in")
    text = text.replace("in./", "in/")
    text = text.replace("oz/in.", "oz/in")
    text = text.replace("lb/in.", "lb/in")
    text = re.sub(r"\bin\.(\d)", r"in^\1", text)
    text = re.sub(r"\(([^()\n]*?)\s+in\.\)", r"(\1 in)", text)
    text = re.sub(r"\b([Ss]ee)\s*,", r"\1", text)
    text = text.replace("outside function in.", "outside function inward.")
    text = text.replace("from the outside in,", "from the outside inward,")
    text = text.replace("being pumped in.", "being pumped inward.")
    text = text.replace("it brings in.", "it earns.")
    text = text.replace("interested in.", "of interest.")
    text = text.replace("interested in,", "of interest,")
    text = text.replace("can move in.", "can move inside.")
    text = text.replace("to sleep in.", "to sleep inside.")
    text = text.replace("pushed in,", "pushed inward,")
    text = text.replace("they were in.", "they were inside.")
    return text


def _next_delim(text: str, delim: str, start: int) -> int:
    index = start
    while index < len(text):
        if text.startswith("\\$", index):
            index += 2
            continue
        if text.startswith(delim, index):
            return index
        index += 1
    return -1


def dollars_balanced(text: str) -> bool:
    """True when every $...$ and $$...$$ pair is closed. A backslash escapes a dollar."""
    index = 0
    while index < len(text):
        if text.startswith("\\$", index):
            index += 2
            continue
        if text.startswith("$$", index):
            close = _next_delim(text, "$$", index + 2)
            if close < 0:
                return False
            index = close + 2
            continue
        if text[index] == "$":
            close = _next_delim(text, "$", index + 1)
            if close < 0 or text.startswith("$$", close):
                return False
            index = close + 1
            continue
        index += 1
    return True
