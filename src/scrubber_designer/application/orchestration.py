"""Calculation orchestration service."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from scrubber_designer.application.validation import (
    validate_absorber,
    validate_cascade,
    validate_stripper,
    ValidationResult,
)
from scrubber_designer.data.component_library import default_property_package
from scrubber_designer.data.presets.loader import load_preset, list_presets
from scrubber_designer.domain.calculations.cascade_solver import solve_cascade
from scrubber_designer.domain.calculations.column_solver import solve_absorber, solve_stripper
from scrubber_designer.domain.models.cascade import AbsorberStripperCascade
from scrubber_designer.domain.models.column import Absorber, Stripper
from scrubber_designer.domain.models.results import CascadeResults, ColumnResults
from scrubber_designer.domain.thermo.property_package import PropertyPackage


class CalculationService:
    """Application facade over the pure domain engine."""

    def __init__(self, property_package: Optional[PropertyPackage] = None) -> None:
        self.package = property_package or default_property_package()
        self._thermo = self.package.build_model()

    def reload_thermo(self) -> None:
        self._thermo = self.package.build_model()

    def set_package(self, package: PropertyPackage) -> None:
        self.package = package
        self.reload_thermo()

    def run_absorber(self, absorber: Absorber) -> Tuple[ValidationResult, ColumnResults]:
        v = validate_absorber(absorber)
        if not v.ok:
            res = ColumnResults(success=False, messages=[i.message for i in v.errors()])
            return v, res
        res = solve_absorber(absorber, self._thermo, self.package.library)
        for w in v.warnings():
            res.warnings.append(w.message)
        return v, res

    def run_stripper(self, stripper: Stripper) -> Tuple[ValidationResult, ColumnResults]:
        v = validate_stripper(stripper)
        if not v.ok:
            res = ColumnResults(success=False, messages=[i.message for i in v.errors()])
            return v, res
        res = solve_stripper(stripper, self._thermo, self.package.library)
        for w in v.warnings():
            res.warnings.append(w.message)
        return v, res

    def run_cascade(
        self, cascade: AbsorberStripperCascade
    ) -> Tuple[ValidationResult, CascadeResults]:
        v = validate_cascade(cascade)
        if not v.ok:
            res = CascadeResults(success=False, messages=[i.message for i in v.errors()])
            return v, res
        res = solve_cascade(cascade, self._thermo, self.package.library)
        for w in v.warnings():
            res.warnings.append(w.message)
        return v, res

    def load_preset_as_objects(self, preset_id: str) -> Dict[str, Any]:
        """Return domain objects constructed from a preset."""
        data = load_preset(preset_id)
        result: Dict[str, Any] = {
            "meta": {
                "id": data.get("id"),
                "name": data.get("name"),
                "description": data.get("description"),
                "assumptions": data.get("assumptions", []),
                "correlations": data.get("correlations", []),
                "operating_ranges": data.get("operating_ranges", {}),
                "references": data.get("references", []),
                "system_type": data.get("system_type"),
            }
        }
        if data.get("property_package"):
            mt = data["property_package"].get("model_type", "henry")
            self.set_package(default_property_package(model_type=mt, name=f"preset:{preset_id}"))
        if "cascade" in data:
            result["cascade"] = AbsorberStripperCascade.from_dict(data["cascade"])
        if "absorber" in data:
            result["absorber"] = Absorber.from_dict(data["absorber"])
        if "stripper" in data:
            result["stripper"] = Stripper.from_dict(data["stripper"])
        return result

    @staticmethod
    def list_presets() -> List[Dict[str, str]]:
        return list_presets()
