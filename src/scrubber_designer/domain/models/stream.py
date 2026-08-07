"""Process stream definition."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class CompositionBasis(str, Enum):
    MOLE_FRACTION = "mole_fraction"
    MOLE_PERCENT = "mole_percent"
    MASS_FRACTION = "mass_fraction"


@dataclass
class Stream:
    """Material stream for absorber/stripper feeds and products.

    Flow rates default to kmol/h (molar) or kg/h (mass). Compositions are
    stored as mole fractions of the solute/key components; inert carrier
    makes up the balance when ``normalize`` is used.
    """

    name: str = "stream"
    temperature_k: float = 298.15
    pressure_pa: float = 101325.0
    # Total molar flow [kmol/h] — preferred basis for stage calculations
    total_flow_kmol_h: float = 100.0
    # Mole fractions by component id (should sum ~1)
    mole_fractions: Dict[str, float] = field(default_factory=dict)
    # Optional mass flow if user prefers mass basis
    total_flow_kg_h: Optional[float] = None
    # Phase hint
    phase: str = "vapor"  # vapor | liquid
    # Carrier / solvent component ids (for dilute bookkeeping)
    carrier_ids: List[str] = field(default_factory=list)
    notes: str = ""

    def mole_fraction(self, component_id: str, default: float = 0.0) -> float:
        return float(self.mole_fractions.get(component_id, default))

    def key_mole_fraction(self, key: str) -> float:
        return self.mole_fraction(key)

    def inert_flow_kmol_h(self, key: str) -> float:
        """Carrier molar flow excluding the key solute."""
        y = self.mole_fraction(key)
        y = min(max(y, 0.0), 0.999999)
        return self.total_flow_kmol_h * (1.0 - y)

    def solute_flow_kmol_h(self, key: str) -> float:
        return self.total_flow_kmol_h * self.mole_fraction(key)

    def normalize(self) -> "Stream":
        s = sum(self.mole_fractions.values())
        if s <= 0:
            return self
        self.mole_fractions = {k: v / s for k, v in self.mole_fractions.items()}
        return self

    def copy(self, **kwargs: Any) -> "Stream":
        data = {
            "name": self.name,
            "temperature_k": self.temperature_k,
            "pressure_pa": self.pressure_pa,
            "total_flow_kmol_h": self.total_flow_kmol_h,
            "mole_fractions": dict(self.mole_fractions),
            "total_flow_kg_h": self.total_flow_kg_h,
            "phase": self.phase,
            "carrier_ids": list(self.carrier_ids),
            "notes": self.notes,
        }
        data.update(kwargs)
        return Stream(**data)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "temperature_k": self.temperature_k,
            "pressure_pa": self.pressure_pa,
            "total_flow_kmol_h": self.total_flow_kmol_h,
            "mole_fractions": dict(self.mole_fractions),
            "total_flow_kg_h": self.total_flow_kg_h,
            "phase": self.phase,
            "carrier_ids": list(self.carrier_ids),
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Stream":
        return cls(
            name=d.get("name", "stream"),
            temperature_k=float(d.get("temperature_k", 298.15)),
            pressure_pa=float(d.get("pressure_pa", 101325.0)),
            total_flow_kmol_h=float(d.get("total_flow_kmol_h", 100.0)),
            mole_fractions=dict(d.get("mole_fractions", {})),
            total_flow_kg_h=d.get("total_flow_kg_h"),
            phase=d.get("phase", "vapor"),
            carrier_ids=list(d.get("carrier_ids", [])),
            notes=d.get("notes", ""),
        )
