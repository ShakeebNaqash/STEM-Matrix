"""Read an OpenStax collection and turn each section module into blocks.

A collection subcollection that contains modules is a chapter. A module is a
section. Chapter introductions stay, numbered as section 0, and are left out
of the 1-based count so public OpenStax URLs still match.
"""

from __future__ import annotations

import re
import unicodedata
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

from corpus.chunking import Piece
from corpus.mathml_latex import is_math, local_name, math_to_latex

_REFS: dict[str, str] = {}
_SECTION_TITLE = ""
_CONTAINERS = {"figure", "table", "equation", "example", "section"}
_FALLBACK = {
    "figure": "the figure below",
    "table": "the table below",
    "equation": "the equation above",
    "section": "the section below",
    "example": "the example below",
}

CNX = "http://cnx.rice.edu/cnxml"
COLLXML = "http://cnx.rice.edu/collxml"
MDML = "http://cnx.rice.edu/mdml"

DROP_TITLES = re.compile(
    r"^(preface|foreword|table of contents|index|answer key|answers|"
    r"answers to selected problems|solutions|solutions to selected problems|"
    r"odd-numbered answers)$",
    re.IGNORECASE,
)


@dataclass
class SectionSource:
    chapter_number: int
    chapter_title: str
    section_number: str
    section_title: str
    anchor_url: str
    pieces: list[Piece]


@dataclass
class DroppedModule:
    document: str
    title: str
    reason: str


def slugify(title: str) -> str:
    normalized = unicodedata.normalize("NFKD", title)
    ascii_title = "".join(char for char in normalized if not unicodedata.combining(char))
    ascii_title = ascii_title.replace("’", "").replace("‘", "").replace("'", "")
    ascii_title = ascii_title.lower()
    ascii_title = re.sub(r"[^a-z0-9]+", "-", ascii_title).strip("-")
    return ascii_title


def normalize_title(title: str) -> str:
    return (
        title.replace("’", "'")
        .replace("‘", "'")
        .replace("—", "-")
        .replace("–", "-")
        .strip()
    )


def read_book(
    repo: Path,
    collection_path: str,
    book_slug: str,
) -> tuple[list[SectionSource], list[DroppedModule]]:
    collection_file = repo / collection_path
    if not collection_file.is_file():
        raise FileNotFoundError(f"Collection file is missing: {collection_file}")
    root = ET.parse(collection_file).getroot()
    _require_license(root, collection_file)
    content = _child(root, "content")
    if content is None:
        raise ValueError(f"{collection_file} has no content")

    chapters, loose, dropped = _outline(content, repo)
    sections: list[SectionSource] = []
    if loose:
        appendix_number = (chapters[-1][0] + 1) if chapters else 1
        chapters.append((appendix_number, "Reference tables", loose))
    planned = _planned_sections(chapters)
    _build_refs(planned, repo)
    for chapter_number, chapter_title, document, section_number, title in planned:
        anchor = _anchor(book_slug, chapter_number, int(section_number.split(".")[-1]), title)
        module_path = repo / "modules" / document / "index.cnxml"
        if not module_path.is_file():
            raise FileNotFoundError(f"Module listed in the collection is missing: {module_path}")
        pieces = read_module(module_path, title)
        if not pieces:
            dropped.append(DroppedModule(document, title, "no body text"))
            continue
        sections.append(
            SectionSource(
                chapter_number=chapter_number,
                chapter_title=chapter_title,
                section_number=section_number,
                section_title=title,
                anchor_url=anchor,
                pieces=pieces,
            )
        )
    return sections, dropped


def _planned_sections(
    chapters: list[tuple[int, str, list[tuple[str, str]]]],
) -> list[tuple[int, str, str, str, str]]:
    planned: list[tuple[int, str, str, str, str]] = []
    for chapter_number, chapter_title, modules in chapters:
        numbered = 0
        for document, title in modules:
            if title.lower() == "introduction":
                section_index = 0
            else:
                numbered += 1
                section_index = numbered
            planned.append((chapter_number, chapter_title, document, f"{chapter_number}.{section_index}", title))
    return planned


