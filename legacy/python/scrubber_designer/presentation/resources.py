"""Resolve bundled assets (icon, styles) for dev and frozen (PyInstaller) runs."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def meipass_dir() -> Optional[Path]:
    """PyInstaller extract dir (one-file) or bundle dir (one-folder)."""
    if is_frozen() and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)  # type: ignore[attr-defined]
    return None


def project_root() -> Path:
    """Repo root in development; directory of the .exe when frozen."""
    if is_frozen():
        return Path(sys.executable).resolve().parent
    # src/scrubber_designer/presentation/resources.py -> repo root
    return Path(__file__).resolve().parents[3]


def icon_path() -> Optional[Path]:
    """Return path to icon.ico if present.

    Search order:
      1. Bundled in PyInstaller archive (_MEIPASS/assets/icon.ico) — one-file EXE
      2. Next to the executable (assets/icon.ico or icon.ico)
      3. Development repo assets/icon.ico
    """
    candidates = []
    mp = meipass_dir()
    if mp is not None:
        candidates.extend(
            [
                mp / "assets" / "icon.ico",
                mp / "icon.ico",
            ]
        )
    root = project_root()
    candidates.extend(
        [
            root / "assets" / "icon.ico",
            root / "icon.ico",
            Path(__file__).resolve().parents[3] / "assets" / "icon.ico",
        ]
    )
    for p in candidates:
        if p.is_file():
            return p
    return None
