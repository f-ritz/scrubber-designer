"""Load built-in component library and Henry overrides from package data."""

from __future__ import annotations

import json
import sys
from importlib import resources
from pathlib import Path
from typing import Any, Dict, Optional

from scrubber_designer.domain.models.component import Component, ComponentLibrary
from scrubber_designer.domain.thermo.property_package import PropertyPackage, MODEL_HENRY


def _read_json(name: str) -> Dict[str, Any]:
    # Prefer importlib.resources for installed package
    candidates: list[Path] = []
    try:
        pkg = resources.files("scrubber_designer.data")
        text = (pkg / name).read_text(encoding="utf-8")
        return json.loads(text)
    except Exception:
        pass
    # Dev path next to this module
    candidates.append(Path(__file__).with_name(name))
    # PyInstaller one-file / one-folder bundle
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        candidates.append(Path(sys._MEIPASS) / "scrubber_designer" / "data" / name)  # type: ignore[attr-defined]
    for path in candidates:
        if path.is_file():
            with open(path, encoding="utf-8") as f:
                return json.load(f)
    raise FileNotFoundError(f"Could not load package data file '{name}'")


def load_component_library() -> ComponentLibrary:
    data = _read_json("components.json")
    comps = [Component.from_dict(c) for c in data.get("components", [])]
    return ComponentLibrary(comps)


def load_henry_overrides() -> Dict[str, Dict[str, float]]:
    data = _read_json("henrys_overrides.json")
    raw = data.get("overrides", {})
    out: Dict[str, Dict[str, float]] = {}
    for k, v in raw.items():
        out[k] = {
            kk: float(vv)
            for kk, vv in v.items()
            if kk != "comment" and vv is not None and not isinstance(vv, str)
        }
    return out


def default_property_package(
    model_type: str = MODEL_HENRY,
    name: str = "built-in",
    extra_henry: Optional[Dict[str, Dict[str, float]]] = None,
) -> PropertyPackage:
    lib = load_component_library()
    henry = load_henry_overrides()
    if extra_henry:
        henry.update(extra_henry)
    return PropertyPackage(
        name=name,
        model_type=model_type,
        library=lib,
        henry_overrides=henry,
        notes="Built-in acid gas / amine / water package",
    )
