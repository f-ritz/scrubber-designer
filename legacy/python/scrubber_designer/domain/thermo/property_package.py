"""Property package: selects and configures a thermo model for a project."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Optional, Tuple

from scrubber_designer.domain.models.component import ComponentLibrary
from scrubber_designer.domain.thermo.activity import BinaryParams, NRTLModel, WilsonModel
from scrubber_designer.domain.thermo.base import ThermoModel
from scrubber_designer.domain.thermo.henrys_law import HenrysLawModel
from scrubber_designer.domain.thermo.raoult import RaoultAntoineModel


MODEL_HENRY = "henry"
MODEL_RAOULT = "raoult_antoine"
MODEL_WILSON = "wilson"
MODEL_NRTL = "nrtl"


@dataclass
class PropertyPackage:
    """Bundles component library + active equilibrium model + interaction data."""

    name: str = "default"
    model_type: str = MODEL_HENRY
    library: ComponentLibrary = field(default_factory=ComponentLibrary)
    # Henry overrides: "SOLUTE|SOLVENT" -> params dict
    henry_overrides: Dict[str, Dict[str, float]] = field(default_factory=dict)
    # Binary params keyed "I|J"
    binary_params: Dict[str, Dict[str, float]] = field(default_factory=dict)
    notes: str = ""

    def _parse_binaries(self) -> Dict[Tuple[str, str], BinaryParams]:
        out: Dict[Tuple[str, str], BinaryParams] = {}
        for key, d in self.binary_params.items():
            parts = key.replace(",", "|").split("|")
            if len(parts) != 2:
                continue
            i, j = parts[0].strip().upper(), parts[1].strip().upper()
            out[(i, j)] = BinaryParams(
                wilson_a_ij=float(d.get("wilson_a_ij", 0.0)),
                wilson_a_ji=float(d.get("wilson_a_ji", 0.0)),
                v_i=float(d.get("v_i", 0.1)),
                v_j=float(d.get("v_j", 0.1)),
                nrtl_a_ij=float(d.get("nrtl_a_ij", 0.0)),
                nrtl_a_ji=float(d.get("nrtl_a_ji", 0.0)),
                nrtl_b_ij=float(d.get("nrtl_b_ij", 0.0)),
                nrtl_b_ji=float(d.get("nrtl_b_ji", 0.0)),
                alpha=float(d.get("alpha", 0.3)),
            )
        return out

    def _parse_henry_overrides(
        self,
    ) -> Dict[Tuple[str, str], Dict[str, float]]:
        out: Dict[Tuple[str, str], Dict[str, float]] = {}
        for key, d in self.henry_overrides.items():
            parts = key.replace(",", "|").split("|")
            if len(parts) != 2:
                continue
            i, j = parts[0].strip().upper(), parts[1].strip().upper()
            out[(i, j)] = {k: float(v) for k, v in d.items() if v is not None}
        return out

    def build_model(self) -> ThermoModel:
        mt = self.model_type.lower()
        if mt in (MODEL_HENRY, "henrys", "henrys_law"):
            return HenrysLawModel(self.library, self._parse_henry_overrides())
        if mt in (MODEL_RAOULT, "raoult", "ideal"):
            return RaoultAntoineModel(self.library)
        if mt == MODEL_WILSON:
            return WilsonModel(self.library, self._parse_binaries())
        if mt == MODEL_NRTL:
            return NRTLModel(self.library, self._parse_binaries())
        raise ValueError(f"Unknown thermo model type '{self.model_type}'")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "model_type": self.model_type,
            "library": self.library.to_dict(),
            "henry_overrides": self.henry_overrides,
            "binary_params": self.binary_params,
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "PropertyPackage":
        lib = ComponentLibrary.from_dict(d["library"]) if "library" in d else ComponentLibrary()
        return cls(
            name=d.get("name", "default"),
            model_type=d.get("model_type", MODEL_HENRY),
            library=lib,
            henry_overrides=dict(d.get("henry_overrides", {})),
            binary_params=dict(d.get("binary_params", {})),
            notes=d.get("notes", ""),
        )
