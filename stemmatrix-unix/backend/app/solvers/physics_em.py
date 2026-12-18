"""Standalone deterministic Electricity & Magnetism solvers (OpenStax Physics Vol. 2).

Kept intentionally decoupled from SolverRegistry and QuestionRouter so backend
maintainers can wire selected functions into the dispatcher without merge conflicts.
All inputs and outputs use SI units unless explicitly noted.
"""
from __future__ import annotations

import math
from typing import Any, Sequence

COULOMB_K = 8.9875517923e9        # N·m^2 / C^2
EPSILON_0 = 8.8541878128e-12      # F / m
MU_0 = 4.0 * math.pi * 1e-7       # T·m / A


def _check_finite(name: str, value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a real number, not {type(value).__name__}")
    val = float(value)
    if not math.isfinite(val):
        raise ValueError(f"{name} must be finite")
    return val


def _check_positive(name: str, value: Any) -> float:
    val = _check_finite(name, value)
    if val <= 0.0:
        raise ValueError(f"{name} must be strictly positive")
    return val


def coulombs_law(q1: float, q2: float, distance: float) -> dict[str, Any]:
    """Electrostatic force magnitude F = k_e * |q1 * q2| / r^2 (N)."""
    c1 = _check_finite("q1", q1)
    c2 = _check_finite("q2", q2)
    r = _check_positive("distance", distance)
    force = COULOMB_K * abs(c1 * c2) / (r ** 2)
    interaction = "zero" if c1 == 0 or c2 == 0 else ("repulsive" if c1 * c2 > 0 else "attractive")
    return {
        "value": force,
        "unit": "N",
        "interaction": interaction,
        "formula": "F = k_e * |q1 * q2| / r^2",
    }


def electric_field_point_charge(charge: float, distance: float) -> dict[str, Any]:
    """Electric field magnitude E = k_e * |q| / r^2 (N/C)."""
    q = _check_finite("charge", charge)
    r = _check_positive("distance", distance)
    field = COULOMB_K * abs(q) / (r ** 2)
    direction = "zero" if q == 0 else ("radially outward" if q > 0 else "radially inward")
    return {
        "value": field,
        "unit": "N/C",
        "direction": direction,
        "formula": "E = k_e * |q| / r^2",
    }


def electric_potential_point_charge(charge: float, distance: float) -> dict[str, Any]:
    """Electric potential V = k_e * q / r relative to infinity (V)."""
    q = _check_finite("charge", charge)
    r = _check_positive("distance", distance)
    potential = COULOMB_K * q / r
    return {
        "value": potential,
        "unit": "V",
        "formula": "V = k_e * q / r",
    }


def parallel_plate_capacitance(area: float, separation: float, dielectric_k: float = 1.0) -> dict[str, Any]:
    """Capacitance C = kappa * epsilon_0 * A / d (F)."""
    a = _check_positive("area", area)
    d = _check_positive("separation", separation)
    k = _check_finite("dielectric_k", dielectric_k)
    if k < 1.0:
        raise ValueError("dielectric_k must be >= 1.0")
    cap = k * EPSILON_0 * a / d
    return {
        "value": cap,
        "unit": "F",
        "formula": "C = kappa * epsilon_0 * A / d",
    }


def capacitor_energy(
    capacitance: float | None = None,
    voltage: float | None = None,
    charge: float | None = None,
) -> dict[str, Any]:
    """Energy stored in a capacitor (J) from any two of (capacitance, voltage, charge)."""
    provided = sum(x is not None for x in (capacitance, voltage, charge))
    if provided != 2:
        raise ValueError("Provide exactly two of capacitance, voltage, and charge")

    if capacitance is not None and voltage is not None:
        c = _check_positive("capacitance", capacitance)
        v = _check_finite("voltage", voltage)
        energy = 0.5 * c * (v ** 2)
        formula = "U = 0.5 * C * V^2"
    elif charge is not None and capacitance is not None:
        q = _check_finite("charge", charge)
        c = _check_positive("capacitance", capacitance)
        energy = 0.5 * (q ** 2) / c
        formula = "U = 0.5 * Q^2 / C"
    else:
        q = _check_finite("charge", charge)
        v = _check_finite("voltage", voltage)
        if q * v < 0:
            raise ValueError("charge and voltage must have consistent signs")
        energy = 0.5 * q * v
        formula = "U = 0.5 * Q * V"

    return {"value": energy, "unit": "J", "formula": formula}


def equivalent_capacitance(capacitances: Sequence[float], connection: str = "parallel") -> dict[str, Any]:
    """Equivalent capacitance (F) for capacitors in 'series' or 'parallel'."""
    if not capacitances:
        raise ValueError("capacitances must be a non-empty sequence")
    vals = [_check_positive(f"capacitances[{i}]", c) for i, c in enumerate(capacitances)]
    mode = connection.strip().lower()
    if mode == "parallel":
        eq = sum(vals)
        formula = "C_eq = sum(C_i)"
    elif mode == "series":
        eq = 1.0 / sum(1.0 / c for c in vals)
        formula = "1 / C_eq = sum(1 / C_i)"
    else:
        raise ValueError("connection must be 'series' or 'parallel'")
    return {"value": eq, "unit": "F", "connection": mode, "formula": formula}


def rc_time_constant(resistance: float, capacitance: float) -> dict[str, Any]:
    """RC circuit time constant tau = R * C (s)."""
    r = _check_positive("resistance", resistance)
    c = _check_positive("capacitance", capacitance)
    return {
        "value": r * c,
        "unit": "s",
        "formula": "tau = R * C",
    }


def magnetic_force_charge(
    charge: float,
    speed: float,
    magnetic_field: float,
    angle_deg: float = 90.0,
) -> dict[str, Any]:
    """Magnetic force magnitude F = |q| * v * B * |sin(theta)| (N)."""
    q = _check_finite("charge", charge)
    v = _check_finite("speed", speed)
    b = _check_finite("magnetic_field", magnetic_field)
    theta = _check_finite("angle_deg", angle_deg)
    if v < 0:
        raise ValueError("speed must be non-negative")
    if b < 0:
        raise ValueError("magnetic_field magnitude must be non-negative")
    force = abs(q) * v * b * abs(math.sin(math.radians(theta)))
    return {
        "value": force,
        "unit": "N",
        "formula": "F = |q| * v * B * |sin(theta)|",
    }


def faraday_induced_emf(turns: int, delta_flux: float, delta_time: float) -> dict[str, Any]:
    """Average induced EMF E = -N * (delta_Phi / delta_t) (V)."""
    if isinstance(turns, bool) or not isinstance(turns, int) or turns <= 0:
        raise ValueError("turns must be a positive integer")
    d_phi = _check_finite("delta_flux", delta_flux)
    dt = _check_positive("delta_time", delta_time)
    emf = -turns * (d_phi / dt)
    return {
        "value": emf,
        "unit": "V",
        "formula": "emf = -N * (delta_Phi / delta_t)",
    }


def solenoid_magnetic_field(turns_per_meter: float, current: float) -> dict[str, Any]:
    """Magnetic field inside a long ideal solenoid B = mu_0 * n * I (T)."""
    n = _check_positive("turns_per_meter", turns_per_meter)
    i = _check_finite("current", current)
    if i < 0:
        raise ValueError("current magnitude must be non-negative")
    return {
        "value": MU_0 * n * i,
        "unit": "T",
        "formula": "B = mu_0 * n * I",
    }


# Convenience map for downstream integration into SolverRegistry
OPERATIONS = {
    "physics_coulombs_law": coulombs_law,
    "physics_electric_field": electric_field_point_charge,
    "physics_electric_potential": electric_potential_point_charge,
    "physics_capacitance": parallel_plate_capacitance,
    "physics_capacitor_energy": capacitor_energy,
    "physics_equivalent_capacitance": equivalent_capacitance,
    "physics_rc_time_constant": rc_time_constant,
    "physics_magnetic_force": magnetic_force_charge,
    "physics_faraday_emf": faraday_induced_emf,
    "physics_solenoid_field": solenoid_magnetic_field,
}
