"""Fail-closed recipient package and source marker tests (platform independent)."""
import hashlib
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from assemble_rc5_recipient import safe_parts, checked_extract, safe_members
from reconstruct_rc5_recipient import MARKERS, MARKER_ENV, modify_support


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
