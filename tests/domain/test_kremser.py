"""
Validation: Classic dilute Kremser absorber and stripper examples.

Sources
-------
1. Analytical self-consistency of the Kremser equation (Kremser 1930;
   Treybal, Mass-Transfer Operations, 3rd ed., Ch. 8; McCabe, Smith & Harriott).

2. Textbook-style numerical case (dilute absorber):
   G = 100 kmol/h, y_in = 0.02, x_in = 0 (pure solvent), m = 1.0,
   L = 150 kmol/h => A = L/(mG) = 1.5, N = 6 stages.
   Expected φ = (A^{N+1}-A)/(A^{N+1}-1), recovery and y_out within 1e-6 relative.

3. Minimum solvent rate (infinite stages, rich-end pinch):
   L_min/G = (y_in - y_out)/(y_in/m - x_in)  [Treybal; King]

Tolerances: absolute 1e-6 for compositions unless noted; stages ±0.01.
"""

from __future__ import annotations

import math

import pytest

from scrubber_designer.domain.calculations.kremser import (
    absorption_factor,
    kremser_absorber,
    kremser_stripper,
    l_min_absorber,
    n_stages_absorber,
    n_stages_stripper,
    recovery_absorber,
    recovery_stripper,
    stripping_factor,
    v_min_stripper,
    _phi,
)


def test_phi_A_equals_1():
    # φ = N/(N+1)
    assert abs(_phi(1.0, 5) - 5 / 6) < 1e-12
    assert abs(_phi(1.0, 0) - 0.0) < 1e-12


def test_phi_large_A_approaches_1():
    assert _phi(2.0, 20) > 0.999


def test_phi_A_less_than_1_asymptote():
    # N→∞, A<1 => φ → A
    assert abs(_phi(0.5, 1000) - 0.5) < 1e-6


def test_classic_absorber_rating():
    """Source: Analytical Kremser with A=1.5, N=6, pure solvent, m=1.

    Expected:
      A = 1.5
      φ = (1.5^7 - 1.5)/(1.5^7 - 1) = (17.0859 - 1.5)/(17.0859 - 1) = 15.5859/16.0859
      y_out = y_in * (1 - φ) for x_in=0  => recovery = φ
    """
    G, L, m = 100.0, 150.0, 1.0
    y_in, x_in, N = 0.02, 0.0, 6.0
    A = absorption_factor(L, G, m)
    assert abs(A - 1.5) < 1e-12
    rec, y_out, x_out = recovery_absorber(A, N, y_in, x_in, m)
    phi = _phi(1.5, 6)
    assert abs(rec - phi) < 1e-10
    assert abs(y_out - y_in * (1 - phi)) < 1e-12
    # Material balance
    assert abs(G * (y_in - y_out) - L * (x_out - x_in)) < 1e-10
    assert rec > 0.95  # with A=1.5, N=6 should be high


def test_kremser_absorber_roundtrip_N():
    """Design N from target, then rating recovers same y_out."""
    G, L, m = 100.0, 180.0, 0.8
    y_in, x_in = 0.03, 0.001
    y_out_t = 0.001
    A = absorption_factor(L, G, m)
    N = n_stages_absorber(A, y_in, y_out_t, x_in, m)
    rec, y_out, x_out = recovery_absorber(A, N, y_in, x_in, m)
    assert abs(y_out - y_out_t) < 1e-8
    assert N > 0


def test_l_min_absorber_textbook():
    """Rich-end pinch L_min.

    Source: Treybal / McCabe — for pure solvent x_in=0, m=1.4,
    y_in=0.05, y_out=0.005:
      L_min/G = (0.05-0.005)/(0.05/1.4 - 0) = 0.045 / 0.035714 ≈ 1.26
    """
    G = 1.0
    y_in, y_out, x_in, m = 0.05, 0.005, 0.0, 1.4
    Lmin = l_min_absorber(G, y_in, y_out, x_in, m)
    expected = G * (y_in - y_out) / (y_in / m - x_in)
    assert abs(Lmin - expected) < 1e-12
    assert abs(Lmin - 1.26) < 0.01


