"""Platform-independent checks of Stage A replacement preflights."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from validate_qt_cpp_replacement import (REPLACE_NAMES, add_marker, expect_frozen_native,
                                         fresh_smoke, parse_lock, select_cpp_replacements,
                                         wheel_keys)


class QtReplacementStageATests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.app = self.root / "original"
        self.prefix = self.root / "rebuilt"
        self.inventory = json.loads((ROOT / "docs/license-evidence/rc4-runtime-inventory.json").read_text())
        for row in self.inventory["files"]:
            rel = row["path"]
            path = self.app / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(rel.encode())
            row["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
            if path.name in REPLACE_NAMES:
                tail = rel.split("/plugins/", 1)[1] if "/plugins/" in rel else path.name
                dest = self.prefix / ("plugins" if "/plugins/" in rel else "bin") / tail
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(b"new:" + path.read_bytes())

    def test_all_26_original_hashes_match(self):
        self.assertEqual(len(expect_frozen_native(self.app, self.inventory)), 26)

    def test_hash_drift_is_rejected(self):
        (self.app / self.inventory["files"][0]["path"]).write_bytes(b"wrong")
        with self.assertRaisesRegex(ValueError, "do not match"):
            expect_frozen_native(self.app, self.inventory)

    def test_only_11_cpp_binaries_replaced(self):
        replacements = select_cpp_replacements(self.app, self.prefix, self.inventory)
        self.assertEqual(len(replacements), 11)
        self.assertEqual({Path(rel).name for rel in replacements}, REPLACE_NAMES)
        self.assertEqual(len(expect_frozen_native(self.app, self.inventory)), 26)

    def test_missing_plugin_rejected(self):
        (self.prefix / "plugins/platforms/qwindows.dll").unlink()
        with self.assertRaises(ValueError):
            select_cpp_replacements(self.app, self.prefix, self.inventory)

    def test_identical_stock_copy_rejected(self):
        (self.prefix / "bin/Qt6Core.dll").write_bytes(
            (self.app / "_internal/PySide6/Qt6Core.dll").read_bytes())
        with self.assertRaisesRegex(ValueError, "identical"):
            select_cpp_replacements(self.app, self.prefix, self.inventory)

    def test_wheel_lock_parse_and_normalization(self):
        h = "a" * 64
        self.assertEqual(parse_lock(f"PySide6_Essentials==6.8.3 --hash=sha256:{h}\n"),
                         {("pyside6-essentials", "6.8.3", h)})
        with self.assertRaises(ValueError):
            parse_lock("PySide6_Essentials==6.8.3")

    def test_wheel_duplicate_rejected(self):
        rows = [{"package": "test", "version": "1", "filename": "test.whl", "sha256": "a"*64}
                for _ in range(9)]
        with self.assertRaises(ValueError):
            wheel_keys({"wheels": rows})

    def test_marker_patch_records_before_and_after(self):
        src = self.root / "src"
        src.mkdir()
        p = src / "test.cpp"
        p.write_text("int original;\n")
        record = add_marker(src, ("test.cpp", "Qt6Test.dll", "pynetlab_test_marker"),
                            self.root, "test")
        self.assertNotEqual(record["before"], record["after"])
        self.assertIn("pynetlab_test_marker", p.read_text())
        self.assertIn("pynetlab_test_marker", (self.root / "test-marker.patch").read_text())

    def test_stale_baseline_report_removed_before_smoke(self):
        report = self.root / "smoke-windows.json"
        report.write_text('{"status":"passed"}')
        with patch("validate_qt_cpp_replacement.run_smoke") as run:
            def check(*args):
                self.assertFalse(report.exists())
                return {"status": "passed"}
            run.side_effect = check
            fresh_smoke(self.app, self.root, "windows")


if __name__ == "__main__":
    unittest.main()
