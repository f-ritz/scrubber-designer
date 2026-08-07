"""Simple activity-coefficient models: Wilson and NRTL.

Used for moderately non-ideal liquid mixtures. Binary parameters are
dimensionless (g_ij / R) style as commonly tabulated for engineering use.

Wilson:
    ln γ_i = 1 - ln(Σ_j x_j Λ_ij) - Σ_k [ x_k Λ_ki / Σ_j x_j Λ_kj ]

NRTL:
    ln γ_i = Σ_j x_j τ_ji G_ji / Σ_k x_k G_ki
             + Σ_j [ x_j G_ij / Σ_k x_k G_kj ] * (τ_ij - Σ_m x_m τ_mj G_mj / Σ_k x_k G_kj)

with G_ij = exp(-α_ij τ_ij), τ_ij = a_ij + b_ij / T.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, Optional, Tuple

from scrubber_designer.domain.models.component import ComponentLibrary
from scrubber_designer.domain.thermo.base import ThermoModel
from scrubber_designer.domain.thermo.raoult import RaoultAntoineModel


@dataclass
class BinaryParams:
    """Binary interaction parameters for a pair (i, j)."""

    # Wilson: Λ_ij = (V_j/V_i) exp(-a_ij/T) with a_ij stored; or direct Λ at T
    wilson_a_ij: float = 0.0  # energy param [K]
    wilson_a_ji: float = 0.0
    # Molar volumes for Wilson (m³/kmol) — optional
    v_i: float = 0.1
    v_j: float = 0.1
    # NRTL
    nrtl_a_ij: float = 0.0
    nrtl_a_ji: float = 0.0
    nrtl_b_ij: float = 0.0  # K
    nrtl_b_ji: float = 0.0
    alpha: float = 0.3


class WilsonModel(ThermoModel):
    """Wilson activity coefficients + Raoult Psat for K = γ Psat / P."""

    name = "wilson"

    def __init__(
        self,
        library: ComponentLibrary,
        binaries: Optional[Dict[Tuple[str, str], BinaryParams]] = None,
    ) -> None:
        super().__init__(library)
        self.binaries = binaries or {}
        self._raoult = RaoultAntoineModel(library)

    def _lambda(self, i: str, j: str, t_k: float) -> float:
        if i.lower() == j.lower():
            return 1.0
        key = (i.upper(), j.upper())
        key_r = (j.upper(), i.upper())
        bp = self.binaries.get(key) or self.binaries.get(key_r)
        if bp is None:
            return 1.0  # ideal fallback
        if key in self.binaries:
            a_ij = bp.wilson_a_ij
            v_i, v_j = bp.v_i, bp.v_j
        else:
            a_ij = bp.wilson_a_ji
            v_i, v_j = bp.v_j, bp.v_i
        return (v_j / v_i) * math.exp(-a_ij / t_k)

    def activity_coefficient(
        self,
        component_id: str,
        other_id: str,
        x_component: float,
        temperature_k: float,
    ) -> float:
        """Binary Wilson γ for component in mixture with other."""
        x1 = min(max(x_component, 1e-12), 1.0 - 1e-12)
        x2 = 1.0 - x1
        lam12 = self._lambda(component_id, other_id, temperature_k)
        lam21 = self._lambda(other_id, component_id, temperature_k)
        # ln γ1
        s1 = x1 + x2 * lam12
        s2 = x2 + x1 * lam21
        ln_g1 = 1.0 - math.log(s1) - (x1 / s1) - (x2 * lam21 / s2)
        return math.exp(ln_g1)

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
        gamma = self.activity_coefficient(solute_id, solvent_id, x_solute, temperature_k)
        psat = self._raoult.antoine_psat_pa(self.get_component(solute_id), temperature_k)
        return gamma * psat / pressure_pa


class NRTLModel(ThermoModel):
    """NRTL activity coefficients + Raoult Psat for K = γ Psat / P."""

    name = "nrtl"

    def __init__(
        self,
        library: ComponentLibrary,
        binaries: Optional[Dict[Tuple[str, str], BinaryParams]] = None,
    ) -> None:
        super().__init__(library)
        self.binaries = binaries or {}
        self._raoult = RaoultAntoineModel(library)

    def _tau_g(
        self, i: str, j: str, t_k: float
    ) -> Tuple[float, float, float, float]:
        """Return τ_ij, τ_ji, G_ij, G_ji for pair."""
        if i.lower() == j.lower():
            return 0.0, 0.0, 1.0, 1.0
        key = (i.upper(), j.upper())
        bp = self.binaries.get(key) or self.binaries.get((j.upper(), i.upper()))
        if bp is None:
            return 0.0, 0.0, 1.0, 1.0
        if key in self.binaries:
            a_ij, a_ji = bp.nrtl_a_ij, bp.nrtl_a_ji
            b_ij, b_ji = bp.nrtl_b_ij, bp.nrtl_b_ji
        else:
            a_ij, a_ji = bp.nrtl_a_ji, bp.nrtl_a_ij
            b_ij, b_ji = bp.nrtl_b_ji, bp.nrtl_b_ij
        alpha = bp.alpha
        tau_ij = a_ij + b_ij / t_k
        tau_ji = a_ji + b_ji / t_k
        g_ij = math.exp(-alpha * tau_ij)
        g_ji = math.exp(-alpha * tau_ji)
        return tau_ij, tau_ji, g_ij, g_ji

    def activity_coefficient(
        self,
        component_id: str,
        other_id: str,
        x_component: float,
        temperature_k: float,
    ) -> float:
        x1 = min(max(x_component, 1e-12), 1.0 - 1e-12)
        x2 = 1.0 - x1
        tau12, tau21, g12, g21 = self._tau_g(component_id, other_id, temperature_k)
        # Binary NRTL for component 1
        # ln γ1 = x2² [ τ21 (G21/(x1+x2 G21))² + τ12 G12 / (x2 + x1 G12)² ]
        t1 = tau21 * (g21 / (x1 + x2 * g21)) ** 2
        t2 = tau12 * g12 / (x2 + x1 * g12) ** 2
        ln_g1 = x2 * x2 * (t1 + t2)
        return math.exp(ln_g1)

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
        gamma = self.activity_coefficient(solute_id, solvent_id, x_solute, temperature_k)
        psat = self._raoult.antoine_psat_pa(self.get_component(solute_id), temperature_k)
        return gamma * psat / pressure_pa
