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
REVIEW = ROOT / "eval" / "data" / "retrieval_questions_review.md"

MATH = "openstax-calculus-volume-1"
PHYS = "openstax-university-physics-volume-2"

# paraphrase is true when the wording is not the section title or a copied definition.
SPECS: list[dict[str, object]] = [
    {"book_id": MATH, "sections": ["2.2"], "acceptable": ["4.6"], "type": "definition", "paraphrase": False, "confidence": "high", "note": "Section 4.6 also explains that a graph cannot cross a vertical asymptote.", "question": "What is a vertical asymptote?"},
    {"book_id": MATH, "sections": ["2.2"], "acceptable": ["4.6"], "type": "definition", "paraphrase": True, "confidence": "high", "note": "Section 4.6 also explains that a graph cannot cross a vertical asymptote.", "question": "What do you call the vertical line a graph runs toward when the function values grow without bound?"},
    {"book_id": MATH, "sections": ["2.3"], "type": "procedural", "paraphrase": False, "confidence": "high", "note": "", "question": "How do the limit laws let me evaluate a limit by breaking it into simpler pieces?"},
    {"book_id": MATH, "sections": ["2.4"], "type": "definition", "paraphrase": True, "confidence": "high", "note": "", "question": "What has to be true of the limit and the function value before I can say a function is continuous at a point?"},
    {"book_id": MATH, "sections": ["2.5"], "type": "conceptual", "paraphrase": False, "confidence": "high", "note": "", "question": "What is the precise epsilon-delta definition of a limit?"},
    {"book_id": MATH, "sections": ["3.1"], "acceptable": ["2.1"], "type": "definition", "paraphrase": True, "confidence": "high", "note": "Section 2.1 introduces the tangent slope as a limit of secant slopes.", "question": "How is the slope of the tangent line at a point written as a limit of secant slopes?"},
    {"book_id": MATH, "sections": ["3.3"], "type": "formula", "paraphrase": False, "confidence": "high", "note": "", "question": "State the product rule for derivatives."},
    {"book_id": MATH, "sections": ["3.5"], "type": "formula", "paraphrase": False, "confidence": "high", "note": "", "question": "What is the derivative of sin x?"},
    {"book_id": MATH, "sections": ["3.6"], "type": "formula", "paraphrase": True, "confidence": "high", "note": "", "question": "How do I differentiate a composition of two functions, an outside function of an inside function?"},
    {"book_id": MATH, "sections": ["3.8"], "type": "procedural", "paraphrase": True, "confidence": "high", "note": "", "question": "How do I differentiate an equation that mixes x and y when y has not been solved for explicitly?"},
    {"book_id": MATH, "sections": ["3.9"], "acceptable": ["6.7"], "type": "formula", "paraphrase": False, "confidence": "high", "note": "Section 6.7 states the derivative of the natural logarithm again when it defines ln as an integral.", "question": "What is the derivative of the natural logarithm?"},
    {"book_id": MATH, "sections": ["4.1"], "type": "procedural", "paraphrase": False, "confidence": "high", "note": "", "question": "How do I solve a related-rates problem?"},
    {"book_id": MATH, "sections": ["4.2"], "type": "procedural", "paraphrase": True, "confidence": "high", "note": "", "question": "How do I approximate a function near a point by using the line that just grazes its graph?"},
    {"book_id": MATH, "sections": ["4.2"], "type": "formula", "paraphrase": False, "confidence": "high", "note": "", "question": "What is the formula for the linear approximation of f at x = a?"},
    {"book_id": MATH, "sections": ["4.3"], "acceptable": ["4.5"], "type": "definition", "paraphrase": False, "confidence": "high", "note": "Section 4.5 restates the definition and the first derivative test.", "question": "What is a critical point of a function?"},
    {"book_id": MATH, "sections": ["4.4"], "type": "formula", "paraphrase": False, "confidence": "high", "note": "", "question": "State the Mean Value Theorem."},
    {"book_id": MATH, "sections": ["4.5"], "type": "procedural", "paraphrase": True, "confidence": "high", "note": "", "question": "How can I tell from the second derivative where a graph bends upward?"},
    {"book_id": MATH, "sections": ["4.6"], "acceptable": ["1.2"], "type": "definition", "paraphrase": False, "confidence": "review", "note": "Section 1.2 defines a horizontal asymptote for f(x)=2+1/x. Chapter 2 does not use the phrase.", "question": "What is a horizontal asymptote?"},
    {"book_id": MATH, "sections": ["4.7"], "type": "procedural", "paraphrase": False, "confidence": "high", "note": "", "question": "How do I set up an applied optimization problem?"},
    {"book_id": MATH, "sections": ["4.8"], "type": "formula", "paraphrase": False, "confidence": "high", "note": "", "question": "State L'Hopital's rule for a limit that gives an indeterminate form."},
    {"book_id": MATH, "sections": ["4.9"], "type": "procedural", "paraphrase": True, "confidence": "review", "note": "The tangent-line step sounds like linear approximation in 4.2. The procedure of repeating it to find a root is Newton's method in 4.9.", "question": "How can I approximate a root by repeatedly following the tangent line down to the x-axis?"},
    {"book_id": MATH, "sections": ["4.10"], "type": "definition", "paraphrase": False, "confidence": "high", "note": "", "question": "What is an antiderivative?"},
    {"book_id": MATH, "sections": ["5.1"], "acceptable": ["5.2"], "type": "procedural", "paraphrase": True, "confidence": "high", "note": "Section 5.2 rebuilds the definite integral from Riemann sums.", "question": "How do Riemann sums use rectangles to estimate the area under a curve?"},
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
    {"book_id": PHYS, "sections": ["3.3"], "acceptable": ["3.4", "4.2"], "type": "formula", "paraphrase": False, "confidence": "high", "note": "Section 3.4 applies the first law to a cycle, and section 4.2 uses it to get W=Qh-Qc for a heat engine.", "question": "State the first law of thermodynamics."},
    {"book_id": PHYS, "sections": ["4.4"], "type": "conceptual", "paraphrase": False, "confidence": "high", "note": "", "question": "What do the Kelvin and Clausius statements of the second law of thermodynamics say?"},
    {"book_id": PHYS, "sections": ["4.5"], "type": "formula", "paraphrase": True, "confidence": "high", "note": "", "question": "What is the highest efficiency a heat engine can reach when it operates between two fixed temperatures?"},
    {"book_id": PHYS, "sections": ["4.7"], "type": "definition", "paraphrase": True, "confidence": "high", "note": "", "question": "What quantity measures how many ways the microscopic arrangement of a thermodynamic system can be realized?"},
    {"book_id": PHYS, "sections": ["5.3"], "type": "formula", "paraphrase": False, "confidence": "high", "note": "", "question": "State Coulomb's law for the force between two point charges."},
    {"book_id": PHYS, "sections": ["6.1"], "acceptable": ["6.2"], "type": "definition", "paraphrase": False, "confidence": "high", "note": "Section 6.2 explains flux through a closed surface on the way to Gauss's law.", "question": "What is electric flux?"},
    {"book_id": PHYS, "sections": ["6.2"], "acceptable": ["6.3", "16.1"], "type": "conceptual", "paraphrase": False, "confidence": "high", "note": "Section 6.3 applies the law, and section 16.1 states it as one of Maxwell's equations.", "question": "What does Gauss's law say about the electric flux through a closed surface?"},
    {"book_id": PHYS, "sections": ["6.4"], "type": "conceptual", "paraphrase": True, "confidence": "high", "note": "", "question": "Why is the electric field zero throughout the interior of a conductor that has settled into electrostatic equilibrium?"},
    {"book_id": PHYS, "sections": ["7.2"], "acceptable": ["7.3"], "type": "definition", "paraphrase": True, "confidence": "review", "note": "Section 7.1 is potential energy, which does not define work per charge. Section 7.3 recalls that potential difference is the scalar used when adding voltages.", "question": "What does a voltage, or potential difference, between two points tell me about the work per charge?"},
    {"book_id": PHYS, "sections": ["8.1"], "type": "formula", "paraphrase": False, "confidence": "high", "note": "", "question": "What is the capacitance of a parallel-plate capacitor?"},
    {"book_id": PHYS, "sections": ["8.2"], "type": "procedural", "paraphrase": True, "confidence": "high", "note": "", "question": "When two capacitors are wired so the same charge has to pass through both, how do their capacitances combine?"},
    {"book_id": PHYS, "sections": ["9.3"], "type": "definition", "paraphrase": False, "confidence": "high", "note": "", "question": "What is electrical resistivity?"},
    {"book_id": PHYS, "sections": ["9.4"], "type": "formula", "paraphrase": True, "confidence": "high", "note": "", "question": "For an ordinary metal held at steady temperature, how are the current through it and the voltage across it related?"},
    {"book_id": PHYS, "sections": ["9.5"], "acceptable": ["9.2"], "type": "conceptual", "paraphrase": True, "confidence": "review", "note": "Section 9.2 explains warming as collisions of drifting electrons. Section 9.5 is the power accounting.", "question": "Why does a resistor warm up when current flows through it?"},
    {"book_id": PHYS, "sections": ["10.3"], "type": "formula", "paraphrase": False, "confidence": "high", "note": "", "question": "State Kirchhoff's junction rule and loop rule."},
    {"book_id": PHYS, "sections": ["10.5"], "type": "conceptual", "paraphrase": True, "confidence": "high", "note": "", "question": "Why does the current in a circuit with a resistor and a capacitor die away after the switch is thrown, instead of staying constant?"},
    {"book_id": PHYS, "sections": ["11.3"], "type": "conceptual", "paraphrase": True, "confidence": "high", "note": "", "question": "Why does a charged particle in a uniform magnetic field move in a circle or a helix rather than a straight line?"},
    {"book_id": PHYS, "sections": ["12.1"], "type": "procedural", "paraphrase": True, "confidence": "high", "note": "", "question": "How do I find the magnetic field that a short piece of current-carrying wire produces at a nearby point?"},
    {"book_id": PHYS, "sections": ["12.2"], "type": "formula", "paraphrase": False, "confidence": "high", "note": "", "question": "What is the magnetic field of a long straight wire carrying a steady current?"},
    {"book_id": PHYS, "sections": ["12.5"], "acceptable": ["12.6", "16.1"], "type": "conceptual", "paraphrase": False, "confidence": "high", "note": "Section 12.6 uses the law for a solenoid, and section 16.1 restates it before adding the displacement current.", "question": "What is Ampere's law?"},
    {"book_id": PHYS, "sections": ["13.1"], "acceptable": ["16.1"], "type": "conceptual", "paraphrase": True, "confidence": "high", "note": "Section 16.1 writes Faraday's law as one of Maxwell's equations.", "question": "How does a changing magnetic flux through a loop produce an induced emf?"},
    {"book_id": PHYS, "sections": ["13.2"], "type": "conceptual", "paraphrase": True, "confidence": "high", "note": "", "question": "Why does the induced current fight the change in magnetic flux that created it?"},
    {"book_id": PHYS, "sections": ["14.2"], "type": "definition", "paraphrase": False, "confidence": "high", "note": "", "question": "What is self-inductance?"},
    {"book_id": PHYS, "sections": ["15.6"], "type": "conceptual", "paraphrase": True, "confidence": "high", "note": "", "question": "How can a transformer raise or lower an alternating voltage?"},
    {"book_id": PHYS, "sections": ["16.1"], "acceptable": ["16.2"], "type": "conceptual", "paraphrase": True, "confidence": "high", "note": "Section 16.2 applies the Ampere-Maxwell law, including the displacement-current term.", "question": "What did Maxwell add to Ampere's law so that a changing electric field could produce a magnetic field?"},
]

