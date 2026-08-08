"""
Validation: Packed-column NTU/HTU (Colburn) calculations.

Sources
-------
- Colburn equation for N_OG (Treybal, Mass-Transfer Operations;
  Geankoplis, Transport Processes and Separation Process Principles).
- Analytical inversion: design Z = H_OG * N_OG; rating recovers y_out.

Tolerances: relative 1e-6 on N_OG; recovery absolute 1e-5.
"""

from __future__ import annotations

import math

import pytest

from scrubber_designer.domain.calculations.ntu_htu import (
    ntu_htu_absorber,
    ntu_htu_stripper,
    ntu_og_colburn,
    y_out_from_ntu,
)


def test_ntu_og_A_equals_1():
    # N_OG = (y_in - y_out)/(y_out - m x_in)
    y_in, y_out, x_in, m = 0.05, 0.005, 0.0, 1.0
    N = ntu_og_colburn(1.0, y_in, y_out, x_in, m)
    assert abs(N - (y_in - y_out) / (y_out - m * x_in)) < 1e-12


def test_ntu_og_known_value():
    """A=1.5, pure solvent, 90% recovery of y_in=0.1."""
    A, m, x_in = 1.5, 1.0, 0.0
    y_in = 0.1
    y_out = 0.01
    N = ntu_og_colburn(A, y_in, y_out, x_in, m)
    # Manual Colburn
    ratio = (y_in - 0) / (y_out - 0)
    inv_a = 1 / A
    expected = math.log((1 - inv_a) * ratio + inv_a) / (1 - inv_a)
    assert abs(N - expected) < 1e-10
    assert N > 0


def test_ntu_design_and_rating_roundtrip():
    G, L, m = 100.0, 160.0, 0.9
    y_in, x_in = 0.04, 0.0
    rec_t = 0.95
    design = ntu_htu_absorber(
        G, L, y_in, x_in, m,
        mode="design",
        recovery_target=rec_t,
        htu_og_m=0.5,
    )
    assert design.success
    assert abs(design.recovery - rec_t) < 1e-6
    assert design.packing_height_m is not None and design.packing_height_m > 0

    rating = ntu_htu_absorber(
        G, L, y_in, x_in, m,
        mode="rating",
        packing_height_m=design.packing_height_m,
        htu_og_m=0.5,
    )
    assert rating.success
    assert abs(rating.recovery - rec_t) < 1e-4
    assert abs(rating.y_out - design.y_out) < 1e-5


def test_y_out_from_ntu_inverse():
    A, m, x_in = 1.4, 1.0, 0.0
    y_in = 0.05
    y_out = 0.002
    N = ntu_og_colburn(A, y_in, y_out, x_in, m)
    y_back = y_out_from_ntu(A, N, y_in, x_in, m)
    assert abs(y_back - y_out) < 1e-10


def test_stripper_ntu_design():
    res = ntu_htu_stripper(
        L=100, G=80, x_in=0.15, y_in=0.0, m=1.2,
        mode="design",
        recovery_target=0.9,
        htu_ol_m=0.4,
    )
    assert res.success
    assert abs(res.recovery - 0.9) < 1e-5
    assert res.packing_height_m > 0
