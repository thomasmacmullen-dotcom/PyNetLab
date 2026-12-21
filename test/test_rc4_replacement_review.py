"""Platform-independent checks for the RC4 replacement harness preflight."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from validate_rc4_replacement import checked_file, verify_inputs, validate
from review_rc4_source_candidates import MAPPING


class ReplacementPreflightTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.original = self.root / "original"
        self.replacements = self.root / "replacement"
        self.inventory = json.loads((ROOT / "docs/license-evidence/rc4-runtime-inventory.json").read_text())
        for row in self.inventory["files"]:
            path = row["path"]
            old = self.original / path
            old.parent.mkdir(parents=True, exist_ok=True)
            old.write_bytes(path.encode())
            row["sha256"] = hashlib.sha256(old.read_bytes()).hexdigest()
            if path.split("/")[-1] in MAPPING:
                new = self.replacements / path
                new.parent.mkdir(parents=True, exist_ok=True)
                new.write_bytes(b"rebuilt:" + old.read_bytes())

    def test_preflight_lists_all_native_and_replacement_files(self):
        baseline, changed = verify_inputs(self.original, self.replacements, self.inventory)
        self.assertEqual(len(baseline), 26)
        self.assertEqual(len(changed), 17)

    def test_modified_baseline_rejected(self):
        (self.original / self.inventory["files"][0]["path"]).write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "Original native hash mismatch"):
            verify_inputs(self.original, self.replacements, self.inventory)

    def test_missing_replacement_rejected(self):
        path = next(p for p in self.replacements.rglob("*.dll"))
        path.unlink()
        with self.assertRaisesRegex(ValueError, "Missing or escaping"):
            verify_inputs(self.original, self.replacements, self.inventory)

    def test_stock_qt_copy_rejected(self):
        for row in self.inventory["files"]:
            if row["path"].split("/")[-1] in MAPPING:
                (self.replacements / row["path"]).write_bytes((self.original / row["path"]).read_bytes())
        with self.assertRaisesRegex(ValueError, "No changed binary"):
            verify_inputs(self.original, self.replacements, self.inventory)

    def test_existing_destination_rejected(self):
        with self.assertRaisesRegex(ValueError, "nonexistent destination"):
            validate(self.original, self.replacements, self.original, self.inventory, self.root / "provenance.txt")

    def test_traversal_rejected(self):
        with self.assertRaisesRegex(ValueError, "Invalid relative"):
            checked_file(self.original, "../anything")


if __name__ == "__main__":
    unittest.main()