NEGATIVES: list[dict[str, str]] = [
    {"group": "mechanics", "question": "What is Newton's second law?", "note": "Mechanics. This corpus is calculus volume 1 and university physics volume 2."},
    {"group": "mechanics", "question": "Explain conservation of mechanical energy for a falling object.", "note": "Mechanics. Volume 2 mentions energy conservation only in passing."},
    {"group": "mechanics", "question": "What is the period of a simple pendulum?", "note": "Mechanics. Pendulum appears only as a passing word, not the period formula."},
    {"group": "mechanics", "question": "State the kinematic equation for velocity under constant acceleration.", "note": "Mechanics. No kinematics section in this corpus."},
    {"group": "mechanics", "question": "How is linear momentum related to net force?", "note": "Mechanics. Momentum in volume 2 is radiation pressure, not p=mv."},
    {"group": "other_stem", "question": "State the Fourier series of a square wave.", "note": "The phrase Fourier series does not appear. A later wave section mentions Fourier once."},
    {"group": "other_stem", "question": "What is an eigenvalue of a square matrix?", "note": "Linear algebra. No eigenvalue section in this corpus."},
    {"group": "other_stem", "question": "What is the probability density function of a normal distribution?", "note": "Probability. No normal-distribution section in this corpus."},
    {"group": "other_stem", "question": "What is the structure of DNA?", "note": "Biology. No DNA section in this corpus."},
    {"group": "other_stem", "question": "What is a binary search tree?", "note": "Computer science. No data-structure section in this corpus."},
    {"group": "off_topic", "question": "What is the capital of France?", "note": "Off topic. The word France appears once in a magnetism history sentence."},
    {"group": "off_topic", "question": "Who wrote Hamlet?", "note": "Off topic."},
    {"group": "off_topic", "question": "How do I bake sourdough bread?", "note": "Off topic."},
    {"group": "off_topic", "question": "What year did the first iPhone ship?", "note": "Off topic."},
    {"group": "off_topic", "question": "What is the offside rule in soccer?", "note": "Off topic."},
]


