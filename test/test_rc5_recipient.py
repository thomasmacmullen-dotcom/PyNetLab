"""Fail-closed recipient package and source marker tests (platform independent)."""
import __future__
import hashlib
import os
from pathlib import Path
import sys
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from assemble_rc5_recipient import safe_parts, checked_extract, safe_members
from reconstruct_rc5_recipient import MARKERS, MARKER_ENV, modify_support, verification_command, matching_modified_code, require_markers, marker_addition


class RecipientVerificationTests(unittest.TestCase):
    def test_unsafe_paths(self):
        for bad in ("../bad", "/bad", "a/../b", "a\\b", "c:bad", "a//b", "a."):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                safe_parts(bad)

    def test_zip_collision_and_tamper_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            zpath = root/"a.zip"
            with zipfile.ZipFile(zpath,"w") as z:
                z.writestr("file", "A")
                z.writestr("FILE", "B")
            with zipfile.ZipFile(zpath) as z, self.assertRaises(ValueError):
                safe_members(z)
            with zipfile.ZipFile(zpath,"w") as z:
                z.writestr("file", "A")
            with zipfile.ZipFile(zpath) as z, self.assertRaises(ValueError):
                checked_extract(z,root/"out",{"file":"0"*64})

    def test_isolated_recipe_verification_imports_extracted_app(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            script_dir = root/"recipe/scripts"
            script_dir.mkdir(parents=True)
            app_source = root/"app"
            package = app_source/"pynetlab"
            package.mkdir(parents=True)
            (package/"__init__.py").write_text("VERSION = 'extracted'\n", encoding="utf-8")
            (script_dir/"build_distribution.py").write_text(
                "import sys\nfrom pathlib import Path\nsys.path.insert(0, str(Path(__file__).resolve().parents[1]))\n"
                "from pynetlab import VERSION\n", encoding="utf-8")
            script = script_dir/"validate.py"
            script.write_text(
                "import sys\nfrom build_distribution import VERSION\n"
                "assert sys.flags.isolated\nassert VERSION == 'extracted'\n"
                "assert sys.argv[1:] == ['--verify-only', 'some value']\nprint('verified')\n",
                encoding="utf-8")
            checkout = root/"untrusted-checkout"
            checkout.mkdir()
            (checkout/"pynetlab.py").write_text("raise RuntimeError('wrong application source')\n", encoding="utf-8")
            env = {**os.environ, "PYTHONPATH": str(checkout)}
            result = subprocess.run(verification_command(sys.executable,script,app_source,
                                    "--verify-only", "some value"), cwd=checkout, env=env,
                                    capture_output=True, text=True, check=True)
            self.assertEqual(result.stdout.strip(), "verified")

    def test_modified_bytecode_comparison_does_not_inherit_future_flags(self):
        source = b"def sample(n: int) -> str:\n    return str(n)\n" + marker_addition("probe", "changed")
        exact = compile(source, "frozen-path", "exec", dont_inherit=True, optimize=0)
        result = matching_modified_code("probe", source, exact)
        self.assertIn(0, result["matching_optimize_levels"])
        self.assertEqual(result["source_sha256"], hashlib.sha256(source).hexdigest())
        inherited = compile(source, "frozen-path", "exec", dont_inherit=True,
                            flags=__future__.annotations.compiler_flag, optimize=0)
        with self.assertRaises(ValueError):
            matching_modified_code("probe", source, inherited)
        with self.assertRaises(ValueError):
            matching_modified_code("probe", source.replace(b"changed", b"wrong"), exact)

    def test_marker_evidence_fails_if_missing_or_wrong(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            with self.assertRaises(ValueError):
                require_markers(root, {"probe":"changed"})
            (root/"probe.marker").write_text("wrong", encoding="utf-8")
            with self.assertRaises(ValueError):
                require_markers(root, {"probe":"changed"})
            (root/"probe.marker").write_text("changed", encoding="utf-8")
            self.assertEqual(require_markers(root, {"probe":"changed"}), {"probe.marker":"changed"})

    def test_modified_support_proof_and_opt_in(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            site = root/"venv/Lib/site-packages"
            marker_dir = root/"markers"
            marker_dir.mkdir()
            evidence = root/"ev"
            evidence.mkdir()
            old = b"VALUE = 42\n"
            rows = []
            for module in MARKERS:
                rel = f"{module}/__init__.py"
                path = site/rel
                path.parent.mkdir(parents=True)
                path.write_bytes(old)
                rows.append({"module":module,"status":"compiled source match","candidates":[{
                    "origin":"controlled CMake package site","source_path_within_origin":rel,
                    "source_sha256":hashlib.sha256(old).hexdigest()}]})
            modified = modify_support(site,rows,evidence)
            self.assertEqual(len(modified),2)
            with patch.dict(os.environ,{MARKER_ENV:str(marker_dir)}):
                with patch.object(sys,"frozen",False,create=True):
                    for r in modified:
                        exec(compile((site/r["source"]).read_bytes(),r["source"],"exec"),{})
                self.assertEqual(list(marker_dir.iterdir()),[])
                with patch.object(sys,"frozen",True,create=True):
                    for r in modified:
                        ns = {}
                        exec(compile((site/r["source"]).read_bytes(),r["source"],"exec"),ns)
                        self.assertEqual(ns["VALUE"],42)
            self.assertEqual({p.name:p.read_text() for p in marker_dir.iterdir()},
                             {k+".marker":v for k,v in MARKERS.items()})
            with self.assertRaises(ValueError):
                modify_support(site,rows,evidence)


if __name__ == "__main__":
    unittest.main()
