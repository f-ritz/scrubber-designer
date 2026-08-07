"""Hydraulic helpers: flooding diameter, pressure drop, packing height from HETP.

Uses simplified Eckert generalized pressure-drop / flooding correlation
structure suitable for preliminary design (not a substitute for vendor data).

Flooding capacity parameter (Sherwood–Leva–Eckert style):
    Y = (G_mass² * Fp * μ_L^0.2 * ψ) / (ρ_G * ρ_L * g_c)   (US customary heritage)
Converted here to SI with engineering constants calibrated for order-of-magnitude
agreement with typical random packing flood charts.

References: Eckert; Strigle; Kister; Treybal.
"""

from __future__ import annotations

import math
from typing import Optional

from scrubber_designer.domain.models.column import PackingSpec
from scrubber_designer.domain.models.results import HydraulicResults


def packing_defaults(packing: PackingSpec) -> PackingSpec:
    """Fill typical a, ε, Fp when user left generic values."""
    table = {
        "raschig_ceramic": (190.0, 0.68, 155.0),
        "raschig_metal": (185.0, 0.92, 60.0),
        "pall_metal": (200.0, 0.94, 40.0),
        "pall_plastic": (180.0, 0.90, 52.0),
        "berl_saddle": (250.0, 0.68, 110.0),
        "intalox_saddle": (255.0, 0.77, 60.0),
        "structured_250y": (250.0, 0.97, 21.0),
        "structured_350y": (350.0, 0.95, 33.0),
    }
    key = packing.packing_type.value
    if key in table and packing.packing_factor_fp == 40.0:
        a, void, fp = table[key]
        packing.specific_area_m2_m3 = a
        packing.void_fraction = void
        packing.packing_factor_fp = fp
    return packing


def flood_gas_velocity(
    L_mass_kg_s: float,
    G_mass_kg_s: float,
    rho_l: float,
    rho_g: float,
    packing: PackingSpec,
    mu_l_pa_s: float = 0.001,
    area_m2: float = 1.0,
) -> float:
    """Estimate superficial gas flood velocity [m/s] at given column area.

    Uses a simplified capacity correlation:
        C_s,flood ≈ f(X) where X = (L/G) sqrt(ρ_G/ρ_L)
        u_flood = C_s,flood * sqrt((ρ_L - ρ_G)/ρ_G) / (Fp^{0.5} * ... )
    """
    packing = packing_defaults(packing)
    if G_mass_kg_s <= 0 or rho_g <= 0 or rho_l <= 0:
        return 0.0
    # Flow parameter X
    X = (L_mass_kg_s / G_mass_kg_s) * math.sqrt(rho_g / rho_l)
    # Capacity factor Cs [m/s] approx from flood chart curve fit
    # Cs_flood ≈ 0.12 * exp(-1.2 * X^0.5)  (order-of-magnitude SI fit)
    cs_flood = 0.10 * math.exp(-1.15 * math.sqrt(max(X, 0.0)))
    # Correct for packing factor (Fp in 1/ft historically; our Fp ~ same numeric for metal pall)
    fp = max(packing.packing_factor_fp, 1.0)
    # Higher Fp → lower capacity; reference Fp=40
    fp_corr = math.sqrt(40.0 / fp)
    # Viscosity mild correction
    mu_corr = (0.001 / max(mu_l_pa_s, 1e-6)) ** 0.05
    u_flood = cs_flood * fp_corr * mu_corr * math.sqrt(max(rho_l - rho_g, 1.0) / rho_g)
    return max(u_flood, 0.05)


def estimate_hydraulics(
    G_kmol_h: float,
    L_kmol_h: float,
    mw_gas: float,
    mw_liq: float,
    T_k: float,
    P_pa: float,
    packing: PackingSpec,
    flood_fraction: float = 0.7,
    packing_height_m: Optional[float] = None,
    n_stages: Optional[float] = None,
    diameter_override_m: Optional[float] = None,
    rho_l_kg_m3: float = 1000.0,
    mu_l_pa_s: float = 0.001,
) -> HydraulicResults:
    """Estimate diameter, ΔP, and packing height from HETP if needed."""
    packing = packing_defaults(packing)
    hr = HydraulicResults()
    hr.flood_fraction = flood_fraction

    # Densities
    R = 8314.462618  # J/(kmol·K)
    rho_g = (P_pa * mw_gas) / (R * T_k)  # kg/m³
    rho_l = rho_l_kg_m3

    G_mass = G_kmol_h * mw_gas / 3600.0  # kg/s
    L_mass = L_kmol_h * mw_liq / 3600.0

    # Iterate diameter
    if diameter_override_m and diameter_override_m > 0:
        D = diameter_override_m
    else:
        # Start guess 1 m and iterate
        D = 1.0
        for _ in range(20):
            area = math.pi * (D / 2.0) ** 2
            u_flood = flood_gas_velocity(
                L_mass, G_mass, rho_l, rho_g, packing, mu_l_pa_s, area
            )
            u_op = flood_fraction * u_flood
            # Required area = volumetric gas flow / u_op
            Vdot_g = G_mass / max(rho_g, 1e-6)  # m³/s
            area_req = Vdot_g / max(u_op, 1e-6)
            D_new = math.sqrt(4.0 * area_req / math.pi)
            if abs(D_new - D) < 1e-4:
                D = D_new
                break
            D = 0.5 * D + 0.5 * D_new
        # Round up slightly for design
        D = max(D, 0.3)

    area = math.pi * (D / 2.0) ** 2
    u_flood = flood_gas_velocity(L_mass, G_mass, rho_l, rho_g, packing, mu_l_pa_s, area)
    Vdot_g = G_mass / max(rho_g, 1e-6)
    u_op = Vdot_g / area
    hr.diameter_m = D
    hr.flood_velocity_m_s = u_flood
    hr.operating_velocity_m_s = u_op
    hr.flood_fraction = u_op / u_flood if u_flood > 0 else 0.0

    # Pressure drop: simplified Ergun-like / flood-chart style
    # ΔP/Z ≈ 200–400 Pa/m at 70% flood for metal pall; scale with (u/u_flood)^n
    base_dp = 250.0  # Pa/m at 70% flood
    f = hr.flood_fraction / 0.7 if 0.7 > 0 else 1.0
    hr.pressure_drop_pa_per_m = base_dp * (f ** 2.2) * (packing.packing_factor_fp / 40.0) ** 0.5

    # Packing height
    hetp = packing.hetp_m
    if hetp is None:
        # Rule of thumb: HETP ≈ 0.3–1.0 m; correlate with size
        hetp = max(0.35, 12.0 * packing.nominal_size_m)
        if packing.htu_og_m:
            hetp = packing.htu_og_m  # rough equate
    hr.hetp_m = hetp

    if packing_height_m is not None:
        hr.packing_height_m = packing_height_m
    elif n_stages is not None:
        hr.packing_height_m = float(n_stages) * hetp
    else:
        hr.packing_height_m = 0.0

    hr.total_pressure_drop_pa = hr.pressure_drop_pa_per_m * hr.packing_height_m
    hr.notes = (
        f"Preliminary Eckert-style estimate; Fp={packing.packing_factor_fp}, "
        f"ρG={rho_g:.3g} kg/m³. Validate with vendor software for detailed design."
    )
    return hr