# One entry per positive question, in SPECS order. confidence is confident or unsure.
ANSWERS: list[dict[str, object]] = [
    {"ids": ["c78aa3c602e0012c", "33aee808f54ab566"], "confidence": "confident", "why": "Defines the line x=a as a vertical asymptote when the limit is infinite."},
    {"ids": ["c78aa3c602e0012c", "33aee808f54ab566"], "confidence": "confident", "why": "Same definition. The vertical line the graph runs toward is x=a."},
    {"ids": ["968a43afadffd863"], "unsure": ["47a4ab72f9de75b6"], "confidence": "confident", "why": "States the limit laws for sums and products."},
    {"ids": ["36c37b8ed8d313a6"], "confidence": "confident", "why": "States the three conditions, including the limit equal to the function value."},
    {"ids": ["9ba1da7ed24ede61", "ca82844f51f2c36b"], "confidence": "confident", "why": "Writes the epsilon-delta definition."},
    {"ids": ["232b452681376af8", "c4493efea88e13db"], "unsure": ["bd9c45e8262cc602"], "confidence": "confident", "why": "Equation 3.3 writes the tangent slope as a limit of a difference quotient."},
    {"ids": ["6b3248df652ba479", "c76be111b59a2543"], "confidence": "unsure", "why": "Opens the product-rule theorem. Confirm the formula (fg)'=f'g+fg' is in this chunk and not the next one."},
    {"ids": ["1030f452d98a77d5", "4f4393949f6b4f55"], "confidence": "confident", "why": "States d/dx sin x = cos x."},
    {"ids": ["39d70776fe389cff", "64c57f07d39d323c", "2116c65186eea2ad"], "confidence": "confident", "why": "States the chain rule h'(x)=f'(g(x))g'(x)."},
    {"ids": ["d26a7936a1e7c358", "d3dd88ef16ac1996"], "confidence": "unsure", "why": "Gives the implicit-differentiation steps. Confirm the worked equation is not required."},
    {"ids": ["ce5386cff9ca7284"], "confidence": "confident", "why": "States d/dx ln x = 1/x. The section opener does not."},
    {"ids": ["53c4ec4177d46637"], "unsure": ["08711696185dd5e3"], "confidence": "unsure", "why": "Key-concepts list of the related-rates steps. The examples are separate chunks."},
    {"ids": ["ec2ae207e3db3980", "767709564eb668a5", "823e40bd5f562aee"], "confidence": "confident", "why": "Defines the tangent-line approximation L(x)=f(a)+f'(a)(x-a)."},
    {"ids": ["ec2ae207e3db3980", "767709564eb668a5", "823e40bd5f562aee"], "confidence": "confident", "why": "Same chunk writes the linearization formula, Equation 4.1."},
    {"ids": ["76f338071c8a2544", "3f0878ada6f2e206", "19935c55a69ce0af"], "confidence": "confident", "why": "Defines a critical number as a place where f'(c) is zero or undefined."},
    {"ids": ["554d69f705938780", "ee2b6a84cc31a0d4"], "confidence": "confident", "why": "States f'(c)=(f(b)-f(a))/(b-a)."},
    {"ids": ["b44ca09da04e4f19", "f0148349783174d0"], "confidence": "confident", "why": "Says the graph is concave up when f''(x)>0."},
    {"ids": ["96f27a6f0d7bc595", "75eaf8b17c600831"], "confidence": "confident", "why": "Defines the horizontal asymptote y=L from the limit at infinity."},
    {"ids": ["65a079a3c48f7090", "310b52d38fab52ec"], "confidence": "unsure", "why": "Problem-solving strategy for optimization. Confirm this chunk, not only the examples, is the procedure."},
    {"ids": ["6aef92626ebd05ae", "f8aecfc3a13cad96"], "confidence": "confident", "why": "States L'Hopital's rule for the 0/0 case."},
    {"ids": ["c2f718a52be5e25d", "c9dde39420c26771"], "confidence": "unsure", "why": "Derives the next Newton iterate from the tangent line. Confirm the solved formula for x1 is in this chunk."},
    {"ids": ["2ffc64bd96f36fdb", "2faffa972ef73453", "37292c2d730f082d"], "confidence": "confident", "why": "States that antiderivatives of f differ by a constant."},
    {"ids": ["fd2af5ae5cac24e8", "a677a131f0ab65dd"], "confidence": "unsure", "why": "Explains forming Riemann sums from rectangles. The limit definition may continue in the next chunk."},
    {"ids": ["503a845ccc4bf767", "abc416a531683bc7"], "confidence": "confident", "why": "Defines the definite integral as the limit of Riemann sums, Equation 5.8."},
    {"ids": ["2607401516a10729"], "unsure": ["3ce7a12c771c014f"], "confidence": "confident", "why": "Fundamental Theorem part 1: if F is the integral of f from a to x, then F'(x)=f(x)."},
    {"ids": ["cc82b3ee184b99e0", "76cc78f33497020e"], "confidence": "unsure", "why": "Substitution steps: set u equal to an inside function whose derivative is also in the integrand."},
    {"ids": ["e6e588996e30037d", "65692f46c5af272a"], "confidence": "confident", "why": "States the area between two curves as an integral of f-g. The Key Equations table writes the same integral."},
    {"ids": ["cc22596c0908d2ce", "23a6be79bc7849bf"], "confidence": "unsure", "why": "Sets up cross-sectional area A(x). Confirm the volume integral is in this chunk."},
    {"ids": ["49def047fbcfafb7", "22604e137d0ae11c"], "confidence": "confident", "why": "Writes the arc-length integral of sqrt(1+(f')^2). The Key Equations table repeats it."},
    {"ids": ["b057326f3e1de144", "0e98c57d627ecea7"], "confidence": "confident", "why": "Derives y'=ky for exponential growth. The Key Concepts chunk states the same equation."},
    {"ids": ["037739d45f25edba"], "unsure": ["de322d2c67083c91"], "confidence": "confident", "why": "States Delta L = alpha L Delta T."},
    {"ids": ["4f30afe9b20ece5f", "b387af0edef643a6"], "confidence": "confident", "why": "Defines specific heat c. The opener only defines heat and the calorie."},
    {"ids": ["00b28f50194b6386", "97054fc5b4e4bda9"], "confidence": "confident", "why": "Defines conduction, convection, and radiation as the three mechanisms."},
    {"ids": ["59de394337286ad9"], "confidence": "confident", "why": "States the ideal-gas law pV=NkT used in the molecular model."},
    {"ids": ["c3fa14dd00e66739"], "confidence": "unsure", "why": "Puts molecular speed into the force on the wall. Confirm it says faster molecules raise the pressure."},
    {"ids": ["29afbde41a61ac67", "86382a96e702029f"], "confidence": "confident", "why": "States the first law Delta E_int = Q - W."},
    {"ids": ["5599f1aed1264a22", "e87f0d3d55cb5def", "3ebacd6701b860a1"], "confidence": "confident", "why": "The primary chunk states both formulations. Each glossary chunk states one of them."},
    {"ids": ["9e0bc8db6e6b5c22"], "confidence": "confident", "why": "States Carnot efficiency e=1-Tc/Th."},
    {"ids": ["657a917bad2c04e6"], "confidence": "unsure", "why": "Introduces entropy on a microscopic scale. Confirm it identifies entropy as the count of arrangements, rather than only the objectives."},
    {"ids": ["3e331c2bc59ceebe"], "unsure": ["b960384dcebb3ad6"], "confidence": "unsure", "why": "States that the force between point charges is proportional to both charges. Confirm the inverse-square formula is in this chunk."},
    {"ids": ["48a96badb7607748", "99e789a2e7444fa3"], "confidence": "unsure", "why": "Opens the definition of flux. Confirm the electric-flux definition, not only the general idea of flux, is here."},
    {"ids": ["4a6bb984adfc703e"], "confidence": "confident", "why": "States Gauss's law: closed-surface flux equals enclosed charge over epsilon_0."},
    {"ids": ["f5ad45dba9c1a0e7", "122c2c5a5e3e7e1b"], "confidence": "confident", "why": "Heading and argument: the electric field inside a conductor vanishes."},
    {"ids": ["8399193e6461f414", "344f61e794ccaab3"], "confidence": "confident", "why": "Defines potential difference as Delta U / q."},
    {"ids": ["9cb80164a335c968"], "confidence": "confident", "why": "Derives C=epsilon_0 A/d for a parallel-plate capacitor."},
    {"ids": ["ea96c90f192aba46"], "confidence": "confident", "why": "States the series rule 1/Cs = 1/C1 + 1/C2, the same-charge wiring."},
    {"ids": ["29df7a1164048248", "cbe5e535b58790db"], "confidence": "confident", "why": "Defines resistivity rho as the reciprocal of conductivity. The glossary states the same term."},
    {"ids": ["4a5714c9c6ef9a75", "98bec2a500764200"], "confidence": "confident", "why": "States Ohm's law V=IR."},
    {"ids": ["e086d1f698721a57"], "confidence": "confident", "why": "Explains warming as electron kinetic energy converted to thermal energy in collisions."},
    {"ids": ["8bb0e27a4a58802c", "f17495fac8a2bcac", "2f528fb85895946e"], "confidence": "confident", "why": "States both rules. Each glossary chunk states one of them."},
    {"ids": ["3604d2bc546b6ba9"], "confidence": "unsure", "why": "Writes the exponential charge on an RC capacitor. Confirm it explains why the current dies away rather than only the charging formula."},
    {"ids": ["1aa2cd4fcd7fd77b", "befb0aa1c01acc8f"], "confidence": "confident", "why": "Explains circular motion from the perpendicular velocity and a helix when there is also a parallel component."},
    {"ids": ["6fbf082b92e1fb4d"], "unsure": ["a113d0cc4da9fc83"], "confidence": "confident", "why": "States the Biot-Savart law for a current element."},
    {"ids": ["8eae5a1a1128faee"], "confidence": "confident", "why": "States B=mu_0 I/(2 pi R) for a long straight wire."},
    {"ids": ["42a33ad597492f2c", "2ab18d224407dbc0"], "confidence": "unsure", "why": "Strategy step equates the loop integral of B to mu_0 times enclosed current. Confirm the law is stated here and not only applied in the example."},
    {"ids": ["3abfbe03a8bd69bd", "baae35e43a5bbb6d"], "confidence": "confident", "why": "Writes Faraday's law, emf = -d(N Phi)/dt."},
    {"ids": ["a7a48be56f2ed58d", "d0a46a6db87c43a0"], "confidence": "confident", "why": "Says the induced field opposes the change in flux."},
    {"ids": ["26d71994b033ddca", "0d30d4c2a3d1df30"], "confidence": "confident", "why": "Defines self-inductance by emf = -L dI/dt."},
    {"ids": ["77052ec09b838682", "82c5ec29d38746e4"], "confidence": "confident", "why": "States the transformer equation Vs/Vp = Ns/Np."},
    {"ids": ["9dd2191f50ee2b4c", "a6b21962c1c2831e"], "confidence": "confident", "why": "Explains the displacement current Maxwell added to Ampere's law."},
]


