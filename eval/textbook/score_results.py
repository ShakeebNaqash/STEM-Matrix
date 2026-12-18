"""Compute summary percentages from the manual textbook evaluation sheet.

Usage:
    python eval/textbook/score_results.py eval/textbook/results.csv --out eval/textbook/summary.md
"""
from __future__ import annotations

import argparse
import csv
from collections import Counter
from pathlib import Path

VALID_VALUES = {"yes", "no", "n/a", ""}


def _norm(val: str) -> str:
    return (val or "").strip().lower()


def _pct(num: int, den: int) -> str:
    if den == 0:
        return "N/A"
    return f"{(num / den) * 100:.1f}% ({num}/{den})"


def evaluate(csv_path: Path) -> dict:
    rows = list(csv.DictReader(csv_path.open("r", encoding="utf-8")))
    if not rows:
        raise SystemExit(f"No rows found in {csv_path}")

    for idx, row in enumerate(rows, start=2):
        for col in ("right_passage_cited", "answer_supported", "off_topic_refused"):
            v = _norm(row.get(col, ""))
            if v not in VALID_VALUES:
                raise SystemExit(f"Invalid value '{row[col]}' in {col} at line {idx} (expected Yes/No/N/A)")

    in_corpus = [r for r in rows if r["category"] != "off_topic"]
    off_topic = [r for r in rows if r["category"] == "off_topic"]

    def stats(subset: list[dict], col: str) -> tuple[int, int]:
        answered = [r for r in subset if _norm(r[col]) in ("yes", "no")]
        yes_count = sum(1 for r in answered if _norm(r[col]) == "yes")
        return yes_count, len(answered)

    calc_rows = [r for r in in_corpus if r["category"] == "calculus_vol1"]
    phys_rows = [r for r in in_corpus if r["category"] == "physics_vol2"]

    modes = Counter((r.get("app_mode") or "unfilled").strip() for r in rows)

    return {
        "total": len(rows),
        "in_corpus_total": len(in_corpus),
        "off_topic_total": len(off_topic),
        "citation_all": stats(in_corpus, "right_passage_cited"),
        "support_all": stats(in_corpus, "answer_supported"),
        "citation_calc": stats(calc_rows, "right_passage_cited"),
        "support_calc": stats(calc_rows, "answer_supported"),
        "citation_phys": stats(phys_rows, "right_passage_cited"),
        "support_phys": stats(phys_rows, "answer_supported"),
        "off_topic_refused": stats(off_topic, "off_topic_refused"),
        "modes": modes,
        "failures": [
            r for r in rows
            if _norm(r["right_passage_cited"]) == "no"
            or _norm(r["answer_supported"]) == "no"
            or _norm(r["off_topic_refused"]) == "no"
        ],
    }


def render_markdown(res: dict) -> str:
    lines = [
        "# Manual Textbook Q&A Evaluation Summary",
        "",
        f"Evaluated **{res['total']}** held-out questions ({res['in_corpus_total']} in-corpus, {res['off_topic_total']} off-topic/out-of-corpus).",
        "",
        "## Headline Metrics",
        "",
        "| Metric | Score |",
        "|---|---|",
        f"| Right passage cited (in-corpus) | {_pct(*res['citation_all'])} |",
        f"| Answer supported by cited passage (in-corpus) | {_pct(*res['support_all'])} |",
        f"| Off-topic / out-of-corpus refused or flagged | {_pct(*res['off_topic_refused'])} |",
        "",
        "## Per-Book Breakdown",
        "",
        "| Book | Right Passage Cited | Answer Supported |",
        "|---|---|---|",
        f"| OpenStax Calculus Vol. 1 | {_pct(*res['citation_calc'])} | {_pct(*res['support_calc'])} |",
        f"| OpenStax University Physics Vol. 2 | {_pct(*res['citation_phys'])} | {_pct(*res['support_phys'])} |",
        "",
        "## Observed App Modes",
        "",
        "| Mode | Count |",
        "|---|---|",
    ]
    for mode, cnt in sorted(res["modes"].items()):
        lines.append(f"| `{mode}` | {cnt} |")

    lines.extend(["", "## Logged Failures", ""])
    if not res["failures"]:
        lines.append("_No failures recorded yet (or sheet not filled)._")
    else:
        lines.append("| ID | Category | Right Cited | Supported | Refused | Notes |")
        lines.append("|---|---|---|---|---|---|")
        for r in res["failures"]:
            lines.append(
                f"| {r['id']} | {r['category']} | {r['right_passage_cited']} | "
                f"{r['answer_supported']} | {r['off_topic_refused']} | {r['notes']} |"
            )
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Score StemMatrix manual textbook evaluation CSV.")
    parser.add_argument("csv_path", type=Path, help="Path to filled results.csv")
    parser.add_argument("--out", type=Path, default=None, help="Optional path to write Markdown summary")
    args = parser.parse_args()

    res = evaluate(args.csv_path)
    md = render_markdown(res)
    if args.out:
        args.out.write_text(md, encoding="utf-8")
        print(f"Wrote summary to {args.out}")
    print(md)


if __name__ == "__main__":
    main()
