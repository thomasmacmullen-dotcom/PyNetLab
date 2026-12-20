"""Release metadata, license and bundle inventory checks."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from pynetlab import __version__, display_version
from pynetlab.resources import resource_path
from pynetlab.lab_catalog import discover_labs
from scripts.build_distribution import bundle_manifest, sha256_file

ROOT = Path(__file__).resolve().parents[1]


class ReleaseMetadataTests(unittest.TestCase):
    def test_license_and_notice(self):
        license_text = resource_path("LICENSE").read_text(encoding="utf-8")
        self.assertIn("MIT License", license_text)
        self.assertIn("Copyright (c) 2026 Thomas MacMullen", license_text)
        self.assertIn("THE SOFTWARE IS PROVIDED", license_text)
        notice = (ROOT / "packaging/THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")
        self.assertIn("6.8.3", notice)
        self.assertIn("LGPLv3", notice)
        self.assertIn("corresponding source", notice)
        self.assertIn("MIT", notice)

    def test_metadata_and_frozen_scope(self):
        windows = (ROOT / "packaging/windows_version.txt").read_text(encoding="utf-8")
        start = (ROOT / "packaging/START_HERE.txt").read_text(encoding="utf-8")
        self.assertIn(display_version(), start)
        self.assertIn(display_version().replace("1.0 ", "1.0.0 "), windows)
        self.assertEqual(len(discover_labs()), 76)
        self.assertIn("license: MIT", (ROOT / "CITATION.cff").read_text(encoding="utf-8"))
        self.assertTrue(resource_path("docs", "RELEASE_CHECKLIST.md").is_file())

    def test_manifest_hashes_and_relative_paths(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "plugins").mkdir()
            payload = root / "plugins" / "example.dll"
            payload.write_bytes(b"test payload")
            (root / "PyNetLab").write_bytes(b"app")
            files = bundle_manifest(root)
            records = {record["path"]: record for record in files}
            self.assertEqual(set(records), {"PyNetLab", "plugins/example.dll"})
            record = records["plugins/example.dll"]
            self.assertEqual(record["bytes"], 12)
            self.assertEqual(record["sha256"], hashlib.sha256(b"test payload").hexdigest())
            self.assertEqual(sha256_file(payload), record["sha256"])
            self.assertEqual(json.loads(json.dumps(files)), files)
