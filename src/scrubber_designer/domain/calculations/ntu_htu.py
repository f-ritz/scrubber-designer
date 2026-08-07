"""Packed-column design and rating using NTU/HTU methods.

Overall gas-phase transfer units (dilute, straight operating & equilibrium lines):

    N_OG = ∫_{y_out}^{y_in} dy / (y - y*) 

For linear equilibrium y* = m x and straight operating line:
    L'(x - x_in) = G'(y - y_out)  (solute-free or dilute total flows)

Closed form (Colburn):
    N_OG = ln[ (1 - 1/A)(y_in - m x_in)/(y_out - m x_in) + 1/A ] / (1 - 1/A)   for A ≠ 1
    N_OG = (y_in - y_out)/(y_out - m x_in)   for A = 1

where A = L/(m G).

Height: Z = H_OG * N_OG
Similarly N_OL, H_OL for liquid-film control.

References: Treybal; Geankoplis; McCabe & Smith.
"""

from __future__ import annotations

import math
from typing import List, Optional, Tuple

from scrubber_designer.domain.models.results import ColumnResults, StageProfile


def ntu_og_colburn(
    A: float,
    y_in: float,
    y_out: float,
    x_in: float,
    m: float,
) -> float:
    """Overall gas-phase number of transfer units (Colburn equation)."""
    y_star_in = m * x_in
    if y_out <= y_star_in + 1e-15:
        # Driving force zero/negative at lean end
        if y_out < y_star_in:
            raise ValueError(
                "y_out is below equilibrium with inlet liquid; infeasible"
            )
        # y_out ≈ y*
        return float("inf")
    num = y_in - y_star_in
    den = y_out - y_star_in
    ratio = num / den
    if abs(A - 1.0) < 1e-10:
        # Colburn A=1: N_OG = (y_in - y_out)/(y_out - m x_in)
        return (y_in - y_out) / (y_out - y_star_in)
    # N_OG = ln[(1-1/A)*((yin-mxin)/(yout-mxin)) + 1/A] / (1 - 1/A)
    inv_a = 1.0 / A
    arg = (1.0 - inv_a) * ratio + inv_a
    if arg <= 0:
        raise ValueError(
            f"NTU argument non-positive (A={A:.4g}, ratio={ratio:.4g}); check rates/targets"
        )
    return math.log(arg) / (1.0 - inv_a)


def ntu_ol_from_nog(N_OG: float, A: float) -> float:
    """N_OL = N_OG * A  (for linear dilute systems)."""
    return N_OG * A


def ntu_og_from_recovery(
    A: float,
    y_in: float,
    recovery: float,
    x_in: float,
    m: float,
) -> float:
    y_out = y_in * (1.0 - recovery)
    return ntu_og_colburn(A, y_in, y_out, x_in, m)


def y_out_from_ntu(
    A: float,
    N_OG: float,
    y_in: float,
    x_in: float,
    m: float,
) -> float:
    """Invert Colburn equation for y_out given N_OG."""
    y_star = m * x_in
    if abs(A - 1.0) < 1e-10:
        # N = (yin - yout)/(yout - ystar) => N(yout - ystar) = yin - yout
        # N yout + yout = yin + N ystar => yout = (yin + N ystar)/(N+1)
        return (y_in + N_OG * y_star) / (N_OG + 1.0)
    inv_a = 1.0 / A
    # exp(N*(1-1/A)) = (1-1/A)*ratio + 1/A
    exp_term = math.exp(N_OG * (1.0 - inv_a))
    # exp_term = (1-inv_a)*ratio + inv_a
    ratio = (exp_term - inv_a) / (1.0 - inv_a)
    # ratio = (yin - ystar)/(yout - ystar)
    if ratio <= 0:
        return y_star
    y_out = y_star + (y_in - y_star) / ratio
    return max(0.0, y_out)


def estimate_htu_og(
    G_molar_flux_kmol_m2_s: float,
    Kya: Optional[float] = None,
    htu_override_m: Optional[float] = None,
    packing_size_m: float = 0.025,
    default_htu_m: float = 0.6,
) -> float:
    """Estimate H_OG [m].

    If K_y a [kmol/(m³·s·Δy)] provided: H_OG = G / (K_y a)
    Else use override or rule-of-thumb from packing size.
    """
    if htu_override_m is not None and htu_override_m > 0:
        return htu_override_m
    if Kya is not None and Kya > 0 and G_molar_flux_kmol_m2_s > 0:
        return G_molar_flux_kmol_m2_s / Kya
    # Empirical rough estimate: HETP ~ 0.3–1 m; HTU similar order
    return max(default_htu_m, 10.0 * packing_size_m)


