"""
Validation: Thermodynamic models — Henry T-dependence, Raoult/Antoine, activity.

Sources
-------
- Henry definition p = H x => m = H/P (dilute).
- van't Hoff temperature dependence.
- Water Antoine vapor pressure order-of-magnitude at 100 °C ≈ 1 atm.
"""

from __future__ import annotations

import math

import pytest

from scrubber_designer.data.component_library import default_property_package
from scrubber_designer.domain.thermo.henrys_law import HenrysLawModel
from scrubber_designer.domain.thermo.raoult import RaoultAntoineModel
from scrubber_designer.domain.thermo.activity import WilsonModel, NRTLModel, BinaryParams


def test_henry_m_equals_H_over_P(package):
    model = package.build_model()
    assert isinstance(model, HenrysLawModel)
    T, P = 298.15, 101325.0
    m = model.equilibrium_slope("CO2", "H2O", T, P)
    H = model.henry_constant_pa("CO2", "H2O", T)
    assert abs(m - H / P) < 1e-9
    assert H > 0 and m > 0


def test_henry_temperature_effect_CO2(package):
    """CO2 solubility decreases with T (ΔH_sol < 0 for exothermic => H increases with T).

    Convention: more positive H => less soluble. Exothermic absorption: H rises with T.
    """
    model = package.build_model()
    H25 = model.henry_constant_pa("CO2", "H2O", 298.15)
    H50 = model.henry_constant_pa("CO2", "H2O", 323.15)
    assert H50 > H25  # less soluble at higher T


def test_henry_amine_override_more_soluble_than_water(package):
    model = package.build_model()
    # Effective H2S-MDEA H should be much lower than H2S-water
    H_w = model.henry_constant_pa("H2S", "H2O", 313.15)
    H_a = model.henry_constant_pa("H2S", "MDEA", 313.15)
    assert H_a < H_w


def test_raoult_water_boiling_point(library):
    model = RaoultAntoineModel(library)
    # At 100 C, Psat water ~ 1 bar
    psat = model.antoine_psat_pa(library.get("H2O"), 373.15)
    assert abs(psat - 1.01325e5) / 1.01325e5 < 0.05  # within 5%


def test_wilson_reduces_to_ideal_without_params(library):
    model = WilsonModel(library, binaries={})
    # Without Antoine on MEA may fail — use H2S with Antoine
    # For activity alone:
    g = model.activity_coefficient("H2S", "H2O", 0.1, 300.0)
    assert abs(g - 1.0) < 1e-9


def test_nrtl_with_params_not_unity(library):
    bp = BinaryParams(nrtl_b_ij=200.0, nrtl_b_ji=-100.0, alpha=0.3)
    model = NRTLModel(library, binaries={("H2S", "H2O"): bp})
    g = model.activity_coefficient("H2S", "H2O", 0.05, 300.0)
    assert g > 0 and abs(g - 1.0) > 1e-6
