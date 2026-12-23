"""Prepare hash-bound RC6 inputs; never compile or publish an executable."""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import urllib.parse
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
RC5_SHA = "083d3a1b599030390c56abc4fb9532ce44c4cfffb9a8421006cfc0cb3ec54521"
APP_COMMIT = "eec60b5df6b9e32b2a8880d6cccc90302dec9437"
E3C_SHA = "f2133d6b06fe77cf895e3ca908d6814606e6f9fa136b243bef23015a3d7d487d"
BASELINE = "baseline/PyNetLab-RC5-E3C-Recipient-Source-Candidate.zip"
MANIFEST = "rc6-recipient-manifest.json"
BRANCH = "windows-rc5-controlled-evaluation"
PUBLIC_REPO = "thomasmacmullen-dotcom/PyNetLab"
APPROVAL = "packaging/rc6/APPROVAL.json"
REQUEST = "packaging/rc6/BUILD_REQUEST.json"
AUTHORIZATION = "AUTHORIZE_RC6_CONTROLLED_EVALUATION_ONLY"
DISPOSITIONS = (
    "ownership_and_mit", "qt_pyside_shiboken_and_incorporated_inputs",
    "cpython_and_incorporated_inputs", "pyinstaller", "inno_and_pascalscript",
    "microsoft_toolchain_and_external_runtime", "third_party_notices",
    "corresponding_source_and_reconstruction", "durable_recipient_delivery",
)
RECIPE = (
    ".github/workflows/windows-rc6-controlled-evaluation.yml",
    "scripts/prepare_rc6_build.py", "scripts/build_rc6_installer.py",
    "scripts/assemble_rc5_recipient.py", "scripts/build_rc5_controlled.py",
    "scripts/build_rc5_installer.py", "scripts/validate_qt_cpp_replacement.py",
    "scripts/validate_qt_bindings_replacement.py", "scripts/review_rc4_source_candidates.py",
    "scripts/validate_rc4_replacement.py", "scripts/audit_rc4_frozen_python.py",
    "scripts/verify_rc3_source_archive.py", "scripts/build_distribution.py",
    "scripts/windows_runtime_inventory.py", "packaging/pynetlab_rc5_controlled.spec",
    "packaging/rc5-binding-build-lock.txt", "packaging/rc5-freezer-lock.txt",
    "packaging/windows_installer_rc6.iss", "packaging/windows_payload.py",
    "assets/pynetlab.ico", "docs/license-evidence/rc4-report.json",
    "docs/license-evidence/rc3-wheel-provenance.json",
    "docs/license-evidence/rc4-runtime-inventory.json",
    "docs/license-evidence/rc4-qt-notice-triage.json",
    "test/test_rc6_gate.py", "docs/WINDOWS_RC6_GATED_BUILD.md",
)
DELIVERY = {
    "delivery/INSTALLER_RC6_EVALUATION.txt", "delivery/THIRD_PARTY_NOTICES.md",
    "delivery/SOURCE_DELIVERY.txt",
}
PINNED_NOTICES = {
    "delivery/dependency-notices/Python-LICENSE.txt": "e502c6b880ff58d614901495a9009c136539cd0b1e2a2abb8fc00b934c203419",
    "delivery/dependency-notices/Inno-Setup-6.7.1-LICENSE.txt": "2e5346868c2a18434489824e11d65c3031620f792fefc415d05f19cd441abf5c",
    "delivery/dependency-notices/LGPL-3.0-only.txt": "da7eabb7bafdf7d3ae5e9f223aa5bdc1eece45ac569dc21b3b037520b4464768",
    "delivery/dependency-notices/GPL-3.0-only.txt": "8ceb4b9ee5adedde47b31e975c1d90c73ad27b6b165a1dcd80c7c545eb65b903",
    "delivery/dependency-notices/RemObjects-Pascal-Script-LICENSE.md": "a08799bb2385a3af99a9bbb7c746d0ad9ac7dd07be0fb1473f2f4d1dc3e11bd1",
}
# The retained RC3/RC4 provenance and lock were omitted by the D2 companion.
# Pin their original bytes independently; do not synthesize the comparison input.
PINNED_BUILD_PROVENANCE = {
    "additional-source/BUILD_WHEELS.json": "dffddebc203619c57b759109c7a697186f996ac3b842efb4e8a725848d2f369d",
    "additional-source/WHEEL_LOCK.txt": "76bd02d9b73626a6e02b0ccb1147640b30400a6f115154fa5573c5555f416be0",
}
MAX_BYTES = 3 * 1024**3


def require(condition, why):
    if not condition:
        raise ValueError(why)


