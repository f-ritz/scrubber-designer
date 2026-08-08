"""Henry's law equilibrium model with temperature-dependent constants.

Primary model for dilute acid-gas absorption (H2S, CO2, SO2, NH3 in water/amines).

Definitions
-----------
Henry's constant H [Pa] is defined by:
    p_i = H * x_i     (partial pressure of solute = H * liquid mole fraction)

At total pressure P:
    y_i * P = H * x_i  =>  K = y/x = H/P  =>  m = H/P  (dilute slope)

Temperature dependence (NIST Sander form when A–D available):
    ln(H [Pa]) = A + B/T + C*ln(T) + D*T

Fallback van't Hoff:
    H(T) = H_ref * exp( -ΔH_sol/R * (1/T - 1/T_ref) )
"""

from __future__ import annotations

import math
from typing import Dict, Optional, Tuple

from scrubber_designer.domain.models.component import ComponentLibrary
from scrubber_designer.domain.thermo.base import ThermoModel

R_GAS = 8.314462618  # J/(mol·K)


class HenrysLawModel(ThermoModel):
    """Henry's law with optional solvent-specific override tables."""

    name = "henry"

    def __init__(
        self,
        library: ComponentLibrary,
        solvent_overrides: Optional[Dict[Tuple[str, str], Dict[str, float]]] = None,
    ) -> None:
        """
        Parameters
        ----------
        library : ComponentLibrary
        solvent_overrides : optional map (solute_id, solvent_id) -> henry params
            Keys may include henry_a/b/c/d or henry_href_pa, henry_tref_k, henry_dh_j_mol
        """
        super().__init__(library)
        self.solvent_overrides = solvent_overrides or {}

    def henry_constant_pa(
        self,
        solute_id: str,
        solvent_id: str,
        temperature_k: float,
    ) -> float:
        """Return H in Pa such that p = H x."""
        if temperature_k <= 0:
            raise ValueError("Temperature must be positive")

        key = (solute_id.upper(), solvent_id.upper())
        key_alt = (solute_id.lower(), solvent_id.lower())
        ov = self.solvent_overrides.get(key) or self.solvent_overrides.get(key_alt)

        if ov:
            return self._henry_from_params(ov, temperature_k)

        solute = self.get_component(solute_id)
        # Prefer van't Hoff H_ref (reliable engineering values in this library).
        # Optional NIST-style A–D used when H_ref is absent.
        if solute.henry_href_pa is not None:
            params = {
                "henry_href_pa": solute.henry_href_pa,
                "henry_tref_k": solute.henry_tref_k or 298.15,
                "henry_dh_j_mol": solute.henry_dh_j_mol or 0.0,
            }
            return self._henry_from_params(params, temperature_k)

        if solute.henry_a is not None and solute.henry_b is not None:
            params = {
                "henry_a": solute.henry_a,
                "henry_b": solute.henry_b,
                "henry_c": solute.henry_c or 0.0,
                "henry_d": solute.henry_d or 0.0,
            }
            return self._henry_from_params(params, temperature_k)

        raise ValueError(
            f"No Henry's law data for solute '{solute_id}' "
            f"(solvent '{solvent_id}'). Add coefficients or a solvent override."
        )

    @staticmethod
    def _henry_from_params(params: Dict[str, float], t_k: float) -> float:
        if "henry_a" in params and params.get("henry_a") is not None:
            a = float(params["henry_a"])
            b = float(params.get("henry_b", 0.0) or 0.0)
            c = float(params.get("henry_c", 0.0) or 0.0)
            d = float(params.get("henry_d", 0.0) or 0.0)
            ln_h = a + b / t_k + c * math.log(t_k) + d * t_k
            h = math.exp(ln_h)
            if h <= 0:
                raise ValueError("Computed Henry's constant is non-positive")
            return h

        h_ref = float(params["henry_href_pa"])
        t_ref = float(params.get("henry_tref_k", 298.15) or 298.15)
        # Enthalpy of solution (gas → liquid), typically negative (exothermic).
        # For H defined by p = H·x, H increases with T for most gases:
        #   H(T) = H_ref * exp[ -ΔH_sol/R * (1/T_ref - 1/T) ]
        dh = float(params.get("henry_dh_j_mol", 0.0) or 0.0)
        if abs(dh) < 1e-12:
            return h_ref
        return h_ref * math.exp(-dh / R_GAS * (1.0 / t_ref - 1.0 / t_k))

    def equilibrium_slope(
        self,
        solute_id: str,
        solvent_id: str,
        temperature_k: float,
        pressure_pa: float,
        x_solute: float = 0.0,
    ) -> float:
        if pressure_pa <= 0:
            raise ValueError("Pressure must be positive")
        h = self.henry_constant_pa(solute_id, solvent_id, temperature_k)
        # m = H/P so y* = m x
        return h / pressure_pa
