"""Preset discovery and loading."""

from __future__ import annotations

import json
import sys
from importlib import resources
from pathlib import Path
from typing import Any, Dict, List


def _preset_filesystem_dirs() -> List[Path]:
    dirs = [Path(__file__).parent]
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        dirs.append(Path(sys._MEIPASS) / "scrubber_designer" / "data" / "presets")  # type: ignore[attr-defined]
    return dirs


def list_presets() -> List[Dict[str, str]]:
    """Return list of {id, name, description, path} for built-in presets."""
    results = []
    # Try importlib
    try:
        pkg = resources.files("scrubber_designer.data.presets")
        for item in pkg.iterdir():
            if item.name.endswith(".json") and item.name != "__init__":
                data = json.loads(item.read_text(encoding="utf-8"))
                results.append(
                    {
                        "id": data.get("id", item.name.replace(".json", "")),
                        "name": data.get("name", item.name),
                        "description": data.get("description", ""),
                        "filename": item.name,
                    }
                )
        if results:
            return sorted(results, key=lambda x: x["name"])
    except Exception:
        pass
    for d in _preset_filesystem_dirs():
        if not d.is_dir():
            continue
        for p in sorted(d.glob("*.json")):
            data = json.loads(p.read_text(encoding="utf-8"))
            results.append(
                {
                    "id": data.get("id", p.stem),
                    "name": data.get("name", p.stem),
                    "description": data.get("description", ""),
                    "filename": p.name,
                }
            )
        if results:
            break
    return sorted(results, key=lambda x: x["name"])


def load_preset(preset_id: str) -> Dict[str, Any]:
    """Load preset JSON by id or filename stem."""
    try:
        pkg = resources.files("scrubber_designer.data.presets")
        for item in pkg.iterdir():
            if not item.name.endswith(".json"):
                continue
            data = json.loads(item.read_text(encoding="utf-8"))
            if data.get("id") == preset_id or item.name.replace(".json", "") == preset_id:
                return data
    except Exception:
        pass
    for d in _preset_filesystem_dirs():
        if not d.is_dir():
            continue
        for p in d.glob("*.json"):
            data = json.loads(p.read_text(encoding="utf-8"))
            if data.get("id") == preset_id or p.stem == preset_id:
                return data
    raise FileNotFoundError(f"Preset '{preset_id}' not found")
