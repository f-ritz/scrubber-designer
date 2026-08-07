"""Ideal Raoult's law + Antoine vapor pressure."""

from __future__ import annotations

import math

from scrubber_designer.domain.models.component import Component, ComponentLibrary
from scrubber_designer.domain.thermo.base import ThermoModel


class RaoultAntoineModel(ThermoModel):
    """Ideal mixture: y_i P = x_i Psat_i(T).

    Antoine form used throughout this project:
        log10(Psat [bar]) = A - B / (T[°C] + C)
    """

    name = "raoult_antoine"

    def __init__(self, library: ComponentLibrary) -> None:
        super().__init__(library)

    @staticmethod
    def antoine_psat_pa(comp: Component, temperature_k: float) -> float:
        if comp.antoine_a is None or comp.antoine_b is None or comp.antoine_c is None:
            raise ValueError(
                f"Antoine coefficients missing for component '{comp.id}'"
            )
        t_c = temperature_k - 273.15
        if comp.antoine_tmin_c is not None and t_c < comp.antoine_tmin_c - 5:
            # Soft warning only — still compute
            pass
        if comp.antoine_tmax_c is not None and t_c > comp.antoine_tmax_c + 5:
            pass
        denom = t_c + comp.antoine_c
        if abs(denom) < 1e-12:
            raise ValueError(f"Antoine denominator near zero for '{comp.id}'")
        log10_p_bar = comp.antoine_a - comp.antoine_b / denom
        p_bar = 10.0 ** log10_p_bar
        return p_bar * 1.0e5  # bar -> Pa

    def equilibrium_slope(
        self,
        solute_id: str,
        solvent_id: str,
        temperature_k: float,
        pressure_pa: float,
        x_solute: float = 0.0,
    ) -> float:
        """For dilute ideal: m = Psat_solute / P (solvent non-volatile or separately handled)."""
        if pressure_pa <= 0:
            raise ValueError("Pressure must be positive")
        solute = self.get_component(solute_id)
        psat = self.antoine_psat_pa(solute, temperature_k)
        return psat / pressure_pa

    def k_value_component(
        self,
        component_id: str,
        temperature_k: float,
        pressure_pa: float,
    ) -> float:
        comp = self.get_component(component_id)
        return self.antoine_psat_pa(comp, temperature_k) / pressure_pa
