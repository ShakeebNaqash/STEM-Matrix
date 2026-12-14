"""Build grounded textbook Q&A rows from corpus/processed/chunks.jsonl.

The previous generator copied each passage verbatim into the target. This
generator instead turns a definitional sentence into a question and uses one or
two supporting sentences as the answer, with a citation marker. It also adds
refusal examples so the model learns when not to answer.

This is an extractive baseline: every answer is supported by the cited chunk.
For higher-quality prose, rewrite the answers with a stronger teacher model and
keep this file's schema.

Usage:
    python finetune/generate_textbook_data.py --limit 3000
"""
from __future__ import annotations

import argparse
import json
import random
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CHUNKS = ROOT / "corpus" / "processed" / "chunks.jsonl"
DEFAULT_OUTPUT = ROOT / "finetune" / "data" / "textbook.jsonl"

NOISE_MARKERS = (
    "openstax", "rice university", "creative commons", "access for free",
    "table of contents", "preface", "about this book", "license",
    "all rights reserved", "isbn",
)
SKIP_SUBJECTS = {
    "this", "that", "these", "those", "it", "they", "there", "here",
    "figure", "example", "solution", "table", "chapter", "section", "page",
    "contents", "summary", "key terms", "learning objectives",
    "goal", "many", "major", "one", "part", "rest", "following", "above",
    "below", "first", "second", "next", "last", "other", "such", "same",
    "former", "latter", "each", "every", "some", "most", "all", "both",
    "several", "textbook", "book", "author", "authors", "reviewer",
}
BAD_STARTS = (
    "figure", "example", "solution", "table", "chapter", "section", "page",
    "contents", "summary", "key terms", "learning objectives", "in this",
    "for the", "when the", "if the", "because", "however", "therefore",
    "credit", "source", "note", "find", "calculate", "estimate", "determine",
    "evaluate", "consider", "suppose", "let", "assume", "solve", "compute",
    "show", "use", "sketch", "graph", "plot", "explain", "describe",
    "identify", "state", "verify", "prove", "derive", "check", "compare",
    "express", "write", "draw", "construct", "convert", "round", "complete",
)
EXERCISE_RE = re.compile(
    r"\bfor the following exercises?\b"
    r"|\bsection\s+\d"
    r"|\bchapter\s+\d"
    r"|\bshow that\b"
    r"|\bdetermine whether\b"
    r"|\b(?:find|calculate|determine|evaluate|estimate|compute)\s+the\s+"
    r"(?:value|limit|derivative|integral|equation|slope|area|volume|cost|"
    r"time|distance|speed|velocity|acceleration|force|mass|density|pressure|"
    r"temperature|current|voltage|resistance|power|energy|position)\b",
    re.IGNORECASE,
)
STATEMENT_STARTERS = (
    "This", "The", "A", "An", "Since", "By", "In", "For", "We", "If",
    "When", "Where", "Then", "Thus", "Therefore", "Consider", "Let", "Find",
    "Use", "Show", "Definition", "Example", "Solution", "Figure", "Table",
    "Section", "Chapter", "Estimate", "Calculate", "Determine", "Evaluate",
    "Note", "Recall", "Because", "However", "Substitute", "Suppose",
)
CLAUSE_BREAK_RE = re.compile(
    r"[a-z0-9\u221e)]\s+(?:" + "|".join(STATEMENT_STARTERS) + r")\b"
)
DENOTED_GAP_RE = re.compile(
    r"\b(?:by|of|to|in|with)\s+[A-Z][a-z]+\s+[a-z]+\s+(?:is|are)\b"
)
ANSWER_NOISE = (
    "chapter outline", "credit:", "nps", "answer key", "preface",
    "openstax", "learning objectives", "figure", "table", "[t]",
    "all rights reserved", "isbn",
)
BAD_SUBJECT_WORDS = {
    "since", "at", "find", "let", "if", "when", "for", "suppose", "given",
    "because", "thus", "then", "now", "here", "there", "we", "you", "it",
    "this", "that", "these", "those", "the", "a", "an", "two", "three",
    "one", "many", "some", "most", "all", "both", "each", "every", "no",
    "not", "in", "on", "by", "with", "as", "to", "from", "of", "but",
    "and", "or", "so", "also", "however", "therefore", "figure", "example",
    "solution", "table", "chapter", "section", "page", "contents", "summary",
    "key", "learning", "time", "sometimes", "where", "which", "who", "whom",
    "whose", "how", "why", "goal", "major", "textbook", "book", "author",
    "authors", "reviewer", "credit", "source", "note", "what", "its",
    "their", "his", "her", "our", "your", "my", "water", "gravel",
    "problem", "answer", "result", "value", "number", "graph",
}
SUBJECT_STOPWORDS = {
    "the", "a", "an", "of", "in", "on", "for", "to", "with", "by", "from",
    "as", "and", "or", "at", "into", "between", "under", "over", "per",
}
PRONOUN_WORDS = {
    "we", "you", "it", "they", "this", "that", "these", "those", "there",
    "here", "i", "he", "she", "them", "us", "our", "your", "their", "its",
}
TECH_TERMS = {
    "acceleration", "acid", "algebra", "amplitude", "angle", "antiderivative",
    "area", "atom", "base", "calculus", "capacitance", "charge", "chemistry",
    "circle", "circuit", "coefficient", "concentration", "constant",
    "convergence", "correlation", "cosine", "current", "curve", "decay",
    "density", "derivative", "differential", "displacement", "distance",
    "distribution", "domain", "eigenvalue", "eigenvector", "electric",
    "energy", "entropy", "equation", "equilibrium", "field", "flow",
    "force", "formula", "frequency", "friction", "function", "gas",
    "gradient", "gravity", "heat", "identity", "inductance", "integral",
    "integration", "law", "length", "limit", "line", "logarithm", "mass",
    "matrix", "mean", "median", "method", "model", "mole", "momentum",
    "motion", "normal", "number", "orbit", "oscillation", "parabola",
    "parallel", "pendulum", "period", "permutation", "ph", "plane", "point",
    "polynomial", "potential", "power", "pressure", "probability",
    "proportion", "quantity", "radian", "rate", "ratio", "reaction",
    "resistance", "root", "sequence", "series", "set", "sine", "slope",
    "solid", "solution", "speed", "statistics", "sum", "surface",
    "tangent", "temperature", "theorem", "theory", "thermal", "torque",
    "transformation", "triangle", "trigonometric", "unit", "variable",
    "variance", "vector", "velocity", "volume", "wave", "wavelength",
    "weight", "work", "magnetic", "flux", "photon", "electron", "proton",
    "neutron", "nucleus", "radiation", "capacitor", "resistor", "battery",
    "lens", "mirror", "refraction", "diffraction", "interference",
    "relativity", "quantum", "carbon", "dating", "derivation", "proof",
    "physics", "physic", "thermodynamics", "thermodynamic", "electromagnetism",
    "kinematics", "dynamics", "optics", "circuit", "capacitor", "inductor",
}
VERB_WORDS = {
    "is", "are", "was", "were", "be", "been", "being", "has", "have", "had",
    "do", "does", "did", "can", "could", "will", "would", "should", "may",
    "might", "must", "need", "needs", "used", "use", "uses", "indicate",
    "indicates", "known", "called", "given", "consider", "define", "defined",
    "shown", "measured", "represent", "represents", "calculated",
    "determined", "equal", "equals", "increasing", "decreasing",
    "proportional", "related", "corresponding", "resulting", "obtained",
    "applied", "moving", "based", "depending", "taken", "made", "make",
    "makes", "gives", "give", "goes", "says", "say", "occurs", "occur",
    "depends", "depend", "varies", "vary", "becomes", "become",
}
DEFINITION_RE = re.compile(
    r"^(?P<subject>[A-Z][^.;:]{2,70}?)\s+"
    r"(?:is|are|means|refers to|describes|states|gives|represents|equals|"
    r"can be defined as|is defined as)\s+",
    re.IGNORECASE,
)
MATH_GAP_RE = re.compile(
    r"\b(?:where|of|for|by|with|in|to|from|and|or)\s+(?:and|or)\b"
    r"|\b(?:is|are|was|were)\s+(?:and|or)\b"
    r"|\b(?:the|a|an)\s+(?:is|are)\b"
    r"|\b(?:in|of|for|to|from|at|and|or)\s+(?:for|to|by|with|from|in|at|and|or)\b"
    r"|\bwhere\s+(?:is|are|was|were)\b"
    r"|\bby\s+where\b"
    r"|\b(?:where|given by|of the form)\s+(?:the|a|an)\s+(?:and|or)\b",
    re.IGNORECASE,
)


