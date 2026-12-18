"""Hybrid retrieval: BM25 + TF-IDF cosine, merged with Reciprocal Rank Fusion."""
from __future__ import annotations
import json, math, os, re
from collections import Counter
from pathlib import Path
from . import seed

STOP = set("a an the of to in on for and or is are was be by with as at from that this it its what how do does "
           "state explain define formula tell me about give s t i me my we our us".split())
# Words that describe the *kind* of answer wanted, not the topic. Dropping them
# from a definition question stops "explain ... with an example" from pulling
# worked-example pages instead of the definition.
INTENT = {"example", "explain", "explanation", "define", "definition", "describe", "description", "state",
          "formula", "meaning", "show", "give", "tell", "work", "worked", "step", "simple", "detail", "details",
          "you", "find", "determine", "compute"}  # last three: "how do you find ..."
DEFINITIONAL = re.compile(r"\b(what(?:'s| is| are)|define|definition|explain|describe|state|meaning of|formula for|"
                          r"how (?:do|does|can)|why)\b", re.I)
# A direct "what is X / define X" question must be answered by X itself.
WHAT_IS = re.compile(r"\b(what(?:'s| is| are)|define|definition|meaning of)\b", re.I)
# Pages that look like front matter, indexes, or exercise sets are never a good
# answer to a "what is ..." question.
LOW_VALUE = re.compile(r"\b(contents|preface|glossary|key terms|key equations|key concepts|chapter review|"
                       r"review exercises|answer key|table of (?:integrals|derivatives|contents)|in the following exercises)\b", re.I)
# Whole reference pages ("Key Concepts", "Summary", ...) repeat definitions out
# of context and score well on BM25, but they are not the textbook explanation.
REFERENCE_SECTION = re.compile(
    r"^(?:(?:chapter|unit)\s*\d+\s+)?(?:key terms|key equations|key concepts|summary|review exercises|"
    r"answer key|preface|index)$", re.I)
TOC_LINE = re.compile(r"\b(?:chapter|unit|section)\s+\d+\b", re.I)
NUMBERED = re.compile(r"^\s*(\d+(?:\.\d+)*)\s+(\S[^\n]{0,70})$", re.M)
# Lines that are captions, worked examples, exercise items or lists, not section titles.
NOT_A_HEADING = re.compile(r"^(figure|table|example|solution|checkpoint|proof|note|step|answer|learning objectives|"
                           r"objectives|definition|theorem|corollary|lemma|strategy|introduction|chapter|unit|contents|preface|"
                           r"media|video|access for free at|check your understanding|"
                           r"given|for|find|show|evaluate|calculate|consider|suppose|determine|use|verify|explain)\b"
                           r"|^\d+\s*\.\s", re.I)
# Heading words that say nothing about which topic a section covers.
SUBTYPE = ("one-sided", "infinite", "precise", "epsilon", "ε", "vertical asymptote", "continuity",
           "at infinity", "induced", "calculating", "properties")
CONNECTOR = {"of", "the", "and", "for", "to", "in", "a", "an", "on", "with", "or", "as", "at", "by",
             "from", "its", "into", "via", "vs"}
# Words that narrow a title without naming a different topic: "The Derivative of
# a Function at a Point" still introduces the derivative. Stored stemmed.
GENERIC_TITLE = set("function point line value number equation curve graph surface system particle "
                    "variable variabl interval".split())
SENT_SPLIT = re.compile(r"(?<=[.!?])\s+")
# Inline and display LaTeX. Punctuation inside $...$ (a decimal point, a
# period ending an equation) is not the end of the sentence.
MATH_SPAN = re.compile(r"\$\$.*?\$\$|\$[^$\n]*\$", re.S)
DEF_CUE = re.compile(r"\b(definition|defining|is defined|defined as|defined by|we say that|is called|known as|define[sd]?|"
                     r"for every|such that|if and only if)\b", re.I)
DEF_STRONG = re.compile(r"\b(is defined as|is defined by|is defined|defined as|the following definition|we define|"
                        r"define[sd]? the|is called|called the|known as|refers to|as being|means that|we say that|"
                        r"is a (?:device|measure|quantity|number|function|rate|ratio|relationship|property|law|principle|"
                        r"method|process|state function|type of|form of))\b", re.I)
EXAMPLE_MARK = re.compile(r"\b(for example|let’s|let's|let us|suppose|consider|figure\s+\d|shown in|we can see|"
                          r"in this section|the following example|example\s+\d)\b", re.I)
HISTORY = re.compile(r"\b(?:1[5-9]\d{2}|20\d{2})\b|\b(?:was the first|were performed|is named in honor|"
                     r"discovered)\b", re.I)
# A sentence that immediately follows a topic heading or a box label and
# states something (rather than asking a question, giving an exercise or
# starting an example) is the best candidate for the explanation.
DECLARATIVE = re.compile(r"\b(is|are|was|were|be|means|consists|refers|occurs|flows|drives|oppos\w*|obeys|"
                         r"equals|represents|gives|defines|describes|induces|proportional|states|exists|"
                         r"known|depends|determines|expresses|calculates)\b", re.I)