def test_kremser_absorber_api_rating():
    res = kremser_absorber(
        G=100, L=150, y_in=0.02, x_in=0.0, m=1.0, N=6, mode="rating"
    )
    assert res.success
    assert abs(res.absorption_factor - 1.5) < 1e-9
    assert res.recovery > 0.95
    assert res.y_out < res.y_in


def test_kremser_absorber_design_stages():
    res = kremser_absorber(
        G=100,
        L=160,
        y_in=0.02,
        x_in=0.0,
        m=1.0,
        y_out_target=0.001,
        mode="design",
    )
    assert res.success
    assert res.n_stages > 0
    assert abs(res.y_out - 0.001) < 1e-9
    assert res.l_min_kmol_h is not None
    assert res.liquid_in_kmol_h >= res.l_min_kmol_h * 0.99


def test_classic_stripper_rating():
    """Stripper: S=1.4, N=8, x_in=0.1, y_in=0, m=1.2."""
    L, G, m = 100.0, 50.0, 1.2
    # S = mG/L = 1.2*50/100 = 0.6 — limited recovery
    S = stripping_factor(L, G, m)
    assert abs(S - 0.6) < 1e-12
    rec, x_out, y_out = recovery_stripper(S, 8, 0.1, 0.0, m)
    # φ_max ≈ S for S<1 at large N
    assert rec < 0.65
    assert x_out < 0.1
    # Better strip factor
    G2 = 150.0
    S2 = stripping_factor(L, G2, m)
    assert S2 > 1.0
    rec2, x_out2, y_out2 = recovery_stripper(S2, 8, 0.1, 0.0, m)
    assert rec2 > rec
    assert abs(L * (0.1 - x_out2) - G2 * (y_out2 - 0.0)) < 1e-8


def test_stripper_n_stages_roundtrip():
    L, G, m = 100.0, 120.0, 1.0
    x_in, y_in = 0.2, 0.0
    x_out_t = 0.02
    S = stripping_factor(L, G, m)
    N = n_stages_stripper(S, x_in, x_out_t, y_in, m)
    rec, x_out, y_out = recovery_stripper(S, N, x_in, y_in, m)
    assert abs(x_out - x_out_t) < 1e-8


def test_v_min_stripper():
    L = 100.0
    x_in, x_out, y_in, m = 0.2, 0.02, 0.0, 1.5
    Vmin = v_min_stripper(L, x_in, x_out, y_in, m)
    expected = L * (x_in - x_out) / (m * x_in - y_in)
    assert abs(Vmin - expected) < 1e-12


def test_very_high_recovery_requires_A_gt_1():
    """Edge case: 99.9% recovery with pure solvent."""
    G, m = 100.0, 1.0
    y_in, x_in = 0.05, 0.0
    y_out = y_in * 0.001
    Lmin = l_min_absorber(G, y_in, y_out, x_in, m)
    L = 1.5 * Lmin
    A = absorption_factor(L, G, m)
    assert A > 1.0
    N = n_stages_absorber(A, y_in, y_out, x_in, m)
    assert N < 1e5
    rec, y_o, _ = recovery_absorber(A, N, y_in, x_in, m)
    assert abs(y_o - y_out) < 1e-9


def test_near_minimum_solvent_many_stages():
    """Edge: L slightly above L_min → large N."""
    G, m = 100.0, 1.0
    y_in, y_out, x_in = 0.02, 0.001, 0.0
    Lmin = l_min_absorber(G, y_in, y_out, x_in, m)
    L = 1.05 * Lmin
    A = absorption_factor(L, G, m)
    N = n_stages_absorber(A, y_in, y_out, x_in, m)
    L2 = 1.5 * Lmin
    A2 = absorption_factor(L2, G, m)
    N2 = n_stages_absorber(A2, y_in, y_out, x_in, m)
    assert N > N2
