"""Combined absorber–stripper cascade specification."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Optional

from scrubber_designer.domain.models.column import Absorber, Stripper, ColumnMode
from scrubber_designer.domain.models.stream import Stream


@dataclass
class AbsorberStripperCascade:
    """Integrated acid-gas removal train: absorber + lean-solvent regenerator.

    Solves circulation rate, rich/lean loadings, and basic energy balances
    (heat of absorption, reboiler duty estimate).
    """

    name: str = "Absorber-Stripper Cascade"
    mode: ColumnMode = ColumnMode.DESIGN
    absorber: Absorber = field(default_factory=Absorber)
    stripper: Stripper = field(default_factory=Stripper)
    # Circulation / lean solvent
    lean_loading: Optional[float] = 0.01  # mol solute / mol solvent (amine systems)
    rich_loading_max: Optional[float] = 0.45
    solvent_circulation_kmol_h: Optional[float] = None  # if None, solved
    # Makeup / purge
    solvent_makeup_kmol_h: float = 0.0
    # Energy assumptions
    include_energy_balance: bool = True
    lean_cooler_approach_k: float = 10.0
    heat_exchanger_effectiveness: float = 0.7
    # Feed gas (also on absorber.gas_in — kept in sync by services)
    sour_gas: Optional[Stream] = None
    notes: str = ""

    def sync_from_absorber_feed(self) -> None:
        if self.sour_gas is not None:
            self.absorber.gas_in = self.sour_gas.copy(name="sour_gas")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "mode": self.mode.value,
            "absorber": self.absorber.to_dict(),
            "stripper": self.stripper.to_dict(),
            "lean_loading": self.lean_loading,
            "rich_loading_max": self.rich_loading_max,
            "solvent_circulation_kmol_h": self.solvent_circulation_kmol_h,
            "solvent_makeup_kmol_h": self.solvent_makeup_kmol_h,
            "include_energy_balance": self.include_energy_balance,
            "lean_cooler_approach_k": self.lean_cooler_approach_k,
            "heat_exchanger_effectiveness": self.heat_exchanger_effectiveness,
            "sour_gas": self.sour_gas.to_dict() if self.sour_gas else None,
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "AbsorberStripperCascade":
        return cls(
            name=d.get("name", "Absorber-Stripper Cascade"),
            mode=ColumnMode(d.get("mode", "design")),
            absorber=Absorber.from_dict(d["absorber"]) if "absorber" in d else Absorber(),
            stripper=Stripper.from_dict(d["stripper"]) if "stripper" in d else Stripper(),
            lean_loading=d.get("lean_loading", 0.01),
            rich_loading_max=d.get("rich_loading_max", 0.45),
            solvent_circulation_kmol_h=d.get("solvent_circulation_kmol_h"),
            solvent_makeup_kmol_h=float(d.get("solvent_makeup_kmol_h", 0.0)),
            include_energy_balance=bool(d.get("include_energy_balance", True)),
            lean_cooler_approach_k=float(d.get("lean_cooler_approach_k", 10.0)),
            heat_exchanger_effectiveness=float(d.get("heat_exchanger_effectiveness", 0.7)),
            sour_gas=Stream.from_dict(d["sour_gas"]) if d.get("sour_gas") else None,
            notes=d.get("notes", ""),
        )
