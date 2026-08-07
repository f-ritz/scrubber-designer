"""
Validation: Combined absorber–stripper material balance and hydraulics.

Sources
-------
- Overall acid-gas material balance: solute absorbed ≈ L_circ * (rich - lean).
- GPSA / Kohl & Nielsen amine treating conceptual ranges (engineering).
- Flood diameter must be positive and scale with gas rate.
"""

from __future__ import annotations

import pytest

from scrubber_designer.data.component_library import default_property_package
from scrubber_designer.domain.calculations.cascade_solver import solve_cascade
from scrubber_designer.domain.calculations.hydraulics import estimate_hydraulics
from scrubber_designer.domain.models.cascade import AbsorberStripperCascade
from scrubber_designer.domain.models.column import Absorber, Stripper, PackingSpec, ColumnMode
from scrubber_designer.domain.models.stream import Stream
from scrubber_designer.application.orchestration import CalculationService


def test_cascade_material_balance():
    pkg = default_property_package()
    thermo = pkg.build_model()
    gas = Stream(
        name="sour",
        temperature_k=313.15,
        pressure_pa=1e6,
        total_flow_kmol_h=500.0,
        mole_fractions={"H2S": 0.02, "CH4": 0.98},
        phase="vapor",
    )
    cascade = AbsorberStripperCascade(
        mode=ColumnMode.DESIGN,
        lean_loading=0.01,
        rich_loading_max=0.40,
        sour_gas=gas,
        absorber=Absorber(
            mode=ColumnMode.DESIGN,
            solute_id="H2S",
            solvent_id="MDEA",
            gas_in=gas,
            recovery_target=0.99,
            n_stages=12,
            temperature_k=313.15,
            pressure_pa=1e6,
            solvent_factor=1.4,
        ),
        stripper=Stripper(
            mode=ColumnMode.DESIGN,
            solute_id="H2S",
            solvent_id="MDEA",
            recovery_target=0.95,
            n_stages=10,
            temperature_k=393.15,
            pressure_pa=2e5,
            strip_factor=1.5,
            gas_in=Stream(
                name="steam",
                total_flow_kmol_h=40,
                mole_fractions={"H2O": 1.0},
                phase="vapor",
                temperature_k=393.15,
                pressure_pa=2e5,
            ),
        ),
    )
    res = solve_cascade(cascade, thermo, pkg.library)
    assert res.success
    solute_abs = 500 * 0.02 * 0.99
    # L_circ ≈ solute / (rich_max - lean)
    expected_L = solute_abs / (0.40 - 0.01)
    assert abs(res.solvent_circulation_kmol_h - expected_L) / expected_L < 0.05
    assert res.overall_solute_recovery > 0.9
    assert res.absorber.y_out < gas.mole_fraction("H2S")
    assert res.reboiler_duty_w > 0


def test_hydraulics_diameter_scales_with_flow():
    pack = PackingSpec()
    h1 = estimate_hydraulics(
        G_kmol_h=100, L_kmol_h=150, mw_gas=20, mw_liq=50,
        T_k=313, P_pa=1e6, packing=pack, n_stages=10,
    )
    h2 = estimate_hydraulics(
        G_kmol_h=400, L_kmol_h=600, mw_gas=20, mw_liq=50,
        T_k=313, P_pa=1e6, packing=pack, n_stages=10,
    )
    assert h1.diameter_m > 0
    assert h2.diameter_m > h1.diameter_m
    assert h1.pressure_drop_pa_per_m > 0
    assert h1.packing_height_m > 0


def test_preset_refinery_runs():
    svc = CalculationService()
    data = svc.load_preset_as_objects("refinery_h2s_amine")
    v, res = svc.run_cascade(data["cascade"])
    assert v.ok
    assert res.success
    assert res.overall_solute_recovery > 0.5


def test_preset_water_scrubbing():
    svc = CalculationService()
    data = svc.load_preset_as_objects("water_scrubbing")
    v, res = svc.run_absorber(data["absorber"])
    assert v.ok
    assert res.success
    assert res.packing_height_m is not None and res.packing_height_m > 0


def test_preset_concentrated_so2():
    svc = CalculationService()
    data = svc.load_preset_as_objects("concentrated_so2")
    v, res = svc.run_absorber(data["absorber"])
    assert v.ok
    assert res.success
    assert res.method == "stage_by_stage"
