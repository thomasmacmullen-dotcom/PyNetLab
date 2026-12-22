"""Unit-level preflight for the RC5 immutable native replacement workflow."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import validate_rc5_replacement as e


class ReplacementChecks(unittest.TestCase):
    def test_validated_inventory_and_tampered_hash(self):
        original=e.read_json(e.ROOT/"docs/license-evidence/rc4-runtime-inventory.json")
        native=e.read_json(e.ROOT/"docs/license-evidence/rc5-d2-controlled-native-map.json")
        app={r["path"]:r["sha256"] for r in original["files"]}
        app.update({"_internal/"+k:v for k,v in native.items()})
        self.assertEqual(len(e.validated_inventory(app,native,original)["files"]),26)
        with self.assertRaises(ValueError):
            e.validated_inventory(app,{**native,"unexpected.dll":"a"*64},original)
        key=next(iter(native))
        with self.assertRaises(ValueError):
            e.validated_inventory({**app,"_internal/"+key:"0"*64},native,original)
        nonqt=next(k for k in app if k.removeprefix("_internal/") not in native)
        with self.assertRaises(ValueError):
            e.validated_inventory({**app,nonqt:"0"*64},native,original)

    def test_companion_requires_every_member_and_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            items={f"recipe/file{i}":str(i).encode() for i in range(44)}
            items["recipe/.github/workflows/test.yml"]=items.pop("recipe/file0")
            manifest=json.dumps({k:hashlib.sha256(v).hexdigest() for k,v in items.items()}).encode()
            def archive(path, values):
                with zipfile.ZipFile(path,"w") as z:
                    for k,v in values.items():z.writestr(k,v)
                    z.writestr("companion-manifest.json",manifest)
            valid=root/"valid.zip";archive(valid,items)
            digest=hashlib.sha256(manifest).hexdigest()
            with patch.multiple(e,MANIFEST_SHA=digest,COMPANION_SHA=e.digest(valid),SOURCE_HASHES={}):
                self.assertEqual(len(e.extract_companion(valid,root/"out")),44)
                self.assertTrue((root/"out/recipe/.github/workflows/test.yml").is_file())
            invalid=root/"invalid.zip";archive(invalid,{**items,"recipe/file1":b"tampered"})
            with patch.multiple(e,MANIFEST_SHA=digest,COMPANION_SHA=e.digest(invalid),SOURCE_HASHES={}):
                with self.assertRaises(ValueError):e.extract_companion(invalid,root/"bad")
            missing=root/"missing.zip";archive(missing,{k:v for k,v in items.items() if k!="recipe/file1"})
            with patch.multiple(e,MANIFEST_SHA=digest,COMPANION_SHA=e.digest(missing),SOURCE_HASHES={}):
                with self.assertRaises(ValueError):e.extract_companion(missing,root/"missing")

    def test_generated_support_bytes_must_match(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);rows=[]
            for package in ("PySide6","shiboken6"):
                rel=f"{package}/__init__.py"
                p=root/"Lib/site-packages"/rel;p.parent.mkdir(parents=True);p.write_text(package)
                rows.append({"module":package,"status":"compiled source match","candidates":[{
                    "origin":"controlled CMake package site","source_path_within_origin":rel,
                    "source_sha256":e.digest(p)}]})
            self.assertEqual(len(e.verify_support(root,rows)),2)
            p.write_text("altered")
            with self.assertRaises(ValueError):e.verify_support(root,rows)


if __name__=="__main__":
    unittest.main()
