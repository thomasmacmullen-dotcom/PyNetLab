# -*- mode: python ; coding: utf-8 -*-
import sys
import os
from pathlib import Path
root = Path(SPECPATH).resolve().parent
assets = root / "assets"
icon = assets / ("pynetlab.ico" if sys.platform == "win32" else
                 "pynetlab.icns" if sys.platform == "darwin" else "pynetlab.png")
datas = [(str(root / "examples"), "examples"), (str(root / "docs"), "docs"),
         (str(assets / "pynetlab.png"), "assets"), (str(root / "LICENSE"), ".")]
system_msvc = sys.platform == "win32" and os.environ.get("PYNETLAB_RC4_SYSTEM_MSVC") == "1"
system_crt = sys.platform == "win32" and (system_msvc or os.environ.get("PYNETLAB_RC3_SYSTEM_CRT") == "1")
lean_windows = sys.platform == "win32" and (system_crt or os.environ.get("PYNETLAB_RC2_LEAN") == "1")
excluded = ["_hashlib", "_ssl", "ssl", "PySide6.QtNetwork"] if lean_windows else []
hidden = ["_sha256"] if lean_windows else []
a = Analysis([str(root / "run.py")], pathex=[str(root)], binaries=[], datas=datas,
             hiddenimports=hidden, hookspath=[], hooksconfig={}, runtime_hooks=[], excludes=excluded, noarchive=False)
if lean_windows:
    sys.path.insert(0, str(root / "packaging"))
    from windows_payload import filter_windows_toc
    a.binaries = filter_windows_toc(a.binaries, system_crt, system_msvc)
    a.datas = filter_windows_toc(a.datas, system_crt, system_msvc)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="PyNetLab",
          debug=False, bootloader_ignore_signals=False, strip=False,
          upx=False, console=False, icon=str(icon),
          version=str(root / "packaging" / "windows_version.txt") if sys.platform == "win32" else None)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="PyNetLab")
if sys.platform == "darwin":
    app = BUNDLE(coll, name="PyNetLab.app", icon=str(icon),
                 bundle_identifier="org.pynetlab.desktop", version="1.0.0",
                 info_plist={"CFBundleDisplayName": "PyNetLab", "CFBundleVersion": "1.0.300",
                             "NSHighResolutionCapable": True})