def read_module(path: Path, section_title: str = "") -> list[Piece]:
    global _SECTION_TITLE
    _SECTION_TITLE = section_title
    root = ET.parse(path).getroot()
    pieces: list[Piece] = []
    abstract = _find_first(root, "abstract")
    if abstract is not None:
        text = _plain_block(abstract).strip()
        if text:
            pieces.append(Piece("prose", "Learning objectives\n\n" + text, False))
    content = _child(root, "content")
    if content is not None:
        pieces.extend(_blocks(content))
    glossary = _child(root, "glossary")
    if glossary is not None:
        pieces.extend(_blocks(glossary))
    return _coalesce_prose(pieces)


def _build_refs(
    planned: list[tuple[int, str, str, str, str]],
    repo: Path,
) -> None:
    """Number figures, tables, and equations the way the printed book does."""
    global _REFS
    _REFS = {}
    counters: dict[int, list[int]] = {}
    for chapter_number, _chapter_title, document, section_number, _title in planned:
        counts = counters.setdefault(chapter_number, [0, 0, 0, 0])
        path = repo / "modules" / document / "index.cnxml"
        root = ET.parse(path).getroot()
        parents = _parent_map(root)
        section_label = f"Section {section_number}"
        _REFS[document] = section_label
        for element in root.iter():
            name = local_name(element.tag)
            if name == "figure" and not _inside(element, "figure", parents):
                counts[0] += 1
                _stamp(element, f"Figure {chapter_number}.{counts[0]}")
            elif name == "table" and not _inside(element, "table", parents):
                counts[1] += 1
                _stamp(element, f"Table {chapter_number}.{counts[1]}")
            elif name == "equation" and not _inside(element, "equation", parents):
                if element.attrib.get("class") == "unnumbered":
                    _stamp(element, _FALLBACK["equation"])
                else:
                    counts[2] += 1
                    _stamp(element, f"Equation {chapter_number}.{counts[2]}")
            elif name == "example" and not _inside(element, "example", parents):
                counts[3] += 1
                _stamp(element, f"Example {chapter_number}.{counts[3]}")
        content = _child(root, "content")
        if content is not None:
            _stamp_default(content, section_label)
        glossary = _child(root, "glossary")
        if glossary is not None:
            _stamp_default(glossary, section_label)


def _parent_map(root: ET.Element) -> dict[ET.Element, ET.Element]:
    parents: dict[ET.Element, ET.Element] = {}
    for element in root.iter():
        for child in element:
            parents[child] = element
    return parents


def _inside(element: ET.Element, name: str, parents: dict[ET.Element, ET.Element]) -> bool:
    current = parents.get(element)
    while current is not None:
        if local_name(current.tag) == name:
            return True
        current = parents.get(current)
    return False


def _stamp(element: ET.Element, label: str) -> None:
    target_id = element.attrib.get("id")
    if target_id:
        _REFS[target_id] = label
    for child in element:
        if local_name(child.tag) in _CONTAINERS:
            continue
        _stamp(child, label)


def _stamp_default(element: ET.Element, label: str) -> None:
    target_id = element.attrib.get("id")
    if target_id and target_id not in _REFS:
        _REFS[target_id] = label
    for child in element:
        _stamp_default(child, label)


def _ref_label(element: ET.Element, kind: str) -> str:
    target_id = element.attrib.get("id", "")
    if target_id and target_id in _REFS:
        return _REFS[target_id]
    return _FALLBACK[kind]


def _outline(
    content: ET.Element,
    repo: Path,
) -> tuple[list[tuple[int, str, list[tuple[str, str]]]], list[tuple[str, str]], list[DroppedModule]]:
    chapters: list[tuple[int, str, list[tuple[str, str]]]] = []
    loose_before: list[tuple[str, str]] = []
    loose_after: list[tuple[str, str]] = []
    dropped: list[DroppedModule] = []
    seen_chapter = False

    for node in content:
        name = local_name(node.tag)
        if name == "module":
            document = node.attrib["document"]
            title = _module_title(repo, document)
            if _dropped_title(title):
                dropped.append(DroppedModule(document, title, "front or back matter"))
                continue
            bucket = loose_after if seen_chapter else loose_before
            bucket.append((document, title))
            continue
        if name != "subcollection":
            continue
        seen_chapter = True
        for number, title, modules in _chapters_under(node, repo, dropped):
            chapters.append((len(chapters) + number, title, modules))
    for document, title in loose_before:
        dropped.append(DroppedModule(document, title, "front matter outside the chapters"))
    return chapters, loose_after, dropped


