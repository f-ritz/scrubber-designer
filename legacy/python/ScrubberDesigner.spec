# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller one-file spec — same pattern as FlashDrumDesigner / PFR sizer."""

from pathlib import Path

# SPECPATH = directory containing this .spec (repo root)
project_root = Path(SPECPATH)
icon_path = project_root / "assets" / "icon.ico"

datas = []
if icon_path.is_file():
    datas.append((str(icon_path), "assets"))

# Bundle package data (JSON components, presets, QSS)
data_dir = project_root / "src" / "scrubber_designer" / "data"
presets_dir = data_dir / "presets"
styles_dir = project_root / "src" / "scrubber_designer" / "presentation" / "styles"

if data_dir.is_dir():
    for p in data_dir.glob("*.json"):
        datas.append((str(p), "scrubber_designer/data"))
if presets_dir.is_dir():
    for p in presets_dir.glob("*.json"):
        datas.append((str(p), "scrubber_designer/data/presets"))
if styles_dir.is_dir():
    for p in styles_dir.glob("*.qss"):
        datas.append((str(p), "scrubber_designer/presentation/styles"))

a = Analysis(
    [str(project_root / "src" / "scrubber_designer" / "presentation" / "app.py")],
    pathex=[str(project_root / "src")],
    binaries=[],
    datas=datas,
    hiddenimports=[
        "scrubber_designer",
        "scrubber_designer.domain",
        "scrubber_designer.domain.models",
        "scrubber_designer.domain.thermo",
        "scrubber_designer.domain.calculations",
        "scrubber_designer.application",
        "scrubber_designer.data",
        "scrubber_designer.data.presets",
        "scrubber_designer.presentation",
        "scrubber_designer.presentation.views",
        "scrubber_designer.presentation.widgets",
        "matplotlib.backends.backend_qtagg",
        "PySide6.QtCore",
        "PySide6.QtGui",
        "PySide6.QtWidgets",
        "openpyxl",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="ScrubberDesigner",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(icon_path) if icon_path.is_file() else None,
)
