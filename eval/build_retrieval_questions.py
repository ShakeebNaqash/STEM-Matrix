"""Fill chunk ids for the hand-written retrieval questions.

    python eval/build_retrieval_questions.py
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHUNKS = ROOT / "corpus" / "processed" / "chunks.jsonl"
QUESTIONS = ROOT / "eval" / "data" / "retrieval_questions.jsonl"
CSV_PATH = ROOT / "eval" / "data" / "retrieval_questions.csv"
HELDOUT = ROOT / "eval" / "data" / "heldout_sections.json"

MATH = "openstax-calculus-volume-1"
PHYS = "openstax-university-physics-volume-2"

# paraphrase is true when the wording is not the section title or a copied definition.
SPECS: list[dict[str, object]] = [
    {"book_id": MATH, "sections": ["2.2"], "type": "definition", "paraphrase": False, "confidence": "high", "note": "", "question": "What is a vertical asymptote?"},
    {"book_id": MATH, "sections": ["2.2"], "type": "definition", "paraphrase": True, "confidence": "high", "note": "", "question": "What do you call the vertical line a graph runs toward when the function values grow without bound?"},
    {"book_id": MATH, "sections": ["2.3"], "type": "procedural", "paraphrase": False, "confidence": "high", "note": "", "question": "How do the limit laws let me evaluate a limit by breaking it into simpler pieces?"},
    {"book_id": MATH, "sections": ["2.4"], "type": "definition", "paraphrase": True, "confidence": "high", "note": "", "question": "What has to be true of the limit and the function value before I can say a function is continuous at a point?"},
    {"book_id": MATH, "sections": ["2.5"], "type": "conceptual", "paraphrase": False, "confidence": "high", "note": "", "question": "What is the precise epsilon-delta definition of a limit?"},
    {"book_id": MATH, "sections": ["3.1"], "type": "definition", "paraphrase": True, "confidence": "high", "note": "", "question": "How is the slope of the tangent line at a point written as a limit of secant slopes?"},
    {"book_id": MATH, "sections": ["3.3"], "type": "formula", "paraphrase": False, "confidence": "high", "note": "", "question": "State the product rule for derivatives."},
    {"book_id": MATH, "sections": ["3.5"], "type": "formula", "paraphrase": False, "confidence": "high", "note": "", "question": "What is the derivative of sin x?"},
    {"book_id": MATH, "sections": ["3.6"], "type": "formula", "paraphrase": True, "confidence": "high", "note": "", "question": "How do I differentiate a composition of two functions, an outside function of an inside function?"},
    {"book_id": MATH, "sections": ["3.8"], "type": "procedural", "paraphrase": True, "confidence": "high", "note": "", "question": "How do I differentiate an equation that mixes x and y when y has not been solved for explicitly?"},
    {"book_id": MATH, "sections": ["3.9"], "type": "formula", "paraphrase": False, "confidence": "high", "note": "", "question": "What is the derivative of the natural logarithm?"},
    {"book_id": MATH, "sections": ["4.1"], "type": "procedural", "paraphrase": False, "confidence": "high", "note": "", "question": "How do I solve a related-rates problem?"},
    {"book_id": MATH, "sections": ["4.2"], "type": "procedural", "paraphrase": True, "confidence": "high", "note": "", "question": "How do I approximate a function near a point by using the line that just grazes its graph?"},
    {"book_id": MATH, "sections": ["4.2"], "type": "formula", "paraphrase": False, "confidence": "high", "note": "", "question": "What is the formula for the linear approximation of f at x = a?"},
    {"book_id": MATH, "sections": ["4.3"], "type": "definition", "paraphrase": False, "confidence": "high", "note": "", "question": "What is a critical point of a function?"},
    {"book_id": MATH, "sections": ["4.4"], "type": "formula", "paraphrase": False, "confidence": "high", "note": "", "question": "State the Mean Value Theorem."},
    {"book_id": MATH, "sections": ["4.5"], "type": "procedural", "paraphrase": True, "confidence": "high", "note": "", "question": "How can I tell from the second derivative where a graph bends upward?"},
    {"book_id": MATH, "sections": ["4.6"], "type": "definition", "paraphrase": False, "confidence": "review", "note": "Horizontal asymptotes are also mentioned near limits in chapter 2. The working definition for this question is section 4.6.", "question": "What is a horizontal asymptote?"},
    {"book_id": MATH, "sections": ["4.7"], "type": "procedural", "paraphrase": False, "confidence": "high", "note": "", "question": "How do I set up an applied optimization problem?"},
    {"book_id": MATH, "sections": ["4.8"], "type": "formula", "paraphrase": False, "confidence": "high", "note": "", "question": "State L'Hopital's rule for a limit that gives an indeterminate form."},
    {"book_id": MATH, "sections": ["4.9"], "type": "procedural", "paraphrase": True, "confidence": "review", "note": "The tangent-line step sounds like linear approximation in 4.2. The procedure of repeating it to find a root is Newton's method in 4.9.", "question": "How can I approximate a root by repeatedly following the tangent line down to the x-axis?"},
    {"book_id": MATH, "sections": ["4.10"], "type": "definition", "paraphrase": False, "confidence": "high", "note": "", "question": "What is an antiderivative?"},
    {"book_id": MATH, "sections": ["5.1"], "type": "procedural", "paraphrase": True, "confidence": "high", "note": "", "question": "How do Riemann sums use rectangles to estimate the area under a curve?"},
    {"book_id": MATH, "sections": ["5.2"], "type": "definition", "paraphrase": False, "confidence": "high", "note": "", "question": "What is a definite integral?"},
    {"book_id": MATH, "sections": ["5.3"], "type": "conceptual", "paraphrase": True, "confidence": "high", "note": "", "question": "Why does differentiating an accumulated area under a curve give back the original function?"},
    {"book_id": MATH, "sections": ["5.5"], "type": "formula", "paraphrase": True, "confidence": "high", "note": "", "question": "How do I integrate by replacing an inside function and its derivative with a new variable?"},
    {"book_id": MATH, "sections": ["6.1"], "type": "procedural", "paraphrase": True, "confidence": "high", "note": "", "question": "How do I find the area of a region trapped between two graphs?"},
    {"book_id": MATH, "sections": ["6.2"], "type": "procedural", "paraphrase": True, "confidence": "high", "note": "", "question": "How do I compute the volume of a solid by stacking cross-sectional slices?"},
    {"book_id": MATH, "sections": ["6.4"], "type": "formula", "paraphrase": False, "confidence": "high", "note": "", "question": "What is the arc length formula for a curve y = f(x)?"},
    {"book_id": MATH, "sections": ["6.8"], "type": "formula", "paraphrase": False, "confidence": "high", "note": "", "question": "What differential equation describes exponential growth and decay?"},
    {"book_id": PHYS, "sections": ["1.3"], "type": "formula", "paraphrase": False, "confidence": "high", "note": "", "question": "What is the formula for linear thermal expansion?"},
    {"book_id": PHYS, "sections": ["1.4"], "type": "definition", "paraphrase": False, "confidence": "high", "note": "", "question": "What is specific heat?"},
    {"book_id": PHYS, "sections": ["1.6"], "type": "conceptual", "paraphrase": True, "confidence": "high", "note": "", "question": "What is the difference between heat moving by conduction, convection, and radiation?"},
    {"book_id": PHYS, "sections": ["2.1"], "type": "formula", "paraphrase": False, "confidence": "high", "note": "", "question": "State the ideal gas law used in the molecular model of an ideal gas."},
    {"book_id": PHYS, "sections": ["2.2"], "type": "conceptual", "paraphrase": True, "confidence": "high", "note": "", "question": "Why does the pressure of a gas in a rigid container rise when its molecules move faster?"},
    {"book_id": PHYS, "sections": ["3.3"], "type": "formula", "paraphrase": False, "confidence": "high", "note": "", "question": "State the first law of thermodynamics."},
    {"book_id": PHYS, "sections": ["4.4"], "type": "conceptual", "paraphrase": False, "confidence": "high", "note": "", "question": "What do the Kelvin and Clausius statements of the second law of thermodynamics say?"},
    {"book_id": PHYS, "sections": ["4.5"], "type": "formula", "paraphrase": True, "confidence": "high", "note": "", "question": "What is the highest efficiency a heat engine can reach when it operates between two fixed temperatures?"},
    {"book_id": PHYS, "sections": ["4.7"], "type": "definition", "paraphrase": True, "confidence": "high", "note": "", "question": "What quantity measures how many ways the microscopic arrangement of a thermodynamic system can be realized?"},
    {"book_id": PHYS, "sections": ["5.3"], "type": "formula", "paraphrase": False, "confidence": "high", "note": "", "question": "State Coulomb's law for the force between two point charges."},
    {"book_id": PHYS, "sections": ["6.1"], "type": "definition", "paraphrase": False, "confidence": "high", "note": "", "question": "What is electric flux?"},
    {"book_id": PHYS, "sections": ["6.2"], "type": "conceptual", "paraphrase": False, "confidence": "high", "note": "", "question": "What does Gauss's law say about the electric flux through a closed surface?"},
    {"book_id": PHYS, "sections": ["6.4"], "type": "conceptual", "paraphrase": True, "confidence": "high", "note": "", "question": "Why is the electric field zero throughout the interior of a conductor that has settled into electrostatic equilibrium?"},
    {"book_id": PHYS, "sections": ["7.2"], "type": "definition", "paraphrase": True, "confidence": "review", "note": "Potential energy is section 7.1. This question asks for potential difference, section 7.2.", "question": "What does a voltage, or potential difference, between two points tell me about the work per charge?"},
    {"book_id": PHYS, "sections": ["8.1"], "type": "formula", "paraphrase": False, "confidence": "high", "note": "", "question": "What is the capacitance of a parallel-plate capacitor?"},
    {"book_id": PHYS, "sections": ["8.2"], "type": "procedural", "paraphrase": True, "confidence": "high", "note": "", "question": "When two capacitors are wired so the same charge has to pass through both, how do their capacitances combine?"},
    {"book_id": PHYS, "sections": ["9.3"], "type": "definition", "paraphrase": False, "confidence": "high", "note": "", "question": "What is electrical resistivity?"},
    {"book_id": PHYS, "sections": ["9.4"], "type": "formula", "paraphrase": True, "confidence": "high", "note": "", "question": "For an ordinary metal held at steady temperature, how are the current through it and the voltage across it related?"},
    {"book_id": PHYS, "sections": ["9.5"], "type": "conceptual", "paraphrase": True, "confidence": "review", "note": "Heating could also be discussed in the microscopic conduction model, section 9.2. The energy accounting is section 9.5.", "question": "Why does a resistor warm up when current flows through it?"},
    {"book_id": PHYS, "sections": ["10.3"], "type": "formula", "paraphrase": False, "confidence": "high", "note": "", "question": "State Kirchhoff's junction rule and loop rule."},
    {"book_id": PHYS, "sections": ["10.5"], "type": "conceptual", "paraphrase": True, "confidence": "high", "note": "", "question": "Why does the current in a circuit with a resistor and a capacitor die away after the switch is thrown, instead of staying constant?"},
    {"book_id": PHYS, "sections": ["11.3"], "type": "conceptual", "paraphrase": True, "confidence": "high", "note": "", "question": "Why does a charged particle in a uniform magnetic field move in a circle or a helix rather than a straight line?"},
    {"book_id": PHYS, "sections": ["12.1"], "type": "procedural", "paraphrase": True, "confidence": "high", "note": "", "question": "How do I find the magnetic field that a short piece of current-carrying wire produces at a nearby point?"},
    {"book_id": PHYS, "sections": ["12.2"], "type": "formula", "paraphrase": False, "confidence": "high", "note": "", "question": "What is the magnetic field of a long straight wire carrying a steady current?"},
    {"book_id": PHYS, "sections": ["12.5"], "type": "conceptual", "paraphrase": False, "confidence": "high", "note": "", "question": "What is Ampere's law?"},
    {"book_id": PHYS, "sections": ["13.1"], "type": "conceptual", "paraphrase": True, "confidence": "high", "note": "", "question": "How does a changing magnetic flux through a loop produce an induced emf?"},
    {"book_id": PHYS, "sections": ["13.2"], "type": "conceptual", "paraphrase": True, "confidence": "high", "note": "", "question": "Why does the induced current fight the change in magnetic flux that created it?"},
    {"book_id": PHYS, "sections": ["14.2"], "type": "definition", "paraphrase": False, "confidence": "high", "note": "", "question": "What is self-inductance?"},
    {"book_id": PHYS, "sections": ["15.6"], "type": "conceptual", "paraphrase": True, "confidence": "high", "note": "", "question": "How can a transformer raise or lower an alternating voltage?"},
    {"book_id": PHYS, "sections": ["16.1"], "type": "conceptual", "paraphrase": True, "confidence": "high", "note": "", "question": "What did Maxwell add to Ampere's law so that a changing electric field could produce a magnetic field?"},
]


def main() -> None:
    rows = [json.loads(line) for line in CHUNKS.read_text(encoding="utf-8").splitlines() if line.strip()]
    titles: dict[tuple[str, str], str] = {}
    for row in rows:
        titles[(str(row["book_id"]), str(row["section_number"]))] = str(row["section_title"])
    math_count = sum(1 for spec in SPECS if spec["book_id"] == MATH)
    physics_count = sum(1 for spec in SPECS if spec["book_id"] == PHYS)
    paraphrases = sum(1 for spec in SPECS if spec["paraphrase"])
    if len(SPECS) != 60 or math_count != 30 or physics_count != 30 or paraphrases < 20:
        raise SystemExit(f"Expected 60 questions, 30/30, >=20 paraphrases. Got {len(SPECS)}, {math_count}, {physics_count}, {paraphrases}.")
    questions: list[dict[str, object]] = []
    heldout: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for spec in SPECS:
        book_id = str(spec["book_id"])
        sections = [str(number) for number in spec["sections"]]  # type: ignore[union-attr]
        ids: list[str] = []
        labels: list[str] = []
        for number in sections:
            if (book_id, number) not in titles:
                raise SystemExit(f"Missing section {book_id} {number}")
            title = titles[(book_id, number)]
            labels.append(f"{number} {title}")
            parent = f"{book_id}|{number}"
            for row in rows:
                same_section = row["book_id"] == book_id and row["section_number"] == number
                same_parent = row.get("parent_section_id") == parent
                if same_section or same_parent:
                    chunk_id = str(row["chunk_id"])
                    if chunk_id not in ids:
                        ids.append(chunk_id)
            if (book_id, number) not in seen:
                seen.add((book_id, number))
                heldout.append({"book_id": book_id, "section_number": number, "section_title": title})
        questions.append(
            {
                "question": spec["question"],
                "book_id": book_id,
                "section": "; ".join(labels),
                "sections": sections,
                "type": spec["type"],
                "paraphrase": spec["paraphrase"],
                "confidence": spec["confidence"],
                "note": spec["note"],
                "relevant_chunk_ids": ids,
            }
        )
    QUESTIONS.write_text("".join(json.dumps(item, ensure_ascii=False) + "\n" for item in questions), encoding="utf-8")
    with CSV_PATH.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["question", "section", "chunk_ids", "type", "paraphrase", "confidence", "note"])
        writer.writeheader()
        for item in questions:
            writer.writerow(
                {
                    "question": item["question"],
                    "section": item["section"],
                    "chunk_ids": " ".join(item["relevant_chunk_ids"]),  # type: ignore[arg-type]
                    "type": item["type"],
                    "paraphrase": item["paraphrase"],
                    "confidence": item["confidence"],
                    "note": item["note"],
                }
            )
    HELDOUT.write_text(
        json.dumps(
            {
                "purpose": "Exclude these sections when finetune/generate_data.py rebuilds instructions, so retrieval questions do not leak into training.",
                "sections": heldout,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {len(questions)} questions, {len(heldout)} held-out sections, {paraphrases} paraphrases.")


if __name__ == "__main__":
    main()
