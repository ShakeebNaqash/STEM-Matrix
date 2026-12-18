"""Unit tests for standalone Electricity & Magnetism solvers."""
from __future__ import annotations

import math
import pytest

from app.solvers.physics_em import (
    COULOMB_K,
    EPSILON_0,
    MU_0,
    OPERATIONS,
    capacitor_energy,
    coulombs_law,
    electric_field_point_charge,
    electric_potential_point_charge,
    equivalent_capacitance,
    faraday_induced_emf,
    magnetic_force_charge,
    parallel_plate_capacitance,
    rc_time_constant,
    solenoid_magnetic_field,
)


def test_coulombs_law_attractive_and_repulsive():
    rep = coulombs_law(1e-6, 2e-6, 0.5)
    assert math.isclose(rep["value"], COULOMB_K * 2e-12 / 0.25, rel_tol=1e-12)
    assert rep["unit"] == "N"
    assert rep["interaction"] == "repulsive"

    att = coulombs_law(1e-6, -2e-6, 0.5)
    assert math.isclose(att["value"], rep["value"], rel_tol=1e-12)
    assert att["interaction"] == "attractive"


def test_electric_field_and_potential():
    ef = electric_field_point_charge(-2e-6, 2.0)
    assert math.isclose(ef["value"], COULOMB_K * 2e-6 / 4.0, rel_tol=1e-12)
    assert ef["direction"] == "radially inward"

    pot = electric_potential_point_charge(-2e-6, 2.0)
    assert math.isclose(pot["value"], -COULOMB_K * 1e-6, rel_tol=1e-12)
    assert pot["unit"] == "V"


def test_capacitance_and_energy():
    cap = parallel_plate_capacitance(area=0.02, separation=1e-3, dielectric_k=2.5)
    assert math.isclose(cap["value"], 2.5 * EPSILON_0 * 0.02 / 1e-3, rel_tol=1e-12)

    u_cv = capacitor_energy(capacitance=10e-6, voltage=12.0)
    u_qc = capacitor_energy(charge=120e-6, capacitance=10e-6)
    u_qv = capacitor_energy(charge=120e-6, voltage=12.0)
    assert math.isclose(u_cv["value"], 7.2e-4, rel_tol=1e-12)
    assert math.isclose(u_qc["value"], u_cv["value"], rel_tol=1e-12)
    assert math.isclose(u_qv["value"], u_cv["value"], rel_tol=1e-12)


def test_equivalent_capacitance_series_and_parallel():
    par = equivalent_capacitance([2e-6, 3e-6, 6e-6], connection="parallel")
    assert math.isclose(par["value"], 11e-6, rel_tol=1e-12)

    ser = equivalent_capacitance([2e-6, 3e-6, 6e-6], connection="series")
    assert math.isclose(ser["value"], 1e-6, rel_tol=1e-12)


def test_rc_magnetic_faraday_and_solenoid():
    tau = rc_time_constant(1000.0, 4.7e-6)
    assert math.isclose(tau["value"], 4.7e-3, rel_tol=1e-12)

    f_perp = magnetic_force_charge(1.6e-19, 1e6, 0.5, angle_deg=90.0)
    assert math.isclose(f_perp["value"], 8e-14, rel_tol=1e-12)

    f_parallel = magnetic_force_charge(1.6e-19, 1e6, 0.5, angle_deg=180.0)
    assert math.isclose(f_parallel["value"], 0.0, abs_tol=1e-25)

    emf = faraday_induced_emf(turns=50, delta_flux=0.04, delta_time=0.2)
    assert math.isclose(emf["value"], -10.0, rel_tol=1e-12)

    b_sol = solenoid_magnetic_field(turns_per_meter=1000.0, current=2.0)
    assert math.isclose(b_sol["value"], MU_0 * 2000.0, rel_tol=1e-12)


def test_invalid_inputs_rejected():
    with pytest.raises(ValueError):
        coulombs_law(1.0, 1.0, 0.0)
    with pytest.raises(ValueError):
        coulombs_law(True, 1.0, 1.0)
    with pytest.raises(ValueError):
        parallel_plate_capacitance(1.0, 1.0, dielectric_k=0.5)
    with pytest.raises(ValueError):
        capacitor_energy(capacitance=1.0)
    with pytest.raises(ValueError):
        capacitor_energy(capacitance=1.0, voltage=1.0, charge=1.0)
    with pytest.raises(ValueError):
        equivalent_capacitance([], connection="series")
    with pytest.raises(ValueError):
        equivalent_capacitance([1.0, 2.0], connection="mesh")
    with pytest.raises(ValueError):
        faraday_induced_emf(turns=0, delta_flux=1.0, delta_time=1.0)
    with pytest.raises(ValueError):
        solenoid_magnetic_field(100.0, -1.0)
    with pytest.raises(ValueError):
        rc_time_constant(float("nan"), 1.0)


def test_operations_registry_map_complete():
    assert len(OPERATIONS) == 10
    assert all(callable(fn) for fn in OPERATIONS.values())
