"""Stage-by-stage material balance solvers for higher concentrations.

When constant molar overflow / dilute assumptions fail, solve each equilibrium
stage with total material balances on the key solute and inert carriers.

Assumptions
-----------
- Equilibrium stages (ideal): y_i = K(T,P,x) * x_i  for the key solute
- Inert gas carrier does not absorb (or solvent is non-volatile)
- Optional temperature profile (isothermal default)
- For moderately concentrated systems, total flows vary stage-to-stage

Method
------
Absorber numbered from top (stage 1) to bottom (stage N):
  Gas enters bottom at stage N as stream G_{N+1}, y_{N+1}
  Liquid enters top as L_0, x_0
  At stage n: L_{n-1}, x_{n-1} and G_{n+1}, y_{n+1} → L_n, x_n, G_n, y_n
  with y_n = m_n * x_n (or full K)

Uses successive substitution / nested Newton for robustness.
"""

from __future__ import annotations

import math
from typing import Callable, List, Optional, Tuple

from scrubber_designer.domain.models.results import ColumnResults, StageProfile


def _solve_stage_absorber(
    L_prev: float,
    x_prev: float,
    G_next: float,
    y_next: float,
    m: float,
    inert_G: float,
    inert_L: float,
) -> Tuple[float, float, float, float]:
    """Solve one absorber stage for (L_out, x_out, G_out, y_out).

    Solute MB: L_prev*x_prev + G_next*y_next = L_out*x_out + G_out*y_out
    Inerts: G_out ≈ inert_G / (1 - y_out); L_out ≈ inert_L / (1 - x_out)
    Equilibrium: y_out = m * x_out
    """
    # Unknown x_out; y_out = m x_out
    # L_out = inert_L / (1 - x_out); G_out = inert_G / (1 - y_out)
    def residual(x: float) -> float:
        x = min(max(x, 0.0), 0.999)
        y = min(m * x, 0.999)
        L_out = inert_L / max(1.0 - x, 1e-12)
        G_out = inert_G / max(1.0 - y, 1e-12)
        lhs = L_prev * x_prev + G_next * y_next
        rhs = L_out * x + G_out * y
        return lhs - rhs

    # Bracket and bisection
    lo, hi = 0.0, 0.95
    # Expand hi if needed
    r_lo = residual(lo)
    # Target x roughly between
    for hi_try in [0.5, 0.8, 0.9, 0.95, 0.99]:
        if residual(lo) * residual(hi_try) <= 0:
            hi = hi_try
            break
    else:
        # Fallback dilute estimate
        y_out_d = y_next  # will iterate
        x = x_prev
        for _ in range(40):
            y = min(m * x, 0.999)
            L_out = inert_L / max(1.0 - x, 1e-12)
            G_out = inert_G / max(1.0 - y, 1e-12)
            # From MB: x = (L_prev*x_prev + G_next*y_next - G_out*y) / L_out
            x_new = (L_prev * x_prev + G_next * y_next - G_out * y) / max(L_out, 1e-12)
            x_new = min(max(x_new, 0.0), 0.999)
            if abs(x_new - x) < 1e-12:
                x = x_new
                break
            x = 0.5 * x + 0.5 * x_new
        y = min(m * x, 0.999)
        return inert_L / max(1 - x, 1e-12), x, inert_G / max(1 - y, 1e-12), y

    for _ in range(80):
        mid = 0.5 * (lo + hi)
        rm = residual(mid)
        if abs(rm) < 1e-12 or (hi - lo) < 1e-14:
            x = mid
            break
        if residual(lo) * rm <= 0:
            hi = mid
        else:
            lo = mid
    else:
        x = 0.5 * (lo + hi)

    y = min(m * x, 0.999)
    L_out = inert_L / max(1.0 - x, 1e-12)
    G_out = inert_G / max(1.0 - y, 1e-12)
    return L_out, x, G_out, y