SKIP_FOCUS = re.compile(r"^(?:as we (?:showed|saw|discussed|mentioned)|in this section|we can estimate|"
                        r"the first\b|or suppose\b|suppose\b|consider\b|for example\b)", re.I)
EQ_LEAD = re.compile(r"(?:\bas follows|\bgiven by|\bfollowing (?:definition|equation)|\bas|\bof the form|\bthen|"
                     r"\bwe (?:have|obtain|get|find|write)|\bgives?\b|\byields?\b|\bequals?\b|\bbecomes?\b|"
                     r"\bexists|\bis|\bare|:)\s*[:.]?\s*$", re.I)
SENT_NOISE = re.compile(r"^\s*(?:example\s+\d|solution\b|figure\s+\d|table\s+\d|checkpoint\b|step\s+\d|"
                        r"check your understanding|learning objectives|by the end of this section|"
                        r"media\b|access for free at|•|\d+\s*\.)", re.I)
SUBJECT_HINTS = {"calculus", "integral", "integrate", "derivative", "differentiate", "antiderivative", "matrix", "eigenvalue",
                 "eigenvector", "vector", "scalar", "determinant", "limit", "function", "relation", "equation", "polynomial",
                 "probability", "statistics", "logarithm", "exponential", "sine", "cosine", "tangent", "asymptote",
                 "force", "mass", "acceleration", "velocity", "speed", "momentum", "energy", "work", "power",
                 "kinetic", "potential", "torque", "friction", "rotation", "angular", "oscillation", "harmonic",
                 "charge", "electric", "magnetic", "flux", "emf", "induction", "field", "circuit", "current", "voltage",
                 "resistance", "capacitance", "capacitor", "resistor", "dielectric", "solenoid", "wave", "frequency",
                 "wavelength", "amplitude", "photon", "optics", "lens", "mirror", "refraction", "reflection",
                 "interference", "diffraction", "thermodynamics", "entropy", "enthalpy", "heat", "temperature",
                 "pressure", "gas", "relativity", "quantum", "atom", "electron", "proton", "neutron", "nucleus",
                 "radioactive", "decay", "buoyancy", "density", "fluid", "viscosity", "radiation", "spectrum",
                 "newton", "faraday", "lenz", "ohm", "coulomb", "gauss", "ampere", "maxwell", "law", "theorem"}


def tokens(text: str) -> list[str]:
    # The enriched corpus carries LaTeX (\frac, \lim, ...). Command names are
    # not words: drop them but keep their arguments, which are prose or symbols.
    text = re.sub(r"\\[a-zA-Z]+", " ", text)
    out = []
    for w in re.findall(r"[a-z0-9]+", text.lower()):
        if w in STOP:
            continue
        # "Integration" and "integral" are the same topic word; without this
        # the question "What is integration?" only matches formula boxes that
        # happen to use the word "integration".
        if w in {"integration", "integrate", "integrates", "integrated", "integrating",
                 "integral", "integrals"}:
            w = "integral"
        else:
            for suf in ("ing", "es", "s"):
                if len(w) > 4 and w.endswith(suf):
                    w = w[: -len(suf)]; break
        out.append(w)
    return out


def core_terms(text: str) -> list[str]:
    """Topic words of a query, with answer-shape words such as "explain" removed."""
    return [t for t in tokens(text) if t not in INTENT]


# Stored in stemmed form because headings are compared against `tokens()` output.
FILLER = set(tokens("review introduction defining definition description definite indefinite basic basics overview "
                    "summary applications intuitive formal and or of the a an to in for with as at by on its"))


def title_like(line: str) -> bool:
    """True for a line that reads like a section title, not a sentence fragment.

    Section titles are short and capitalised ("Intuitive Definition of a
    Limit"); prose picked up mid-paragraph ("The limit has the form") is not.
    """
    words = line.split()
    if not words or len(words) > 10:
        return False
    if line[-1] in ",;:":
        return False
    if words[-1].lower().strip(".,;:'\"") in CONNECTOR:
        return False
    for word in words:
        bare = word.strip("()[].,;:!?\"'“”’")
        if not bare or bare.lower() in CONNECTOR:
            continue
        if not (bare[0].isupper() or bare[0].isdigit()):
            return False
    return True


def heading(text: str) -> tuple[str, int]:
    """The section heading a chunk starts with or begins under, plus its offset.

    Textbook pages break mid-section, so a definition chunk either starts on a
    short title line ("Intuitive Definition of a Limit") or reaches a numbered
    heading a few hundred characters in ("5.4 Electric Field"). Key Terms and
    other reference pages start mid-sentence, so they get no heading at all.
    """
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if lines:
        first = " ".join(lines[0].split())
        if len(first) <= 90 and not NOT_A_HEADING.match(first) and title_like(first):
            return first, 0
    # Skip numbered exercise lines ("143 . If f is ...") that come before the
    # real heading ("5.3 The Fundamental Theorem of Calculus").
    for m in NUMBERED.finditer(text[:600]):
        if not NOT_A_HEADING.match(m.group(2)) and title_like(m.group(2)):
            return f"{m.group(1)} {m.group(2)}".strip(), m.start()
    # Unnumbered titles start a few lines in when a page opens with a figure
    # caption or an exercise ("The Derivative of a Function at a Point").
    pos = 0
    for raw in lines[:14]:
        idx = text.find(raw, pos)
        if idx < 0 or idx > 600:
            continue
        pos = idx + len(raw)
        if len(raw) <= 90 and re.search(r"[A-Za-z]", raw) and not NOT_A_HEADING.match(raw) and title_like(raw):
            return raw, idx
    return "", -1


