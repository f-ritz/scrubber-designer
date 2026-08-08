"""Unit systems (SI and US customary) with per-quantity conversion."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Dict, Tuple


class UnitSystem(str, Enum):
    SI = "SI"
    US = "US"


# Internal storage is always SI base for engineering calcs:
# T: K, P: Pa, flow: kmol/h, length: m, energy: W


@dataclass(frozen=True)
class QuantityUnit:
    name: str
    to_si: float  # multiply user value by this to get SI
    offset: float = 0.0  # SI = (user + offset) * to_si  for temperature-style

    def to_internal(self, value: float) -> float:
        return (value + self.offset) * self.to_si

    def from_internal(self, value: float) -> float:
        return value / self.to_si - self.offset


class UnitConverter:
    """Global + per-field unit conversion helpers."""

    TEMPERATURE = {
        UnitSystem.SI: QuantityUnit("°C", 1.0, 273.15),  # store K; display C
        UnitSystem.US: QuantityUnit("°F", 5.0 / 9.0, 459.67),  # Rankine offset path
    }
    # For SI display we show °C from K: C = K - 273.15
    # For US: F = K*9/5 - 459.67

    PRESSURE = {
        UnitSystem.SI: QuantityUnit("kPa", 1000.0),  # user kPa -> Pa
        UnitSystem.US: QuantityUnit("psia", 6894.757),
    }

    FLOW_MOLAR = {
        UnitSystem.SI: QuantityUnit("kmol/h", 1.0),
        UnitSystem.US: QuantityUnit("lbmol/h", 0.45359237),  # lbmol -> kmol
    }

    LENGTH = {
        UnitSystem.SI: QuantityUnit("m", 1.0),
        UnitSystem.US: QuantityUnit("ft", 0.3048),
    }

    ENERGY = {
        UnitSystem.SI: QuantityUnit("kW", 1000.0),  # user kW -> W
        UnitSystem.US: QuantityUnit("MMBtu/h", 293071.07),  # approx
    }

    def __init__(self, system: UnitSystem = UnitSystem.SI) -> None:
        self.system = system

    def set_system(self, system: UnitSystem) -> None:
        self.system = system

    # Temperature special-cased for clarity
    def temp_to_k(self, value: float) -> float:
        if self.system == UnitSystem.SI:
            return value + 273.15  # input °C
        return (value + 459.67) * 5.0 / 9.0  # input °F

    def temp_from_k(self, value: float) -> float:
        if self.system == UnitSystem.SI:
            return value - 273.15
        return value * 9.0 / 5.0 - 459.67

    def pressure_to_pa(self, value: float) -> float:
        return self.PRESSURE[self.system].to_internal(value)

    def pressure_from_pa(self, value: float) -> float:
        return self.PRESSURE[self.system].from_internal(value)

    def flow_to_kmol_h(self, value: float) -> float:
        return self.FLOW_MOLAR[self.system].to_internal(value)

    def flow_from_kmol_h(self, value: float) -> float:
        return self.FLOW_MOLAR[self.system].from_internal(value)

    def length_to_m(self, value: float) -> float:
        return self.LENGTH[self.system].to_internal(value)

    def length_from_m(self, value: float) -> float:
        return self.LENGTH[self.system].from_internal(value)

    def energy_to_w(self, value: float) -> float:
        return self.ENERGY[self.system].to_internal(value)

    def energy_from_w(self, value: float) -> float:
        return self.ENERGY[self.system].from_internal(value)

    def labels(self) -> Dict[str, str]:
        return {
            "temperature": "°C" if self.system == UnitSystem.SI else "°F",
            "pressure": "kPa" if self.system == UnitSystem.SI else "psia",
            "flow_molar": "kmol/h" if self.system == UnitSystem.SI else "lbmol/h",
            "length": "m" if self.system == UnitSystem.SI else "ft",
            "energy": "kW" if self.system == UnitSystem.SI else "MMBtu/h",
        }
