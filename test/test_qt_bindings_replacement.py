import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from validate_qt_bindings_replacement import (
    BINDING_NAMES, BINDING_MARKERS, BINDING_INSTALL_PATHS, load_manifest,
    select_binding_replacements, binding_install_directory, binding_build_command,
    payload_hashes,
)

def sha(data):
    return hashlib.sha256(data).hexdigest()


class BindingReplacementTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.app, self.install = self.root / "app", self.root / "install"
        self.app.mkdir()
        self.install.mkdir()
        self.inventory = {"files": []}
        for name in BINDING_NAMES:
            package = "shiboken6" if name.lower().startswith("shiboken") else "PySide6"
            tail = package + "/" + name
            path = "_internal/" + tail
            for root, rel, data in ((self.app, path, b"original"),
                    (self.install, BINDING_INSTALL_PATHS[tail], b"rebuild")):
                p = root / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(data)
            self.inventory["files"].append({"path": path, "sha256": sha(b"original")})
    def test_six_distinct_binding_paths(self):
        candidates = select_binding_replacements(self.app, self.install, self.inventory)
        self.assertEqual(len(candidates), 6)
        self.assertTrue(all(row[2] == sha(b"rebuild") for row in candidates.values()))
        self.assertEqual(len(BINDING_MARKERS), 2)
        for rel, (_, rebuilt, _) in candidates.items():
            self.assertEqual(rebuilt, self.install / BINDING_INSTALL_PATHS[rel.removeprefix("_internal/")])
        self.assertEqual({p.name for p in (self.install / "bin").glob("*.dll")},
                         {"pyside6.abi3.dll", "shiboken6.abi3.dll"})
    def test_missing_binding_rejected(self):
        next(self.install.rglob("*.pyd")).unlink()
        with self.assertRaises(ValueError):
            select_binding_replacements(self.app, self.install, self.inventory)
    def test_stock_binding_rejected(self):
        next(self.install.rglob("*.pyd")).write_bytes(b"original")
        with self.assertRaises(ValueError):
            select_binding_replacements(self.app, self.install, self.inventory)
    def test_incomplete_inventory_rejected(self):
        self.inventory["files"].pop()
        with self.assertRaises(ValueError):
            select_binding_replacements(self.app, self.install, self.inventory)
    def test_duplicate_inventory_path_rejected(self):
        self.inventory["files"].append(self.inventory["files"][0].copy())
        with self.assertRaises(ValueError):
            select_binding_replacements(self.app, self.install, self.inventory)
    def test_wrong_package_path_rejected(self):
        self.inventory["files"][0]["path"] = "_internal/Unexpected/" + Path(self.inventory["files"][0]["path"]).name
        with self.assertRaises(ValueError):
            select_binding_replacements(self.app, self.install, self.inventory)
    def test_install_prefix_unique_and_no_packaging_fallback(self):
        p = self.root / "build/venva/install"
        p.mkdir(parents=True)
        wheel_root = self.root / "build/venva/package_for_wheels"
        (wheel_root / "PySide6").mkdir(parents=True)
        (wheel_root / "shiboken6").mkdir()
        self.assertEqual(binding_install_directory(self.root), p)
        other = self.root / "build/other/install"
        other.mkdir(parents=True)
        with self.assertRaises(RuntimeError):
            binding_install_directory(self.root)
        other.rmdir()
        p.rmdir()
        with self.assertRaises(RuntimeError):
            binding_install_directory(self.root)
    def test_wheel_layout_not_accepted_as_native_install(self):
        tail = "PySide6/QtCore.pyd"
        (self.install / BINDING_INSTALL_PATHS[tail]).unlink()
        wheel_file = self.install / tail
        wheel_file.parent.mkdir()
        wheel_file.write_bytes(b"rebuild")
        with self.assertRaises(ValueError):
            select_binding_replacements(self.app, self.install, self.inventory)
    def test_native_build_command_skips_only_packaging(self):
        command = binding_build_command(Path("python.exe"), Path("qt"), 4)
        self.assertEqual(command[:3], [Path("python.exe"), "setup.py", "build"])
        self.assertIn("--skip-packaging", command)
        self.assertIn("--module-subset=Core,Gui,Widgets", command)
        self.assertIn("--limited-api=yes", command)
        self.assertIn("--parallel=4", command)
        self.assertNotIn("--skip-cmake", command)
        self.assertNotIn("--only-package", command)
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