def ntu_htu_absorber(
    G: float,
    L: float,
    y_in: float,
    x_in: float,
    m: float,
    *,
    mode: str = "design",
    recovery_target: Optional[float] = None,
    y_out_target: Optional[float] = None,
    packing_height_m: Optional[float] = None,
    htu_og_m: Optional[float] = None,
    htu_ol_m: Optional[float] = None,
    diameter_m: Optional[float] = None,
    packing_size_m: float = 0.025,
) -> ColumnResults:
    """Packed absorber design (find Z) or rating (find recovery)."""
    res = ColumnResults(method="ntu_htu", mode=mode, success=True)
    res.m_equilibrium_slope = m
    res.gas_in_kmol_h = G
    res.liquid_in_kmol_h = L
    res.y_in = y_in
    res.x_in = x_in

    if G <= 0 or L <= 0 or m <= 0:
        res.success = False
        res.messages.append("G, L, m must be positive")
        return res

    A = L / (m * G)
    res.absorption_factor = A

    # Default HTU
    # Convert G to flux if diameter known
    G_flux = None
    if diameter_m and diameter_m > 0:
        area = math.pi * (diameter_m / 2.0) ** 2
        G_flux = (G / 3600.0) / area  # kmol/(m²·s)
    H_OG = estimate_htu_og(
        G_flux or 0.05,
        htu_override_m=htu_og_m,
        packing_size_m=packing_size_m,
    )
    res.htu_og_m = H_OG
    if htu_ol_m:
        res.htu_ol_m = htu_ol_m
    else:
        res.htu_ol_m = H_OG * A if A > 0 else H_OG

    try:
        if mode == "design":
            if recovery_target is not None and y_out_target is None:
                y_out_target = y_in * (1.0 - recovery_target)
            if y_out_target is None:
                res.success = False
                res.messages.append("Design requires recovery or y_out target")
                return res
            y_out = max(0.0, min(y_out_target, y_in))
            N_OG = ntu_og_colburn(A, y_in, y_out, x_in, m)
            Z = H_OG * N_OG
            res.ntu_og = N_OG
            res.ntu_ol = ntu_ol_from_nog(N_OG, A)
            res.packing_height_m = Z
            res.y_out = y_out
            res.recovery = (y_in - y_out) / y_in if y_in > 0 else 0.0
            x_out = x_in + (G / L) * (y_in - y_out)
            res.x_out = x_out
        else:
            if packing_height_m is None or packing_height_m <= 0:
                res.success = False
                res.messages.append("Rating requires packing_height_m > 0")
                return res
            N_OG = packing_height_m / H_OG
            res.ntu_og = N_OG
            res.ntu_ol = ntu_ol_from_nog(N_OG, A)
            res.packing_height_m = packing_height_m
            y_out = y_out_from_ntu(A, N_OG, y_in, x_in, m)
            res.y_out = y_out
            res.recovery = (y_in - y_out) / y_in if y_in > 0 else 0.0
            res.x_out = x_in + (G / L) * (y_in - y_out)

        res.gas_out_kmol_h = G
        res.liquid_out_kmol_h = L
        # Profile vs height
        n_pts = 40
        Z = res.packing_height_m or 0.0
        zs, ys, xs, yeqs = [], [], [], []
        for i in range(n_pts):
            z = Z * i / (n_pts - 1) if n_pts > 1 else 0
            # Approximate linear profiles for plotting
            frac = i / (n_pts - 1) if n_pts > 1 else 0
            # From bottom (rich) to top (lean): z=0 bottom
            y = res.y_in + (res.y_out - res.y_in) * frac
            x = res.x_out + (res.x_in - res.x_out) * frac
            zs.append(z)
            ys.append(y)
            xs.append(x)
            yeqs.append(m * x)
        res.profile = StageProfile(stage_or_z=zs, y=ys, x=xs, y_eq=yeqs)
        res.operating_line_x = [res.x_in, res.x_out]
        res.operating_line_y = [res.y_out, res.y_in]
        xmax = max(res.x_out, res.x_in, 1e-9) * 1.1
        res.equilibrium_line_x = [0.0, xmax]
        res.equilibrium_line_y = [0.0, m * xmax]
        # Equivalent stages ~ N_OG for rough metric
        res.n_stages = res.ntu_og
        res.messages.append(
            f"NTU/HTU absorber: N_OG={res.ntu_og:.3g}, H_OG={H_OG:.3g} m, "
            f"Z={res.packing_height_m:.3g} m, recovery={res.recovery:.4%}"
        )
        if A < 1:
            res.warnings.append("A < 1: large NTU may be required for high recovery")
    except Exception as exc:
        res.success = False
        res.messages.append(str(exc))
    return res


