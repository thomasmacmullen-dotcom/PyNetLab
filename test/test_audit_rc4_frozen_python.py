import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import audit_rc4_frozen_python as a


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_source_matches_filename_independent(self):
        p = self.root / "pkg.py"
        p.write_text("def f(x):\n    return x + 1\n")
        row = a.compare_code("pkg", compile(p.read_bytes(), "another/location", "exec"),
                             [("known", self.root)])
        self.assertEqual(row["status"], "compiled source match")

    def test_changed_nested_bytecode_unresolved(self):
        (self.root / "pkg.py").write_text("def f(x):\n    return x + 1\n")
        row = a.compare_code("pkg", compile("def f(x):\n    return x + 2\n", "x", "exec"),
                             [("known", self.root)])
        self.assertEqual(row["status"], "unresolved source correspondence")

    def test_fake_module_root_and_declared_header(self):
        site = self.root / "site"
        fake = site / "PyInstaller" / "fake-modules"
        package = fake / "_pyi_rth_utils"
        package.mkdir(parents=True)
        source = b"# SPDX-License-Identifier: Apache-2.0\nx = 1\n"
        (package / "__init__.py").write_bytes(source)
        (package / "qt.py").write_bytes(source)
        for module, relative in [("_pyi_rth_utils", "_pyi_rth_utils/__init__.py"),
                                 ("_pyi_rth_utils.qt", "_pyi_rth_utils/qt.py")]:
            code = compile(source, "frozen", "exec")
            self.assertEqual(a.compare_code(module, code, [("site", site)])["status"],
                             "unresolved source correspondence")
            row = a.compare_code(module, code, [("site", site), ("fake", fake)])
            self.assertEqual(row["status"], "compiled source match")
            self.assertEqual(row["candidates"][0]["source_path_within_origin"], relative)
            self.assertEqual(row["candidates"][0]["declared_spdx"], ["Apache-2.0"])

    def test_namespace_and_unknown(self):
        self.assertEqual(a.compare_code("foo", None, [])["status"], "namespace/no embedded code")
        self.assertEqual(a.compare_code("foo", b"code", [])["status"], "unexpected embedded object")
        self.assertEqual(a.possible_sources("../outside", [("x", self.root)]), [])

    def test_manifest_rejects_extra_or_drift(self):
        p = self.root / "a"
        p.write_bytes(b"known")
        m = {"a": a.digest(p)}
        self.assertEqual(a.verify_app(self.root, m), m)
        (self.root / "extra").write_text("x")
        with self.assertRaises(ValueError):
            a.verify_app(self.root, m)
        (self.root / "extra").unlink()
        p.write_bytes(b"changed")
        with self.assertRaises(ValueError):
            a.verify_app(self.root, m)

    def test_frozen_manifest_identity(self):
        p = self.root / "manifest.json"
        p.write_text(json.dumps({"files": [{"type":"file", "path":str(i), "sha256":"x"} for i in range(141)]}))
        with self.assertRaises(ValueError):
            a.manifest_for(p)
        with patch.object(a, "MANIFEST", a.digest(p)):
            self.assertEqual(len(a.manifest_for(p)), 141)

    def test_wheel_hashes(self):
        p = self.root / "a.whl"
        p.write_bytes(b"wheel")
        expected = [{"filename":"a.whl", "sha256":a.digest(p)}]
        self.assertEqual(a.wheel_records(self.root, expected), {"a.whl":a.digest(p)})
        p.write_bytes(b"drift")
        with self.assertRaises(ValueError):
            a.wheel_records(self.root, expected)

    def test_notice_code_and_drift(self):
        installed = self.root / "installed"
        notices = installed / "dependency-notices"
        evidence = self.root / "evidence"
        for root in (notices, evidence):
            root.mkdir(parents=True)
            (root / "LICENSE.txt").write_bytes(b"notice")
            (root / "miscollected.py").write_bytes(b"code")
        rows = a.notice_records(installed, evidence)
        self.assertEqual({r["classification"] for r in rows}, {"notice candidate","code/non-notice candidate"})
        (notices / "LICENSE.txt").write_bytes(b"changed")
        with self.assertRaises(ValueError):
            a.notice_records(installed, evidence)

if __name__ == "__main__":
    unittest.main()