def clean_text(text: str) -> str:
    text = text.replace("\u00ad", "")
    text = re.sub(r"-\s*\n\s*", "", text)
    text = re.sub(r"Access for free at openstax\.org\.?", " ", text, flags=re.IGNORECASE)
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"\b\d+\s+\d+\s*•\s*[^.]{0,80}", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def letter_ratio(text: str) -> float:
    if not text:
        return 0.0
    return sum(ch.isalpha() for ch in text) / len(text)


def informative(sentence: str) -> bool:
    sentence = sentence.strip()
    if not 60 <= len(sentence) <= 420:
        return False
    if letter_ratio(sentence) < 0.6:
        return False
    low = sentence.lower()
    if low.startswith(BAD_STARTS):
        return False
    if any(marker in low for marker in NOISE_MARKERS):
        return False
    if any(marker in low for marker in ANSWER_NOISE):
        return False
    if "\u2022" in sentence or "interactive" in low or "visit this site" in low:
        return False
    # Drop exercise/scaffolding text that follows a numbered section header.
    if re.search(r"\b\d+\.\d+\s+(estimate|find|calculate|determine|evaluate|for the following)\b", low):
        return False
    if re.search(r"\b(estimate|find|calculate|determine|evaluate)\b.*\b(shown here|following exercises?)\b", low):
        return False
    if MATH_GAP_RE.search(sentence):
        return False
    if EXERCISE_RE.search(sentence):
        return False
    if CLAUSE_BREAK_RE.search(sentence) or DENOTED_GAP_RE.search(sentence):
        return False
    if sentence[0].isdigit() or sentence[0].islower():
        return False
    if not re.search(r"[.!?][\"'\u201d\u2019]?$", sentence):
        return False
    if re.search(r"\b(?:as seen|as shown|of the form|in the form)\s+(?:if|when|where|and|or)\b", low):
        return False
    if sentence.count("∞") > 1:
        return False
    if sentence.count("=") > 3:
        return False
    return True


def sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+", text)
    return [part.strip() for part in parts if informative(part)]


def base_word(word: str) -> str:
    word = word.lower().strip("'-")
    for suffix in ("ing", "es", "s"):
        if len(word) > len(suffix) + 3 and word.endswith(suffix):
            return word[: -len(suffix)]
    return word


def clean_subject(subject: str) -> str | None:
    subject = re.sub(
        r"^(?:the|a|an|in|for|when|if|this|that|these|those)\s+",
        "",
        subject.strip(),
        flags=re.IGNORECASE,
    )
    subject = subject.strip(" ,:;")
    words = subject.split()
    if not 1 <= len(words) <= 4:
        return None
    if subject.lower() in SKIP_SUBJECTS:
        return None
    if any(word.lower() in PRONOUN_WORDS for word in words):
        return None
    if any(word.lower() in VERB_WORDS for word in words):
        return None
    if any(word.lower() in {"the", "a", "an"} for word in words[1:]):
        return None
    if len(subject) < 3 or len(subject) > 50:
        return None
    if not re.search(r"[A-Za-z]", subject):
        return None
    if re.search(r"[=()0-9]", subject):
        return None
    if subject.lower().startswith(BAD_STARTS):
        return None
    low = subject.lower()
    if any(phrase in low for phrase in (" like this", " of each", " in this", " for the ", " to the ")):
        return None
    if "," in subject or " and " in low:
        return None

    content_words = [
        word for word in words if word.lower() not in SUBJECT_STOPWORDS
    ]
    if not content_words:
        return None
    if words[0].lower() in SUBJECT_STOPWORDS or words[-1].lower() in SUBJECT_STOPWORDS:
        return None
    if any(word.lower() in BAD_SUBJECT_WORDS and word.lower() not in SUBJECT_STOPWORDS for word in words):
        return None

    bases: list[str] = []
    for word in content_words:
        lowered = word.lower()
        bases.append(lowered)
        abbreviation = base_word(lowered)
        if abbreviation != lowered:
            bases.append(abbreviation)
    tech_hits = [item for item in bases if item in TECH_TERMS]
    if not tech_hits:
        return None
    return subject


def question_for(subject: str, sentence: str, rng: random.Random) -> str:
    if "=" in sentence or "formula" in sentence.lower():
        return f"What is the formula for {subject}?"
    last_word = subject.split()[-1].lower()
    plural = last_word.endswith("s") and not last_word.endswith(
        ("ss", "us", "is", "ics", "series", "species")
    )
    choices = [
        f"What {'are' if plural else 'is'} {subject}?",
        f"Explain {subject}.",
        f"What does the textbook say about {subject}?",
    ]
    return rng.choice(choices)