def _chapters_under(
    node: ET.Element,
    repo: Path,
    dropped: list[DroppedModule],
) -> list[tuple[int, str, list[tuple[str, str]]]]:
    title = normalize_title(_element_title(node) or "Untitled")
    body = _child(node, "content")
    if body is None:
        return []
    modules: list[tuple[str, str]] = []
    nested: list[tuple[int, str, list[tuple[str, str]]]] = []
    for child in body:
        name = local_name(child.tag)
        if name == "module":
            document = child.attrib["document"]
            module_title = _module_title(repo, document)
            if _dropped_title(module_title):
                dropped.append(DroppedModule(document, module_title, "front or back matter"))
                continue
            modules.append((document, module_title))
        elif name == "subcollection":
            nested.extend(_chapters_under(child, repo, dropped))
    found: list[tuple[int, str, list[tuple[str, str]]]] = []
    if modules:
        found.append((1, title, modules))
    found.extend(nested)
    return found


def _dropped_title(title: str) -> bool:
    return DROP_TITLES.match(title.strip()) is not None


def _module_title(repo: Path, document: str) -> str:
    path = repo / "modules" / document / "index.cnxml"
    if not path.is_file():
        raise FileNotFoundError(f"Module listed in the collection is missing: {path}")
    root = ET.parse(path).getroot()
    for element in root.iter():
        if element.tag == f"{{{MDML}}}title" and (element.text or "").strip():
            return normalize_title(element.text or "")
    for element in root:
        if local_name(element.tag) == "title" and (element.text or "").strip():
            return normalize_title(element.text or "")
    raise ValueError(f"Module {document} has no title")


def _anchor(book_slug: str, chapter: int, section: int, title: str) -> str:
    if section == 0:
        page = f"{chapter}-introduction"
    else:
        page = f"{chapter}-{section}-{slugify(title)}"
    return f"https://openstax.org/books/{book_slug}/pages/{page}"


def _require_license(root: ET.Element, path: Path) -> None:
    for element in root.iter():
        if local_name(element.tag) != "license":
            continue
        url = element.attrib.get("url", "")
        name = "".join(element.itertext())
        combined = f"{url} {name}".lower()
        if "by-nc-sa/4.0" in combined or "by-nc-sa 4.0" in combined:
            return
        raise ValueError(f"{path} is not marked CC BY-NC-SA 4.0: {name}")
    raise ValueError(f"{path} has no license element")


def _blocks(element: ET.Element) -> list[Piece]:
    pieces: list[Piece] = []
    name = local_name(element.tag)
    if name in {"example"}:
        pieces.append(Piece("example", _example_text(element), True))
        return pieces
    if name in {"exercise"}:
        pieces.append(Piece("exercise", _labelled_block(element, "Exercise"), True))
        return pieces
    if name == "definition":
        pieces.append(Piece("definition", _definition(element), True))
        return pieces
    if name == "note" and _is_theorem(element):
        pieces.append(Piece("theorem", _labelled_block(element, "Theorem"), True))
        return pieces
    if name == "note" and element.attrib.get("class") == "checkpoint":
        pieces.append(Piece("exercise", _labelled_block(element, "Checkpoint"), True))
        return pieces
    if name == "note" and element.attrib.get("class") == "problem-solving":
        pieces.append(Piece("prose", _labelled_block(element, "Problem-solving strategy"), True))
        return pieces
    if name == "section" and element.attrib.get("class") == "section-exercises":
        return _exercise_section(element)
    if name == "section" and element.attrib.get("class") == "key-equations":
        return _key_equations(element)
    if name == "equation":
        latex = _display_equation(element)
        if latex:
            pieces.append(Piece("formula", latex, False))
        return pieces
    if name == "section":
        heading = _element_title(element)
        if heading:
            pieces.append(Piece("prose", heading, False, heading=True))
        for child in element:
            if local_name(child.tag) == "title":
                continue
            pieces.extend(_blocks(child))
        return pieces
    if name in {"para", "problem", "solution", "meaning", "caption", "item", "entry", "quote", "commentary"}:
        text = _plain_block(element).strip()
        if name == "solution" and text:
            text = "Solution\n\n" + text
        if text:
            pieces.append(Piece("prose", text, False))
        return pieces
    if name == "list":
        text = _list_text(element).strip()
        if text:
            pieces.append(Piece("prose", text, False))
        return pieces
    if name == "figure":
        caption = _child(element, "caption")
        text = " ".join(_plain_block(caption).split()) if caption is not None else ""
        label = _ref_label(element, "figure")
        if text:
            pieces.append(Piece("prose", f"{label}. {text}", False))
        elif label.startswith("Figure "):
            pieces.append(Piece("prose", label, False))
        return pieces
    if name == "table":
        body = _table_text(element).strip()
        title = _element_title(element)
        label = _ref_label(element, "table")
        head = f"{label}. {title}" if title else label
        text = head if not body else head + "\n\n" + body
        if text.strip():
            kind = "formula" if "$" in text else "prose"
            pieces.append(Piece(kind, text, kind == "formula"))
        return pieces
    if name == "media":
        alt = element.attrib.get("alt", "").strip()
        if not alt:
            image = _child(element, "image")
            if image is not None:
                alt = image.attrib.get("alt", "").strip()
        if alt:
            if alt.startswith("Figure "):
                alt = "The figure " + alt[len("Figure ") :]
            pieces.append(Piece("prose", alt, False))
        return pieces
    if name in {"image", "label", "title"}:
        return pieces
    for child in element:
        pieces.extend(_blocks(child))
    return pieces


