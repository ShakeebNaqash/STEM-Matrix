"""Write the confidence-gate questions and add their sections to the held-out list.

These questions are not part of the 60-question recall set. The calibration
script splits this file in half.

    python eval/build_confidence_questions.py
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHUNKS = ROOT / "corpus" / "processed" / "chunks.jsonl"
OUT = ROOT / "eval" / "data" / "confidence_questions.jsonl"
HELDOUT = ROOT / "eval" / "data" / "heldout_sections.json"

MATH = "openstax-calculus-volume-1"
PHYS = "openstax-university-physics-volume-2"

POSITIVES: list[dict[str, str]] = [
    {"book_id": MATH, "section": "1.1", "question": "What is the difference between a function and the set of points on its graph?"},
    {"book_id": MATH, "section": "1.3", "question": "How is the sine of an angle defined from the side lengths of a right triangle?"},
    {"book_id": MATH, "section": "1.4", "question": "What is an inverse function, and when does a function have one?"},
    {"book_id": MATH, "section": "1.5", "question": "How are an exponential function and a logarithm inverses of each other?"},
    {"book_id": MATH, "section": "3.2", "question": "How is the derivative function f'(x) obtained from the limit of a difference quotient?"},
    {"book_id": MATH, "section": "3.4", "question": "How is instantaneous velocity the derivative of position with respect to time?"},
    {"book_id": MATH, "section": "3.7", "question": "What is the formula for the derivative of an inverse function?"},
    {"book_id": MATH, "section": "5.4", "question": "What does the net change theorem say about integrating a rate of change?"},
    {"book_id": MATH, "section": "5.6", "question": "What is the indefinite integral of e to the x?"},
    {"book_id": MATH, "section": "5.7", "question": "Which integral evaluates to the inverse tangent?"},
    {"book_id": MATH, "section": "6.3", "question": "How does the method of cylindrical shells compute a volume of revolution?"},
    {"book_id": MATH, "section": "6.5", "question": "How is the work done by a variable force written as an integral?"},
    {"book_id": MATH, "section": "6.6", "question": "How is the center of mass of a thin rod defined with an integral?"},
    {"book_id": MATH, "section": "6.9", "question": "What is the derivative of the hyperbolic sine?"},
    {"book_id": PHYS, "section": "1.1", "question": "What does it mean for two objects to be in thermal equilibrium?"},
    {"book_id": PHYS, "section": "1.2", "question": "How is a Celsius temperature converted to kelvin?"},
    {"book_id": PHYS, "section": "1.5", "question": "What happens to the temperature of a substance while it is changing phase?"},
    {"book_id": PHYS, "section": "2.3", "question": "What does the equipartition theorem say about energy per degree of freedom?"},
    {"book_id": PHYS, "section": "2.4", "question": "What is the Maxwell-Boltzmann distribution of molecular speeds?"},
    {"book_id": PHYS, "section": "3.1", "question": "What is a thermodynamic system, and what is its surroundings?"},
    {"book_id": PHYS, "section": "3.2", "question": "How do work and heat differ as ways of transferring energy?"},
    {"book_id": PHYS, "section": "3.5", "question": "What is the molar heat capacity of an ideal gas at constant volume?"},
    {"book_id": PHYS, "section": "3.6", "question": "What is an adiabatic process for an ideal gas?"},
    {"book_id": PHYS, "section": "4.1", "question": "What distinguishes a reversible thermodynamic process from an irreversible one?"},
    {"book_id": PHYS, "section": "4.3", "question": "How does a refrigerator move heat from a colder body to a hotter body?"},
    {"book_id": PHYS, "section": "4.6", "question": "How is a change in entropy defined for a reversible heat transfer?"},
    {"book_id": PHYS, "section": "5.1", "question": "What is electric charge, and how do like charges interact?"},
    {"book_id": PHYS, "section": "5.2", "question": "How does charging by induction put a net charge on a conductor?"},
    {"book_id": PHYS, "section": "5.4", "question": "What is an electric field?"},
    {"book_id": PHYS, "section": "5.5", "question": "How do you calculate the electric field of a continuous charge distribution?"},
    {"book_id": PHYS, "section": "5.6", "question": "What do electric field lines represent?"},
    {"book_id": PHYS, "section": "5.7", "question": "What is an electric dipole?"},
    {"book_id": PHYS, "section": "7.1", "question": "What is electric potential energy of a charge in an electric field?"},
    {"book_id": PHYS, "section": "7.4", "question": "How can the electric field be recovered from the electric potential?"},
    {"book_id": PHYS, "section": "7.5", "question": "What is an equipotential surface?"},
    {"book_id": PHYS, "section": "8.3", "question": "How much energy is stored in a charged capacitor?"},
    {"book_id": PHYS, "section": "8.4", "question": "What does inserting a dielectric do to the capacitance of a capacitor?"},
    {"book_id": PHYS, "section": "9.1", "question": "What is electric current?"},
    {"book_id": PHYS, "section": "10.1", "question": "What is electromotive force?"},
    {"book_id": PHYS, "section": "10.2", "question": "How do you find the equivalent resistance of resistors wired in parallel?"},
]

NEGATIVES: list[dict[str, str]] = [
    {"group": "near_domain", "question": "What is the period of a transverse wave on a string under tension?"},
    {"group": "near_domain", "question": "How does a double-slit experiment produce a pattern of bright and dark fringes?"},
    {"group": "near_domain", "question": "State Snell's law relating the angles of incidence and refraction."},
    {"group": "near_domain", "question": "How is the focal length of a thin lens related to the object and image distances?"},
    {"group": "near_domain", "question": "What is the condition for an infinite series of real numbers to converge?"},
    {"group": "near_domain", "question": "What is the ratio test for convergence of a series?"},
    {"group": "near_domain", "question": "What does it mean for a sequence of real numbers to converge?"},
    {"group": "near_domain", "question": "How do you row-reduce a matrix to reduced row echelon form?"},
    {"group": "near_domain", "question": "What is the determinant of a two-by-two matrix?"},
    {"group": "near_domain", "question": "What is a basis for a finite-dimensional vector space?"},
    {"group": "near_domain", "question": "What does it mean for a set of vectors to be linearly independent?"},
    {"group": "near_domain", "question": "What is the sample space of a probability experiment?"},
    {"group": "near_domain", "question": "State Bayes' theorem for two events."},
    {"group": "near_domain", "question": "What is the expected value of a discrete random variable?"},
    {"group": "near_domain", "question": "What does the Reynolds number tell you about a flowing fluid?"},
    {"group": "near_domain", "question": "What is the continuity equation for an incompressible fluid?"},
    {"group": "near_domain", "question": "What is dynamic viscosity?"},
    {"group": "near_domain", "question": "How does a concave mirror form a real image of a distant object?"},
    {"group": "near_domain", "question": "What is the wavelength of the fundamental standing sound wave in a pipe closed at one end?"},
    {"group": "near_domain", "question": "What is the radius of convergence of a power series?"},
    {"group": "off_topic", "question": "What is the capital of Japan?"},
    {"group": "off_topic", "question": "Who wrote Pride and Prejudice?"},
    {"group": "off_topic", "question": "How do you knead pizza dough?"},
    {"group": "off_topic", "question": "In what year was the Eiffel Tower completed?"},
    {"group": "off_topic", "question": "How many players are on a cricket team?"},
    {"group": "off_topic", "question": "What language is spoken in Brazil?"},
    {"group": "off_topic", "question": "Who painted the Mona Lisa?"},
    {"group": "off_topic", "question": "What is the capital of Canada?"},
    {"group": "off_topic", "question": "How do you change a bicycle inner tube?"},
    {"group": "off_topic", "question": "What is the plot of The Great Gatsby?"},
    {"group": "off_topic", "question": "How do you tie a bowline knot?"},
    {"group": "off_topic", "question": "What is the main ingredient in hummus?"},
    {"group": "off_topic", "question": "Who was the first person to walk on the Moon?"},
    {"group": "off_topic", "question": "What is the name of the longest river in Africa?"},
    {"group": "off_topic", "question": "How many strings does a standard violin have?"},
    {"group": "mechanics", "question": "What is the moment of inertia of a solid sphere about an axis through its center?"},
    {"group": "mechanics", "question": "How do you compute the torque of a force about a chosen pivot?"},
    {"group": "mechanics", "question": "What is the condition for static equilibrium of a rigid body?"},
    {"group": "mechanics", "question": "What is the orbital speed of a satellite in a circular orbit?"},
    {"group": "mechanics", "question": "How does kinetic friction do negative work on a block sliding across a floor?"},
    {"group": "mechanics", "question": "What is the impulse-momentum theorem?"},
    {"group": "mechanics", "question": "What is the period of a mass oscillating on a spring?"},
    {"group": "mechanics", "question": "When is the angular momentum of a system conserved?"},
    {"group": "mechanics", "question": "What is the gravitational potential energy of a mass near Earth's surface?"},
    {"group": "mechanics", "question": "How do you resolve the weight of a block on an inclined plane into components?"},
    {"group": "mechanics", "question": "What is the centripetal acceleration of uniform circular motion?"},
    {"group": "mechanics", "question": "What is the coefficient of kinetic friction?"},
    {"group": "mechanics", "question": "What is the work-energy theorem for a single particle?"},
    {"group": "mechanics", "question": "How is a rocket's thrust related to the speed of its exhaust?"},
    {"group": "mechanics", "question": "What is Young's modulus?"},
]


def main() -> None:
    titles: dict[tuple[str, str], str] = {}
    for line in CHUNKS.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        titles[(str(row["book_id"]), str(row["section_number"]))] = str(row["section_title"])
    groups = [item["group"] for item in NEGATIVES]
    if len(POSITIVES) != 40 or len(NEGATIVES) != 50:
        raise SystemExit(f"Expected 40 positives and 50 negatives, got {len(POSITIVES)} and {len(NEGATIVES)}.")
    if groups.count("near_domain") != 20 or groups.count("off_topic") != 15 or groups.count("mechanics") != 15:
        raise SystemExit(f"Expected 20/15/15 negatives, got {groups.count('near_domain')}/{groups.count('off_topic')}/{groups.count('mechanics')}.")
    questions: list[dict[str, object]] = []
    new_sections: list[dict[str, str]] = []
    for item in POSITIVES:
        key = (item["book_id"], item["section"])
        if key not in titles:
            raise SystemExit(f"Missing section {key}")
        questions.append(
            {
                "question": item["question"],
                "book_id": item["book_id"],
                "section_number": item["section"],
                "section_title": titles[key],
                "negative": False,
            }
        )
        new_sections.append({"book_id": item["book_id"], "section_number": item["section"], "section_title": titles[key]})
    for item in NEGATIVES:
        questions.append(
            {
                "question": item["question"],
                "book_id": None,
                "section_number": None,
                "section_title": None,
                "negative": True,
                "negative_group": item["group"],
            }
        )
    OUT.write_text("".join(json.dumps(item, ensure_ascii=False) + "\n" for item in questions), encoding="utf-8")
    payload = json.loads(HELDOUT.read_text(encoding="utf-8"))
    list_name = "retrieval_eval" if "retrieval_eval" in payload else "sections"
    existing = {(str(item["book_id"]), str(item["section_number"])) for item in payload.get(list_name, [])}
    added = 0
    for item in new_sections:
        key = (item["book_id"], item["section_number"])
        if key in existing:
            continue
        payload.setdefault(list_name, []).append(item)
        existing.add(key)
        added += 1
    if "generation_eval" not in payload:
        payload["purpose"] = (
            "Exclude these sections when finetune/generate_data.py rebuilds instructions, so retrieval "
            "and confidence-calibration questions do not leak into training. Includes primary sections, "
            "acceptable sections, and the sections used by eval/data/confidence_questions.jsonl. "
            "Negative questions have no section. Held-out sections stay in the retrieval index."
        )
    HELDOUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(questions)} confidence questions and added {added} sections to {list_name}.")


if __name__ == "__main__":
    main()