def strict_json(raw):
    def pairs(items):
        out = {}
        for k, v in items:
            require(k not in out, "Duplicate JSON key")
            out[k] = v
        return out
    return json.loads(raw, object_pairs_hook=pairs)


def sha(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def is_sha(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def real_text(value):
    return isinstance(value, str) and bool(value.strip()) and not re.search(
        r"\b(?:PENDING|PLACEHOLDER|TODO|TBD|UNAPPROVED)\b|<[^>]+>", value, re.I)


def iso_date(value):
    try:
        return isinstance(value, str) and dt.date.fromisoformat(value).isoformat() == value and dt.date.fromisoformat(value) <= dt.date.today()
    except ValueError:
        return False


def safe_url(url, redirect=False):
    require(isinstance(url, str), "Source URL is missing")
    u = urllib.parse.urlsplit(url)
    require(u.scheme == "https" and u.hostname and not u.username and not u.password and
            not u.fragment and not any(c.isspace() for c in url),
            "Source URL must be direct HTTPS without credentials")
    if not redirect:
        require(not u.query and "/actions/" not in u.path.lower() and u.path.lower().endswith(".zip")
                and u.hostname.lower() not in {"example.com", "example.org", "example.invalid"},
                "Use a durable ZIP URL, not a temporary Actions artifact or signed link")
    return url


def approval_check(root, repo, branch, private):
    require(private is True and repo.casefold() != PUBLIC_REPO.casefold(),
            "RC6 may build only in a separate private evaluation repository")
    require(branch == BRANCH, "Unexpected evaluation branch")
    p, q = root / APPROVAL, root / REQUEST
    require(p.is_file() and q.is_file() and not p.is_symlink() and not q.is_symlink(), "HOLD: actual approval and maintainer build request are required")
    approval_bytes = p.read_bytes()
    a, r = strict_json(approval_bytes), strict_json(q.read_bytes())
    require(a.get("schema") == 1 and a.get("status") == "approved_for_controlled_evaluation"
            and a.get("public_redistribution") == "HOLD", "Approval is not for RC6 controlled evaluation")
    require(a.get("rc5_installer_sha256") == RC5_SHA and a.get("application_source_commit") == APP_COMMIT
            and a.get("e3c_baseline_sha256") == E3C_SHA, "Approval does not cover the frozen baseline")
    require(a.get("evaluation_repository") == repo, "Wrong private evaluation destination")
    for k in ("reviewer", "reviewer_role", "review_reference", "source_availability_policy"):
        require(real_text(a.get(k)), f"Missing approved review field: {k}")
    require(iso_date(a.get("review_date")), "Invalid review date")
    dispositions = a.get("dispositions", {})
    require(isinstance(dispositions, dict) and set(dispositions) == set(DISPOSITIONS)
            and all(isinstance(d, dict) and d.get("status") == "approved" and real_text(d.get("reference"))
                    for d in dispositions.values()), "All review dispositions must be explicitly approved and referenced")
    s = a.get("recipient_source", {})
    require(isinstance(s, dict) and is_sha(s.get("sha256")), "Missing exact reviewed recipient ZIP hash")
    safe_url(s.get("url"))
    require(r.get("schema") == 1 and r.get("authorization") == AUTHORIZATION and
            r.get("approval_sha256") == hashlib.sha256(approval_bytes).hexdigest() and
            real_text(r.get("maintainer")) and iso_date(r.get("requested_on")),
            "No explicit maintainer authorization bound to the exact approval record")
    require(dt.date.fromisoformat(r["requested_on"]) >= dt.date.fromisoformat(a["review_date"]),
            "Build authorization predates review")
    return a


def event_context():
    p = os.environ.get("GITHUB_EVENT_PATH")
    require(bool(p), "Use the designated private GitHub Actions workflow")
    event = strict_json(Path(p).read_bytes())
    repo = event.get("repository", {})
    return os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_REF_NAME"], (
        repo.get("private") is True and repo.get("visibility") in (None, "private")
        and repo.get("full_name") == os.environ["GITHUB_REPOSITORY"])


def safe_name(name):
    parts = name.split("/")
    reserved = re.compile(r"^(?:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\.|$)", re.I)
    require(all(p and p not in {".", ".."} and not p.endswith((".", " ")) and
                not re.search(r'[\\:<>|"\x00-\x1f?*]', p) and not reserved.match(p)
                for p in parts), f"Unsafe Windows archive path: {name!r}")
    return name


def permitted(name):
    if name in DELIVERY or name == BASELINE or name == "README.md":
        return True
    if name.startswith("recipe/"):
        return name.removeprefix("recipe/") in RECIPE
    if name.startswith("additional-source/"):
        return True
    if name.startswith("delivery/dependency-notices/"):
        # Only license/document files go into the installer; no scripts/binaries.
        return PurePosixPath(name).suffix.lower() in {"", ".txt", ".md", ".rst", ".license", ".notice", ".apache", ".bsd", ".html", ".json", ".mit", ".gpl", ".lgpl"}
    return False


def verify_bundle(path, approved, root, destination=None):
    """Verify every reviewed member and exact recipe. Do not execute/archive code."""
    require(sha(path) == approved["recipient_source"]["sha256"], "Recipient ZIP hash changed")
    with zipfile.ZipFile(path) as z:
        info = z.infolist()
        names = [safe_name(i.filename) for i in info]
        require(len(names) == len(set(n.casefold() for n in names)), "Duplicate or case-colliding archive paths")
        require(all(not i.is_dir() and not stat.S_ISLNK(i.external_attr >> 16)
                    and not i.flag_bits & 1 for i in info),
                "Directories, encrypted members and links are not allowed")
        require(sum(i.file_size for i in info) <= MAX_BYTES, "Recipient package expands beyond limit")
        files = strict_json(z.read(MANIFEST))
        require(isinstance(files, dict) and set(names) == set(files) | {MANIFEST}
                and MANIFEST not in files and all(is_sha(h) and permitted(n) for n, h in files.items()),
                "Unexpected recipient manifest or member type")
        required = (DELIVERY | {BASELINE, "README.md"} | set(PINNED_NOTICES) |
                    set(PINNED_BUILD_PROVENANCE) | {"recipe/" + p for p in RECIPE})
        require(required <= set(files), "Missing reviewed notices, baseline, build provenance or recipe")
        require(files[BASELINE] == E3C_SHA and all(files[n] == h for n, h in PINNED_NOTICES.items()),
                "Original pinned notice or E3C source hash changed")
        require(all(files[n] == h for n, h in PINNED_BUILD_PROVENANCE.items()),
                "Original pinned build provenance hash changed")
        for rel in RECIPE:
            local = root / rel
            require(local.is_file() and not local.is_symlink() and sha(local) == files["recipe/" + rel],
                    f"Checked-out recipe differs from reviewed source: {rel}")
        for n, h in files.items():
            with z.open(n) as f:
                require(hashlib.file_digest(f, "sha256").hexdigest() == h, f"Member hash mismatch: {n}")
        source = approved["recipient_source"]["url"]
        text = {n: z.read(n).decode("utf-8-sig") for n in DELIVERY}
        for n in DELIVERY:
            require(text[n].strip() and not re.search(r"\b(?:TBD|TODO|PLACEHOLDER)\b|\[INSERT", text[n], re.I),
                    f"Unfinished recipient text: {n}")
        require(source in text["delivery/SOURCE_DELIVERY.txt"] and
                source in text["delivery/INSTALLER_RC6_EVALUATION.txt"],
                "Approved source location must be visible during setup and after install")
        require("RemObjects Pascal Script" in text["delivery/THIRD_PARTY_NOTICES.md"] and
                "https://github.com/remobjects/pascalscript" in text["delivery/THIRD_PARTY_NOTICES.md"] and
                "Qt" in text["delivery/THIRD_PARTY_NOTICES.md"] and
                "LGPL" in text["delivery/THIRD_PARTY_NOTICES.md"],
                "Required visible attribution/source-review markers are missing")
        if destination is not None:
            destination.mkdir(parents=True, exist_ok=False)
            for n in sorted(files):
                if n == BASELINE or n.startswith("delivery/") or n in PINNED_BUILD_PROVENANCE:
                    p = destination.joinpath(*n.split("/"))
                    p.parent.mkdir(parents=True, exist_ok=True)
                    with z.open(n) as f, p.open("xb") as out:
                        shutil.copyfileobj(f, out)
                    require(sha(p) == files[n], f"Extracted file changed: {n}")
        return files


class HttpsOnly(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        safe_url(newurl, redirect=True)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def download(approved, target):
    source = approved["recipient_source"]
    req = urllib.request.Request(safe_url(source["url"]), headers={"User-Agent": "PyNetLab-RC6-review"})
    opener = urllib.request.build_opener(HttpsOnly())
    target.parent.mkdir(parents=True, exist_ok=True)
    total = 0
    with opener.open(req, timeout=90) as f, target.open("xb") as out:
        safe_url(f.geturl(), redirect=True)
        while chunk := f.read(1024 * 1024):
            total += len(chunk)
            require(total <= MAX_BYTES, "Download exceeds size limit")
            out.write(chunk)
    require(sha(target) == source["sha256"], "Signed-out source download hash mismatch")


def stage_build_provenance(reviewed, prepared):
    """Restore original records omitted by the historical companion, fail closed."""
    source = prepared / "source"
    require(source.is_dir() and not source.is_symlink(), "Prepared source directory missing")
    for name, expected in PINNED_BUILD_PROVENANCE.items():
        original = reviewed.joinpath(*safe_name(name).split("/"))
        target = source / PurePosixPath(name).name
        require(original.is_file() and not original.is_symlink() and sha(original) == expected,
                f"Original build provenance missing or changed: {name}")
        require(not target.exists() and not target.is_symlink(), f"Unexpected existing build record: {target.name}")
        with original.open("rb") as data, target.open("xb") as out:
            shutil.copyfileobj(data, out)
        require(sha(target) == expected, f"Staged build provenance changed: {target.name}")


def prepare(root, output, approved):
    require(not output.exists(), "RC6 input directory must be fresh")
    output.mkdir(parents=True)
    archive = output / "approved-recipient-source.zip"
    download(approved, archive)
    files = verify_bundle(archive, approved, root, output / "reviewed")
    from assemble_rc5_recipient import unpack, prepare as prepare_baseline
    unpack(output / "reviewed" / BASELINE, E3C_SHA, output / "baseline")
    prepare_baseline(output / "baseline", output / "prepared")
    stage_build_provenance(output / "reviewed", output / "prepared")
    (output / "approved-files.json").write_text(json.dumps(files, indent=2) + "\n", encoding="utf-8")
    print("Approved source and all recipient notice bytes verified; no installer created.")


def assemble_review_zip(root, baseline, delivery, readme, extra, url, target):
    """Assemble review input locally, without issuing an approval or build request."""
    safe_url(url)
    require(sha(baseline) == E3C_SHA, "Use the exact pinned E3C source ZIP")
    paths = {BASELINE: baseline, "README.md": readme}
    paths.update({"recipe/" + n: root / n for n in RECIPE})
    for folder, prefix in ((delivery, "delivery/"), (extra, "additional-source/")):
        if folder is None:
            continue
        require(folder.is_dir() and not folder.is_symlink(), f"Invalid review input directory: {folder}")
        for p in sorted(folder.rglob("*")):
            require(not p.is_symlink(), f"Review input must not contain symlinks: {p}")
            if p.is_file():
                n = prefix + p.relative_to(folder).as_posix()
                require(permitted(safe_name(n)), f"Unexpected review input: {n}")
                paths[n] = p
    require(all(p.is_file() and not p.is_symlink() for p in paths.values()), "Missing or unsafe review recipe/input")
    hashes = {n: sha(p) for n, p in sorted(paths.items())}
    require(len(hashes) == len(set(n.casefold() for n in hashes)), "Case-colliding review input")
    # Fail validation without leaving a misleading completed ZIP.
    require(not target.exists(), "Review ZIP must not already exist")
    tmp = target.with_name(target.name + ".incomplete")
    require(not tmp.exists(), "Remove incomplete review ZIP first")
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        with zipfile.ZipFile(tmp, "x", compression=zipfile.ZIP_DEFLATED) as z:
            for n, p in sorted(paths.items()):
                z.write(p, n, compress_type=zipfile.ZIP_STORED if n.endswith((".zip", ".tar.gz", ".tar.xz")) else zipfile.ZIP_DEFLATED)
            z.writestr(MANIFEST, json.dumps(hashes, indent=2, sort_keys=True) + "\n")
        verify_bundle(tmp, {"recipient_source": {"url": url, "sha256": sha(tmp)}}, root)
        tmp.rename(target)
    finally:
        tmp.unlink(missing_ok=True)
    print(f"Review-only source ZIP: {target.name} SHA-256 {sha(target)}; no approval issued.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["check", "prepare", "assemble-review-zip"])
    p.add_argument("--output", type=Path)
    for name in ("baseline", "delivery", "readme", "additional-source"):
        p.add_argument("--"+name, type=Path)
    p.add_argument("--url")
    args = p.parse_args()
    if args.mode == "assemble-review-zip":
        require(args.baseline and args.delivery and args.readme and args.url and args.output,
                "Review assembly requires baseline, delivery, readme, url, output")
        assemble_review_zip(ROOT, args.baseline, args.delivery, args.readme, args.additional_source, args.url, args.output)
        return
    a = approval_check(ROOT, *event_context())
    if args.mode == "prepare":
        require(args.output is not None, "Output directory is required")
        prepare(ROOT, args.output.resolve(), a)
    else:
        print("Explicit approval and build authorization validated. Not a legal opinion.")


if __name__ == "__main__":
    main()
