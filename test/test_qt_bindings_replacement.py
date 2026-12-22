import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from validate_qt_bindings_replacement import (
    BINDING_NAMES, BINDING_MARKERS, load_manifest, select_binding_replacements,
    package_directory, payload_hashes,
)

def sha(data):
    return hashlib.sha256(data).hexdigest()


class BindingReplacementTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.app, self.pkg = self.root / "app", self.root / "pkg"
        self.app.mkdir()
        self.pkg.mkdir()
        self.inventory = {"files": []}
        for name in BINDING_NAMES:
            package = "shiboken6" if name.lower().startswith("shiboken") else "PySide6"
            tail = package + "/" + name
            path = "_internal/" + tail
            for root, rel, data in ((self.app, path, b"original"), (self.pkg, tail, b"rebuild")):
                p = root / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(data)
            self.inventory["files"].append({"path": path, "sha256": sha(b"original")})
    def test_six_distinct_binding_paths(self):
        candidates = select_binding_replacements(self.app, self.pkg, self.inventory)
        self.assertEqual(len(candidates), 6)
        self.assertTrue(all(row[2] == sha(b"rebuild") for row in candidates.values()))
        self.assertEqual(len(BINDING_MARKERS), 2)
    def test_missing_binding_rejected(self):
        next(self.pkg.rglob("*.pyd")).unlink()
        with self.assertRaises(ValueError):
            select_binding_replacements(self.app, self.pkg, self.inventory)
    def test_stock_binding_rejected(self):
        next(self.pkg.rglob("*.pyd")).write_bytes(b"original")
        with self.assertRaises(ValueError):
            select_binding_replacements(self.app, self.pkg, self.inventory)
    def test_incomplete_inventory_rejected(self):
        self.inventory["files"].pop()
        with self.assertRaises(ValueError):
            select_binding_replacements(self.app, self.pkg, self.inventory)
    def test_package_tree_unique(self):
        p = self.root / "build/package_for_wheels"
        (p / "PySide6").mkdir(parents=True)
        (p / "shiboken6").mkdir()
        self.assertEqual(package_directory(self.root), p)
        other = self.root / "build2/package_for_wheels"
        (other / "PySide6").mkdir(parents=True)
        (other / "shiboken6").mkdir()
        with self.assertRaises(RuntimeError):
            package_directory(self.root)
    def test_manifest_hash_and_full_count(self):
        f = self.root / "manifest.json"
        files = [{"path": "PyNetLab.exe", "sha256": sha(b"exe"), "type": "file"}]
        files += [{"path": f"data/{i}", "sha256": sha(b"x"), "type": "file"} for i in range(140)]
        f.write_text(json.dumps({"files": files}))
        with self.assertRaises(ValueError):
            load_manifest(f)
        with patch("validate_qt_bindings_replacement.MANIFEST_HASH", sha(f.read_bytes())):
            self.assertEqual(len(load_manifest(f)), 141)
    def test_payload_hashes_detect_changed_non_native(self):
        f = self.app / "PyNetLab.exe"
        f.write_bytes(b"original")
        manifest = {"PyNetLab.exe": sha(b"original")}
        self.assertEqual(payload_hashes(self.app, manifest), manifest)
        f.write_bytes(b"changed")
        self.assertNotEqual(payload_hashes(self.app, manifest), manifest)

if __name__ == "__main__":
    unittest.main()
