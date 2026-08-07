# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec for Scrubber Designer (one-folder, Windows)

import sys
from pathlib import Path

block_cipher = None
root = Path(SPECPATH).parent  # packaging/ -> repo root when run from packaging/

a = Analysis(
    [str(root / "src" / "scrubber_designer" / "presentation" / "app.py")],
    pathex=[str(root / "src")],
    binaries=[],
    datas=[
        (str(root / "src" / "scrubber_designer" / "data" / "*.json"), "scrubber_designer/data"),
        (str(root / "src" / "scrubber_designer" / "data" / "presets" / "*.json"), "scrubber_designer/data/presets"),
        (str(root / "src" / "scrubber_designer" / "presentation" / "styles" / "*.qss"), "scrubber_designer/presentation/styles"),
    ],
    hiddenimports=[
        "scrubber_designer",
        "scrubber_designer.domain",
        "scrubber_designer.application",
        "scrubber_designer.presentation",
        "matplotlib.backends.backend_qtagg",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="ScrubberDesigner",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="ScrubberDesigner",
)