def ntu_htu_stripper(
    L: float,
    G: float,
    x_in: float,
    y_in: float,
    m: float,
    *,
    mode: str = "design",
    recovery_target: Optional[float] = None,
    x_out_target: Optional[float] = None,
    packing_height_m: Optional[float] = None,
    htu_ol_m: Optional[float] = None,
    htu_og_m: Optional[float] = None,
    packing_size_m: float = 0.025,
) -> ColumnResults:
    """Packed stripper using overall liquid transfer units.

    For stripper, N_OL analogous Colburn with S = mG/L:
    N_OL = ln[(1-S)(x_in - y_in/m)/(x_out - y_in/m) + S] / (1-S)  etc.
    We map to the absorber formula by swapping roles.
    """
    res = ColumnResults(method="ntu_htu", mode=mode, success=True)
    res.m_equilibrium_slope = m
    res.gas_in_kmol_h = G
    res.liquid_in_kmol_h = L
    res.x_in = x_in
    res.y_in = y_in

    if G <= 0 or L <= 0 or m <= 0:
        res.success = False
        res.messages.append("G, L, m must be positive")
        return res

    S = m * G / L
    res.stripping_factor = S
    H_OL = htu_ol_m if htu_ol_m and htu_ol_m > 0 else estimate_htu_og(
        0.05, htu_override_m=htu_og_m, packing_size_m=packing_size_m, default_htu_m=0.5
    )
    res.htu_ol_m = H_OL

    try:
        # Reuse absorber Colburn by mapping: treat X like Y with A→S
        # "y_in" for formula ← x_in, "y_out" ← x_out, "x_in" ← y_in/m, m_eff=1, A_eff=S
        # Actually standard stripper N_OL formula is identical in form with S and x.
        def ntu_ol(S_: float, x_in_: float, x_out_: float, y_in_: float, m_: float) -> float:
            x_star = y_in_ / m_
            if abs(S_ - 1.0) < 1e-10:
                return (x_in_ - x_out_) / (x_out_ - x_star)
            ratio = (x_in_ - x_star) / (x_out_ - x_star)
            inv = 1.0 / S_
            arg = (1.0 - inv) * ratio + inv
            if arg <= 0:
                raise ValueError("NTU_OL argument non-positive")
            return math.log(arg) / (1.0 - inv)

        if mode == "design":
            if recovery_target is not None and x_out_target is None:
                x_out_target = x_in * (1.0 - recovery_target)
            if x_out_target is None:
                res.success = False
                res.messages.append("Design requires recovery or x_out target")
                return res
            x_out = max(0.0, min(x_out_target, x_in))
            N_OL = ntu_ol(S, x_in, x_out, y_in, m)
            Z = H_OL * N_OL
            res.ntu_ol = N_OL
            res.ntu_og = N_OL / S if S > 0 else N_OL
            res.packing_height_m = Z
            res.x_out = x_out
            res.recovery = (x_in - x_out) / x_in if x_in > 0 else 0.0
            res.y_out = y_in + (L / G) * (x_in - x_out)
        else:
            if not packing_height_m or packing_height_m <= 0:
                res.success = False
                res.messages.append("Rating requires packing_height_m")
                return res
            N_OL = packing_height_m / H_OL
            res.ntu_ol = N_OL
            res.packing_height_m = packing_height_m
            # Invert for x_out (mirror of y_out_from_ntu)
            x_star = y_in / m
            if abs(S - 1.0) < 1e-10:
                x_out = (x_in + N_OL * x_star) / (N_OL + 1.0)
            else:
                inv = 1.0 / S
                exp_term = math.exp(N_OL * (1.0 - inv))
                ratio = (exp_term - inv) / (1.0 - inv)
                x_out = x_star + (x_in - x_star) / ratio
            res.x_out = max(0.0, x_out)
            res.recovery = (x_in - res.x_out) / x_in if x_in > 0 else 0.0
            res.y_out = y_in + (L / G) * (x_in - res.x_out)
            res.ntu_og = N_OL / S if S > 0 else N_OL

        res.gas_out_kmol_h = G
        res.liquid_out_kmol_h = L
        res.htu_og_m = H_OL / S if S > 0 else H_OL
        res.n_stages = res.ntu_ol
        res.operating_line_x = [res.x_in, res.x_out]
        res.operating_line_y = [res.y_out, res.y_in]
        res.messages.append(
            f"NTU/HTU stripper: N_OL={res.ntu_ol:.3g}, Z={res.packing_height_m:.3g} m, "
            f"recovery={res.recovery:.4%}"
        )
    except Exception as exc:
        res.success = False
        res.messages.append(str(exc))
    return res
