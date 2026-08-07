"""Project save/load (JSON)."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from scrubber_designer.domain.models.cascade import AbsorberStripperCascade
from scrubber_designer.domain.models.column import Absorber, Stripper
from scrubber_designer.domain.models.component import Component, ComponentLibrary
from scrubber_designer.domain.thermo.property_package import PropertyPackage


PROJECT_VERSION = 1


@dataclass
class Project:
    name: str = "Untitled Project"
    description: str = ""
    unit_system: str = "SI"
    system_type: str = "absorber"  # absorber | stripper | cascade
    absorber: Optional[Absorber] = None
    stripper: Optional[Stripper] = None
    cascade: Optional[AbsorberStripperCascade] = None
    property_package: Optional[Dict[str, Any]] = None
    custom_components: List[Dict[str, Any]] = field(default_factory=list)
    notes: str = ""
    created_utc: str = ""
    modified_utc: str = ""
    results: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat()
        return {
            "format": "scrubber-designer-project",
            "version": PROJECT_VERSION,
            "name": self.name,
            "description": self.description,
            "unit_system": self.unit_system,
            "system_type": self.system_type,
            "absorber": self.absorber.to_dict() if self.absorber else None,
            "stripper": self.stripper.to_dict() if self.stripper else None,
            "cascade": self.cascade.to_dict() if self.cascade else None,
            "property_package": self.property_package,
            "custom_components": self.custom_components,
            "notes": self.notes,
            "created_utc": self.created_utc or now,
            "modified_utc": now,
            "results": self.results,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Project":
        return cls(
            name=d.get("name", "Untitled Project"),
            description=d.get("description", ""),
            unit_system=d.get("unit_system", "SI"),
            system_type=d.get("system_type", "absorber"),
            absorber=Absorber.from_dict(d["absorber"]) if d.get("absorber") else None,
            stripper=Stripper.from_dict(d["stripper"]) if d.get("stripper") else None,
            cascade=AbsorberStripperCascade.from_dict(d["cascade"]) if d.get("cascade") else None,
            property_package=d.get("property_package"),
            custom_components=list(d.get("custom_components", [])),
            notes=d.get("notes", ""),
            created_utc=d.get("created_utc", ""),
            modified_utc=d.get("modified_utc", ""),
            results=d.get("results"),
        )


class ProjectService:
    @staticmethod
    def save(project: Project, path: str | Path) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(project.to_dict(), f, indent=2)

    @staticmethod
    def load(path: str | Path) -> Project:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        if data.get("format") not in (None, "scrubber-designer-project"):
            # still try
            pass
        return Project.from_dict(data)

    @staticmethod
    def new_blank(system_type: str = "absorber") -> Project:
        p = Project(system_type=system_type)
        if system_type == "absorber":
            p.absorber = Absorber()
        elif system_type == "stripper":
            p.stripper = Stripper()
        else:
            p.cascade = AbsorberStripperCascade()
            p.absorber = p.cascade.absorber
            p.stripper = p.cascade.stripper
        return p