def stage_by_stage_absorber(
    G_in: float,
    L_in: float,
    y_in: float,
    x_in: float,
    m: float,
    N: int,
    m_func: Optional[Callable[[float], float]] = None,
) -> ColumnResults:
    """Equilibrium-stage absorber with variable total flows.

    Parameters
    ----------
    G_in, L_in : total molar flows in [kmol/h]
    y_in, x_in : mole fractions of key
    m : constant K = y/x if m_func is None
    N : number of equilibrium stages
    m_func : optional m(x) for composition-dependent equilibrium
    """
    res = ColumnResults(method="stage_by_stage", mode="rating", success=True)
    res.m_equilibrium_slope = m
    res.gas_in_kmol_h = G_in
    res.liquid_in_kmol_h = L_in
    res.y_in = y_in
    res.x_in = x_in
    res.n_stages = float(N)
    res.n_stages_actual = N

    if N < 1:
        res.success = False
        res.messages.append("N must be >= 1")
        return res
    if G_in <= 0 or L_in <= 0:
        res.success = False
        res.messages.append("Flows must be positive")
        return res

    inert_G = G_in * (1.0 - y_in)
    inert_L = L_in * (1.0 - x_in)

    # Iterate bottom-up / top-down until convergence of intermediate streams
    # Unknown: gas composition leaving each stage. Start with linear guess.
    y = [0.0] * (N + 2)  # y[N+1] = y_in; y[1] = y_out
    x = [0.0] * (N + 1)  # x[0] = x_in; x[N] = x_out
    G = [0.0] * (N + 2)
    L = [0.0] * (N + 1)
    y[N + 1] = y_in
    G[N + 1] = G_in
    x[0] = x_in
    L[0] = L_in

    # Initial guess: linear y profile
    y_out_guess = y_in * 0.1
    for n in range(1, N + 1):
        frac = n / (N + 1)
        y[n] = y_out_guess + (y_in - y_out_guess) * frac

    for iteration in range(200):
        max_dy = 0.0
        # Top to bottom
        L_prev, x_prev = L_in, x_in
        for n in range(1, N + 1):
            y_next = y[n + 1] if n < N else y_in
            G_next = inert_G / max(1.0 - y_next, 1e-12)
            m_n = m_func(x_prev) if m_func else m
            L_out, x_out, G_out, y_out = _solve_stage_absorber(
                L_prev, x_prev, G_next, y_next, m_n, inert_G, inert_L
            )
            max_dy = max(max_dy, abs(y_out - y[n]))
            y[n] = 0.5 * y[n] + 0.5 * y_out  # damping
            x[n] = x_out
            L[n] = L_out
            G[n] = G_out
            L_prev, x_prev = L_out, x_out

        if max_dy < 1e-10:
            break
    else:
        res.warnings.append("Stage-by-stage absorber did not fully converge")

    y_out = y[1]
    x_out = x[N]
    L_out = L[N]
    G_out = G[1]
    rec = (G_in * y_in - G_out * y_out) / (G_in * y_in) if G_in * y_in > 0 else 0.0

    res.y_out = y_out
    res.x_out = x_out
    res.gas_out_kmol_h = G_out
    res.liquid_out_kmol_h = L_out
    res.recovery = max(0.0, min(1.0, rec))
    res.absorption_factor = (L_in / (m * G_in)) if m * G_in > 0 else None

    res.profile = StageProfile(
        stage_or_z=[float(i) for i in range(N + 1)],
        y=[y[1]] + [y[i] for i in range(1, N + 1)],
        x=[x[0]] + [x[i] for i in range(1, N + 1)],
        y_eq=[(m_func(x[i]) if m_func else m) * x[i] for i in range(0, N + 1)],
        temperature_k=[],
    )
    # Operating line endpoints
    res.operating_line_x = [x_in, x_out]
    res.operating_line_y = [y_out, y_in]
    res.equilibrium_line_x = [0, max(x_out, x_in) * 1.1 + 1e-6]
    res.equilibrium_line_y = [0, m * res.equilibrium_line_x[1]]
    res.messages.append(
        f"Stage-by-stage absorber: N={N}, recovery={res.recovery:.4%}, y_out={y_out:.4g}"
    )
    return res