def _is_theorem(element: ET.Element) -> bool:
    if element.attrib.get("class") == "theorem":
        return True
    title = _element_title(element) or ""
    lowered = title.lower()
    return lowered.startswith("theorem") or lowered.startswith("rule:")


def _definition(element: ET.Element) -> str:
    term = _child(element, "term")
    meaning = _child(element, "meaning")
    term_text = _plain_block(term).strip() if term is not None else ""
    meaning_text = _plain_block(meaning).strip() if meaning is not None else ""
    prefix = _SECTION_TITLE or "Definition"
    if term_text and meaning_text:
        return f"{prefix}. {term_text}: {meaning_text}"
    return f"{prefix}. {term_text or meaning_text}"


def _example_text(element: ET.Element) -> str:
    title = _nested_problem_title(element)
    body_nodes: list[ET.Element] = []
    for child in element:
        if local_name(child.tag) == "title":
            continue
        if local_name(child.tag) == "exercise":
            for grandchild in child:
                if local_name(grandchild.tag) == "title":
                    continue
                if local_name(grandchild.tag) == "problem":
                    body_nodes.extend(_without_title(grandchild))
                else:
                    body_nodes.append(grandchild)
        else:
            body_nodes.append(child)
    parts: list[str] = []
    for node in body_nodes:
        for piece in _blocks(node):
            if piece.text.strip():
                parts.append(piece.text.strip())
    number = _ref_label(element, "example")
    if number.startswith("Example "):
        heading = f"{number}\n\n{title}" if title else number
    else:
        heading = f"Example\n\n{title}" if title else "Example"
    return (heading + "\n\n" + "\n\n".join(parts)).strip()


def _nested_problem_title(element: ET.Element) -> str:
    direct = _element_title(element)
    if direct:
        return direct
    for child in element.iter():
        if local_name(child.tag) == "problem":
            title = _element_title(child)
            if title:
                return title
    return ""


def _without_title(element: ET.Element) -> list[ET.Element]:
    return [child for child in element if local_name(child.tag) != "title"]


def _labelled_block(element: ET.Element, label: str) -> str:
    title = _element_title(element)
    body_parts: list[str] = []
    for child in element:
        if local_name(child.tag) == "title":
            continue
        for piece in _blocks(child):
            if piece.text.strip():
                body_parts.append(piece.text.strip())
    body = "\n\n".join(body_parts).strip()
    heading = f"{label}: {title}" if title else label
    if title and (
        title.lower().startswith(label.lower())
        or title.lower().startswith("rule:")
        or title.lower().startswith("theorem")
    ):
        heading = title
    return (heading + "\n\n" + body).strip()


