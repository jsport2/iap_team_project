# -*- mode: python ; coding: utf-8 -*-

from PyInstaller.utils.hooks import collect_all, copy_metadata
from pathlib import Path

assets = Path(SPECPATH).parent / "desktop" / "assets"
datas = [(str(assets / filename), "desktop/assets") for filename in ("kanana-notes.ico", "kanana-notes.png")]
binaries = []
hiddenimports = []

for package in ("transformers", "huggingface_hub"):
    package_datas, package_binaries, package_hidden = collect_all(package)
    datas += package_datas
    binaries += package_binaries
    hiddenimports += package_hidden

for package in ("torch", "pypdf", "python-docx"):
    try:
        datas += copy_metadata(package)
    except Exception:
        pass

a = Analysis(
    ["../ui.py"],
    pathex=[".."],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["pytest"],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="KananaDocumentNotes",
    icon=str(assets / "kanana-notes.ico"),
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="KananaDocumentNotes",
)
