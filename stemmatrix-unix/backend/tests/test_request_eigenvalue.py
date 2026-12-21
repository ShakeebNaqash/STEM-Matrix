from app.solvers.dispatcher import SolverDispatcher
from app.solvers.domain_stem import interpret_question
from app.solvers.question_map import map_question, solver_text
from app.solvers.request_fallback import displayed_number, request_from_pieces


def _payload(matrix: str, select: str = "") -> dict[str, str]:
    return {
        "operation": "eigenvalue",
        "expression": "",
        "variable": "",
        "lower": "",
        "upper": "",
        "point": "",
        "matrix": matrix,
        "rounding": "",
        "select": select,
    }


def test_empty_select_reads_largest_from_the_question() -> None:
    question = "What is the greatest eigenvalue of [[7, 0], [0, 2]]?"
    request = request_from_pieces(question, _payload("[[7, 0], [0, 2]]"))
    assert request is not None
    assert request.extra_params.get("select") == "largest"
    shown = displayed_number(question, SolverDispatcher().dispatch(request))
    assert shown == 7.0


def test_empty_select_reads_smallest_from_the_question() -> None:
    question = "What is the smallest eigenvalue of [[7, 0], [0, 2]]?"
    request = request_from_pieces(question, _payload("[[7, 0], [0, 2]]"))
    assert request is not None
    assert request.extra_params.get("select") == "smallest"
    shown = displayed_number(question, SolverDispatcher().dispatch(request))
    assert shown == 2.0


def test_all_eigenvalues_and_spectrum_return_the_list() -> None:
    matrix = "[[3, 0], [0, -1]]"
    for question in (
        "List all eigenvalues of [[3, 0], [0, -1]].",
        "Find the spectrum of [[3, 0], [0, -1]].",
        "Determine the eigenvalues of [[3, 0], [0, -1]].",
    ):
        request = request_from_pieces(question, _payload(matrix))
        assert request is not None, question
        assert "select" not in request.extra_params
        response = SolverDispatcher().dispatch(request)
        assert response.numeric_result is None
        text = solver_text(question, response)
        assert text is not None
        assert "3" in text and "-1" in text


def test_copied_largest_select_still_picks_the_largest() -> None:
    question = "What is the dominant eigenvalue of [[8, 0], [0, 1]]?"
    request = request_from_pieces(question, _payload("[[8, 0], [0, 1]]", "dominant"))
    assert request is not None
    shown = displayed_number(question, SolverDispatcher().dispatch(request))
    assert shown == 8.0


def test_highest_and_lowest_select_one_eigenvalue() -> None:
    matrix = "[[9, 0], [0, 3]]"
    highest = "What is the highest eigenvalue of [[9, 0], [0, 3]]?"
    lowest = "What is the lowest eigenvalue of [[9, 0], [0, 3]]?"
    high_request = request_from_pieces(highest, _payload(matrix))
    low_request = request_from_pieces(lowest, _payload(matrix))
    assert high_request is not None
    assert low_request is not None
    assert high_request.extra_params.get("select") == "largest"
    assert low_request.extra_params.get("select") == "smallest"
    high_shown = displayed_number(highest, SolverDispatcher().dispatch(high_request))
    low_shown = displayed_number(lowest, SolverDispatcher().dispatch(low_request))
    assert high_shown == 9.0
    assert low_shown == 3.0
    mapped = map_question(highest)
    assert mapped is not None
    assert mapped.get("extra_params") == {"select": "largest"}


def test_regex_mapper_still_asks_which_eigenvalue_on_a_bare_singular() -> None:
    bare = interpret_question("What is the eigenvalue of [[4, 0], [0, 1]]?")
    assert bare["status"] == "needs_clarification"
    mapped = map_question("What is the largest eigenvalue of [[4, 0], [0, 1]]?")
    assert mapped is not None
    assert mapped.get("extra_params") == {"select": "largest"}
    smallest = interpret_question("What is the smallest eigenvalue of [[4, 0], [0, 1]]?")
    assert smallest["status"] == "needs_clarification"