def build_row(chunk: dict[str, Any], passage: str, rng: random.Random) -> dict[str, Any] | None:
    candidates = sentences(passage)
    if not candidates:
        return None

    for index, sentence in enumerate(candidates):
        match = DEFINITION_RE.match(sentence)
        if not match:
            continue
        subject = clean_subject(match.group("subject"))
        if not subject:
            continue
        answer_parts = [sentence]
        if index + 1 < len(candidates):
            candidate = candidates[index + 1]
            if len(" ".join(answer_parts + [candidate])) <= 440:
                answer_parts.append(candidate)
        answer = " ".join(answer_parts).strip()
        if not 80 <= len(answer) <= 460:
            continue
        question = question_for(subject, sentence, rng)
        return {
            "instruction": question,
            "input": passage[:1600],
            "output": f"{answer} [1]",
            "task_type": "textbook_qa",
            "book_id": chunk.get("book_id"),
            "page": chunk.get("page"),
            "source_chunk_ids": [chunk["chunk_id"]],
            "subject": subject,
        }
    return None


OUT_OF_SCOPE = [
    "Who won the 2018 FIFA World Cup?",
    "What is the capital of France?",
    "Summarise the plot of Hamlet.",
    "How do I bake sourdough bread?",
    "What caused the fall of the Roman Empire?",
    "Who painted the Mona Lisa?",
    "What is the best recipe for chicken curry?",
    "Which team won the 2024 cricket World Cup?",
    "What is the history of jazz music?",
    "How do I write a cover letter?",
    "What is the stock price of Apple today?",
    "Translate hello into Japanese.",
    "What is the plot of the movie Inception?",
    "Who is the author of Pride and Prejudice?",
    "What is the capital of Australia?",
]

NOT_FOUND = [
    "What is the Krebs cycle?",
    "How does photosynthesis work?",
    "What is the structure of DNA?",
    "Explain the water cycle.",
    "What is the function of the mitochondria?",
    "How do vaccines work?",
    "What is the periodic table trend for electronegativity?",
    "Explain the rock cycle.",
    "What is the role of chlorophyll?",
    "How does the human digestive system work?",
]

OUT_OF_SCOPE_ANSWER = "That is outside the subjects StemMatrix covers: engineering mathematics and physics."
NOT_FOUND_ANSWER = (
    "I could not find this in the textbooks, so I will not state it as sourced. "
    "Try rephrasing, or choose a different book."
)


def refusal_rows() -> list[dict[str, Any]]:
    rows = []
    for question in OUT_OF_SCOPE:
        rows.append({
            "instruction": question,
            "input": "",
            "output": OUT_OF_SCOPE_ANSWER,
            "task_type": "refusal",
            "refusal_type": "out_of_scope",
            "source_chunk_ids": [],
        })
    for question in NOT_FOUND:
        rows.append({
            "instruction": question,
            "input": "",
            "output": NOT_FOUND_ANSWER,
            "task_type": "refusal",
            "refusal_type": "not_found",
            "source_chunk_ids": [],
        })
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate grounded textbook Q&A rows.")
    parser.add_argument("--chunks", default=str(DEFAULT_CHUNKS))
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT))
    parser.add_argument("--limit", type=int, default=3000)
    parser.add_argument("--per-chunk", type=int, default=1)
    parser.add_argument("--min-page", type=int, default=15, help="skip front matter before this page")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    rng = random.Random(args.seed)
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    skipped_noise = 0
    skipped_short = 0

    with Path(args.chunks).open(encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            chunk = json.loads(line)
            try:
                page = int(chunk.get("page") or 0)
            except (TypeError, ValueError):
                page = 0
            if page and page < args.min_page:
                skipped_noise += 1
                continue
            text = clean_text(chunk.get("text", ""))
            low = text.lower()
            if any(marker in low for marker in NOISE_MARKERS):
                skipped_noise += 1
                continue
            if len(text) < 220 or letter_ratio(text) < 0.55:
                skipped_short += 1
                continue
            passage = text[:1600]
            produced = 0
            local_seen: set[str] = set()
            for _ in range(args.per_chunk * 2):
                row = build_row(chunk, passage, rng)
                if not row:
                    break
                key = row["instruction"].lower() + "|" + row["output"].lower()
                if key in seen or key in local_seen:
                    break
                seen.add(key)
                local_seen.add(key)
                rows.append(row)
                produced += 1
                if produced >= args.per_chunk:
                    break
            if len(rows) >= args.limit:
                break

    rows.extend(refusal_rows())
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
    print(f"Wrote {len(rows)} rows to {args.output}")
    print(f"Skipped {skipped_noise} noise chunks and {skipped_short} short/equation-heavy chunks.")


if __name__ == "__main__":
    main()
