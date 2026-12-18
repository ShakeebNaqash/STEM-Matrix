# Integrating the Electricity & Magnetism solvers

`stemmatrix-unix/backend/app/solvers/physics_em.py` adds 10 deterministic solvers. They are deliberately **not** wired into the dispatcher, mapper or router. This note lists what the backend owner needs to change.

## The 10 operations

All values are SI. Each function returns a dict with `value`, `unit` and `formula` (plus a few extras).

| Operation name | Function | Inputs | Result |
|---|---|---|---|
| `physics_coulombs_law` | `coulombs_law` | `q1`, `q2` (C), `distance` (m, > 0) | force in N, plus `interaction` (repulsive / attractive / zero) |
| `physics_electric_field` | `electric_field_point_charge` | `charge` (C), `distance` (m, > 0) | N/C, plus `direction` |
| `physics_electric_potential` | `electric_potential_point_charge` | `charge` (C), `distance` (m, > 0) | V |
| `physics_capacitance` | `parallel_plate_capacitance` | `area` (m^2), `separation` (m), optional `dielectric_k` (>= 1) | F |
| `physics_capacitor_energy` | `capacitor_energy` | exactly two of `capacitance` (F), `voltage` (V), `charge` (C) | J |
| `physics_equivalent_capacitance` | `equivalent_capacitance` | `capacitances` (list of F), `connection` ("series" or "parallel") | F |
| `physics_rc_time_constant` | `rc_time_constant` | `resistance` (ohm), `capacitance` (F) | s |
| `physics_magnetic_force` | `magnetic_force_charge` | `charge` (C), `speed` (m/s), `magnetic_field` (T), optional `angle_deg` | N |
| `physics_faraday_emf` | `faraday_induced_emf` | `turns` (positive **integer**), `delta_flux` (Wb), `delta_time` (s, > 0) | V |
| `physics_solenoid_field` | `solenoid_magnetic_field` | `turns_per_meter`, `current` (A, >= 0) | T |

The module also exposes `OPERATIONS`, a dict from these names to the functions.

## Steps to wire them in

1. **Schema.** Add the 10 names to the `SolverName` literal in `app/schemas/models.py`. `SolverRequest` rejects any name not listed there.
2. **Wrapper class.** The functions return plain dicts, so wrap them in a solver class. A minimal version:

```python
from app.schemas.models import SolverRequest, SolverResponse, VerificationResult
from app.solvers.physics_em import OPERATIONS


class PhysicsEMSolver:
    name = "physics_em"
    operations = set(OPERATIONS)

    def solve(self, request: SolverRequest) -> SolverResponse:
        try:
            out = OPERATIONS[request.solver](**request.extra_params)
        except (ValueError, TypeError) as exc:
            return SolverResponse(request_id=request.request_id, status="failed",
                                  solver=request.solver, error=str(exc))
        value = out["value"]
        return SolverResponse(
            request_id=request.request_id, status="success", solver=request.solver,
            result=out, exact_result=str(value), numeric_result=float(value),
            details={k: v for k, v in out.items() if k != "value"},
            verification=VerificationResult(
                passed=True, message="Formula evaluated; input assumptions must hold"),
        )
```

3. **Registry.** In `app/solvers/registry.py`, register the new class the same way `DomainSTEMSolver` is registered (one `register_alias` per operation name).
4. **Preflight specs (optional but recommended).** Add an `OpSpec` per operation in `app/inputs/specs.py`, following the `physics_force` pattern, so inputs such as "2 uC" or "5 cm" are converted to SI. Without a spec, check how the preflight treats the operation; inputs must then already be in SI.
5. **Mapper (optional).** To accept plain-English questions, add patterns to `interpret_question` in `domain_stem.py`.
6. **Tests.** Reuse `tests/test_physics_em.py` for the formulas, and add a dispatcher-level test for each operation once step 1 and 3 are done.

## Things to watch

- `faraday_induced_emf` requires `turns` to be an integer. If JSON delivers `100.0`, convert it first or the call fails.
- `capacitor_energy` rejects anything except exactly two inputs.
- All of these are textbook formulas with stated assumptions (point charges, ideal solenoid, parallel plates). They are educational calculations.