def passage_heading(passage: dict) -> tuple[str, int]:
    """Section title from the text, or the stored section for seed passages."""
    head, offset = heading(passage["text"])
    if head:
        return head, offset
    section = (passage.get("section") or "").strip()
    if section and not re.match(r"(?:page|chapter|unit|section)\b", section, re.I):
        return section, 0
    return "", -1


def table_like(text: str) -> bool:
    """True for table cells, figure captions and other stacked short lines."""
    lines = [ln.strip() for ln in text[:700].splitlines() if ln.strip()]
    if len(lines) < 4:
        return False
    short = sum(1 for ln in lines if len(ln.split()) <= 4)
    return short / len(lines) >= 0.6


def low_value(text: str) -> bool:
    """Front matter, chapter contents and reference lists are never a good answer."""
    if LOW_VALUE.search(text[:400]):
        return True
    # Review pages repeat every key phrase of the chapter, which makes them
    # score well on BM25 while saying nothing in prose.
    if re.search(r"\b(chapter review|key terms|key equations|key concepts|review exercises)\b", text, re.I):
        return True
    if text.count("•") >= 4 and len(re.findall(r"\bsee\b", text, re.I)) >= 2:
        return True
    if len(TOC_LINE.findall(text[:600])) >= 3:
        return True
    # A chapter opener that lists "8.1 ... 8.2 ... 8.3 ..." is a contents page.
    # Learning objectives ("1.1.1 Use ...") are numbered too, but they are
    # sentences, not titles, so they do not count.
    sections = [m for m in NUMBERED.finditer(text[:600]) if title_like(m.group(2))]
    return len(sections) >= 3


def sentences(text: str) -> list[str]:
    """Split a passage into sentences, discarding fragments cut by chunking."""
    # A box label ("Definition", "Theorem") belongs to the text below it.
    text = re.sub(r"\b(Definition|Theorem|Lemma|Corollary|Proof|Solution|Example|Strategy)\s*\n\s*",
                  r"\1 ", text)
    # PDF lines break at bullets and math. A bullet always starts a new
    # sentence and the text after the last bullet is new too; other newlines
    # are mid-sentence page breaks ("... discoverer, Heinrich" | "Lenz").
    text = re.sub(r"\s*\n\s*(?=•)", ". ", text)
    text = re.sub(r"(•[^\n]*)\n\s*(?=[A-Z])", r"\1. ", text)
    out = []
    # Web-derived chunks separate paragraphs, headings and display equations
    # with blank lines. Treat those as hard sentence boundaries, then split
    # each block on punctuation that is outside math.
    for block in re.split(r"\n\s*\n", text):
        block = re.sub(r"\s*\n\s*", " ", block).strip()
        if not block:
            continue
        masked = MATH_SPAN.sub(lambda m: "\0" * len(m.group(0)), block)
        cut = 0
        for match in SENT_SPLIT.finditer(masked):
            s = " ".join(block[cut:match.start()].split())
            if s:
                out.append(s)
            cut = match.end()
        s = " ".join(block[cut:].split())
        if s:
            out.append(s)
    # A chunk that stops mid-sentence leaves a final fragment: drop it so it is
    # never shown as a "definition" or quoted as textbook support.
    if out and out[-1][-1] not in ".!?\"'”’:)$":
        out.pop()
    return out


def fragment(sentence: str) -> bool:
    """True for a sentence that starts with a word broken off by chunking."""
    return bool(re.match(r"^[a-z]", sentence))


def term_pat(term: str) -> str:
    """Match a term and its plural/possessive, not unrelated longer words.

    "Ohmic material" is not a definition of Ohm's law, so the term may not
    grow into an arbitrary suffix (the old ``\\w*`` matched "ohm" -> "ohmic").
    """
    return re.escape(term) + r"(?:e?s|['’]s)?\b"


def defines_sentence(sentence: str, core: list[str]) -> bool:
    """True when this sentence defines one of the core terms.

    The term has to be the thing being defined: the subject of a copula
    ("A capacitor is a device ...", "Entropy, like internal energy, is a state
    function") or the name introduced by a cue ("... called the electric
    field"). A sentence that merely uses the word ("the area vector ... is
    defined to point") does not define it.
    """
    if fragment(sentence):
        return False
    low = sentence.lower()
    # A sentence about a "field" in general does not define the "electric
    # field"; require every topic word to appear when the question names a
    # compound concept.
    terms = list(dict.fromkeys(core))
    if not all(re.search(rf"\b{term_pat(t)}", low) for t in terms):
        return False
    for term in core:
        t = term_pat(term)
        if re.search(rf"^(?:definition\s+)?(?:a|an|the)?\s*{t}[^.;:()]{{0,24}}\s+(?:is|are)\s+(?:a|an|the)\b", low):
            return True
        if re.search(rf"^(?:definition\s+)?(?:a|an|the)?\s*{t}\s+consists of\b", low):
            return True
        if re.search(rf"\bthe concept of (?:a |an |the )?{t}\b", low):
            return True
        if re.search(rf"\b(?:called|known as|defined as|defined to be|we call|we define|define[sd]?)\s+"
                     rf"(?:a |an |the )?{t}", low):
            return True
        if re.search(rf"\b{t}\s+(?:is|are)\s+defined\s+(?:as|to be)\b", low):
            return True
    return False


