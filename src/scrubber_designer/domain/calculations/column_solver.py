"""High-level absorber/stripper solvers orchestrating methods + thermo + hydraulics."""

from __future__ import annotations

import math
from typing import Optional

from scrubber_designer.domain.calculations.hydraulics import estimate_hydraulics
from scrubber_designer.domain.calculations.kremser import (
    kremser_absorber,
    kremser_stripper,
    l_min_absorber,
    v_min_stripper,
)
from scrubber_designer.domain.calculations.ntu_htu import ntu_htu_absorber, ntu_htu_stripper
from scrubber_designer.domain.calculations.stage_by_stage import (
    stage_by_stage_absorber,
    stage_by_stage_stripper,
)
from scrubber_designer.domain.models.column import (
    Absorber,
    Stripper,
    ColumnMode,
    EquilibriumMethod,
)
from scrubber_designer.domain.models.component import ComponentLibrary
from scrubber_designer.domain.models.results import ColumnResults
from scrubber_designer.domain.thermo.base import ThermoModel


def _mw_mix(mole_fracs: dict, library: ComponentLibrary, default: float = 28.0) -> float:
    total = 0.0
    acc = 0.0
    for cid, x in mole_fracs.items():
        c = library.get_optional(cid)
        if c:
            acc += x * c.mw
            total += x
    if total <= 0:
        return default
    return acc / total


def _heat_abs_w(
    solute_id: str,
    moles_absorbed_kmol_h: float,
    library: ComponentLibrary,
) -> float:
    c = library.get_optional(solute_id)
    dh = None
    if c:
        dh = c.heat_of_absorption_j_mol or c.henry_dh_j_mol
    if dh is None:
        # Typical acid gas order of magnitude
        dh = -4.0e4  # J/mol exothermic
    # W = (kmol/h)*(1000 mol/kmol)*(J/mol) / 3600
    return moles_absorbed_kmol_h * 1000.0 * dh / 3600.0