def _exercise_section(element: ET.Element) -> list[Piece]:
    pieces: list[Piece] = []
    intro: list[str] = []

    def flush_intro() -> None:
        text = "\n\n".join(part for part in intro if part).strip()
        intro.clear()
        if text:
            pieces.append(Piece("exercise", text, False, leads=True))

    for child in element:
        child_name = local_name(child.tag)
        if child_name == "title":
            continue
        if child_name == "exercise":
            flush_intro()
            pieces.append(Piece("exercise", _labelled_block(child, "Exercise"), True))
            continue
        if child_name == "note" and child.attrib.get("class") == "checkpoint":
            flush_intro()
            pieces.append(Piece("exercise", _labelled_block(child, "Checkpoint"), True))
            continue
        for piece in _blocks(child):
            if piece.kind == "exercise":
                flush_intro()
                pieces.append(piece)
            elif piece.text.strip():
                intro.append(piece.text.strip())
    flush_intro()
    return pieces


def _key_equations(element: ET.Element) -> list[Piece]:
    heading = _element_title(element) or "Key Equations"
    body: list[str] = []
    for child in element:
        if local_name(child.tag) == "title":
            continue
        for piece in _blocks(child):
            if piece.text.strip():
                body.append(piece.text.strip())
    text = heading if not body else heading + "\n\n" + "\n\n".join(body)
    return [Piece("formula", text.strip(), True)]


def _equation_latex(element: ET.Element) -> str:
    for child in element.iter():
        if is_math(child) and local_name(child.tag) == "math":
            return math_to_latex(child)
    return ""


def _equation_number(element: ET.Element) -> str:
    label = _REFS.get(element.attrib.get("id", ""), "")
    prefix = "Equation "
    if label.startswith(prefix):
        return label[len(prefix) :]
    return ""


def _display_equation(element: ET.Element) -> str:
    latex = _equation_latex(element).strip()
    if not latex:
        return ""
    number = _equation_number(element)
    if number and "\\tag{" not in latex:
        latex = f"{latex} \\tag{{{number}}}"
    return "$$\n" + latex + "\n$$"


def _phrase_words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower().replace("-", " "))


def _strip_repeated_on_phrase(label: str, tail: str) -> str:
    """Drop a trailing 'on <slug>' that repeats the link text."""
    marker = re.match(r"\s+on\s+", tail, re.IGNORECASE)
    if not marker:
        return tail
    label_words = _phrase_words(label)
    if not label_words:
        return tail
    rest = tail[marker.end() :]
    position = 0
    collected: list[str] = []
    word = re.compile(r"[A-Za-z]+(?:-[A-Za-z]+)*")
    while collected != label_words:
        found = word.match(rest, position)
        if not found:
            return tail
        bits = _phrase_words(found.group())
        if collected + bits != label_words[: len(collected) + len(bits)]:
            return tail
        collected.extend(bits)
        position = found.end()
        if collected == label_words:
            break
        gap = re.match(r"[-\s]+", rest[position:])
        if not gap:
            return tail
        position += gap.end()
    return tail[: marker.start()] + rest[position:]


def _module_link(element: ET.Element) -> tuple[str, str]:
    label = _link_label(element)
    tail = element.tail or ""
    if not element.attrib.get("document"):
        return label, tail
    split = re.search(r"\s+on\s+", label, re.IGNORECASE)
    if split and _phrase_words(label[: split.start()]) == _phrase_words(label[split.end() :]):
        label = label[: split.start()]
    return label, _strip_repeated_on_phrase(label, tail)


def _plain_block(element: ET.Element) -> str:
    parts: list[str] = []
    if element.text:
        parts.append(_escape_prose(element.text))
    for child in element:
        name = local_name(child.tag)
        if is_math(child) and name == "math":
            latex = math_to_latex(child).strip()
            if latex and latex not in {".", ",", ";", ":", "?", "!", "(", ")"}:
                parts.append(" $" + latex + "$ ")
            elif latex:
                parts.append(latex)
        elif name == "equation":
            latex = _display_equation(child)
            if latex:
                parts.append("\n\n" + latex + "\n\n")
        elif is_math(child):
            if name not in {"annotation", "annotation-xml"}:
                latex = math_to_latex(child).strip()
                if latex and latex not in {".", ",", ";", ":", "?", "!", "(", ")"}:
                    parts.append(" $" + latex + "$ ")
                elif latex:
                    parts.append(latex)
        elif name in {"link", "cnxn"}:
            label, tail = _module_link(child)
            if label:
                parts.append(label)
            if tail:
                parts.append(_escape_prose(tail))
            continue
        elif name == "table":
            table = _table_text(child).strip()
            if table:
                parts.append("\n" + table + "\n")
        elif name == "list":
            parts.append("\n" + _list_text(child) + "\n")
        elif name == "newline":
            parts.append("\n")
        elif name in {"media", "image", "label"}:
            pass
        else:
            parts.append(_plain_block(child))
        if child.tail:
            parts.append(_escape_prose(child.tail))
    return "".join(parts)


