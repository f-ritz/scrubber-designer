"""Combined absorber + stripper cascade solver with solvent circulation."""

from __future__ import annotations

from scrubber_designer.domain.calculations.column_solver import solve_absorber, solve_stripper
from scrubber_designer.domain.calculations.kremser import l_min_absorber
from scrubber_designer.domain.models.cascade import AbsorberStripperCascade
from scrubber_designer.domain.models.column import ColumnMode, Absorber, Stripper
from scrubber_designer.domain.models.component import ComponentLibrary
from scrubber_designer.domain.models.results import CascadeResults, ColumnResults
from scrubber_designer.domain.models.stream import Stream
from scrubber_designer.domain.thermo.base import ThermoModel


def solve_cascade(
    cascade: AbsorberStripperCascade,
    thermo: ThermoModel,
    library: ComponentLibrary,
) -> CascadeResults:
    """Solve integrated absorber–stripper material & basic energy balances.

    Design path
    -----------
    1. From sour gas and recovery target, compute solute absorbed.
    2. From lean/rich loading window, compute solvent circulation.
    3. Raise circulation if needed so L >= L_min * solvent_factor (physical eq. limit).
    4. Rate absorber with lean solvent composition; get rich solvent.
    5. Rate/design stripper to regenerate lean loading.
    6. Energy: heat of absorption, reboiler, lean cooler.
    """
    out = CascadeResults(success=True)
    key = cascade.absorber.solute_id
    solvent = cascade.absorber.solvent_id

    gas = cascade.sour_gas or cascade.absorber.gas_in
    G = gas.total_flow_kmol_h
    y_in = gas.mole_fraction(key)
    rec = cascade.absorber.recovery_target or 0.99
    solute_in = G * y_in
    solute_absorbed = solute_in * rec

    lean_ld = cascade.lean_loading if cascade.lean_loading is not None else 0.01
    rich_max = cascade.rich_loading_max if cascade.rich_loading_max is not None else 0.45

    # Circulation: solute_absorbed ≈ L_solv * (rich - lean) for amine mole loadings
    # Loading defined as mol solute / mol solvent (amine). Total liquid ≈ solvent + water + solute.
    # For engineering estimate, L_circulation (solvent basis) = solute_absorbed / (rich - lean)
    delta_ld = rich_max - lean_ld
    if delta_ld <= 1e-9:
        out.success = False
        out.messages.append("rich_loading_max must exceed lean_loading")
        return out

    if cascade.solvent_circulation_kmol_h is not None:
        L_circ = cascade.solvent_circulation_kmol_h
        # Implied rich loading
        rich_ld = lean_ld + solute_absorbed / max(L_circ, 1e-12)
        if rich_ld > rich_max * 1.05:
            out.warnings.append(
                f"Implied rich loading {rich_ld:.3f} exceeds rich_loading_max {rich_max}"
            )
    else:
        L_circ = solute_absorbed / delta_ld
        rich_ld = rich_max

    # Build lean solvent stream (mole frac of solute ≈ loading / (1+loading) for binary)
    # For amine systems loading is mol/mol amine; with water solvent fraction is complex.
    # Simple model: x_lean = lean_ld / (1 + lean_ld), total flow = L_circ * (1 + lean_ld)
    x_lean = lean_ld / (1.0 + lean_ld)
    L_total_lean = L_circ * (1.0 + lean_ld)

    # Ensure solvent rate can meet recovery under the equilibrium model (L >= L_min * factor)
    T_abs = cascade.absorber.temperature_k
    P_abs = cascade.absorber.pressure_pa
    m_abs = thermo.equilibrium_slope(key, solvent, T_abs, P_abs, x_lean)
    y_out_t = y_in * (1.0 - rec)
    try:
        Lmin = l_min_absorber(G, y_in, y_out_t, x_lean, m_abs)
        L_need = Lmin * max(cascade.absorber.solvent_factor, 1.05)
        if L_total_lean < L_need:
            out.warnings.append(
                f"Loading-based circulation ({L_total_lean:.4g} kmol/h) below "
                f"L_min×factor ({L_need:.4g}); increasing solvent rate for equilibrium recovery."
            )
            L_total_lean = L_need
            L_circ = L_total_lean / (1.0 + lean_ld)
            rich_ld = lean_ld + solute_absorbed / max(L_circ, 1e-12)
    except ValueError as exc:
        out.warnings.append(f"L_min check skipped: {exc}")

    out.solvent_circulation_kmol_h = L_circ
    out.lean_loading = lean_ld
    out.rich_loading = rich_ld

    absorber = Absorber.from_dict(cascade.absorber.to_dict())
    absorber.gas_in = gas.copy(name="sour_gas")
    absorber.liquid_in = Stream(
        name="lean_solvent",
        temperature_k=cascade.absorber.temperature_k,
        pressure_pa=cascade.absorber.pressure_pa,
        total_flow_kmol_h=L_total_lean,
        mole_fractions={key: x_lean, solvent: 1.0 - x_lean},
        phase="liquid",
    )
    absorber.liquid_rate_kmol_h = L_total_lean
    absorber.solute_id = key
    absorber.solvent_id = solvent
    # Ensure design uses recovery
    if absorber.mode == ColumnMode.DESIGN and absorber.n_stages is None:
        # Provide stages if stripper has them as default design
        if absorber.method.value == "kremser":
            absorber.n_stages = absorber.n_stages  # may still be None → kremser designs N from L

    abs_res = solve_absorber(absorber, thermo, library)
    out.absorber = abs_res

    # Rich solvent from absorber
    x_rich = abs_res.x_out
    L_rich = abs_res.liquid_out_kmol_h or L_total_lean
    # Update rich loading estimate
    if x_rich < 1.0:
        out.rich_loading = x_rich / max(1.0 - x_rich, 1e-12)

    # Stripper: regenerate to lean loading
    x_lean_target = x_lean
    stripper = Stripper.from_dict(cascade.stripper.to_dict())
    stripper.solute_id = key
    stripper.solvent_id = solvent
    stripper.liquid_in = Stream(
        name="rich_solvent",
        temperature_k=stripper.temperature_k,
        pressure_pa=stripper.pressure_pa,
        total_flow_kmol_h=L_rich,
        mole_fractions={key: x_rich, solvent: max(0.0, 1.0 - x_rich)},
        phase="liquid",
    )
    stripper.outlet_loading_target = x_lean_target
    if stripper.recovery_target is None:
        # recovery to hit lean
        if x_rich > 0:
            stripper.recovery_target = max(0.0, min(0.999, 1.0 - x_lean_target / x_rich))
    # Stripping gas default: pure steam if not set
    if not stripper.gas_in.mole_fractions:
        stripper.gas_in = Stream(
            name="steam",
            temperature_k=stripper.temperature_k,
            pressure_pa=stripper.pressure_pa,
            total_flow_kmol_h=stripper.gas_rate_kmol_h or max(L_rich * 0.3, 1.0),
            mole_fractions={"H2O": 1.0},
            phase="vapor",
        )
    if stripper.gas_rate_kmol_h is None:
        stripper.gas_rate_kmol_h = stripper.gas_in.total_flow_kmol_h

    str_res = solve_stripper(stripper, thermo, library)
    out.stripper = str_res

    # Overall metrics
    out.overall_solute_recovery = abs_res.recovery
    out.sweet_gas_kmol_h = abs_res.gas_out_kmol_h
    out.acid_gas_to_flare_kmol_h = (str_res.gas_out_kmol_h or 0.0) * (str_res.y_out or 0.0)
    out.heat_of_absorption_w = abs_res.heat_of_absorption_w or 0.0
    out.reboiler_duty_w = str_res.reboiler_duty_w or 0.0
    # Lean cooler: cool from stripper T to absorber T
    # Q ≈ m_dot * Cp * ΔT
    cp = 3500.0  # J/(kg·K) aqueous amine-ish
    solvent_comp = library.get_optional(solvent)
    mw = solvent_comp.mw if solvent_comp else 50.0
    mass_kg_s = (L_total_lean * mw) / 3600.0
    dT = stripper.temperature_k - absorber.temperature_k
    # Cross-exchanger recovers effectiveness fraction
    q_total_cool = mass_kg_s * cp * max(dT, 0.0)
    out.lean_cooler_duty_w = q_total_cool * (1.0 - cascade.heat_exchanger_effectiveness)
    out.condenser_duty_w = str_res.condenser_duty_w or (0.3 * out.reboiler_duty_w)

    out.metrics = {
        "solvent_circulation_kmol_h": L_circ,
        "lean_loading": out.lean_loading,
        "rich_loading": out.rich_loading,
        "solute_absorbed_kmol_h": solute_absorbed,
        "absorber_recovery": abs_res.recovery,
        "stripper_recovery": str_res.recovery,
        "reboiler_MW": out.reboiler_duty_w / 1e6,
        "absorption_heat_MW": abs(out.heat_of_absorption_w) / 1e6,
    }

    if not abs_res.success:
        out.success = False
        out.messages.append("Absorber calculation failed")
        out.messages.extend(abs_res.messages)
    if not str_res.success:
        out.success = False
        out.messages.append("Stripper calculation failed")
        out.messages.extend(str_res.messages)

    out.messages.append(
        f"Cascade: L_circ={L_circ:.4g} kmol/h, lean={out.lean_loading:.4g}, "
        f"rich={out.rich_loading:.4g}, recovery={out.overall_solute_recovery:.2%}"
    )
    out.warnings.extend(abs_res.warnings)
    out.warnings.extend(str_res.warnings)
    return out
