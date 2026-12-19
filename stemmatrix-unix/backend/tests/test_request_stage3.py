import math

from app.solvers.dispatcher import SolverDispatcher
from app.solvers.request_builders import physics_work_body
from app.solvers.request_fallback import displayed_number, request_from_pieces


def _shown(question: str, payload: dict[str, str]) -> float:
    request = request_from_pieces(question, payload)
    assert request is not None, question
    shown = displayed_number(question, SolverDispatcher().dispatch(request))
    assert shown is not None, question
    return shown


def test_momentum_potential_pressure_and_heat_show_a_number() -> None:
    momentum_q = "Find the momentum of a 3 kg cart moving at 4 m/s."
    momentum = {"operation": "momentum", "mass": "3", "velocity": "4"}
    assert math.isclose(_shown(momentum_q, momentum), 12.0, rel_tol=1e-8, abs_tol=1e-12)
    invented = dict(momentum)
    invented["mass"] = "8"
    assert request_from_pieces(momentum_q, invented) is None

    energy_q = "What is the potential energy of a 2 kg mass at 5 m?"
    energy = {"operation": "potential_energy", "mass": "2", "height": "5"}
    shown = _shown(energy_q, energy)
    assert math.isclose(shown, 2 * 9.80665 * 5, rel_tol=1e-8, abs_tol=1e-12)
    invented_e = dict(energy)
    invented_e["height"] = "9"
    assert request_from_pieces(energy_q, invented_e) is None

    pressure_q = "Find the pressure from a 20 N force on 4 m^2."
    pressure = {"operation": "pressure", "force": "20", "area": "4"}
    assert math.isclose(_shown(pressure_q, pressure), 5.0, rel_tol=1e-8, abs_tol=1e-12)
    invented_p = dict(pressure)
    invented_p["area"] = "8"
    assert request_from_pieces(pressure_q, invented_p) is None

    heat_q = "Find Q for mass 2 kg, specific heat 100 J/kg K, and temperature change 3 K."
    heat = {
        "operation": "heat_energy",
        "mass": "2",
        "specific_heat": "100",
        "temperature_change": "3",
    }
    assert math.isclose(_shown(heat_q, heat), 600.0, rel_tol=1e-8, abs_tol=1e-12)
    invented_h = dict(heat)
    invented_h["mass"] = "7"
    assert request_from_pieces(heat_q, invented_h) is None


def test_force_kinetic_wave_power_and_density_show_a_number() -> None:
    force_q = "What force accelerates a 250 g mass at 2 m/s^2?"
    force = {"operation": "physics_force", "mass": "250", "acceleration": "2"}
    assert math.isclose(_shown(force_q, force), 0.5, rel_tol=1e-8, abs_tol=1e-12)
    invented = dict(force)
    invented["acceleration"] = "9"
    assert request_from_pieces(force_q, invented) is None

    kinetic_q = "Find the kinetic energy of a 2 kg object moving at 3 m/s."
    kinetic = {"operation": "physics_kinetic_energy", "mass": "2", "velocity": "3"}
    assert math.isclose(_shown(kinetic_q, kinetic), 9.0, rel_tol=1e-8, abs_tol=1e-12)
    invented_k = dict(kinetic)
    invented_k["velocity"] = "8"
    assert request_from_pieces(kinetic_q, invented_k) is None

    wave_q = "Find the wave speed for frequency 10 Hz and wavelength 2 m."
    wave = {"operation": "physics_wave_speed", "frequency": "10", "wavelength": "2"}
    assert math.isclose(_shown(wave_q, wave), 20.0, rel_tol=1e-8, abs_tol=1e-12)
    invented_w = dict(wave)
    invented_w["frequency"] = "15"
    assert request_from_pieces(wave_q, invented_w) is None

    power_q = "Find the power when 12 V drives a current of 2 A."
    power = {"operation": "physics_electrical_power", "voltage": "12", "current": "2"}
    assert math.isclose(_shown(power_q, power), 24.0, rel_tol=1e-8, abs_tol=1e-12)
    invented_pw = dict(power)
    invented_pw["current"] = "5"
    assert request_from_pieces(power_q, invented_pw) is None

    density_q = "Find the density from a mass of 6 kg and a volume of 2 m^3."
    density = {"operation": "physics_density", "mass": "6", "volume": "2"}
    assert math.isclose(_shown(density_q, density), 3.0, rel_tol=1e-8, abs_tol=1e-12)
    invented_d = dict(density)
    invented_d["volume"] = "9"
    assert request_from_pieces(density_q, invented_d) is None


def test_ohms_law_and_ideal_gas_build_without_a_single_displayed_number() -> None:
    ohms_q = "A 4 ohm resistor is connected across 12 V. What current flows through it?"
    ohms = {"operation": "physics_ohms_law", "voltage": "12", "resistance": "4"}
    request = request_from_pieces(ohms_q, ohms)
    assert request is not None
    response = SolverDispatcher().dispatch(request)
    assert response.status == "success"
    invented = dict(ohms)
    invented["voltage"] = "18"
    assert request_from_pieces(ohms_q, invented) is None

    gas_q = "Check PV = nRT for P = 101325 Pa, V = 0.024 m^3, n = 1 mol, T = 300 K."
    gas = {
        "operation": "ideal_gas",
        "pressure": "101325",
        "volume": "0.024",
        "moles": "1",
        "temperature": "300",
    }
    request = request_from_pieces(gas_q, gas)
    assert request is not None
    response = SolverDispatcher().dispatch(request)
    assert response.status == "success"
    invented_g = dict(gas)
    invented_g["temperature"] = "310"
    assert request_from_pieces(gas_q, invented_g) is None


def test_work_pieces_map_when_work_is_the_asked_physics_quantity() -> None:
    question = "Find the work done by a 10 N force acting over 2 m at 0 degrees."
    payload = {
        "operation": "physics_work",
        "force": "10",
        "displacement": "2",
        "angle_degrees": "0",
    }
    body = physics_work_body(question, payload)
    assert body is not None
    assert body["solver"] == "physics_work"
    shown = displayed_number(question, SolverDispatcher().dispatch(request_from_pieces(question, payload)))
    assert shown is not None
    assert math.isclose(shown, 20.0, rel_tol=1e-8, abs_tol=1e-12)
    invented = dict(payload)
    invented["force"] = "11"
    assert request_from_pieces(question, invented) is None
