"""Export results to CSV, Excel, and text reports."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from scrubber_designer.domain.models.results import CascadeResults, ColumnResults


def _flatten_column(prefix: str, r: ColumnResults) -> Dict[str, Any]:
    d = {
        f"{prefix}success": r.success,
        f"{prefix}method": r.method,
        f"{prefix}mode": r.mode,
        f"{prefix}recovery": r.recovery,
        f"{prefix}n_stages": r.n_stages,
        f"{prefix}A": r.absorption_factor,
        f"{prefix}S": r.stripping_factor,
        f"{prefix}m": r.m_equilibrium_slope,
        f"{prefix}y_in": r.y_in,
        f"{prefix}y_out": r.y_out,
        f"{prefix}x_in": r.x_in,
        f"{prefix}x_out": r.x_out,
        f"{prefix}L_kmol_h": r.liquid_in_kmol_h,
        f"{prefix}G_kmol_h": r.gas_in_kmol_h,
        f"{prefix}L_min": r.l_min_kmol_h,
        f"{prefix}V_min": r.v_min_kmol_h,
        f"{prefix}NTU_OG": r.ntu_og,
        f"{prefix}HTU_OG_m": r.htu_og_m,
        f"{prefix}packing_height_m": r.packing_height_m,
        f"{prefix}Q_abs_W": r.heat_of_absorption_w,
        f"{prefix}Q_reb_W": r.reboiler_duty_w,
    }
    if r.hydraulics:
        d[f"{prefix}diameter_m"] = r.hydraulics.diameter_m
        d[f"{prefix}dP_Pa_per_m"] = r.hydraulics.pressure_drop_pa_per_m
    return d


def results_to_rows(
    results: Union[ColumnResults, CascadeResults],
) -> List[Dict[str, Any]]:
    if isinstance(results, CascadeResults):
        row = {
            "type": "cascade",
            "success": results.success,
            "solvent_circulation_kmol_h": results.solvent_circulation_kmol_h,
            "lean_loading": results.lean_loading,
            "rich_loading": results.rich_loading,
            "overall_recovery": results.overall_solute_recovery,
            "Q_abs_W": results.heat_of_absorption_w,
            "Q_reb_W": results.reboiler_duty_w,
            "Q_cooler_W": results.lean_cooler_duty_w,
        }
        row.update(_flatten_column("abs_", results.absorber))
        row.update(_flatten_column("str_", results.stripper))
        return [row]
    row = {"type": "column"}
    row.update(_flatten_column("", results))
    return [row]


def export_csv(results: Union[ColumnResults, CascadeResults], path: str | Path) -> None:
    rows = results_to_rows(results)
    path = Path(path)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    # Also write profile if available
    col = results.absorber if isinstance(results, CascadeResults) else results
    if col.profile and col.profile.stage_or_z:
        prof_path = path.with_name(path.stem + "_profile.csv")
        with open(prof_path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["stage_or_z", "y", "x", "y_eq"])
            for i, z in enumerate(col.profile.stage_or_z):
                y = col.profile.y[i] if i < len(col.profile.y) else ""
                x = col.profile.x[i] if i < len(col.profile.x) else ""
                ye = col.profile.y_eq[i] if i < len(col.profile.y_eq) else ""
                w.writerow([z, y, x, ye])


def export_excel(results: Union[ColumnResults, CascadeResults], path: str | Path) -> None:
    try:
        from openpyxl import Workbook
    except ImportError as e:
        raise ImportError("openpyxl is required for Excel export") from e

    wb = Workbook()
    ws = wb.active
    ws.title = "Summary"
    rows = results_to_rows(results)
    headers = list(rows[0].keys())
    ws.append(headers)
    for row in rows:
        ws.append([row.get(h) for h in headers])

    col = results.absorber if isinstance(results, CascadeResults) else results
    if col.profile and col.profile.stage_or_z:
        wp = wb.create_sheet("Profile")
        wp.append(["stage_or_z", "y", "x", "y_eq"])
        for i, z in enumerate(col.profile.stage_or_z):
            y = col.profile.y[i] if i < len(col.profile.y) else None
            x = col.profile.x[i] if i < len(col.profile.x) else None
            ye = col.profile.y_eq[i] if i < len(col.profile.y_eq) else None
            wp.append([z, y, x, ye])

    if col.operating_line_x:
        wo = wb.create_sheet("OperatingLine")
        wo.append(["x", "y_operating", "x_eq", "y_eq"])
        for i, x in enumerate(col.operating_line_x):
            y = col.operating_line_y[i] if i < len(col.operating_line_y) else None
            xe = col.equilibrium_line_x[i] if i < len(col.equilibrium_line_x) else None
            ye = col.equilibrium_line_y[i] if i < len(col.equilibrium_line_y) else None
            wo.append([x, y, xe, ye])

    wb.save(path)


def format_report(
    results: Union[ColumnResults, CascadeResults],
    title: str = "Scrubber Designer Report",
    meta: Optional[Dict[str, Any]] = None,
) -> str:
    lines = [
        "=" * 72,
        title,
        "=" * 72,
    ]
    if meta:
        for k, v in meta.items():
            lines.append(f"{k}: {v}")
        lines.append("-" * 72)

    if isinstance(results, CascadeResults):
        lines.append("SYSTEM: Absorber–Stripper Cascade")
        lines.append(f"Success: {results.success}")
        lines.append(f"Solvent circulation: {results.solvent_circulation_kmol_h:.4g} kmol/h")
        lines.append(f"Lean loading: {results.lean_loading:.4g}")
        lines.append(f"Rich loading: {results.rich_loading:.4g}")
        lines.append(f"Overall solute recovery: {results.overall_solute_recovery:.4%}")
        lines.append(f"Heat of absorption: {results.heat_of_absorption_w/1e3:.4g} kW")
        lines.append(f"Reboiler duty: {results.reboiler_duty_w/1e3:.4g} kW")
        lines.append(f"Lean cooler duty: {results.lean_cooler_duty_w/1e3:.4g} kW")
        lines.append("")
        lines.append("--- Absorber ---")
        lines.append(_column_text(results.absorber))
        lines.append("")
        lines.append("--- Stripper ---")
        lines.append(_column_text(results.stripper))
    else:
        lines.append("SYSTEM: Single Column")
        lines.append(_column_text(results))

    if results.messages:
        lines.append("")
        lines.append("Messages:")
        for m in results.messages:
            lines.append(f"  • {m}")
    warnings = results.warnings if hasattr(results, "warnings") else []
    if warnings:
        lines.append("Warnings:")
        for w in warnings:
            lines.append(f"  ⚠ {w}")
    lines.append("=" * 72)
    return "\n".join(lines)


def _column_text(r: ColumnResults) -> str:
    lines = [
        f"  Method: {r.method}  Mode: {r.mode}  Success: {r.success}",
        f"  Recovery: {r.recovery:.4%}",
        f"  Stages (ideal): {r.n_stages}",
        f"  m (eq. slope): {r.m_equilibrium_slope:.6g}",
        f"  A: {r.absorption_factor}   S: {r.stripping_factor}",
        f"  y_in → y_out: {r.y_in:.6g} → {r.y_out:.6g}",
        f"  x_in → x_out: {r.x_in:.6g} → {r.x_out:.6g}",
        f"  L: {r.liquid_in_kmol_h:.4g} kmol/h   G: {r.gas_in_kmol_h:.4g} kmol/h",
    ]
    if r.l_min_kmol_h is not None:
        lines.append(f"  L_min: {r.l_min_kmol_h:.4g} kmol/h")
    if r.ntu_og is not None:
        lines.append(
            f"  N_OG: {r.ntu_og:.4g}  H_OG: {r.htu_og_m} m  Z: {r.packing_height_m} m"
        )
    if r.hydraulics:
        h = r.hydraulics
        lines.append(
            f"  Diameter: {h.diameter_m:.3g} m  Flood: {h.flood_fraction:.1%}  "
            f"ΔP: {h.pressure_drop_pa_per_m:.3g} Pa/m"
        )
    return "\n".join(lines)


def export_report(
    results: Union[ColumnResults, CascadeResults],
    path: str | Path,
    title: str = "Scrubber Designer Report",
    meta: Optional[Dict[str, Any]] = None,
) -> None:
    text = format_report(results, title=title, meta=meta)
    Path(path).write_text(text, encoding="utf-8")