def solve_absorber(
    absorber: Absorber,
    thermo: ThermoModel,
    library: ComponentLibrary,
) -> ColumnResults:
    """Solve absorber in design or rating mode with selected method."""
    key = absorber.solute_id
    G = absorber.gas_in.total_flow_kmol_h
    y_in = absorber.gas_in.mole_fraction(key)
    x_in = absorber.liquid_in.mole_fraction(key)
    T = absorber.temperature_k
    P = absorber.pressure_pa
    m = thermo.equilibrium_slope(key, absorber.solvent_id, T, P, x_in)

    mode = absorber.mode.value
    method = absorber.method

    # Resolve liquid rate
    L = absorber.liquid_rate_kmol_h
    if L is None:
        L = absorber.liquid_in.total_flow_kmol_h

    y_out_target = absorber.outlet_mole_fraction_target
    rec_t = absorber.recovery_target

    if mode == ColumnMode.DESIGN.value:
        if y_out_target is None and rec_t is not None:
            y_out_target = y_in * (1.0 - rec_t)
        # Solvent rate from L_min * factor if not specified
        if (absorber.liquid_rate_kmol_h is None) and y_out_target is not None:
            try:
                Lmin = l_min_absorber(G, y_in, y_out_target, x_in, m)
                L = Lmin * absorber.solvent_factor
            except ValueError:
                pass

    # Method dispatch
    if method == EquilibriumMethod.KREMSER or (
        method == EquilibriumMethod.NTU_HTU and not absorber.is_packed
    ):
        if method == EquilibriumMethod.NTU_HTU and not absorber.is_packed:
            # fall through to packed path below if is_packed; else kremser
            pass
        res = kremser_absorber(
            G=G,
            L=L or 0.0,
            y_in=y_in,
            x_in=x_in,
            m=m,
            N=float(absorber.n_stages) if absorber.n_stages is not None else None,
            y_out_target=y_out_target,
            recovery_target=rec_t,
            mode=mode,
        )
    elif method == EquilibriumMethod.STAGE_BY_STAGE:
        N = absorber.n_stages or 10
        if mode == ColumnMode.DESIGN.value and y_out_target is not None:
            # Find N by increasing stages
            N_found = None
            for n in range(1, 200):
                trial = stage_by_stage_absorber(G, L or 0.0, y_in, x_in, m, n)
                if trial.y_out <= y_out_target + 1e-12:
                    N_found = n
                    res = trial
                    break
            if N_found is None:
                res = stage_by_stage_absorber(G, L or 0.0, y_in, x_in, m, 199)
                res.warnings.append("Target not reached within 199 stages")
            else:
                res.mode = mode
        else:
            res = stage_by_stage_absorber(G, L or 0.0, y_in, x_in, m, int(N))
            res.mode = mode
    else:
        # NTU/HTU packed
        res = ntu_htu_absorber(
            G=G,
            L=L or 0.0,
            y_in=y_in,
            x_in=x_in,
            m=m,
            mode=mode,
            recovery_target=rec_t,
            y_out_target=y_out_target,
            packing_height_m=absorber.packing_height_m,
            htu_og_m=absorber.packing.htu_og_m,
            htu_ol_m=absorber.packing.htu_ol_m,
            diameter_m=absorber.diameter_m,
            packing_size_m=absorber.packing.nominal_size_m,
        )

    # Energy
    moles_abs = G * y_in * res.recovery
    res.heat_of_absorption_w = _heat_abs_w(key, moles_abs, library)

    # Hydraulics
    mw_g = _mw_mix(absorber.gas_in.mole_fractions, library, 20.0)
    solvent = library.get_optional(absorber.solvent_id)
    mw_l = solvent.mw if solvent else 50.0
    rho_l = solvent.density_liquid_kg_m3 if solvent and solvent.density_liquid_kg_m3 else 1000.0
    z = res.packing_height_m
    if z is None and res.n_stages:
        z = None  # estimate_hydraulics uses n_stages * HETP
    res.hydraulics = estimate_hydraulics(
        G_kmol_h=G,
        L_kmol_h=res.liquid_in_kmol_h or L or 0.0,
        mw_gas=mw_g,
        mw_liq=mw_l,
        T_k=T,
        P_pa=P,
        packing=absorber.packing,
        flood_fraction=absorber.flood_fraction,
        packing_height_m=res.packing_height_m,
        n_stages=res.n_stages,
        diameter_override_m=absorber.diameter_m,
        rho_l_kg_m3=rho_l,
    )
    if res.packing_height_m is None:
        res.packing_height_m = res.hydraulics.packing_height_m

    # Actual trays from efficiency
    if res.n_stages is not None and absorber.tray_efficiency > 0 and not absorber.is_packed:
        res.metrics["n_real_trays"] = res.n_stages / absorber.tray_efficiency
    res.metrics["m"] = m
    res.metrics["L_kmol_h"] = res.liquid_in_kmol_h
    res.metrics["G_kmol_h"] = G
    return res