def defines(text: str, core: list[str], strict: bool = False) -> bool:
    """True when the passage states a definition of the core term(s).

    The cue has to sit next to the term: "a quantity, called the electric
    field" defines the field, while "this allows us to define the grad"
    somewhere else on the page does not. In strict mode every term has to
    appear, so "... Coulomb's law is called ..." does not pass for Newton's
    second law.
    """
    parts = sentences(text)
    for index, sentence in enumerate(parts):
        if fragment(sentence):
            continue
        # A box label naming the term ("Lenz's Law") introduces the statement
        # in the next sentence, even when that sentence does not repeat the name.
        if len(sentence.split()) <= 8 and title_like(sentence.rstrip(".")) and heading_matches(sentence, core):
            nxt = parts[index + 1] if index + 1 < len(parts) else ""
            if nxt and not fragment(nxt) and not nxt.rstrip().endswith("?") and not SENT_NOISE.match(nxt):
                return True
        low = sentence.lower()
        # In strict mode the cue must sit right next to the term: "the area
        # vector of a part of a closed surface is defined" describes an area
        # vector, it does not define a vector.
        span = 30 if strict else 70
        for cue in DEF_CUE.finditer(low):
            window = low[max(0, cue.start() - span): cue.end() + span]
            found = [t for t in core if re.search(rf"\b{re.escape(t)}", window)]
            if found and (not strict or len(found) == len(core)):
                return True
        # "A capacitor is a device used to store charge" / "Entropy is a
        # measure of disorder": a term followed by a copula plus article.
        if strict:
            if all(re.search(rf"\b{term_pat(t)}\s+(?:is|are)\s+(?:a|an|the)\b", low) for t in core):
                return True
        else:
            for term in core:
                if re.search(rf"\b{term_pat(term)}\s+(?:is|are)\s+(?:a|an|the)\b", low):
                    return True
    return False


def heading_matches(heading_text: str, core: list[str]) -> bool:
    """True when every topic word of the query is named by the heading."""
    words = tokens(heading_text)
    return bool(core) and all(
        any(w.startswith(t[:6]) or t.startswith(w[:6]) for w in words) for t in core)


def merge_math_units(sents: list[str]) -> list[str]:
    """Keep a lead-in and the display equation it introduces together.

    Turning "Symbolically, ... as" and the following ``$$...$$`` into one unit
    keeps the equation with its sentence instead of scoring it as a short,
    standalone fragment.
    """
    units: list[str] = []
    i = 0
    while i < len(sents):
        s = sents[i]
        if i + 1 < len(sents) and sents[i + 1].lstrip().startswith("$$") and EQ_LEAD.search(s[-120:]):
            units.append(s + " " + sents[i + 1])
            i += 2
            continue
        units.append(s)
        i += 1
    return units


def declarative_sentence(sentence: str) -> bool:
    if (fragment(sentence) or SENT_NOISE.match(sentence) or EXAMPLE_MARK.search(sentence)
            or sentence.rstrip().endswith("?") or len(sentence.split()) < 5):
        return False
    if len(sentence.split()) <= 8 and title_like(sentence.rstrip(".")):
        return False
    return bool(DECLARATIVE.search(sentence))


def topic_bonus(passage: dict, core: list[str], query: str, text: str | None = None) -> float:
    """Reward the section that introduces the concept the question asks about.

    A heading that is *just* the topic ("5.4 Electric Field") is the section
    that introduces it, so it outranks sections about a neighbouring concept
    ("6.1 Electric Flux", "Voltage and Electric Field"). The heading has to
    carry every topic word: "Second Law of Thermodynamics" is not Newton's.
    """
    own, own_offset = heading(passage["text"])
    section = (passage.get("section") or "").strip()
    section = section if section and not re.match(r"(?:page|chapter|unit|section)\b", section, re.I) else ""
    own_other = False
    if own and heading_matches(own, core):
        head, offset, inherited = own, own_offset, False
    elif section and heading_matches(section, core):
        # The chunk may start under a subheading ("Defining a Field") that
        # does not name the topic; the containing section still introduces it,
        # but the subheading is a weaker signal than prose continuing the
        # section without an unrelated title.
        head, offset, inherited = section, 0, True
        own_other = bool(own)
    elif own:
        head, offset, inherited = own, own_offset, False
    else:
        head, offset = heading(text or passage["text"])
        inherited = True
    if not head:
        return 0.0
    lower = head.lower()
    if not all(re.search(rf"\b{re.escape(t)}", lower) for t in core):
        return 0.0
    words = tokens(re.sub(r"^\s*\d+(?:\.\d+)*\s*", "", lower))
    extra = set(words) - FILLER - set(core)
    # "Capacitance" is not a different topic from "capacitor".
    extra = {w for w in extra if not any(w[:6] == t[:6] for t in core)}
    if not extra or extra <= GENERIC_TITLE or any(s in query for s in SUBTYPE):
        bonus = 20.0
    else:
        bonus = 10.0
        # "one-sided", "induced", "charging" ... build on the asked-for concept
        # rather than introducing it.
        first = next((w for w in lower.split() if w[0].isalpha()), "")
        if any(s in lower for s in SUBTYPE) or first.endswith("ing"):
            bonus = 3.0
    if inherited:
        bonus *= 0.7
    if own_other:
        bonus *= 0.5
    if offset > 0:
        bonus *= max(0.7, 1.0 - offset / 1000)
    return bonus


