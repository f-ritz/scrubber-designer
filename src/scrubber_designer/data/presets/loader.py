"""Preset discovery and loading."""

from __future__ import annotations

import json
from importlib import resources
from pathlib import Path
from typing import Any, Dict, List, Optional


def _preset_dir() -> Path:
    try:
        pkg = resources.files("scrubber_designer.data.presets")
        # Convert to path if possible
        return Path(str(pkg))
    except Exception:
        return Path(__file__).parent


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
        return sorted(results, key=lambda x: x["name"])
    except Exception:
        pass
    d = Path(__file__).parent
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
    return results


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
    d = Path(__file__).parent
    for p in d.glob("*.json"):
        data = json.loads(p.read_text(encoding="utf-8"))
        if data.get("id") == preset_id or p.stem == preset_id:
            return data
    raise FileNotFoundError(f"Preset '{preset_id}' not found")
