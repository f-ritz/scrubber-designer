"""Absorber and stripper column specifications."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

from scrubber_designer.domain.models.stream import Stream


class ColumnMode(str, Enum):
    """Design finds size/rate for targets; rating predicts performance for fixed equipment."""

    DESIGN = "design"
    RATING = "rating"


class PackingType(str, Enum):
    RASCHIG_CERAMIC = "raschig_ceramic"
    RASCHIG_METAL = "raschig_metal"
    PALL_METAL = "pall_metal"
    PALL_PLASTIC = "pall_plastic"
    BERL_SADDLE = "berl_saddle"
    INTALOX_SADDLE = "intalox_saddle"
    STRUCTURED_250Y = "structured_250y"
    STRUCTURED_350Y = "structured_350y"
    CUSTOM = "custom"


class TrayType(str, Enum):
    SIEVE = "sieve"
    VALVE = "valve"
    BUBBLE_CAP = "bubble_cap"
    NONE = "none"


class EquilibriumMethod(str, Enum):
    KREMSER = "kremser"  # dilute, analytical
    STAGE_BY_STAGE = "stage_by_stage"  # higher concentration
    NTU_HTU = "ntu_htu"  # packed continuous contact


@dataclass
class PackingSpec:
    """Packing geometry / mass-transfer parameters."""

    packing_type: PackingType = PackingType.PALL_METAL
    nominal_size_m: float = 0.025  # 1 inch
    specific_area_m2_m3: float = 200.0  # a, m²/m³
    void_fraction: float = 0.94
    packing_factor_fp: float = 40.0  # packing factor for flooding (1/ft typically converted)
    hetp_m: Optional[float] = None  # user override HETP
    # Mass transfer: K_y a or HTU values if known
    htu_og_m: Optional[float] = None
    htu_ol_m: Optional[float] = None
    # Flooding correlation constants (Eckert-style capacity factor)
    capacity_parameter: float = 1.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "packing_type": self.packing_type.value,
            "nominal_size_m": self.nominal_size_m,
            "specific_area_m2_m3": self.specific_area_m2_m3,
            "void_fraction": self.void_fraction,
            "packing_factor_fp": self.packing_factor_fp,
            "hetp_m": self.hetp_m,
            "htu_og_m": self.htu_og_m,
            "htu_ol_m": self.htu_ol_m,
            "capacity_parameter": self.capacity_parameter,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "PackingSpec":
        return cls(
            packing_type=PackingType(d.get("packing_type", "pall_metal")),
            nominal_size_m=float(d.get("nominal_size_m", 0.025)),
            specific_area_m2_m3=float(d.get("specific_area_m2_m3", 200.0)),
            void_fraction=float(d.get("void_fraction", 0.94)),
            packing_factor_fp=float(d.get("packing_factor_fp", 40.0)),
            hetp_m=d.get("hetp_m"),
            htu_og_m=d.get("htu_og_m"),
            htu_ol_m=d.get("htu_ol_m"),
            capacity_parameter=float(d.get("capacity_parameter", 1.0)),
        )


@dataclass
class Absorber:
    """Gas absorber specification."""

    name: str = "Absorber"
    mode: ColumnMode = ColumnMode.DESIGN
    method: EquilibriumMethod = EquilibriumMethod.KREMSER
    # Key solute
    solute_id: str = "H2S"
    solvent_id: str = "MDEA"
    # Streams
    gas_in: Stream = field(default_factory=lambda: Stream(name="gas_in", phase="vapor"))
    liquid_in: Stream = field(
        default_factory=lambda: Stream(name="lean_solvent", phase="liquid")
    )
    # Design targets
    recovery_target: Optional[float] = 0.99  # fractional recovery of solute
    outlet_mole_fraction_target: Optional[float] = None  # y_out target alternative
    # Equipment (rating or fixed design)
    n_stages: Optional[int] = None
    packing_height_m: Optional[float] = None
    diameter_m: Optional[float] = None
    # Liquid rate design: if None, solve for L given recovery and stages
    liquid_rate_kmol_h: Optional[float] = None
    # Multiples of minimum solvent (design)
    solvent_factor: float = 1.5  # L/L_min
    # Operating
    temperature_k: float = 313.15
    pressure_pa: float = 1013250.0  # 10 bar typical amine
    # Packing / trays
    is_packed: bool = False
    packing: PackingSpec = field(default_factory=PackingSpec)
    tray_type: TrayType = TrayType.VALVE
    tray_efficiency: float = 0.5  # Murphree overall for stage count conversion
    # Flooding design fraction
    flood_fraction: float = 0.7
    notes: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "mode": self.mode.value,
            "method": self.method.value,
            "solute_id": self.solute_id,
            "solvent_id": self.solvent_id,
            "gas_in": self.gas_in.to_dict(),
            "liquid_in": self.liquid_in.to_dict(),
            "recovery_target": self.recovery_target,
            "outlet_mole_fraction_target": self.outlet_mole_fraction_target,
            "n_stages": self.n_stages,
            "packing_height_m": self.packing_height_m,
            "diameter_m": self.diameter_m,
            "liquid_rate_kmol_h": self.liquid_rate_kmol_h,
            "solvent_factor": self.solvent_factor,
            "temperature_k": self.temperature_k,
            "pressure_pa": self.pressure_pa,
            "is_packed": self.is_packed,
            "packing": self.packing.to_dict(),
            "tray_type": self.tray_type.value,
            "tray_efficiency": self.tray_efficiency,
            "flood_fraction": self.flood_fraction,
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Absorber":
        return cls(
            name=d.get("name", "Absorber"),
            mode=ColumnMode(d.get("mode", "design")),
            method=EquilibriumMethod(d.get("method", "kremser")),
            solute_id=d.get("solute_id", "H2S"),
            solvent_id=d.get("solvent_id", "MDEA"),
            gas_in=Stream.from_dict(d["gas_in"]) if "gas_in" in d else Stream(name="gas_in"),
            liquid_in=Stream.from_dict(d["liquid_in"])
            if "liquid_in" in d
            else Stream(name="lean_solvent", phase="liquid"),
            recovery_target=d.get("recovery_target", 0.99),
            outlet_mole_fraction_target=d.get("outlet_mole_fraction_target"),
            n_stages=d.get("n_stages"),
            packing_height_m=d.get("packing_height_m"),
            diameter_m=d.get("diameter_m"),
            liquid_rate_kmol_h=d.get("liquid_rate_kmol_h"),
            solvent_factor=float(d.get("solvent_factor", 1.5)),
            temperature_k=float(d.get("temperature_k", 313.15)),
            pressure_pa=float(d.get("pressure_pa", 1013250.0)),
            is_packed=bool(d.get("is_packed", False)),
            packing=PackingSpec.from_dict(d["packing"]) if "packing" in d else PackingSpec(),
            tray_type=TrayType(d.get("tray_type", "valve")),
            tray_efficiency=float(d.get("tray_efficiency", 0.5)),
            flood_fraction=float(d.get("flood_fraction", 0.7)),
            notes=d.get("notes", ""),
        )


@dataclass
class Stripper:
    """Solvent regenerator / stripper specification."""

    name: str = "Stripper"
    mode: ColumnMode = ColumnMode.DESIGN
    method: EquilibriumMethod = EquilibriumMethod.KREMSER
    solute_id: str = "H2S"
    solvent_id: str = "MDEA"
    # Rich liquid feed and stripping gas (steam / inert)
    liquid_in: Stream = field(
        default_factory=lambda: Stream(name="rich_solvent", phase="liquid")
    )
    gas_in: Stream = field(
        default_factory=lambda: Stream(name="stripping_gas", phase="vapor")
    )
    # Design targets
    recovery_target: Optional[float] = 0.95  # fraction of solute stripped from liquid
    outlet_loading_target: Optional[float] = None  # lean mole frac target
    n_stages: Optional[int] = None
    packing_height_m: Optional[float] = None
    diameter_m: Optional[float] = None
    gas_rate_kmol_h: Optional[float] = None
    strip_factor: float = 1.4  # V/V_min multiple
    temperature_k: float = 393.15  # ~120 C regenerator
    pressure_pa: float = 200000.0  # ~2 bar
    is_packed: bool = False
    packing: PackingSpec = field(default_factory=PackingSpec)
    tray_type: TrayType = TrayType.VALVE
    tray_efficiency: float = 0.5
    flood_fraction: float = 0.7
    # Energy
    reboiler_duty_override_w: Optional[float] = None
    notes: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "mode": self.mode.value,
            "method": self.method.value,
            "solute_id": self.solute_id,
            "solvent_id": self.solvent_id,
            "liquid_in": self.liquid_in.to_dict(),
            "gas_in": self.gas_in.to_dict(),
            "recovery_target": self.recovery_target,
            "outlet_loading_target": self.outlet_loading_target,
            "n_stages": self.n_stages,
            "packing_height_m": self.packing_height_m,
            "diameter_m": self.diameter_m,
            "gas_rate_kmol_h": self.gas_rate_kmol_h,
            "strip_factor": self.strip_factor,
            "temperature_k": self.temperature_k,
            "pressure_pa": self.pressure_pa,
            "is_packed": self.is_packed,
            "packing": self.packing.to_dict(),
            "tray_type": self.tray_type.value,
            "tray_efficiency": self.tray_efficiency,
            "flood_fraction": self.flood_fraction,
            "reboiler_duty_override_w": self.reboiler_duty_override_w,
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Stripper":
        return cls(
            name=d.get("name", "Stripper"),
            mode=ColumnMode(d.get("mode", "design")),
            method=EquilibriumMethod(d.get("method", "kremser")),
            solute_id=d.get("solute_id", "H2S"),
            solvent_id=d.get("solvent_id", "MDEA"),
            liquid_in=Stream.from_dict(d["liquid_in"])
            if "liquid_in" in d
            else Stream(name="rich_solvent", phase="liquid"),
            gas_in=Stream.from_dict(d["gas_in"])
            if "gas_in" in d
            else Stream(name="stripping_gas", phase="vapor"),
            recovery_target=d.get("recovery_target", 0.95),
            outlet_loading_target=d.get("outlet_loading_target"),
            n_stages=d.get("n_stages"),
            packing_height_m=d.get("packing_height_m"),
            diameter_m=d.get("diameter_m"),
            gas_rate_kmol_h=d.get("gas_rate_kmol_h"),
            strip_factor=float(d.get("strip_factor", 1.4)),
            temperature_k=float(d.get("temperature_k", 393.15)),
            pressure_pa=float(d.get("pressure_pa", 200000.0)),
            is_packed=bool(d.get("is_packed", False)),
            packing=PackingSpec.from_dict(d["packing"]) if "packing" in d else PackingSpec(),
            tray_type=TrayType(d.get("tray_type", "valve")),
            tray_efficiency=float(d.get("tray_efficiency", 0.5)),
            flood_fraction=float(d.get("flood_fraction", 0.7)),
            reboiler_duty_override_w=d.get("reboiler_duty_override_w"),
            notes=d.get("notes", ""),
        )