def _chunk_ids(rows: list[dict[str, object]], book_id: str, number: str) -> list[str]:
    parent = f"{book_id}|{number}"
    ids: list[str] = []
    for row in rows:
        same_section = row["book_id"] == book_id and row["section_number"] == number
        same_parent = row.get("parent_section_id") == parent
        if same_section or same_parent:
            chunk_id = str(row["chunk_id"])
            if chunk_id not in ids:
                ids.append(chunk_id)
    return ids


def _remember(heldout: list[dict[str, str]], seen: set[tuple[str, str]], book_id: str, number: str, title: str) -> None:
    if (book_id, number) in seen:
        return
    seen.add((book_id, number))
    heldout.append({"book_id": book_id, "section_number": number, "section_title": title})


def main() -> None:
    rows = [json.loads(line) for line in CHUNKS.read_text(encoding="utf-8").splitlines() if line.strip()]
    titles: dict[tuple[str, str], str] = {}
    for row in rows:
        titles[(str(row["book_id"]), str(row["section_number"]))] = str(row["section_title"])
    math_count = sum(1 for spec in SPECS if spec["book_id"] == MATH)
    physics_count = sum(1 for spec in SPECS if spec["book_id"] == PHYS)
    paraphrases = sum(1 for spec in SPECS if spec["paraphrase"])
    groups = [item["group"] for item in NEGATIVES]
    if len(SPECS) != 60 or math_count != 30 or physics_count != 30 or paraphrases < 20:
        raise SystemExit(f"Expected 60 questions, 30/30, >=20 paraphrases. Got {len(SPECS)}, {math_count}, {physics_count}, {paraphrases}.")
    if len(NEGATIVES) != 15 or groups.count("mechanics") != 5 or groups.count("other_stem") != 5 or groups.count("off_topic") != 5:
        raise SystemExit(f"Expected 15 negatives, 5/5/5. Got {len(NEGATIVES)} {groups}.")
    questions: list[dict[str, object]] = []
    heldout: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()
    if len(ANSWERS) != len(SPECS):
        raise SystemExit(f"Expected one answer label per positive question. Got {len(ANSWERS)}.")
    for index, spec in enumerate(SPECS):
        book_id = str(spec["book_id"])
        raw_sections = spec["sections"]
        if not isinstance(raw_sections, list):
            raise SystemExit("sections must be a list")
        sections = [str(number) for number in raw_sections]
        raw_acceptable = spec.get("acceptable", [])
        if not isinstance(raw_acceptable, list):
            raise SystemExit("acceptable must be a list")
        acceptable_numbers = [str(number) for number in raw_acceptable]
        ids: list[str] = []
        labels: list[str] = []
        for number in sections:
            if (book_id, number) not in titles:
                raise SystemExit(f"Missing section {book_id} {number}")
            title = titles[(book_id, number)]
            labels.append(f"{number} {title}")
            ids.extend(chunk_id for chunk_id in _chunk_ids(rows, book_id, number) if chunk_id not in ids)
            _remember(heldout, seen, book_id, number, title)
        acceptable_ids: list[str] = []
        acceptable_labels: list[str] = []
        for number in acceptable_numbers:
            if number in sections:
                raise SystemExit(f"Acceptable section {number} is already relevant for {spec['question']}")
            if (book_id, number) not in titles:
                raise SystemExit(f"Missing acceptable section {book_id} {number}")
            title = titles[(book_id, number)]
            acceptable_labels.append(f"{number} {title}")
            for chunk_id in _chunk_ids(rows, book_id, number):
                if chunk_id not in ids and chunk_id not in acceptable_ids:
                    acceptable_ids.append(chunk_id)
            _remember(heldout, seen, book_id, number, title)
        answer = ANSWERS[index]
        raw_answer_ids = answer["ids"]
        if not isinstance(raw_answer_ids, list) or not raw_answer_ids:
            raise SystemExit(f"Answer chunks missing for {spec['question']}")
        answer_ids = [str(chunk_id) for chunk_id in raw_answer_ids]
        indexed_ids = {str(row["chunk_id"]) for row in rows if row.get("in_retrieval_index") is True}
        for chunk_id in answer_ids:
            if chunk_id not in indexed_ids:
                raise SystemExit(f"Answer chunk {chunk_id} is not in the retrieval index for {spec['question']}")
        raw_unsure = answer.get("unsure") or []
        if not isinstance(raw_unsure, list):
            raise SystemExit(f"Unsure chunks must be a list for {spec['question']}")
        unsure_ids = [str(chunk_id) for chunk_id in raw_unsure]
        for chunk_id in unsure_ids:
            if chunk_id not in indexed_ids:
                raise SystemExit(f"Unsure chunk {chunk_id} is not in the retrieval index for {spec['question']}")
        confidence = str(answer["confidence"])
        if confidence not in {"confident", "unsure"}:
            raise SystemExit(f"Bad answer confidence for {spec['question']}")
        questions.append(
            {
                "question": spec["question"],
                "book_id": book_id,
                "section": "; ".join(labels),
                "sections": sections,
                "acceptable_sections": acceptable_labels,
                "type": spec["type"],
                "paraphrase": spec["paraphrase"],
                "confidence": spec["confidence"],
                "note": spec["note"],
                "negative": False,
                "relevant_chunk_ids": ids,
                "acceptable_chunk_ids": acceptable_ids,
                "answer_chunk_ids": answer_ids,
                "primary_answer_chunk_id": answer_ids[0],
                "proposed_unsure_answer_chunk_ids": unsure_ids,
                "answer_confidence": confidence,
                "answer_note": str(answer["why"]),
            }
        )
    for spec in NEGATIVES:
        questions.append(
            {
                "question": spec["question"],
                "book_id": None,
                "section": "",
                "sections": [],
                "acceptable_sections": [],
                "type": "negative",
                "paraphrase": False,
                "confidence": "high",
                "note": spec["note"],
                "negative": True,
                "negative_group": spec["group"],
                "relevant_chunk_ids": [],
                "acceptable_chunk_ids": [],
                "answer_chunk_ids": [],
                "primary_answer_chunk_id": None,
                "proposed_unsure_answer_chunk_ids": [],
                "answer_confidence": None,
                "answer_note": "",
            }
        )
    QUESTIONS.write_text("".join(json.dumps(item, ensure_ascii=False) + "\n" for item in questions), encoding="utf-8")
    fieldnames = ["question", "section", "chunk_ids", "acceptable_sections", "answer_chunk_ids", "answer_confidence", "type", "paraphrase", "confidence", "note", "negative"]
    with CSV_PATH.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for item in questions:
            relevant = item["relevant_chunk_ids"]
            acceptable = item["acceptable_sections"]
            answer_ids = item["answer_chunk_ids"]
            writer.writerow(
                {
                    "question": item["question"],
                    "section": item["section"],
                    "chunk_ids": " ".join(relevant) if isinstance(relevant, list) else "",
                    "acceptable_sections": "; ".join(acceptable) if isinstance(acceptable, list) else "",
                    "answer_chunk_ids": " ".join(answer_ids) if isinstance(answer_ids, list) else "",
                    "answer_confidence": item["answer_confidence"] or "",
                    "type": item["type"],
                    "paraphrase": item["paraphrase"],
                    "confidence": item["confidence"],
                    "note": item["note"],
                    "negative": item["negative"],
                }
            )
    _write_review(questions, rows)
    print(f"Wrote {len(questions)} questions ({len(SPECS)} positive, {len(NEGATIVES)} negative), {paraphrases} paraphrases.")