def solve_stripper(
    stripper: Stripper,
    thermo: ThermoModel,
    library: ComponentLibrary,
) -> ColumnResults:
    """Solve stripper in design or rating mode."""
    key = stripper.solute_id
    L = stripper.liquid_in.total_flow_kmol_h
    x_in = stripper.liquid_in.mole_fraction(key)
    y_in = stripper.gas_in.mole_fraction(key)
    G = stripper.gas_rate_kmol_h
    if G is None:
        G = stripper.gas_in.total_flow_kmol_h
    T = stripper.temperature_k
    P = stripper.pressure_pa
    m = thermo.equilibrium_slope(key, stripper.solvent_id, T, P, x_in)

    mode = stripper.mode.value
    method = stripper.method
    x_out_target = stripper.outlet_loading_target
    rec_t = stripper.recovery_target

    if mode == ColumnMode.DESIGN.value:
        if x_out_target is None and rec_t is not None:
            x_out_target = x_in * (1.0 - rec_t)
        if stripper.gas_rate_kmol_h is None and x_out_target is not None:
            try:
                Vmin = v_min_stripper(L, x_in, x_out_target, y_in, m)
                G = Vmin * stripper.strip_factor
            except ValueError:
                pass

    if method == EquilibriumMethod.STAGE_BY_STAGE:
        N = stripper.n_stages or 10
        if mode == ColumnMode.DESIGN.value and x_out_target is not None:
            res = None
            for n in range(1, 200):
                trial = stage_by_stage_stripper(L, G or 0.0, x_in, y_in, m, n)
                if trial.x_out <= x_out_target + 1e-12:
                    res = trial
                    break
            if res is None:
                res = stage_by_stage_stripper(L, G or 0.0, x_in, y_in, m, 199)
                res.warnings.append("Target not reached within 199 stages")
            res.mode = mode
        else:
            res = stage_by_stage_stripper(L, G or 0.0, x_in, y_in, m, int(N))
            res.mode = mode
    elif method == EquilibriumMethod.NTU_HTU or stripper.is_packed:
        res = ntu_htu_stripper(
            L=L,
            G=G or 0.0,
            x_in=x_in,
            y_in=y_in,
            m=m,
            mode=mode,
            recovery_target=rec_t,
            x_out_target=x_out_target,
            packing_height_m=stripper.packing_height_m,
            htu_ol_m=stripper.packing.htu_ol_m,
            htu_og_m=stripper.packing.htu_og_m,
            packing_size_m=stripper.packing.nominal_size_m,
        )
    else:
        res = kremser_stripper(
            L=L,
            G=G or 0.0,
            x_in=x_in,
            y_in=y_in,
            m=m,
            N=float(stripper.n_stages) if stripper.n_stages is not None else None,
            x_out_target=x_out_target,
            recovery_target=rec_t,
            mode=mode,
        )

    moles_stripped = L * x_in * res.recovery
    # Reboiler duty: heat to reverse absorption + sensible + vaporization allowance
    q_rev = -_heat_abs_w(key, moles_stripped, library)  # positive if absorption was exothermic
    # Steam / reboiler: add latent heat estimate for stripping steam
    # Assume stripping medium is steam generated in reboiler ~ 2–3× solute molar for order
    lambda_steam = 2.26e6  # J/kg
    steam_kg_h = (G or 0.0) * 18.015  # if gas is steam
    q_steam = steam_kg_h * lambda_steam / 3600.0
    if stripper.reboiler_duty_override_w is not None:
        res.reboiler_duty_w = stripper.reboiler_duty_override_w
    else:
        res.reboiler_duty_w = max(q_rev, 0.0) + 0.5 * q_steam

    mw_g = _mw_mix(stripper.gas_in.mole_fractions, library, 18.0)
    solvent = library.get_optional(stripper.solvent_id)
    mw_l = solvent.mw if solvent else 50.0
    rho_l = solvent.density_liquid_kg_m3 if solvent and solvent.density_liquid_kg_m3 else 1000.0
    res.hydraulics = estimate_hydraulics(
        G_kmol_h=G or 0.0,
        L_kmol_h=L,
        mw_gas=mw_g,
        mw_liq=mw_l,
        T_k=T,
        P_pa=P,
        packing=stripper.packing,
        flood_fraction=stripper.flood_fraction,
        packing_height_m=res.packing_height_m,
        n_stages=res.n_stages,
        diameter_override_m=stripper.diameter_m,
        rho_l_kg_m3=rho_l,
    )
    if res.packing_height_m is None:
        res.packing_height_m = res.hydraulics.packing_height_m
    if res.n_stages is not None and stripper.tray_efficiency > 0 and not stripper.is_packed:
        res.metrics["n_real_trays"] = res.n_stages / stripper.tray_efficiency
    res.metrics["m"] = m
    return res
