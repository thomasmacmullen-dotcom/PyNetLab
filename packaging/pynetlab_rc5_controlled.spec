# Windows only, independent native evaluation candidate.
import json
import os
import sys
from pathlib import Path
root = Path(os.environ["PYNETLAB_RC5_APP_SOURCE"]).resolve()
stage = Path(os.environ["PYNETLAB_RC5_SITE"]).resolve()
native = json.loads(Path(os.environ["PYNETLAB_RC5_NATIVE_MAP"]).read_text(encoding="utf-8"))
assert sys.platform == "win32"
assert len(native) == 17
assets = root / "assets"
datas = [(str(root / "examples"), "examples"), (str(root / "docs"), "docs"),
         (str(assets / "pynetlab.png"), "assets"), (str(root / "LICENSE"), ".")]
binaries = [(str(stage / rel), str(Path(rel).parent)) for rel in native]
a = Analysis([str(root / "run.py")], pathex=[str(root)], binaries=binaries, datas=datas,
             hiddenimports=["_sha256"], hookspath=[], hooksconfig={}, runtime_hooks=[],
             excludes=["_hashlib", "_ssl", "ssl", "PySide6.QtNetwork"], noarchive=False)
sys.path.insert(0, str(root / "packaging"))
from windows_payload import filter_windows_toc
a.binaries = filter_windows_toc(a.binaries, True, True)
a.datas = filter_windows_toc(a.datas, True, True)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="PyNetLab",
          debug=False, bootloader_ignore_signals=False, strip=False, upx=False,
          console=False, icon=str(assets / "pynetlab.ico"),
          version=str(root / "packaging" / "windows_version.txt"))
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="PyNetLab")
