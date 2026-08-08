"""Parametric / sensitivity study tools."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence

from scrubber_designer.domain.calculations.column_solver import solve_absorber, solve_stripper
from scrubber_designer.domain.models.column import Absorber, Stripper
from scrubber_designer.domain.models.component import ComponentLibrary
from scrubber_designer.domain.thermo.base import ThermoModel


@dataclass
class SensitivityPoint:
    parameter: float
    recovery: float
    n_stages: float
    y_out: float
    x_out: float
    extras: Dict[str, float] = field(default_factory=dict)


@dataclass
class SensitivityResult:
    parameter_name: str
    points: List[SensitivityPoint] = field(default_factory=list)
    messages: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "parameter_name": self.parameter_name,
            "points": [
                {
                    "parameter": p.parameter,
                    "recovery": p.recovery,
                    "n_stages": p.n_stages,
                    "y_out": p.y_out,
                    "x_out": p.x_out,
                    "extras": p.extras,
                }
                for p in self.points
            ],
            "messages": self.messages,
        }


def _linspace(start: float, stop: float, n: int) -> List[float]:
    if n < 2:
        return [start]
    return [start + (stop - start) * i / (n - 1) for i in range(n)]


def sensitivity_absorber(
    base: Absorber,
    thermo: ThermoModel,
    library: ComponentLibrary,
    parameter: str,
    values: Sequence[float],
) -> SensitivityResult:
    """Vary one absorber parameter and collect recovery / stages.

    Supported parameters:
      solvent_factor, liquid_rate_kmol_h, n_stages, recovery_target,
      temperature_k, pressure_pa, y_in (gas mole frac of solute)
    """
    result = SensitivityResult(parameter_name=parameter)
    for val in values:
        a = Absorber.from_dict(base.to_dict())
        try:
            if parameter == "solvent_factor":
                a.solvent_factor = val
                a.liquid_rate_kmol_h = None  # recompute from Lmin
            elif parameter == "liquid_rate_kmol_h":
                a.liquid_rate_kmol_h = val
            elif parameter == "n_stages":
                a.n_stages = int(round(val))
            elif parameter == "recovery_target":
                a.recovery_target = val
            elif parameter == "temperature_k":
                a.temperature_k = val
            elif parameter == "pressure_pa":
                a.pressure_pa = val
            elif parameter == "y_in":
                key = a.solute_id
                # renormalize lightly
                a.gas_in.mole_fractions[key] = val
            else:
                result.messages.append(f"Unknown parameter {parameter}")
                break
            res = solve_absorber(a, thermo, library)
            result.points.append(
                SensitivityPoint(
                    parameter=val,
                    recovery=res.recovery,
                    n_stages=res.n_stages or 0.0,
                    y_out=res.y_out,
                    x_out=res.x_out,
                    extras={
                        "A": res.absorption_factor or 0.0,
                        "L": res.liquid_in_kmol_h,
                        "success": 1.0 if res.success else 0.0,
                    },
                )
            )
        except Exception as exc:
            result.messages.append(f"value={val}: {exc}")
    return result


def sensitivity_recovery_vs_stages(
    base: Absorber,
    thermo: ThermoModel,
    library: ComponentLibrary,
    n_min: int = 1,
    n_max: int = 30,
) -> SensitivityResult:
    return sensitivity_absorber(
        base,
        thermo,
        library,
        "n_stages",
        list(range(n_min, n_max + 1)),
    )


def sensitivity_recovery_vs_solvent(
    base: Absorber,
    thermo: ThermoModel,
    library: ComponentLibrary,
    factor_min: float = 1.05,
    factor_max: float = 3.0,
    n: int = 20,
) -> SensitivityResult:
    # Need fixed stages for rating-like sweep of solvent
    a = Absorber.from_dict(base.to_dict())
    if a.n_stages is None:
        a.n_stages = 10
    a.mode = a.mode  # keep
    # For solvent factor sweep in design with fixed N
    values = _linspace(factor_min, factor_max, n)
    result = SensitivityResult(parameter_name="solvent_factor")
    from scrubber_designer.domain.calculations.kremser import l_min_absorber
    from scrubber_designer.domain.calculations.column_solver import solve_absorber as sa

    key = a.solute_id
    y_in = a.gas_in.mole_fraction(key)
    for f in values:
        trial = Absorber.from_dict(a.to_dict())
        trial.solvent_factor = f
        trial.liquid_rate_kmol_h = None
        # Force design with fixed N
        trial.n_stages = a.n_stages
        res = sa(trial, thermo, library)
        result.points.append(
            SensitivityPoint(
                parameter=f,
                recovery=res.recovery,
                n_stages=res.n_stages or 0.0,
                y_out=res.y_out,
                x_out=res.x_out,
                extras={"L": res.liquid_in_kmol_h, "A": res.absorption_factor or 0.0},
            )
        )
    return result
