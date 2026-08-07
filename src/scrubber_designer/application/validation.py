"""Input validation with engineering error messages."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

from scrubber_designer.domain.models.column import Absorber, Stripper, ColumnMode
from scrubber_designer.domain.models.cascade import AbsorberStripperCascade


@dataclass
class ValidationIssue:
    severity: str  # error | warning
    field: str
    message: str


@dataclass
class ValidationResult:
    issues: List[ValidationIssue] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not any(i.severity == "error" for i in self.issues)

    def errors(self) -> List[ValidationIssue]:
        return [i for i in self.issues if i.severity == "error"]

    def warnings(self) -> List[ValidationIssue]:
        return [i for i in self.issues if i.severity == "warning"]

    def summary(self) -> str:
        if self.ok and not self.issues:
            return "Validation passed."
        lines = []
        for i in self.issues:
            lines.append(f"[{i.severity.upper()}] {i.field}: {i.message}")
        return "\n".join(lines)


def validate_absorber(a: Absorber) -> ValidationResult:
    r = ValidationResult()
    if a.gas_in.total_flow_kmol_h <= 0:
        r.issues.append(
            ValidationIssue("error", "gas_in.flow", "Gas molar flow must be positive.")
        )
    y = a.gas_in.mole_fraction(a.solute_id)
    if y <= 0:
        r.issues.append(
            ValidationIssue(
                "error",
                "gas_in.composition",
                f"Inlet gas must contain solute '{a.solute_id}' with y > 0.",
            )
        )
    if y >= 0.5:
        r.issues.append(
            ValidationIssue(
                "warning",
                "gas_in.composition",
                f"Solute mole fraction {y:.2%} is high; prefer stage-by-stage over dilute Kremser.",
            )
        )
    if a.temperature_k < 200 or a.temperature_k > 600:
        r.issues.append(
            ValidationIssue(
                "error",
                "temperature",
                f"Temperature {a.temperature_k:.1f} K outside reasonable range (200–600 K).",
            )
        )
    if a.pressure_pa <= 0:
        r.issues.append(ValidationIssue("error", "pressure", "Pressure must be positive."))
    if a.mode == ColumnMode.DESIGN:
        if a.recovery_target is None and a.outlet_mole_fraction_target is None:
            r.issues.append(
                ValidationIssue(
                    "error",
                    "targets",
                    "Design mode requires recovery_target or outlet mole fraction target.",
                )
            )
        if a.recovery_target is not None and not (0 < a.recovery_target < 1):
            r.issues.append(
                ValidationIssue(
                    "error",
                    "recovery_target",
                    "Recovery target must be between 0 and 1 (exclusive of endpoints for design).",
                )
            )
        if a.recovery_target is not None and a.recovery_target > 0.999:
            r.issues.append(
                ValidationIssue(
                    "warning",
                    "recovery_target",
                    "Very high recovery (>99.9%) may require large A and many stages.",
                )
            )
    else:
        if a.n_stages is None and a.packing_height_m is None:
            r.issues.append(
                ValidationIssue(
                    "error",
                    "equipment",
                    "Rating mode requires n_stages or packing_height_m.",
                )
            )
        if (a.liquid_rate_kmol_h is None or a.liquid_rate_kmol_h <= 0) and a.liquid_in.total_flow_kmol_h <= 0:
            r.issues.append(
                ValidationIssue(
                    "error",
                    "liquid_rate",
                    "Rating mode requires a positive liquid rate.",
                )
            )
    if a.solvent_factor < 1.0:
        r.issues.append(
            ValidationIssue(
                "warning",
                "solvent_factor",
                "Solvent factor L/Lmin < 1 is below minimum for infinite-stage design.",
            )
        )
    if a.tray_efficiency <= 0 or a.tray_efficiency > 1:
        r.issues.append(
            ValidationIssue(
                "error",
                "tray_efficiency",
                "Tray efficiency must be in (0, 1].",
            )
        )
    return r


def validate_stripper(s: Stripper) -> ValidationResult:
    r = ValidationResult()
    if s.liquid_in.total_flow_kmol_h <= 0:
        r.issues.append(
            ValidationIssue("error", "liquid_in.flow", "Liquid molar flow must be positive.")
        )
    x = s.liquid_in.mole_fraction(s.solute_id)
    if x <= 0:
        r.issues.append(
            ValidationIssue(
                "error",
                "liquid_in.composition",
                f"Rich liquid must contain solute '{s.solute_id}'.",
            )
        )
    if s.temperature_k < 250 or s.temperature_k > 550:
        r.issues.append(
            ValidationIssue(
                "warning",
                "temperature",
                f"Stripper temperature {s.temperature_k:.1f} K is unusual.",
            )
        )
    if s.mode == ColumnMode.DESIGN:
        if s.recovery_target is None and s.outlet_loading_target is None:
            r.issues.append(
                ValidationIssue(
                    "error",
                    "targets",
                    "Design mode requires recovery or outlet loading target.",
                )
            )
    else:
        if s.n_stages is None and s.packing_height_m is None:
            r.issues.append(
                ValidationIssue(
                    "error",
                    "equipment",
                    "Rating mode requires n_stages or packing height.",
                )
            )
    return r


def validate_cascade(c: AbsorberStripperCascade) -> ValidationResult:
    r = ValidationResult()
    r.issues.extend(validate_absorber(c.absorber).issues)
    # Stripper liquid is set by solver — only soft checks
    if c.lean_loading is not None and c.rich_loading_max is not None:
        if c.rich_loading_max <= c.lean_loading:
            r.issues.append(
                ValidationIssue(
                    "error",
                    "loadings",
                    "rich_loading_max must be greater than lean_loading.",
                )
            )
    if c.lean_loading is not None and c.lean_loading < 0:
        r.issues.append(
            ValidationIssue("error", "lean_loading", "Lean loading must be ≥ 0.")
        )
    return r
