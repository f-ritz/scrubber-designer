"""
Validation: Stage-by-stage material balances for moderately concentrated systems.

Sources
-------
- Material balance + equilibrium stage definition (Treybal; King).
- Cross-check: dilute limit of stage-by-stage ≈ Kremser recovery within a few %.

Case: y_in=0.10 SO2-like, N=8, high L/G — recovery should be substantial.
"""

from __future__ import annotations

import pytest

from scrubber_designer.domain.calculations.kremser import kremser_absorber
from scrubber_designer.domain.calculations.stage_by_stage import (
    stage_by_stage_absorber,
    stage_by_stage_stripper,
)


def test_stage_by_stage_absorber_runs():
    res = stage_by_stage_absorber(
        G_in=100, L_in=400, y_in=0.10, x_in=0.0, m=0.5, N=8
    )
    assert res.success
    assert res.y_out < res.y_in
    assert res.x_out > res.x_in
    assert 0 < res.recovery <= 1.0
    # Overall solute balance (allow numerical tolerance)
    solute_in = 100 * 0.10 + 400 * 0.0
    solute_out = res.gas_out_kmol_h * res.y_out + res.liquid_out_kmol_h * res.x_out
    assert abs(solute_in - solute_out) / solute_in < 0.02


def test_stage_by_stage_dilute_near_kremser():
    """At low y, stage-by-stage recovery close to Kremser."""
    G, L, y_in, x_in, m, N = 100.0, 150.0, 0.01, 0.0, 1.0, 6
    sbs = stage_by_stage_absorber(G, L, y_in, x_in, m, N)
    krem = kremser_absorber(G, L, y_in, x_in, m, N=N, mode="rating")
    assert sbs.success and krem.success
    assert abs(sbs.recovery - krem.recovery) < 0.03


def test_stage_by_stage_stripper():
    res = stage_by_stage_stripper(
        L_in=100, G_in=80, x_in=0.2, y_in=0.0, m=1.0, N=6
    )
    assert res.success
    assert res.x_out < res.x_in
    assert res.recovery > 0
