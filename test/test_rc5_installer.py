import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import build_rc5_installer as d

class InstallerTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.root=Path(t.name)
        self.app=self.root/"app";self.app.mkdir()
        self.evidence=self.root/"evidence";self.evidence.mkdir()
    def test_derive_runtime_floor(self):
        self.assertEqual(d.runtime_version("14.44.35207"),(44,35207,"14.44.35207"))
        self.assertEqual(d.runtime_version("14.45.12345\\")[:2],(45,12345))
        for bad in (None,"14.39.33520","14.44.35206","15.0.1","14.44.35207 junk"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):d.runtime_version(bad)
    def test_exact_tree_and_manifest(self):
        (self.app/"PyNetLab.exe").write_bytes(b"app")
        m=d.file_map(self.app)
        self.assertEqual(d.verify_tree(self.app,m),1)
        (self.app/"extra").write_text("extra")
        with self.assertRaises(ValueError):d.verify_tree(self.app,m)
        (self.app/"extra").unlink()
        (self.app/"PyNetLab.exe").write_bytes(b"altered")
        with self.assertRaises(ValueError):d.verify_tree(self.app,m)
        row={"path":"PyNetLab.exe","type":"file","sha256":"x"}
        self.assertEqual(d.manifest_map({"files":[row]}),{"PyNetLab.exe":"x"})
        with self.assertRaises(ValueError):d.manifest_map({"files":[row,row]})
        with self.assertRaises(ValueError):d.manifest_map({"files":[dict(row,type="symlink")]})
    def test_installed_payload_must_match_and_no_unreviewed_extra(self):
        installed=self.root/"installed";p=installed/"PyNetLab";p.mkdir(parents=True)
        (p/"PyNetLab.exe").write_bytes(b"app")
        (installed/"README.md").write_text("notice")
        payload=d.file_map(installed)
        (installed/"unins000.exe").write_bytes(b"uninstaller")
        (installed/"unins000.dat").write_bytes(b"data")
        app=d.file_map(p)
        self.assertEqual(d.verify_installed(payload,installed,app),2)
        extra=installed/"other.dll";extra.write_bytes(b"unreviewed")
        with self.assertRaises(ValueError):d.verify_installed(payload,installed,app)
        extra.unlink()
        (installed/"README.md").write_text("changed")
        with self.assertRaises(ValueError):d.verify_installed(payload,installed,app)
    def test_source_input_hash_drift(self):
        src=self.root/"sources";src.mkdir()
        archive=src/"a.tar.xz";archive.write_bytes(b"source")
        notice=src/"UPSTREAM_NOTICE_CANDIDATES.zip";notice.write_bytes(b"notice")
        archives=[{"file":"a.tar.xz","sha256":d.digest(archive)}]
        cross={"archives":archives,"notice_archive_sha256":d.digest(notice)}
        d.write_json(src/"SOURCE_CANDIDATES.json",{"archives":archives})
        d.write_json(self.evidence/"rc4-source-crosscheck.json",cross)
        self.assertEqual(d.source_inputs(src,self.evidence),notice)
        archive.write_bytes(b"changed")
        with self.assertRaises(ValueError):d.source_inputs(src,self.evidence)
    def test_d1_manifest_and_exact_new_build_gate(self):
        (self.app/"PyNetLab.exe").write_bytes(b"app")
        for i in range(140):(self.app/f"file{i}").write_bytes(str(i).encode())
        files=[{"path":k,"sha256":v,"type":"file"} for k,v in d.file_map(self.app).items()]
        mp=self.evidence/"controlled-manifest.json"
        d.write_json(mp,{"files":files})
        result={"status":"controlled onedir validation passed","application_source_commit":d.APP_COMMIT,
                "native_qt_files":17,"native_total":26,"pyz_unresolved":[],"labs_per_smoke":76,
                "installer_created":False,"public_redistribution":"HOLD","manifest_sha256":d.digest(mp),
                "exe_sha256":d.digest(self.app/"PyNetLab.exe")}
        d.write_json(self.evidence/"stage-d1-result.json",result)
        d.write_json(self.evidence/"controlled-native-map.json",{})
        d.write_json(self.evidence/"controlled-pe-inventory.json",{"count":26,"unmatched_origins":[],
         "uses_os_ucrt":True,"uses_system_msvc":True,"msvc_imports":sorted(d.MSVC_IMPORTS)})
        # The native validator has its own five focused D1 unit tests.
        with patch.object(d,"verify_frozen_native",return_value={}):
            expected,*_=d.validate_d1_input(self.app,self.evidence)
            self.assertEqual(len(expected),141)
            (self.app/"extra").write_bytes(b"x")
            with self.assertRaises(ValueError):d.validate_d1_input(self.app,self.evidence)
            (self.app/"extra").unlink()
            d.write_json(self.evidence/"stage-d1-result.json",dict(result,pyz_unresolved=["bad"]))
            with self.assertRaises(ValueError):d.validate_d1_input(self.app,self.evidence)

if __name__=="__main__":unittest.main()
