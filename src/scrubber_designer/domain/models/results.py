"""Calculation result objects."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class StageProfile:
    """Per-stage or per-height composition profile."""

    stage_or_z: List[float] = field(default_factory=list)  # stage number or height m
    y: List[float] = field(default_factory=list)  # gas mole frac key
    x: List[float] = field(default_factory=list)  # liquid mole frac key
    y_eq: List[float] = field(default_factory=list)  # equilibrium y*
    temperature_k: List[float] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "stage_or_z": list(self.stage_or_z),
            "y": list(self.y),
            "x": list(self.x),
            "y_eq": list(self.y_eq),
            "temperature_k": list(self.temperature_k),
        }


@dataclass
class HydraulicResults:
    """Approximate hydraulics from flooding correlations."""

    diameter_m: float = 0.0
    flood_velocity_m_s: float = 0.0
    operating_velocity_m_s: float = 0.0
    flood_fraction: float = 0.0
    pressure_drop_pa_per_m: float = 0.0
    total_pressure_drop_pa: float = 0.0
    packing_height_m: float = 0.0
    hetp_m: Optional[float] = None
    notes: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "diameter_m": self.diameter_m,
            "flood_velocity_m_s": self.flood_velocity_m_s,
            "operating_velocity_m_s": self.operating_velocity_m_s,
            "flood_fraction": self.flood_fraction,
            "pressure_drop_pa_per_m": self.pressure_drop_pa_per_m,
            "total_pressure_drop_pa": self.total_pressure_drop_pa,
            "packing_height_m": self.packing_height_m,
            "hetp_m": self.hetp_m,
            "notes": self.notes,
        }


@dataclass
class ColumnResults:
    """Results for a single absorber or stripper."""

    success: bool = True
    messages: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    method: str = ""
    mode: str = ""
    # Performance
    recovery: float = 0.0
    n_stages: float = 0.0  # may be fractional for analytical
    n_stages_actual: Optional[int] = None
    absorption_factor: Optional[float] = None  # A
    stripping_factor: Optional[float] = None  # S
    m_equilibrium_slope: float = 0.0
    # Flows [kmol/h]
    gas_in_kmol_h: float = 0.0
    gas_out_kmol_h: float = 0.0
    liquid_in_kmol_h: float = 0.0
    liquid_out_kmol_h: float = 0.0
    l_min_kmol_h: Optional[float] = None
    v_min_kmol_h: Optional[float] = None
    # Compositions (key solute)
    y_in: float = 0.0
    y_out: float = 0.0
    x_in: float = 0.0
    x_out: float = 0.0
    # Packed
    ntu_og: Optional[float] = None
    ntu_ol: Optional[float] = None
    htu_og_m: Optional[float] = None
    htu_ol_m: Optional[float] = None
    packing_height_m: Optional[float] = None
    # Energy
    heat_of_absorption_w: Optional[float] = None
    reboiler_duty_w: Optional[float] = None
    condenser_duty_w: Optional[float] = None
    # Profiles for plotting
    profile: StageProfile = field(default_factory=StageProfile)
    operating_line_x: List[float] = field(default_factory=list)
    operating_line_y: List[float] = field(default_factory=list)
    equilibrium_line_x: List[float] = field(default_factory=list)
    equilibrium_line_y: List[float] = field(default_factory=list)
    hydraulics: Optional[HydraulicResults] = None
    # Extra metrics
    metrics: Dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "success": self.success,
            "messages": list(self.messages),
            "warnings": list(self.warnings),
            "method": self.method,
            "mode": self.mode,
            "recovery": self.recovery,
            "n_stages": self.n_stages,
            "n_stages_actual": self.n_stages_actual,
            "absorption_factor": self.absorption_factor,
            "stripping_factor": self.stripping_factor,
            "m_equilibrium_slope": self.m_equilibrium_slope,
            "gas_in_kmol_h": self.gas_in_kmol_h,
            "gas_out_kmol_h": self.gas_out_kmol_h,
            "liquid_in_kmol_h": self.liquid_in_kmol_h,
            "liquid_out_kmol_h": self.liquid_out_kmol_h,
            "l_min_kmol_h": self.l_min_kmol_h,
            "v_min_kmol_h": self.v_min_kmol_h,
            "y_in": self.y_in,
            "y_out": self.y_out,
            "x_in": self.x_in,
            "x_out": self.x_out,
            "ntu_og": self.ntu_og,
            "ntu_ol": self.ntu_ol,
            "htu_og_m": self.htu_og_m,
            "htu_ol_m": self.htu_ol_m,
            "packing_height_m": self.packing_height_m,
            "heat_of_absorption_w": self.heat_of_absorption_w,
            "reboiler_duty_w": self.reboiler_duty_w,
            "condenser_duty_w": self.condenser_duty_w,
            "profile": self.profile.to_dict(),
            "operating_line_x": list(self.operating_line_x),
            "operating_line_y": list(self.operating_line_y),
            "equilibrium_line_x": list(self.equilibrium_line_x),
            "equilibrium_line_y": list(self.equilibrium_line_y),
            "hydraulics": self.hydraulics.to_dict() if self.hydraulics else None,
            "metrics": dict(self.metrics),
        }


@dataclass
class CascadeResults:
    """Results for absorber + stripper integrated system."""

    success: bool = True
    messages: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    absorber: ColumnResults = field(default_factory=ColumnResults)
    stripper: ColumnResults = field(default_factory=ColumnResults)
    # Circulation
    solvent_circulation_kmol_h: float = 0.0
    lean_loading: float = 0.0  # mol/mol solvent
    rich_loading: float = 0.0
    # Energy
    heat_of_absorption_w: float = 0.0
    reboiler_duty_w: float = 0.0
    lean_cooler_duty_w: float = 0.0
    condenser_duty_w: float = 0.0
    # Overall
    overall_solute_recovery: float = 0.0
    acid_gas_to_flare_kmol_h: float = 0.0
    sweet_gas_kmol_h: float = 0.0
    metrics: Dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "success": self.success,
            "messages": list(self.messages),
            "warnings": list(self.warnings),
            "absorber": self.absorber.to_dict(),
            "stripper": self.stripper.to_dict(),
            "solvent_circulation_kmol_h": self.solvent_circulation_kmol_h,
            "lean_loading": self.lean_loading,
            "rich_loading": self.rich_loading,
            "heat_of_absorption_w": self.heat_of_absorption_w,
            "reboiler_duty_w": self.reboiler_duty_w,
            "lean_cooler_duty_w": self.lean_cooler_duty_w,
            "condenser_duty_w": self.condenser_duty_w,
            "overall_solute_recovery": self.overall_solute_recovery,
            "acid_gas_to_flare_kmol_h": self.acid_gas_to_flare_kmol_h,
            "sweet_gas_kmol_h": self.sweet_gas_kmol_h,
            "metrics": dict(self.metrics),
        }