def _list_text(element: ET.Element) -> str:
    list_type = (element.attrib.get("list-type") or element.attrib.get("type") or "").lower()
    numbered = list_type in {"enumerated", "numbered", "ordered"}
    lines: list[str] = []
    item_number = 0
    for child in element:
        if local_name(child.tag) != "item":
            continue
        item_number += 1
        text = " ".join(_plain_block(child).split())
        if not text:
            continue
        marker = f"{item_number}." if numbered else "-"
        lines.append(f"{marker} {text}")
    return "\n".join(lines)


def _table_rows(element: ET.Element) -> list[ET.Element]:
    rows: list[ET.Element] = []
    for child in element:
        name = local_name(child.tag)
        if name == "row":
            rows.append(child)
        elif name in {"tgroup", "tbody", "thead", "tfoot"}:
            rows.extend(_table_rows(child))
    return rows


def _table_text(element: ET.Element) -> str:
    rows: list[str] = []
    for row in _table_rows(element):
        cells = []
        for entry in row:
            if local_name(entry.tag) != "entry":
                continue
            cell = " ".join(_plain_block(entry).split())
            if cell:
                cells.append(cell)
        if cells:
            rows.append(" | ".join(cells))
    return "\n".join(rows)


def _escape_prose(text: str) -> str:
    return (
        text.replace("$", "\\$")
        .replace("\u00a0", " ")
        .replace("\u2212", "-")
        .replace("\u2061", "")
        .replace("\u2062", "")
        .replace("\u2063", "")
        .replace("\u2064", "")
    )


def _link_label(element: ET.Element) -> str:
    own = _inline_text(element).strip(" .")
    if own:
        return own
    target = element.attrib.get("target-id") or element.attrib.get("target") or ""
    document = element.attrib.get("document") or ""
    if target and target in _REFS:
        return _REFS[target]
    if document and document in _REFS:
        return _REFS[document]
    return _FALLBACK["section"]


def _inline_text(element: ET.Element) -> str:
    parts: list[str] = []
    if element.text:
        parts.append(_escape_prose(element.text))
    for child in element:
        name = local_name(child.tag)
        if is_math(child) and name == "math":
            latex = math_to_latex(child).strip()
            if latex:
                parts.append("$" + latex + "$")
        elif name not in {"link", "cnxn"}:
            parts.append(_plain_block(child))
        if child.tail:
            parts.append(_escape_prose(child.tail))
    return " ".join("".join(parts).split())


def _element_title(element: ET.Element) -> str:
    for child in element:
        if local_name(child.tag) == "title":
            return normalize_title(" ".join(_plain_block(child).split()))
    return ""


def _child(element: ET.Element, name: str) -> ET.Element | None:
    for child in element:
        if local_name(child.tag) == name:
            return child
    return None


def _find_first(element: ET.Element, name: str) -> ET.Element | None:
    for child in element.iter():
        if local_name(child.tag) == name:
            return child
    return None


def _coalesce_prose(pieces: list[Piece]) -> list[Piece]:
    merged: list[Piece] = []
    index = 0
    while index < len(pieces):
        piece = pieces[index]
        text = piece.text.strip()
        if not text:
            index += 1
            continue
        if piece.heading and index + 1 < len(pieces):
            nxt = pieces[index + 1]
            nxt_text = nxt.text.strip()
            if nxt.kind == "prose" and not nxt.atomic and not nxt.heading and nxt_text:
                merged.append(Piece("prose", text + "\n\n" + nxt_text, False))
                index += 2
                continue
        if (
            merged
            and piece.kind == "prose"
            and not piece.atomic
            and not piece.heading
            and merged[-1].kind == "prose"
            and not merged[-1].atomic
            and not merged[-1].heading
        ):
            merged[-1] = Piece("prose", merged[-1].text + "\n\n" + text, False)
        else:
            merged.append(Piece(piece.kind, text, piece.atomic, leads=piece.leads, heading=piece.heading))
        index += 1
    return merged