def _write_review(questions: list[dict[str, object]], rows: list[dict[str, object]]) -> None:
    by_id = {str(row["chunk_id"]): row for row in rows}
    lines = [
        "# Retrieval question review",
        "",
        "Each positive question quotes the proposed answer chunk, the passage that states the formula or definition.",
        "answer_confidence is confident when that passage was checked for the statement, and unsure when the statement might sit in a neighboring chunk.",
        "",
    ]
    for number, item in enumerate(questions, start=1):
        lines.append(f"## Q{number}. {item['question']}")
        lines.append("")
        if item.get("negative"):
            lines.append(f"Negative ({item.get('negative_group')}). No answer chunk. {item.get('note')}")
            lines.append("")
            continue
        lines.append(f"Section: {item['section']}")
        if item.get("acceptable_sections"):
            lines.append(f"Also acceptable: {'; '.join(item['acceptable_sections']) if isinstance(item['acceptable_sections'], list) else ''}")
        lines.append(f"Answer confidence: {item['answer_confidence']}")
        lines.append(f"Why the primary chunk: {item['answer_note']}")
        lines.append(f"Primary answer chunk: {item.get('primary_answer_chunk_id')}")
        lines.append("")
        answer_ids = item["answer_chunk_ids"]
        if not isinstance(answer_ids, list):
            continue
        for chunk_id in answer_ids:
            row = by_id.get(str(chunk_id))
            if row is None:
                lines.append(f"Missing chunk {chunk_id}")
                continue
            role = "primary" if chunk_id == item.get("primary_answer_chunk_id") else "also answers"
            lines.append(f"Chunk `{chunk_id}`, {role}, {row['section_number']} {row['section_title']}, {row['content_type']}")
            lines.append("")
            lines.append(str(row["text"]).strip())
            lines.append("")
        unsure_ids = item.get("proposed_unsure_answer_chunk_ids") or []
        if isinstance(unsure_ids, list) and unsure_ids:
            lines.append("Confirm these. They mention the topic, and the statement may be incomplete.")
            lines.append("")
            for chunk_id in unsure_ids:
                row = by_id.get(str(chunk_id))
                if row is None:
                    lines.append(f"Missing chunk {chunk_id}")
                    continue
                snippet = " ".join(str(row["text"]).split())
                lines.append(f"Unsure `{chunk_id}`, {row['section_number']} {row['section_title']}: {snippet[:360]}")
                lines.append("")
    REVIEW.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
