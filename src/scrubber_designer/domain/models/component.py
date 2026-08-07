"""Pure-component definition and in-memory component library."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Any, Dict, Iterable, List, Optional


@dataclass
class Component:
    """Chemical species with pure-component properties used by thermo models.

    Temperatures in K, pressures in Pa, molar masses in kg/kmol (g/mol).
    Antoine coefficients for log10(P_sat [bar]) = A - B/(T[C] + C) by default
    unless ``antoine_form`` indicates otherwise.
    """

    id: str
    name: str
    formula: str
    mw: float  # kg/kmol
    tc: Optional[float] = None  # critical T, K
    pc: Optional[float] = None  # critical P, Pa
    omega: Optional[float] = None  # acentric factor
    # Antoine: log10(Psat_bar) = A - B / (T_C + C)
    antoine_a: Optional[float] = None
    antoine_b: Optional[float] = None
    antoine_c: Optional[float] = None
    antoine_tmin_c: Optional[float] = None
    antoine_tmax_c: Optional[float] = None
    # Henry's law H(T) for solute in a reference solvent (default water)
    # form: ln(H [Pa]) = A + B/T + C*ln(T) + D*T   (T in K)  — NIST-style
    henry_a: Optional[float] = None
    henry_b: Optional[float] = None
    henry_c: Optional[float] = None
    henry_d: Optional[float] = None
    # Fallback simple van't Hoff: H = H_ref * exp(-dH/R * (1/T - 1/T_ref))
    henry_href_pa: Optional[float] = None  # H at T_ref, Pa (partial pressure / mole frac)
    henry_tref_k: Optional[float] = 298.15
    henry_dh_j_mol: Optional[float] = None  # enthalpy of solution, J/mol
    # Heat of absorption / solution (J/mol solute) for energy balances
    heat_of_absorption_j_mol: Optional[float] = None
    # Liquid density correlation (simple constant or linear)
    density_liquid_kg_m3: Optional[float] = None
    # Notes / source
    source: str = ""
    tags: List[str] = field(default_factory=list)
    custom: bool = False
    overrides: Dict[str, Any] = field(default_factory=dict)

    def with_overrides(self, **kwargs: Any) -> "Component":
        """Return a copy with selected fields overridden."""
        data = {**self.overrides, **kwargs}
        base = replace(self, custom=True)
        for k, v in data.items():
            if hasattr(base, k):
                setattr(base, k, v)
        base.overrides = data
        return base

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "formula": self.formula,
            "mw": self.mw,
            "tc": self.tc,
            "pc": self.pc,
            "omega": self.omega,
            "antoine_a": self.antoine_a,
            "antoine_b": self.antoine_b,
            "antoine_c": self.antoine_c,
            "antoine_tmin_c": self.antoine_tmin_c,
            "antoine_tmax_c": self.antoine_tmax_c,
            "henry_a": self.henry_a,
            "henry_b": self.henry_b,
            "henry_c": self.henry_c,
            "henry_d": self.henry_d,
            "henry_href_pa": self.henry_href_pa,
            "henry_tref_k": self.henry_tref_k,
            "henry_dh_j_mol": self.henry_dh_j_mol,
            "heat_of_absorption_j_mol": self.heat_of_absorption_j_mol,
            "density_liquid_kg_m3": self.density_liquid_kg_m3,
            "source": self.source,
            "tags": list(self.tags),
            "custom": self.custom,
            "overrides": dict(self.overrides),
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Component":
        known = {f.name for f in cls.__dataclass_fields__.values()}  # type: ignore[attr-defined]
        kwargs = {k: v for k, v in d.items() if k in known}
        return cls(**kwargs)


class ComponentLibrary:
    """In-memory registry of components with lookup and custom-component support."""

    def __init__(self, components: Optional[Iterable[Component]] = None) -> None:
        self._by_id: Dict[str, Component] = {}
        if components:
            for c in components:
                self.add(c)

    def add(self, component: Component, overwrite: bool = False) -> None:
        key = component.id.lower()
        if key in self._by_id and not overwrite:
            raise ValueError(f"Component '{component.id}' already exists")
        self._by_id[key] = component

    def get(self, component_id: str) -> Component:
        key = component_id.lower()
        if key not in self._by_id:
            raise KeyError(f"Unknown component '{component_id}'")
        return self._by_id[key]

    def get_optional(self, component_id: str) -> Optional[Component]:
        return self._by_id.get(component_id.lower())

    def remove(self, component_id: str) -> None:
        key = component_id.lower()
        if key in self._by_id:
            del self._by_id[key]

    def list(self) -> List[Component]:
        return sorted(self._by_id.values(), key=lambda c: c.id.lower())

    def ids(self) -> List[str]:
        return [c.id for c in self.list()]

    def by_tag(self, tag: str) -> List[Component]:
        t = tag.lower()
        return [c for c in self.list() if t in [x.lower() for x in c.tags]]

    def __contains__(self, component_id: str) -> bool:
        return component_id.lower() in self._by_id

    def __len__(self) -> int:
        return len(self._by_id)

    def to_dict(self) -> Dict[str, Any]:
        return {"components": [c.to_dict() for c in self.list()]}

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "ComponentLibrary":
        comps = [Component.from_dict(x) for x in d.get("components", [])]
        return cls(comps)

    def merge_custom(self, customs: Iterable[Component]) -> "ComponentLibrary":
        """Return a copy with custom/overridden components applied."""
        lib = ComponentLibrary(self.list())
        for c in customs:
            lib.add(c, overwrite=True)
        return lib
