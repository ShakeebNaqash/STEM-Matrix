from app.solvers.dispatcher import SolverDispatcher
from app.solvers.request_fallback import displayed_number, request_from_pieces


def test_density_from_a_mass_and_a_volume_maps() -> None:
    question = "Find the density from a mass of 8 kg and a volume of 2 m^3."
    payload = {"operation": "physics_density", "mass": "8", "volume": "2"}
    request = request_from_pieces(question, payload)
    assert request is not None
    shown = displayed_number(question, SolverDispatcher().dispatch(request))
    assert shown == 4.0


def test_volume_of_the_solid_of_revolution_is_still_demoted() -> None:
    question = "Find the volume of the solid of revolution of y = p from p = 0 to p = 2."
    payload = {
        "operation": "integral",
        "expression": "p",
        "variable": "p",
        "lower": "0",
        "upper": "2",
    }
    assert request_from_pieces(question, payload) is None
