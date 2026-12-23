"""Synthetic preflight only: no real approval, installer or network calls."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import prepare_rc6_build as gate


def digest(data):
    return hashlib.sha256(data).hexdigest()


class GateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.repo = "maintainer/TEST-PRIVATE"
        self.a = {
            "schema": 1, "status": "approved_for_controlled_evaluation",
            "public_redistribution": "HOLD",
            "evaluation_repository": self.repo,
            "rc5_installer_sha256": gate.RC5_SHA,
            "application_source_commit": gate.APP_COMMIT,
            "e3c_baseline_sha256": gate.E3C_SHA,
            "reviewer": "Synthetic test reviewer", "reviewer_role": "Synthetic qualified role", "review_reference": "Synthetic review record",
            "review_date": "2025-01-01", "source_availability_policy": "Synthetic test policy",
            "recipient_source": {"url": "https://source.test.invalid/rc6.zip", "sha256": "a"*64},
            "dispositions": {k: {"status": "approved", "reference": "Synthetic test only"}
                             for k in gate.DISPOSITIONS},
        }
        self.r = {"schema": 1, "authorization": gate.AUTHORIZATION,
                  "maintainer": "Synthetic maintainer", "requested_on": "2025-01-02"}

    def write(self):
        p, q = self.root/gate.APPROVAL, self.root/gate.REQUEST
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(self.a), encoding="utf-8")
        self.r["approval_sha256"] = gate.sha(p)
        q.write_text(json.dumps(self.r), encoding="utf-8")

    def test_missing_approval_fails(self):
        with self.assertRaisesRegex(ValueError, "HOLD"):
            gate.approval_check(self.root, self.repo, gate.BRANCH, True)

    def test_public_repo_fails_even_with_synthetic_approval(self):
        self.write()
        with self.assertRaisesRegex(ValueError, "private"):
            gate.approval_check(self.root, self.repo, gate.BRANCH, False)

    def test_original_repo_not_an_evaluation_destination(self):
        self.a["evaluation_repository"] = gate.PUBLIC_REPO
        self.write()
        with self.assertRaisesRegex(ValueError, "private"):
            gate.approval_check(self.root, gate.PUBLIC_REPO, gate.BRANCH, True)

    def test_wrong_branch_fails(self):
        self.write()
        with self.assertRaisesRegex(ValueError, "branch"):
            gate.approval_check(self.root, self.repo, "main", True)

    def test_unresolved_disposition_fails(self):
        self.a["dispositions"]["cpython_and_incorporated_inputs"]["status"] = "pending"
        self.write()
        with self.assertRaisesRegex(ValueError, "dispositions"):
            gate.approval_check(self.root, self.repo, gate.BRANCH, True)

    def test_approval_changed_after_request_fails(self):
        self.write()
        p = self.root/gate.APPROVAL
        p.write_bytes(p.read_bytes()+b"\n")
        with self.assertRaisesRegex(ValueError, "authorization"):
            gate.approval_check(self.root, self.repo, gate.BRANCH, True)

    def test_documented_source_url_required(self):
        self.a["recipient_source"]["url"] = "https://github.com/a/b/actions/runs/1/artifacts/2.zip"
        self.write()
        with self.assertRaisesRegex(ValueError, "durable"):
            gate.approval_check(self.root, self.repo, gate.BRANCH, True)

    def test_authorized_synthetic_record_passes_without_build(self):
        self.write()
        self.assertEqual(gate.approval_check(self.root, self.repo, gate.BRANCH, True), self.a)

    def test_reject_path_traversal_windows_aliases(self):
        for n in ("../a", "a/../b", "a\\b", "a/CON.txt", "a/FILE. ", "a/x:y", "/a"):
            with self.subTest(n=n), self.assertRaises(ValueError):
                gate.safe_name(n)

    def test_https_required_and_no_credentials(self):
        for u in ("http://host/a.zip", "https://u:p@host/a.zip", "https://host/a.zip?t=expired"):
            with self.subTest(u=u), self.assertRaises(ValueError):
                gate.safe_url(u)

    def test_duplicate_json_key_rejected(self):
        with self.assertRaisesRegex(ValueError,"Duplicate"):
            gate.strict_json(b'{"status":"HOLD","status":"approved"}')

    def make_bundle(self, *, wrong_member=False, alias=False, missing=False, missing_provenance=False, bad_provenance=False):
        # Replace immutable pins only within this synthetic unit test. No
        # actually approved candidate, program or real installer is generated.
        baseline = b"synthetic baseline"
        notice = b"synthetic notice"
        recipe = "scripts/test_recipe.py"
        p = self.root/recipe
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b"synthetic recipe")
        notice_path = "delivery/dependency-notices/LICENSE.txt"
        url = self.a["recipient_source"]["url"].encode()
        data = {
            gate.BASELINE: baseline,
            "README.md": b"synthetic source description",
            "recipe/"+recipe: p.read_bytes(),
            "delivery/INSTALLER_RC6_EVALUATION.txt": b"Setup source: "+url,
            "delivery/SOURCE_DELIVERY.txt": b"Source: "+url,
            "delivery/THIRD_PARTY_NOTICES.md": b"Qt LGPL; RemObjects Pascal Script https://github.com/remobjects/pascalscript",
            notice_path: notice,
            "additional-source/BUILD_WHEELS.json": b"synthetic wheel record",
            "additional-source/WHEEL_LOCK.txt": b"synthetic lock",
        }
        if missing:
            del data["delivery/SOURCE_DELIVERY.txt"]
        if missing_provenance:
            del data["additional-source/WHEEL_LOCK.txt"]
        if bad_provenance:
            data["additional-source/BUILD_WHEELS.json"] = b"changed"
        manifest = {k: digest(v) for k,v in data.items()}
        archive = self.root/"source.zip"
        with zipfile.ZipFile(archive, "w") as z:
            for k,v in data.items():
                z.writestr(k, b"tampered" if wrong_member and k == notice_path else v)
            if alias:
                z.writestr(notice_path.upper(), notice)
            z.writestr(gate.MANIFEST, json.dumps(manifest))
        self.a["recipient_source"]["sha256"] = gate.sha(archive)
        return archive, patch.multiple(gate, E3C_SHA=digest(baseline), RECIPE=(recipe,),
                                       PINNED_NOTICES={notice_path: digest(notice)},
                                       PINNED_BUILD_PROVENANCE={
                                           "additional-source/BUILD_WHEELS.json": digest(b"synthetic wheel record"),
                                           "additional-source/WHEEL_LOCK.txt": digest(b"synthetic lock")})

    def test_reviewed_bundle_readback_and_recipe_binding(self):
        z, pins = self.make_bundle()
        with pins:
            got = gate.verify_bundle(z, self.a, self.root, self.root/"reviewed")
            self.assertEqual(gate.sha(self.root/"reviewed"/gate.BASELINE), got[gate.BASELINE])
            for n in gate.PINNED_BUILD_PROVENANCE:
                self.assertEqual(gate.sha(self.root/"reviewed"/n), got[n])
            (self.root/"scripts/test_recipe.py").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "recipe differs"):
                gate.verify_bundle(z, self.a, self.root)

    def test_assemble_review_zip_never_issues_approval(self):
        baseline = self.root/"baseline.zip"
        baseline.write_bytes(b"baseline")
        delivery = self.root/"delivery"
        (delivery/"dependency-notices").mkdir(parents=True)
        (delivery/"dependency-notices/LICENSE.txt").write_bytes(b"notice")
        url = self.a["recipient_source"]["url"]
        (delivery/"INSTALLER_RC6_EVALUATION.txt").write_text("Setup source: "+url, encoding="utf-8")
        (delivery/"SOURCE_DELIVERY.txt").write_text("Source: "+url, encoding="utf-8")
        (delivery/"THIRD_PARTY_NOTICES.md").write_text(
            "Qt LGPL; RemObjects Pascal Script https://github.com/remobjects/pascalscript", encoding="utf-8")
        recipe = self.root/"recipe.py"
        recipe.write_bytes(b"recipe")
        readme = self.root/"readme.md"
        readme.write_text("Synthetic source instructions", encoding="utf-8")
        extra = self.root/"additional-source"
        extra.mkdir()
        (extra/"BUILD_WHEELS.json").write_bytes(b"synthetic wheel record")
        (extra/"WHEEL_LOCK.txt").write_bytes(b"synthetic lock")
        target = self.root/"review.zip"
        with patch.multiple(gate, E3C_SHA=gate.sha(baseline), RECIPE=("recipe.py",),
                            PINNED_NOTICES={"delivery/dependency-notices/LICENSE.txt": digest(b"notice")},
                            PINNED_BUILD_PROVENANCE={
                                "additional-source/BUILD_WHEELS.json": digest(b"synthetic wheel record"),
                                "additional-source/WHEEL_LOCK.txt": digest(b"synthetic lock")}):
            gate.assemble_review_zip(self.root, baseline, delivery, readme, extra, url, target)
            self.assertTrue(target.is_file())
            self.assertFalse((self.root/gate.APPROVAL).exists())
            self.assertFalse((self.root/gate.REQUEST).exists())
            (delivery/"SOURCE_DELIVERY.txt").unlink()
            bad = self.root/"bad.zip"
            with self.assertRaises(ValueError):
                gate.assemble_review_zip(self.root, baseline, delivery, readme, extra, url, bad)
            self.assertFalse(bad.exists())
            self.assertFalse(bad.with_name("bad.zip.incomplete").exists())

    def test_missing_original_build_provenance_fails(self):
        z, pins = self.make_bundle(missing_provenance=True)
        with pins, self.assertRaisesRegex(ValueError, "Missing reviewed notices"):
            gate.verify_bundle(z, self.a, self.root)

    def test_changed_original_build_provenance_fails(self):
        z, pins = self.make_bundle(bad_provenance=True)
        with pins, self.assertRaisesRegex(ValueError, "pinned build provenance"):
            gate.verify_bundle(z, self.a, self.root)

    def test_stage_original_build_records(self):
        z, pins = self.make_bundle()
        with pins:
            reviewed = self.root/"reviewed"
            prepared = self.root/"prepared"
            (prepared/"source").mkdir(parents=True)
            gate.verify_bundle(z, self.a, self.root, reviewed)
            gate.stage_build_provenance(reviewed, prepared)
            for n, expected in gate.PINNED_BUILD_PROVENANCE.items():
                self.assertEqual(gate.sha(prepared/"source"/Path(n).name), expected)
            with self.assertRaisesRegex(ValueError, "existing build record"):
                gate.stage_build_provenance(reviewed, prepared)

    def test_wrong_source_archive_sha_fails(self):
        z, pins = self.make_bundle()
        self.a["recipient_source"]["sha256"] = "b"*64
        with pins, self.assertRaisesRegex(ValueError, "ZIP hash changed"):
            gate.verify_bundle(z, self.a, self.root)

    def test_inner_notice_tampering_fails(self):
        z, pins = self.make_bundle(wrong_member=True)
        with pins, self.assertRaisesRegex(ValueError, "Member hash mismatch"):
            gate.verify_bundle(z, self.a, self.root)

    def test_case_collision_fails(self):
        z, pins = self.make_bundle(alias=True)
        with pins, self.assertRaisesRegex(ValueError, "case-colliding"):
            gate.verify_bundle(z, self.a, self.root)

    def test_incomplete_delivery_fails(self):
        z, pins = self.make_bundle(missing=True)
        with pins, self.assertRaisesRegex(ValueError, "Missing reviewed notices"):
            gate.verify_bundle(z, self.a, self.root)


if __name__ == "__main__":
    unittest.main()
