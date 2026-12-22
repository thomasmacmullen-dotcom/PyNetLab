import csv
import hashlib
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from build_rc5_controlled import (expected_native,map_native,stage_packages,
    local_metadata,verify_frozen_native,BINDING_INSTALL_PATHS,MAPPING)

class ControlledTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root=Path(t.name)
        self.qt,self.bind,self.site,self.app=[self.root/x for x in ("qt","bindings","site","app")]
        for p in (self.qt,self.bind,self.site,self.app): p.mkdir()
        self.frozen={}
        # Construct exact expected 17 native paths and a nine-file Python inventory.
        for name in MAPPING:
            prefix="shiboken6" if name.lower().startswith("shiboken") else "PySide6"
            categories={"qico.dll":"imageformats","qsvg.dll":"imageformats",
                        "qsvgicon.dll":"iconengines","qminimal.dll":"platforms",
                        "qoffscreen.dll":"platforms","qwindows.dll":"platforms",
                        "qmodernwindowsstyle.dll":"styles"}
            tail=f"{prefix}/plugins/{categories[name]}/{name}" if name in categories else f"{prefix}/{name}"
            self.frozen[tail]=hashlib.sha256(b"stock").hexdigest()
            rel=BINDING_INSTALL_PATHS.get(tail)
            if rel: p=self.bind/rel
            elif name in categories: p=self.qt/("plugins/"+tail.split("/plugins/")[1])
            else: p=self.qt/("bin/"+name)
            p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(name.encode())
        for name in ("PySide6","shiboken6"):
            (self.bind/"Lib/site-packages"/name/"__init__.py").write_text("value=1")
        self.inv={"files":[{"path":"_internal/"+k,"sha256":v} for k,v in self.frozen.items()]}
        for name in ("python311.dll","python3.dll","_bz2.pyd","_decimal.pyd","_lzma.pyd","_socket.pyd","_uuid.pyd","select.pyd","unicodedata.pyd"):
            self.inv["files"].append({"path":"_internal/"+name,"sha256":hashlib.sha256(name.encode()).hexdigest()})
    def test_valid_assembly_and_metadata(self):
        self.assertEqual(expected_native(self.inv),self.frozen)
        native=map_native(self.qt,self.bind,self.frozen)
        extra=self.bind/"Lib/site-packages/PySide6/QtExampleIcons.pyd"
        extra.write_bytes(b"not shipped")
        rec=stage_packages(self.site,self.bind,native)
        self.assertEqual(len(native),17)
        self.assertIn("PySide6/QtExampleIcons.pyd",rec["excluded_install_members"])
        self.assertFalse((self.site/"PySide6/QtExampleIcons.pyd").exists())
        self.assertEqual((self.site/"PySide6/__init__.py").read_text(),"value=1")
        local_metadata(self.site)
        with (self.site/"PySide6_Essentials-6.8.3.dist-info/RECORD").open(newline="") as f:
            paths=[row[0] for row in csv.reader(f)]
        self.assertIn("PySide6/QtCore.pyd",paths)
        self.assertIn("PySide6/__init__.py",paths)
    def test_no_stock_or_missing_binary(self):
        path=self.bind/BINDING_INSTALL_PATHS["PySide6/QtCore.pyd"]
        path.write_bytes(b"stock")
        with self.assertRaises(ValueError): map_native(self.qt,self.bind,self.frozen)
        path.unlink()
        with self.assertRaises(ValueError): map_native(self.qt,self.bind,self.frozen)
    def test_existing_package_refused(self):
        (self.site/"PySide6").mkdir()
        with self.assertRaises(ValueError): stage_packages(self.site,self.bind,map_native(self.qt,self.bind,self.frozen))
    def test_frozen_payload_exact(self):
        native=map_native(self.qt,self.bind,self.frozen)
        expected={k:hashlib.sha256(p.read_bytes()).hexdigest() for k,p in native.items()}
        for rel,p in native.items():
            dest=self.app/"_internal"/rel;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(p.read_bytes())
        for row in self.inv["files"]:
            if row["path"].removeprefix("_internal/") not in native:
                f=self.app/row["path"];f.write_bytes(f.name.encode())
        self.assertEqual(len(verify_frozen_native(self.app,expected,self.inv)),26)
        extra=self.app/"_internal/PySide6/unreviewed.dll";extra.write_bytes(b"x")
        with self.assertRaises(ValueError):verify_frozen_native(self.app,expected,self.inv)
        extra.unlink()
        (self.app/"_internal/PySide6/QtCore.pyd").write_bytes(b"stock")
        with self.assertRaises(ValueError):verify_frozen_native(self.app,expected,self.inv)
    def test_frozen_native_missing_inventory(self):
        self.inv["files"].pop(0)
        with self.assertRaises(ValueError):expected_native(self.inv)

if __name__=="__main__": unittest.main()