def stage_by_stage_stripper(
    L_in: float,
    G_in: float,
    x_in: float,
    y_in: float,
    m: float,
    N: int,
    m_func: Optional[Callable[[float], float]] = None,
) -> ColumnResults:
    """Equilibrium-stage stripper with variable total flows."""
    res = ColumnResults(method="stage_by_stage", mode="rating", success=True)
    res.m_equilibrium_slope = m
    res.gas_in_kmol_h = G_in
    res.liquid_in_kmol_h = L_in
    res.x_in = x_in
    res.y_in = y_in
    res.n_stages = float(N)
    res.n_stages_actual = N

    if N < 1 or L_in <= 0 or G_in <= 0:
        res.success = False
        res.messages.append("N>=1 and positive flows required")
        return res

    inert_L = L_in * (1.0 - x_in)
    inert_G = G_in * (1.0 - y_in)

    # Stages from top (liquid in) to bottom
    # Stripper: liquid enters top, stripping gas enters bottom
    x = [0.0] * (N + 1)
    y = [0.0] * (N + 2)
    x[0] = x_in
    y[N + 1] = y_in  # gas entering bottom

    # Initial linear guess
    for n in range(1, N + 1):
        x[n] = x_in * (1.0 - n / (N + 1))

    for iteration in range(200):
        max_dx = 0.0
        L_prev, x_prev = L_in, x_in
        for n in range(1, N + 1):
            y_next = y[n + 1] if n < N else y_in
            G_next = inert_G / max(1.0 - y_next, 1e-12)
            m_n = m_func(x_prev) if m_func else m
            # Same stage equations as absorber (countercurrent)
            L_out, x_out, G_out, y_out = _solve_stage_absorber(
                L_prev, x_prev, G_next, y_next, m_n, inert_G, inert_L
            )
            max_dx = max(max_dx, abs(x_out - x[n]))
            x[n] = 0.5 * x[n] + 0.5 * x_out
            y[n] = y_out
            L_prev, x_prev = L_out, x_out
        if max_dx < 1e-10:
            break
    else:
        res.warnings.append("Stage-by-stage stripper did not fully converge")

    x_out = x[N]
    y_out = y[1]
    G_out = inert_G / max(1.0 - y_out, 1e-12)
    L_out = inert_L / max(1.0 - x_out, 1e-12)
    rec = (L_in * x_in - L_out * x_out) / (L_in * x_in) if L_in * x_in > 0 else 0.0

    res.x_out = x_out
    res.y_out = y_out
    res.gas_out_kmol_h = G_out
    res.liquid_out_kmol_h = L_out
    res.recovery = max(0.0, min(1.0, rec))
    res.stripping_factor = (m * G_in / L_in) if L_in > 0 else None
    res.profile = StageProfile(
        stage_or_z=[float(i) for i in range(N + 1)],
        y=[y[1]] + [y[i] for i in range(1, N + 1)],
        x=[x[0]] + [x[i] for i in range(1, N + 1)],
        y_eq=[(m_func(x[i]) if m_func else m) * x[i] for i in range(0, N + 1)],
        temperature_k=[],
    )
    res.operating_line_x = [x_in, x_out]
    res.operating_line_y = [y_out, y_in]
    res.equilibrium_line_x = [0, max(x_in, 1e-6) * 1.05]
    res.equilibrium_line_y = [0, m * res.equilibrium_line_x[1]]
    res.messages.append(
        f"Stage-by-stage stripper: N={N}, recovery={res.recovery:.4%}, x_out={x_out:.4g}"
    )
    return res
