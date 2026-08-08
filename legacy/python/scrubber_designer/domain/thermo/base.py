"""Abstract thermo model interface."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict, Optional

from scrubber_designer.domain.models.component import Component, ComponentLibrary


@dataclass
class EquilibriumResult:
    """VLE result for a key solute (and optional multi-component y*, x*)."""

    # Equilibrium slope m = dy/dx ≈ y/x for dilute linear (Henry / ideal)
    m: float
    K: float  # K-value y/x at given state
    y_eq: Optional[float] = None  # equilibrium vapor mole frac for given x
    x_eq: Optional[float] = None  # equilibrium liquid mole frac for given y
    temperature_k: float = 298.15
    pressure_pa: float = 101325.0
    model_name: str = ""
    extras: Optional[Dict[str, float]] = None


class ThermoModel(ABC):
    """Pluggable equilibrium model.

    Implementations must provide K-values / equilibrium slopes for the key
    solute in the solvent system at T, P. Used by Kremser, stage-by-stage,
    and NTU solvers.
    """

    name: str = "base"

    def __init__(self, library: ComponentLibrary) -> None:
        self.library = library

    def get_component(self, component_id: str) -> Component:
        return self.library.get(component_id)

    @abstractmethod
    def equilibrium_slope(
        self,
        solute_id: str,
        solvent_id: str,
        temperature_k: float,
        pressure_pa: float,
        x_solute: float = 0.0,
    ) -> float:
        """Return m = (dy/dx)_eq ≈ K for dilute systems (y* = m x)."""

    def k_value(
        self,
        solute_id: str,
        solvent_id: str,
        temperature_k: float,
        pressure_pa: float,
        x_solute: float = 0.0,
    ) -> float:
        return self.equilibrium_slope(
            solute_id, solvent_id, temperature_k, pressure_pa, x_solute
        )

    def y_equilibrium(
        self,
        x: float,
        solute_id: str,
        solvent_id: str,
        temperature_k: float,
        pressure_pa: float,
    ) -> float:
        m = self.equilibrium_slope(solute_id, solvent_id, temperature_k, pressure_pa, x)
        return m * x

    def x_equilibrium(
        self,
        y: float,
        solute_id: str,
        solvent_id: str,
        temperature_k: float,
        pressure_pa: float,
    ) -> float:
        m = self.equilibrium_slope(solute_id, solvent_id, temperature_k, pressure_pa, 0.0)
        if abs(m) < 1e-30:
            raise ValueError("Equilibrium slope m is zero; cannot invert y*=m x")
        return y / m

    def evaluate(
        self,
        solute_id: str,
        solvent_id: str,
        temperature_k: float,
        pressure_pa: float,
        x_solute: float = 0.0,
    ) -> EquilibriumResult:
        m = self.equilibrium_slope(
            solute_id, solvent_id, temperature_k, pressure_pa, x_solute
        )
        return EquilibriumResult(
            m=m,
            K=m,
            y_eq=m * x_solute,
            temperature_k=temperature_k,
            pressure_pa=pressure_pa,
            model_name=self.name,
        )
