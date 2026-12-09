# -*- mode: python ; coding: utf-8 -*-

from PyInstaller.utils.hooks import collect_all, copy_metadata
from pathlib import Path
import sys
import struct

project = Path(SPECPATH).resolve().parent
assets = project / "desktop" / "assets"
icon = assets / "kanana-notes.ico"
if sys.platform == "darwin":
    # ICNS supports a 256 px PNG representation under the ic08 element.
    png = (assets / "kanana-notes.png").read_bytes()
    icon = Path(workpath) / "kanana-notes.icns"
    icon.write_bytes(struct.pack(">4sI4sI", b"icns", len(png)+16, b"ic08", len(png)+8) + png)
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

datas += copy_metadata("transformers", recursive=True)
a = Analysis(
    [str(project / "ui.py")],
    pathex=[str(project)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["pytest"],
    noarchive=False,
    module_collection_mode={"transformers": "pyz+py", "torch": "pyz+py"},
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="KananaDocumentNotes",
    icon=str(icon),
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

if sys.platform == "darwin":
    app = BUNDLE(coll, name="Kanana Document Notes.app", icon=str(icon),
                 bundle_identifier="org.kentech.iap.kanananotes",
                 info_plist={"CFBundleShortVersionString": "1.1.0", "CFBundleVersion": "1.1.0",
                             "NSHighResolutionCapable": True, "LSMinimumSystemVersion": "15.0"})
