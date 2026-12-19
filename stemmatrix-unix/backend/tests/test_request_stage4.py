import math

from app.solvers.dispatcher import SolverDispatcher
from app.solvers.request_fallback import displayed_number, request_from_pieces


def _shown(question: str, payload: dict[str, str]) -> float:
    request = request_from_pieces(question, payload)
    assert request is not None, question
    shown = displayed_number(question, SolverDispatcher().dispatch(request))
    assert shown is not None, question
    return shown


def test_stats_and_probability_show_a_number() -> None:
    mean_q = "Find the mean of [2, 4, 6, 8]."
    mean = {"operation": "mean", "data": "[2, 4, 6, 8]"}
    assert math.isclose(_shown(mean_q, mean), 5.0, rel_tol=1e-8, abs_tol=1e-12)
    invented = dict(mean)
    invented["data"] = "[2, 4, 6, 9]"
    assert request_from_pieces(mean_q, invented) is None

    median_q = "Find the median of [1, 9, 3]."
    median = {"operation": "median", "data": "[1, 9, 3]"}
    assert math.isclose(_shown(median_q, median), 3.0, rel_tol=1e-8, abs_tol=1e-12)
    invented_m = dict(median)
    invented_m["data"] = "[1, 9, 4]"
    assert request_from_pieces(median_q, invented_m) is None

    variance_q = "Find the population variance of [1, 3, 5]."
    variance = {"operation": "variance", "data": "[1, 3, 5]"}
    shown = _shown(variance_q, variance)
    assert math.isclose(shown, 8.0 / 3.0, rel_tol=1e-8, abs_tol=1e-12)
    invented_v = dict(variance)
    invented_v["data"] = "[1, 3, 7]"
    assert request_from_pieces(variance_q, invented_v) is None

    std_q = "Find the population standard deviation of [2, 2, 2]."
    std = {"operation": "standard_deviation", "data": "[2, 2, 2]"}
    assert math.isclose(_shown(std_q, std), 0.0, rel_tol=1e-8, abs_tol=1e-12)
    invented_s = dict(std)
    invented_s["data"] = "[2, 2, 4]"
    assert request_from_pieces(std_q, invented_s) is None

    percentile_q = "What is the 50th percentile of [1, 2, 3, 4]?"
    percentile = {"operation": "percentile", "data": "[1, 2, 3, 4]", "percentile": "50"}
    shown_p = _shown(percentile_q, percentile)
    assert math.isclose(shown_p, 2.5, rel_tol=1e-8, abs_tol=1e-12)
    invented_p = dict(percentile)
    invented_p["percentile"] = "90"
    assert request_from_pieces(percentile_q, invented_p) is None

    z_q = "Find the z-score of 12 when the mean is 10 and the standard deviation is 2."
    z_payload = {"operation": "z_score", "value": "12", "mean": "10", "standard_deviation": "2"}
    assert math.isclose(_shown(z_q, z_payload), 1.0, rel_tol=1e-8, abs_tol=1e-12)
    invented_z = dict(z_payload)
    invented_z["value"] = "14"
    assert request_from_pieces(z_q, invented_z) is None

    normal_q = "What is the probability that a normal variable with mean 0 and standard deviation 1 is below 0?"
    normal = {
        "operation": "normal_probability",
        "mean": "0",
        "standard_deviation": "1",
        "x": "0",
    }
    shown_n = _shown(normal_q, normal)
    assert math.isclose(shown_n, 0.5, rel_tol=1e-8, abs_tol=1e-12)
    invented_n = dict(normal)
    invented_n["x"] = "2"
    assert request_from_pieces(normal_q, invented_n) is None

    binom_q = "What is the probability of exactly 2 successes in 4 trials with success probability 0.5?"
    binom = {"operation": "binomial_probability", "n": "4", "k": "2", "p": "0.5"}
    shown_b = _shown(binom_q, binom)
    assert math.isclose(shown_b, 0.375, rel_tol=1e-8, abs_tol=1e-12)
    invented_b = dict(binom)
    invented_b["k"] = "3"
    assert request_from_pieces(binom_q, invented_b) is None


def test_vectors_molar_mass_and_unit_convert() -> None:
    dot_q = "Find the dot product of [1, 2, 3] and [4, 0, -1]."
    dot = {"operation": "vector_dot", "vector": "[1, 2, 3]", "vector_b": "[4, 0, -1]"}
    assert math.isclose(_shown(dot_q, dot), 1.0, rel_tol=1e-8, abs_tol=1e-12)
    invented = dict(dot)
    invented["vector_b"] = "[4, 0, -2]"
    assert request_from_pieces(dot_q, invented) is None

    norm_q = "Find the magnitude of [3, 4, 0]."
    norm = {"operation": "vector_norm", "vector": "[3, 4, 0]"}
    assert math.isclose(_shown(norm_q, norm), 5.0, rel_tol=1e-8, abs_tol=1e-12)
    invented_n = dict(norm)
    invented_n["vector"] = "[3, 4, 1]"
    assert request_from_pieces(norm_q, invented_n) is None

    cross_q = "Find the cross product of [1, 0, 0] and [0, 1, 0]."
    cross = {"operation": "vector_cross", "vector": "[1, 0, 0]", "vector_b": "[0, 1, 0]"}
    request = request_from_pieces(cross_q, cross)
    assert request is not None
    response = SolverDispatcher().dispatch(request)
    assert response.status == "success"
    invented_c = dict(cross)
    invented_c["vector"] = "[1, 0, 1]"
    assert request_from_pieces(cross_q, invented_c) is None

    mass_q = "Find the molar mass of NaCl."
    mass = {"operation": "chemistry_molar_mass", "formula": "NaCl"}
    request = request_from_pieces(mass_q, mass)
    assert request is not None
    response = SolverDispatcher().dispatch(request)
    assert response.status == "success"
    invented_f = dict(mass)
    invented_f["formula"] = "KCl"
    assert request_from_pieces(mass_q, invented_f) is None

    convert_q = "Convert 2 km to m."
    convert = {
        "operation": "unit_convert",
        "value": "2",
        "from_unit": "km",
        "to_unit": "m",
    }
    request = request_from_pieces(convert_q, convert)
    assert request is not None
    response = SolverDispatcher().dispatch(request)
    assert response.status == "success"
    invented_u = dict(convert)
    invented_u["to_unit"] = "cm"
    assert request_from_pieces(convert_q, invented_u) is None
