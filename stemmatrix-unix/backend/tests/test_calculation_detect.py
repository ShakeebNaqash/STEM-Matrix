from app.orchestrator.chat import ChatPipeline
from app.orchestrator.estimate import ESTIMATE_LINE
from app.orchestrator.model_client import ScriptedMockModelClient
from app.orchestrator.router import QuestionRouter, looks_like_calculation
from app.orchestrator.self_healing import SelfHealingSolver
from app.solvers.dispatcher import SolverDispatcher
from app.solvers.request_fallback import prepare_regex

HIT = {
    "chunk_id": "calc-1",
    "book": "Calculus Volume 1",
    "book_id": "openstax-calculus-volume-1",
    "chapter": "Limits",
    "section": "2.2",
    "section_title": "The Limit Laws",
    "page": 12,
    "text": "A cited passage from the indexed book.",
}

CALCULATIONS = (
    "Find the arc length of y = x**2 from x = 0 to x = 1.",
    "How far does a pebble fall in 2.5 seconds from rest?",
    "Compute the average value of 3*t + 1 on the interval from 0 to 4.",
    "Determine the work to stretch a spring 0.2 m if k = 40 N/m.",
    "Evaluate the line integral of x dy along y = x**2 from 0 to 1.",
    "How many joules are stored in a 2 F capacitor charged to 5 V?",
    "Calculate the torque when a 6 N force acts 0.4 m from the pivot.",
    "Find the radius of convergence of sum n*x**n for n starting at 1.",
    "How long does a 12 ohm heater take to use 480 J at 2 A?",
    "Compute the flux of (y, -x) through the circle of radius 2.",
    "What is the value of the surface integral of 3 over the unit disk?",
    "Solve for the tension in a 5 kg lamp hanging from two 30 degree wires.",
    "How fast is the area of a circle growing when the radius is 4 cm and dr/dt is 0.5 cm/s?",
    "Find the centroid of the triangle with vertices (0, 0), (6, 0) and (0, 3).",
    "Determine the impulse delivered by a 8 N force lasting 0.25 s.",
    "Evaluate the Fourier coefficient a0 for f(x) = x on -1 to 1.",
    "How much charge flows past a point in 3 s if the current is 1.5 A?",
    "Compute the divergence of (x**2, y**2, z**2) at (1, 2, 3).",
    "Find the angle between the vectors (1, 2, 2) and (2, 0, 1).",
    "Calculate the pressure at 4 m depth in water of density 1000 kg/m**3.",
)

CONCEPTUAL = (
    "What is a vertical asymptote?",
    "Explain why a derivative can be negative.",
    "Define a 3 by 3 identity matrix.",
    "State the quadratic formula for a*x**2 + b*x + c = 0.",
    "Describe the graph of y = x**2.",
    "Compare kinetic energy at 2 m/s and 4 m/s.",
    "Why is the integral of 1/x equal to ln|x|?",
    "Explain the chain rule with f(x) = (2*x + 1)**3.",
    "What is a vertical asymptote of 1/(x - 2)?",
    "Describe continuity of x**2 at x = 0.",
    "Compare a 2 ohm resistor with a 4 ohm resistor in words.",
    "Define electric flux through a 5 cm square.",
    "State Ohm's law for a 12 V battery.",
    "Explain what a 2 by 2 determinant measures.",
    "Describe simple harmonic motion with period 0.5 s.",
    "Why does a 1 kg mass weigh about 9.8 N on Earth?",
    "What is the chain rule?",
    "Explain integration by parts.",
    "Describe the idea of a limit.",
    "Compare speed and velocity in plain language.",
    "Define the dot product of two vectors.",
)


class RecordingEstimate:
    def __init__(self) -> None:
        self.questions: list[str] = []

    def complete(self, question: str) -> str:
        self.questions.append(question)
        return "Working from the given values.\nAnswer: 7"


def _pipeline(estimate: RecordingEstimate):
    calls: list[str] = []

    def search(query: str, **kwargs: object) -> list[dict[str, object]]:
        calls.append(query)
        return [HIT]

    mock = ScriptedMockModelClient(["A cited passage from the indexed book [1]."] * 40)
    pipeline = ChatPipeline(
        QuestionRouter(),
        search,
        mock,
        SelfHealingSolver(SolverDispatcher(), model_client=mock, max_attempts=1),
        estimate_model=estimate,
    )
    return pipeline, calls


WHAT_CALCULATIONS = (
    "What is 9 times 7?",
    "What does 18 divided by 3 equal?",
    "What current flows in a 6 ohm wire at 12 V?",
    "What speed covers 20 m in 4 s?",
)

WHAT_TRAPS = (
    "What is a 3 by 3 identity matrix?",
    "What is the chain rule?",
    "What does Ohm's law say?",
    "Explain what is 4 plus 5.",
    "What is a root of x**2 - 4?",
)


def test_what_questions_with_a_number_look_like_calculations() -> None:
    for question in WHAT_CALCULATIONS:
        assert looks_like_calculation(question), question
        assert prepare_regex(question) is None, question


def test_what_traps_stay_off_the_estimate_path() -> None:
    for question in WHAT_TRAPS:
        assert looks_like_calculation(question) is False, question


def test_twenty_calculation_questions_look_like_calculations() -> None:
    assert len(CALCULATIONS) >= 20
    for question in CALCULATIONS:
        assert looks_like_calculation(question), question
        assert prepare_regex(question) is None, question


def test_twenty_conceptual_questions_do_not_look_like_calculations() -> None:
    assert len(CONCEPTUAL) >= 20
    numbered = [question for question in CONCEPTUAL if any(character.isdigit() for character in question)]
    assert len(numbered) >= 5
    for question in CONCEPTUAL:
        assert looks_like_calculation(question) is False, question


def test_calculation_questions_take_the_labelled_estimate_path() -> None:
    estimate = RecordingEstimate()
    pipeline, calls = _pipeline(estimate)
    for question in CALCULATIONS:
        events = list(pipeline.events(question))
        segment = next(payload for name, payload in events if name == "segment")
        assert segment["text"].startswith(ESTIMATE_LINE), question
        assert segment["unverified"] is True, question
        assert events[0][1]["mode"] == "problem_solving", question
    assert estimate.questions == list(CALCULATIONS)
    assert calls == []


def test_what_traps_stay_on_the_textbook_path() -> None:
    estimate = RecordingEstimate()
    pipeline, calls = _pipeline(estimate)
    for question in WHAT_TRAPS:
        events = list(pipeline.events(question))
        segment = next(payload for name, payload in events if name == "segment")
        assert events[0][1]["mode"] == "textbook_qa", question
        assert segment["source_type"] == "textbook", question
        assert "unverified" not in segment, question
    assert estimate.questions == []
    assert calls == list(WHAT_TRAPS)


def test_conceptual_questions_stay_on_the_textbook_path_with_citations() -> None:
    estimate = RecordingEstimate()
    pipeline, calls = _pipeline(estimate)
    for question in CONCEPTUAL:
        events = list(pipeline.events(question))
        segment = next(payload for name, payload in events if name == "segment")
        assert events[0][1]["mode"] == "textbook_qa", question
        assert segment["source_type"] == "textbook", question
        assert segment["citations"], question
        assert "unverified" not in segment, question
    assert estimate.questions == []
    assert calls == list(CONCEPTUAL)