def _overlap(a: str, b: str, limit: int = 2000) -> int:
    """Length of the shared text at the end of `a` and the start of `b`."""
    maxk = min(limit, len(a), len(b))
    if maxk < 40:
        return 0
    anchor = b[:40]
    pos = a.rfind(anchor, len(a) - maxk)
    while pos != -1:
        k = len(a) - pos
        if k <= len(b) and a[pos:] == b[:k]:
            return k
        pos = a.rfind(anchor, len(a) - maxk, pos)
    return 0


class Corpus:
    def __init__(self):
        self.books: dict[str, dict] = {}
        self.passages: list[dict] = []
        path = os.getenv("STEMMATRIX_CHUNKS", "")
        if path and Path(path).exists():
            self._load_chunks(Path(path))
        if not self.passages:
            self.books = dict(seed.BOOKS)
            self.passages = [dict(p) for p in seed.P]
            self.origin = "seed"
        else:
            self.origin = path
        self.by_id = {p["chunk_id"]: p for p in self.passages}
        self._link_chunks()
        self._index()

    def _link_chunks(self):
        """Link the overlapping chunks of a page so reads can cross boundaries.

        The corpus was cut every ~1,100 characters with ~150 characters of
        overlap, which often splits a definition in half ("...called the el" |
        "ectric field"). Remembering the neighbour and the overlap lets
        `context()` restore the full sentence.
        """
        for a, b in zip(self.passages, self.passages[1:]):
            if a["book_id"] != b["book_id"]:
                continue
            # Chunks normally overlap within a page. Across a page break it is
            # still a continuation unless the new page starts a fresh section
            # (a heading at offset 0); a heading picked up mid-chunk means the
            # page opened mid-sentence.
            if a["page"] != b["page"] and heading(b["text"])[1] == 0:
                continue
            k = _overlap(a["text"], b["text"])
            if k == 0:
                continue
            a["next"], b["prev"] = b["chunk_id"], a["chunk_id"]
            a["next_overlap"] = b["prev_overlap"] = k

    def context(self, p: dict) -> str:
        """The passage text with adjacent chunks stitched back on."""
        if p.get("_ctx"):
            return p["_ctx"]
        text = p["text"]
        prev = self.by_id.get(p.get("prev", ""))
        if prev:
            first = sentences(text)
            if first and fragment(first[0]):
                k = p.get("prev_overlap", 0)
                text = prev["text"] + ("" if k else " ") + text[k:]
        # A definition can continue across two chunk boundaries (a page of
        # prose, then the next page), so follow the continuation chain a
        # little way instead of stopping after one chunk.
        cur = p
        for _ in range(2):
            nxt = self.by_id.get(cur.get("next", ""))
            if not nxt:
                break
            k = cur.get("next_overlap", 0)
            text += ("" if k else " ") + nxt["text"][k:]
            cur = nxt
            if len(text) > 4000:
                break
        p["_ctx"] = text
        return text

    def _load_chunks(self, path: Path):
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            c = json.loads(line)
            if c.get("in_retrieval_index") is False:
                continue
            bid = c["book_id"]
            subj = "Physics" if c.get("subject") == "physics" else "Engineering mathematics"
            self.books.setdefault(bid, {"title": c.get("title") or bid, "short_title": c.get("short_title") or c.get("title") or bid, "subject": subj})
            section = c.get("section")
            if not section:
                number = str(c.get("section_number") or "").strip()
                title = str(c.get("section_title") or "").strip()
                section = f"{number} {title}".strip() if (number or title) else f"Page {c.get('page') or '?'}"
            self.passages.append(dict(chunk_id=c["chunk_id"], book_id=bid,
                                      chapter=c.get("chapter") or c.get("chapter_title") or "Textbook",
                                      section=section, page=c.get("page"), text=c["text"]))

    def _index(self):
        self.docs = [tokens(p["text"] + " " + p["section"] + " " + p["chapter"]) for p in self.passages]
        self.N = len(self.docs)
        self.avg = sum(len(d) for d in self.docs) / max(1, self.N)
        df = Counter(t for d in self.docs for t in set(d))
        self.idf = {t: math.log(1 + (self.N - n + 0.5) / (n + 0.5)) for t, n in df.items()}
        self.tf = [Counter(d) for d in self.docs]
        self.norm = [math.sqrt(sum((c * self.idf[t]) ** 2 for t, c in tf.items())) or 1.0 for tf in self.tf]

    def bm25(self, q: list[str], k1=1.5, b=0.75) -> list[float]:
        scores = []
        for tf, d in zip(self.tf, self.docs):
            s = 0.0
            for t in q:
                if t in tf:
                    s += self.idf[t] * tf[t] * (k1 + 1) / (tf[t] + k1 * (1 - b + b * len(d) / self.avg))
            scores.append(s)
        return scores

    def cosine(self, q: list[str]) -> list[float]:
        qtf = Counter(q)
        qn = math.sqrt(sum((c * self.idf.get(t, 0)) ** 2 for t, c in qtf.items())) or 1.0
        return [sum(c * self.idf.get(t, 0) * tf.get(t, 0) * self.idf.get(t, 0) for t, c in qtf.items()) / (qn * n)
                for tf, n in zip(self.tf, self.norm)]

    def search(self, query: str, k: int = 3, book_id: str | None = None, subject: str | None = None) -> list[dict]:
        q = tokens(query)
        if not q:
            return []
        core = core_terms(query)
        definitional = bool(DEFINITIONAL.search(query))
        # "What is a limit? Explain with an example" is about the limit, not
        # about examples: rank on the topic words so examples do not take over.
        terms = core if (definitional and core) else q
        bm, cs = self.bm25(terms), self.cosine(terms)
        def ranks(scores):
            order = sorted(range(self.N), key=lambda i: -scores[i])
            return {i: r for r, i in enumerate(order)}
        hits = []
        for i, p in enumerate(self.passages):
            if book_id and p["book_id"] != book_id:
                continue
            if subject and self.books[p["book_id"]]["subject"] != subject:
                continue
            if bm[i] <= 0 and cs[i] <= 0:
                continue
            score = bm[i] + 1.2 * cs[i]
            if low_value(p["text"]) or REFERENCE_SECTION.match((p.get("section") or "").strip()):
                score -= 12.0
            if definitional and core:
                ctx = self.context(p)
                score += topic_bonus(p, core, query.lower(), ctx)
                if defines(p["text"], core):
                    score += 3.0
                # Section openers spend their first lines on Learning
                # Objectives, so they are intros, not the definition itself.
                opener = "learning objectives" in p["text"][:280].lower()
                if opener:
                    score -= 6.0
                    # A section opener with Learning Objectives is usually an
                    # overview; when it does not define the topic either, the
                    # actual explanation is in a later chunk.
                    if not defines(p["text"], core):
                        score -= 6.0
                # An exercise set headed like the topic is still not the
                # explanation the question asked for.
                if p["text"].count("?") >= 5:
                    score -= 8.0
                # Review pages repeat section titles above "Key Concepts" bullet
                # lists; a page-break section opens with Learning Objectives.
                _, off = heading(p["text"])
                after = p["text"][off:off + 300] if off > 0 else ""
                if after.count("•") >= 2 and "learning objectives" not in after[:120].lower():
                    score -= 10.0
            hits.append({**p, "bm25": bm[i], "cosine": cs[i], "score": score})
        hits.sort(key=lambda h: (-h["score"], -h["bm25"]))
        return hits[:k]

    def confident(self, hit: dict, min_bm25: float = 1.5, query: str = "") -> bool:
        if hit["bm25"] < min_bm25:
            return False
        # A "what is X" question is only really answered when the hit is about
        # X: a section headed X or a sentence that defines X. Otherwise the
        # books do not cover it and the model should answer unsourced.
        if query and WHAT_IS.search(query) and core_terms(query):
            core = core_terms(query)
            text = self.context(hit)
            own = tokens(passage_heading(hit)[0])
            if own and all(any(w.startswith(t[:6]) or t.startswith(w[:6]) for w in own) for t in core):
                return True
            return any(defines_sentence(s, core) for s in sentences(text))
        return True

    def citation(self, p: dict) -> dict:
        return {"book": self.books[p["book_id"]]["title"], "chapter": p["chapter"], "section": p["section"],
                "page": p["page"], "chunk_id": p["chunk_id"]}

    def source(self, chunk_id: str) -> dict | None:
        p = self.by_id.get(chunk_id)
        if not p:
            return None
        b = self.books[p["book_id"]]
        return {"chunk_id": chunk_id, "book": b["title"], "book_id": p["book_id"], "subject": b["subject"],
                "chapter": p["chapter"], "section": p["section"], "page": p["page"], "text": p["text"]}

    def book_list(self) -> list[dict]:
        out = []
        for bid, b in self.books.items():
            chapters, seen = [], set()
            for p in self.passages:
                if p["book_id"] == bid and p["chapter"] not in seen:
                    seen.add(p["chapter"])
                    chapters.append({"id": re.sub(r"[^a-z0-9]+", "-", p["chapter"].lower()).strip("-"), "title": p["chapter"]})
            out.append({"id": bid, "title": b["title"], "short_title": b["short_title"], "subject": b["subject"], "chapters": chapters})
        return out

    def _extract_context(self, hit: dict) -> str:
        """The hit's own text, extended only when a sentence crosses a border."""
        text = hit["text"]
        first = sentences(text)
        prev = self.by_id.get(hit.get("prev", ""))
        if prev and first and fragment(first[0]):
            k = hit.get("prev_overlap", 0)
            if k and prev["text"].endswith(text[:k]):
                text = prev["text"] + text[k:]
            else:
                text = prev["text"] + " " + text
        cur = hit
        for _ in range(2):
            stripped = text.rstrip()
            # Stop at a complete sentence; a trailing colon introduces an
            # equation or definition on the next chunk.
            if stripped and stripped[-1] in ".!?\"'”’)$" and not stripped.endswith(":"):
                break
            nxt = self.by_id.get(cur.get("next", ""))
            if not nxt:
                break
            k = cur.get("next_overlap", 0)
            text += ("" if k else " ") + nxt["text"][k:]
            cur = nxt
        return text

    def extract(self, query: str, hit: dict, n: int = 2) -> str:
        """Pick the most on-topic, self-contained run of sentences from a passage.

        Choosing adjacent sentences (rather than the top n sentences in any
        order) keeps the excerpt readable and avoids stitching together
        fragments from opposite ends of a page.
        """
        # Read the hit's own text (extended only across a split sentence), and
        # start at its heading so exercises on the previous page are not quoted.
        text = self._extract_context(hit)
        own, _ = heading(hit["text"])
        if own:
            offset = text.find(own)
            offset = offset if offset >= 0 else 0
        else:
            _, offset = heading(text)
        # Never quote the section title or the exercise block that precedes it.
        if offset == 0:
            text = text.split("\n", 1)[1] if "\n" in text else ""
        elif offset > 0:
            text = text[offset:]
            first = text.split("\n", 1)[0].strip()
            if "\n" in text and title_like(first.rstrip(".")):
                text = text.split("\n", 1)[1]
        sents = merge_math_units(sentences(text))
        if not sents:
            return ""
        q = set(core_terms(query))
        scores = []

        # A matching heading or box label hands the topic to the sentence that
        # follows it ("Lenz's Law" -> "The direction of the induced emf ...").
        heading_text = own or ((hit.get("section") or "").strip()
                               if not re.match(r"(?:page|chapter|unit|section)\b",
                                               (hit.get("section") or "").strip(), re.I) else "")
        focus: dict[int, float] = {}
        labels = [i for i, s in enumerate(sents)
                  if len(s.split()) <= 8 and title_like(s.rstrip(".")) and heading_matches(s, q)]
        if heading_text and heading_matches(heading_text, q) and not labels:
            content = [i for i, s in enumerate(sents)
                       if not SENT_NOISE.match(s) and not (len(s.split()) <= 8 and title_like(s.rstrip(".")))]
            if content:
                first = content[0]
                # If the section opens with a worked example, do not hand the
                # topic to the example's sentences.
                if not EXAMPLE_MARK.search(sents[first]):
                    for i in content[:6]:
                        s = sents[i]
                        if declarative_sentence(s) and not SKIP_FOCUS.match(s):
                            focus[i] = max(focus.get(i, 0.0), 6.0)
                            break
                        if SKIP_FOCUS.match(s) or EXAMPLE_MARK.search(s):
                            continue
        for i in labels:
            # A box label or internal title naming the topic, e.g. "Lenz's Law".
            for j in range(i + 1, min(len(sents), i + 5)):
                cand = sents[j]
                if not SENT_NOISE.match(cand) and declarative_sentence(cand):
                    focus[j] = max(focus.get(j, 0.0), 12.0)
                    break
                if SENT_NOISE.match(cand) or (len(cand.split()) <= 8 and title_like(cand.rstrip("."))):
                    continue

        definitional = bool(DEFINITIONAL.search(query))
        for i, s in enumerate(sents):
            score = 2.0 * len(q & set(tokens(s)))
            # Rewarding the sentence that actually defines the asked-about term
            # keeps "the set of inputs is called the domain" from beating
            # "a function is a special type of relation".
            defined = defines_sentence(s, q)
            if defined:
                score += 6.0
            if s.lstrip().lower().startswith(("definition ", "theorem ", "lemma ", "corollary ")):
                score += 3.0
            score += focus.get(i, 0.0)
            if DEF_STRONG.search(s):
                score += 2.0
            if DEF_CUE.search(s):
                score += 1.0
            if s.lower().startswith(("a ", "an ", "the ")) and q & set(tokens(s[:60])):
                score += 1.5
            # "A capacitor is a device ..." opens with the term being defined.
            if any(re.search(rf"^\s*(?:a|an|the)?\s*{term_pat(t)}\s+(?:is|are)\b", s, re.I) for t in q):
                score += 2.0
            if EXAMPLE_MARK.search(s):
                score -= 3.0
            if definitional and HISTORY.search(s):
                score -= 3.0
            # A repeated page header ("Lenz's Law.") or a box label is not a
            # sentence worth quoting.
            if len(s.split()) <= 8 and title_like(s.rstrip(".")):
                score -= 4.0
            if re.match(r"^(?:to use|to apply|use |follow|step \d)", s, re.I):
                score -= 3.0
            # Exercise prompts ("What should the magnitude ... be?") are not
            # explanations, even when the section is the right one.
            if s.rstrip().endswith("?"):
                score -= 4.0
            if SENT_NOISE.match(s):
                score -= 6.0
            if fragment(s):
                score -= 4.0
            if len(s) < 45:
                score -= 1.5
            if len(s) > 420:
                score -= 1.0
            scores.append(score)
        n = max(1, min(n, len(sents)))
        starts = [i for i in range(len(sents) - n + 1)
                  if not fragment(sents[i]) and not SENT_NOISE.match(sents[i])]
        starts = starts or list(range(len(sents) - n + 1))

        def math_bonus(start: int, length: int) -> float:
            window = sents[start:start + length]
            joined = " ".join(window)
            if "$$" not in joined:
                return 0.0
            if any(defines_sentence(x, q) or DEF_CUE.search(x) or DEF_STRONG.search(x) for x in window):
                return 8.0
            return 0.0

        candidates: list[tuple[int, int]] = [(i, n) for i in starts]
        # Allow one extra sentence when it brings in a display equation that
        # belongs to the definition (the formal limit definition, for example).
        if n >= 2:
            for i in range(len(sents) - n):
                if not fragment(sents[i]) and not SENT_NOISE.match(sents[i]):
                    joined = " ".join(sents[i:i + n + 1])
                    if "$$" in joined and math_bonus(i, n + 1) > 0 and len(joined) <= 720:
                        candidates.append((i, n + 1))
        best, length = max(
            candidates,
            key=lambda c: (sum(scores[c[0]:c[0] + c[1]]) + math_bonus(*c), -c[1], -c[0]))
        # "Stated more carefully, we have the following definition:" only reads
        # well together with the sentence that introduces it.
        if best > 0 and re.match(r"^(?:stated (?:more )?carefully|more formally|formally|in other words)\b",
                                 sents[best], re.I):
            prev = sents[best - 1]
            if q & set(tokens(prev)) and not fragment(prev) and not SENT_NOISE.match(prev):
                best -= 1
                length += 1
        # Do not drag the first line of a proof ("Proof Let P = ...") along
        # just to fill the second sentence of an otherwise complete statement.
        tail_noise = re.compile(r"^(?:Proof|Solution|Strategy|Analysis|Example|Checkpoint)\b", re.I)
        for offset in range(1, length):
            if tail_noise.match(sents[best + offset]):
                length = offset
                break
        while length > 1 and tail_noise.match(sents[best + length - 1]):
            length -= 1
        # If the selected run ends with a lead-in ("... as follows."), bring in
        # the formula it introduces even when a short box label sits between.
        chosen = " ".join(sents[best:best + length])
        if "$$" not in chosen and EQ_LEAD.search(sents[best + length - 1][-120:]):
            for extra in range(1, 4):
                j = best + length - 1 + extra
                if j >= len(sents):
                    break
                if "$$" in sents[j]:
                    candidate = " ".join(sents[best:j + 1])
                    if len(candidate) <= 780:
                        length = j - best + 1
                    break
        # If the selected definition still has no display equation, pull in
        # the nearest one that introduces it (and fits the excerpt budget).
        chosen = " ".join(sents[best:best + length])
        if definitional and "$$" not in chosen:
            last = best + length - 1
            for j in range(last + 1, min(len(sents), last + 7)):
                target = sents[j]
                if "$$" not in target or fragment(target) or SENT_NOISE.match(target):
                    continue
                if len(target.split()) <= 8 and title_like(target.rstrip(".")):
                    continue
                candidate = " ".join(sents[best:j + 1])
                if len(candidate) <= 860:
                    length = j - best + 1
                    # Keep a second equation that directly follows the first
                    # (Faraday's flux law and its induced-emf form).
                    k = j + 1
                    while (k < len(sents) and "$$" in sents[k]
                           and len(" ".join(sents[best:k + 1])) <= 860):
                        length = k - best + 1
                        k += 1
                break
            else:
                # Try a display equation just before the selected window.
                for j in range(best - 1, max(-1, best - 5), -1):
                    target = sents[j]
                    if "$$" not in target or fragment(target) or SENT_NOISE.match(target):
                        continue
                    if len(target.split()) <= 8 and title_like(target.rstrip(".")):
                        continue
                    candidate = " ".join(sents[j:best + length])
                    if len(candidate) <= 860:
                        length = best + length - j
                        best = j
                    break
        # A trailing "where ..." or "Here, ..." explains the equation's symbols.
        end = best + length
        while end < len(sents) and re.match(r"^(?:where|here)\b", sents[end], re.I):
            if len(" ".join(sents[best:end + 1])) > 880:
                break
            length += 1
            end += 1
        return " ".join(sents[best:best + length])

    def in_scope(self, query: str) -> bool:
        """Is this a maths/physics question, or at least one the books cover?

        A bare statistical hit is not enough: "Who won the World Cup?" matches
        a word problem that happens to contain "world", and "photosynthesis"
        matches an applications table in the optics chapter.
        """
        if set(tokens(query)) & SUBJECT_HINTS:
            return True
        hit = next(iter(self.search(query, 1)), None)
        if not hit or not core_terms(query):
            return False
        if (table_like(hit["text"]) or low_value(hit["text"])
                or REFERENCE_SECTION.match((hit.get("section") or "").strip())):
            return False
        return (topic_bonus(hit, core_terms(query), query.lower(), self.context(hit)) > 0
                or defines(self.context(hit), core_terms(query)))
