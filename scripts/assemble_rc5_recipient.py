"""Assemble/verify/extract the RC5 E3C source-only reconstruction candidate."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import stat
import tarfile
import zipfile

COMPANION = "PyNetLab-RC5-Controlled-Evaluation-Source-Companion-Complete.zip"
ARCHIVE = "PyNetLab-RC5-E3C-Recipient-Source-Candidate.zip"
MANIFEST = "recipient-manifest.json"
SOURCE_MANIFEST_SHA = "9ff5a394d9296198f7ae714dfaa95ed3c2c2f4c51eadc08cbb519f49d4584027"
APP_SOURCE = "pynetlab-1.0.0-app-source"
PINS = {
    "native/" + COMPANION: "9ca9fe5eb3d61e401c4d63759265a3d39307abf744296c8c051f51d7ad1fffad",
    "notices/RC5-Qt-Notice-Candidates-Expanded.zip": "37785c991e522f23024d2638a12bbd5259e4d02c6737b9f6dfbe869196dcb171",
    "baseline/controlled-manifest.json": "4baf41d1cefb72a8dfa7575017e02c08830ec30f8971846bcaef75f307ec5a16",
    "baseline/installed-payload-manifest.json": "5167d17efe1c823d34e4fd8d3036527ba12625bf4c5c67ef1c13a44093e4862f",
    "baseline/controlled-embedded-bindings.json": "b23f68e05fb49117adf279fe036f8cb4cde926f32990a0516799e52e7afc68e3",
}
TOOLS = ("assemble_rc5_recipient.py", "reconstruct_rc5_recipient.py",
         "validate_rc5_replacement.py", "repair_rc5_source_companion.py")
DOC = "WINDOWS_RC5_STAGE_E3C_RECIPIENT.md"
AUDITS = ("rc5-e3ab-evidence-audit.json", "rc5-e3b-external-source-candidates.json",
          "rc5-e3a-notice-audit.json", "rc5-e3a-qt-attribution-reference-review.json")
PINS["external/cpython-3.11.9.tar.gz"] = "d5b106c173e1b927f729dc0ddbee316642dffd084bc0f7409c8ab3a531394018"
PINS["external/cpython-bzip2-1.0.8.tar.gz"] = "b4e8999c8d8482f5e6d0623bc4d3fd3f6b56f40381e93493d8bfb89423104a7c"
PINS["external/cpython-xz-5.2.5.tar.gz"] = "daa95cd299f70a1458fb239859d497c9f8c7499d7ce75fa7cdb794f0405c644c"
PINS["external/cpython-zlib-1.3.1.tar.gz"] = "6ff24df4ae987745eb84d156ac27868187e70f8033698b16cb4026e7c4062a06"
PINS["external/pyinstaller-6.16.0.tar.gz"] = "315606d4e013f5561f45d970b9f6e75335a9fde72f5aa5025a738a2694000ddf"
PINS["external/inno-pascalscript.tar.gz"] = "3b7ef65815dabf82ff1147ede680f1554ae319643335f4da5b1cdcd19a3da299"
PINS["external/inno-setup-6.7.1.tar.gz"] = "011937596c8cec788b680eba097a06136e3b960478ed5d8c7eac952f9c4c7a9d"
PINS["external/pynetlab-1.0.0-app-source.tar.gz"] = "e0f4f51c4875f475a6bb8c23f59a7fa01ac6ef36dccced4ba2c13202900c6b55"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def digest_bytes(raw):
    return hashlib.sha256(raw).hexdigest()


def safe_parts(name):
    parts = name.split("/")
    if any(p in ("", ".", "..") or ":" in p or "\\" in p or p.endswith((".", " "))
           for p in parts):
        raise ValueError(f"Unsafe member: {name}")
    return parts


def safe_members(z):
    names = z.namelist()
    if len(names) != len(set(n.casefold() for n in names)):
        raise ValueError("Duplicate or case-colliding ZIP member")
    for info in z.infolist():
        safe_parts(info.filename)
        if info.is_dir() or stat.S_ISLNK(info.external_attr >> 16):
            raise ValueError(f"Unexpected non-file ZIP member: {info.filename}")
    return set(names)


def checked_extract(z, destination, expected):
    if safe_members(z) != set(expected):
        raise ValueError("ZIP member set differs from manifest")
    for rel, sha in expected.items():
        target = destination.joinpath(*safe_parts(rel))
        target.parent.mkdir(parents=True, exist_ok=True)
        with z.open(rel) as inp, target.open("xb") as out:
            shutil.copyfileobj(inp, out)
        if digest(target) != sha:
            raise ValueError(f"Member hash mismatch: {rel}")


def read_manifest(z):
    safe_members(z)
    raw = z.read(MANIFEST)
    m = json.loads(raw)
    if m["status"] != "review candidate; public redistribution HOLD":
        raise ValueError("Unexpected source package disposition")
    files = m["files"]
    wanted = set(PINS) | {"tools/" + n for n in TOOLS} | {"README.md"} | {"review/" + n for n in AUDITS}
    if set(files) != wanted or any(files[n] != h for n, h in PINS.items()):
        raise ValueError("Unexpected source inventory or pinned inputs")
    return {**files, MANIFEST: digest_bytes(raw)}


def assemble(args):
    root = args.repo
    files = {
        "native/" + COMPANION: args.companion,
        "notices/RC5-Qt-Notice-Candidates-Expanded.zip": args.notices,
        "baseline/controlled-manifest.json": args.d1 / "controlled-manifest.json",
        "baseline/controlled-embedded-bindings.json": args.d1 / "controlled-embedded-bindings.json",
        "baseline/installed-payload-manifest.json": args.d2 / "installed-payload-manifest.json",
        "README.md": root / "docs" / DOC,
    }
    files.update({n: args.external / Path(n).name for n in PINS if n.startswith("external/")})
    files.update({"tools/" + n: root / "scripts" / n for n in TOOLS})
    files.update({"review/" + n: root / "docs/license-evidence" / n for n in AUDITS})
    manifest = {n: digest(p) for n, p in sorted(files.items())}
    if any(manifest[n] != h for n, h in PINS.items()):
        raise ValueError("Pinned E3C input hash mismatch")
    args.output.mkdir(parents=True)
    target = args.output / ARCHIVE
    with zipfile.ZipFile(target, "x", compression=zipfile.ZIP_DEFLATED) as z:
        for n, p in sorted(files.items()):
            z.write(p, n, compress_type=zipfile.ZIP_STORED if n in PINS and n.endswith((".zip", ".tar.gz")) else zipfile.ZIP_DEFLATED)
        z.writestr(MANIFEST, json.dumps({"status":"review candidate; public redistribution HOLD",
                    "rc5_installer_sha256":"083d3a1b599030390c56abc4fb9532ce44c4cfffb9a8421006cfc0cb3ec54521",
                    "files":manifest}, indent=2) + "\n")
    with zipfile.ZipFile(target) as z:
        hashes = read_manifest(z)
        for name, sha in hashes.items():
            with z.open(name) as f:
                if hashlib.file_digest(f, "sha256").hexdigest() != sha:
                    raise ValueError(f"Archive readback mismatch: {name}")
    sha = digest(target)
    (args.output / (ARCHIVE + ".sha256")).write_text(f"{sha}  {ARCHIVE}\n", encoding="utf-8")
    print(f"Verified {len(manifest)} source-package members: {sha}")


def unpack(archive, sha, destination):
    if digest(archive) != sha:
        raise ValueError("Recipient ZIP hash mismatch")
    destination.mkdir(parents=True)
    with zipfile.ZipFile(archive) as z:
        checked_extract(z, destination, read_manifest(z))


def prepare(bundle, work):
    # Revalidate all package bytes against the manifest and immutable input pins.
    raw = (bundle / MANIFEST).read_bytes()
    m = json.loads(raw)
    expected = m["files"]
    wanted = set(PINS) | {"tools/" + n for n in TOOLS} | {"README.md"} | {"review/" + n for n in AUDITS}
    if set(expected) != wanted or any(expected[n] != h for n,h in PINS.items()):
        raise ValueError("Unexpected recipient package manifest")
    for rel, sha in expected.items():
        if digest(bundle.joinpath(*safe_parts(rel))) != sha:
            raise ValueError(f"Package changed: {rel}")
    work.mkdir(parents=True)
    source = work / "source"
    source.mkdir()
    with zipfile.ZipFile(bundle / "native" / COMPANION) as z:
        raw = z.read("companion-manifest.json")
        if digest_bytes(raw) != SOURCE_MANIFEST_SHA or len(json.loads(raw)) != 44:
            raise ValueError("Native companion manifest mismatch")
        checked_extract(z, source, {**json.loads(raw), "companion-manifest.json": SOURCE_MANIFEST_SHA})
    recipe = source / "recipe"
    for name in TOOLS:
        shutil.copyfile(bundle / "tools" / name, recipe / "scripts" / name)
    with tarfile.open(bundle / "external" / (APP_SOURCE + ".tar.gz"), "r:gz") as tar:
        members = tar.getmembers()
        paths = set()
        for m in members:
            name = m.name.rstrip("/")
            parts = safe_parts(name)
            if parts[0] != APP_SOURCE or not (m.isfile() or m.isdir()) or name.casefold() in paths:
                raise ValueError(f"Unexpected application source member: {name}")
            paths.add(name.casefold())
        tar.extractall(work, members=members, filter="data")
    print(f"Prepared exact native and app source in {work}")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    a = sub.add_parser("assemble")
    for name in ("repo", "companion", "notices", "external", "d1", "d2", "output"):
        a.add_argument("--" + name, type=Path, required=True)
    u = sub.add_parser("unpack")
    u.add_argument("--archive", type=Path, required=True)
    u.add_argument("--sha256", required=True)
    u.add_argument("--destination", type=Path, required=True)
    r = sub.add_parser("prepare")
    r.add_argument("--bundle", type=Path, required=True)
    r.add_argument("--work", type=Path, required=True)
    args = p.parse_args()
    if args.command == "assemble":
        assemble(args)
    elif args.command == "unpack":
        unpack(args.archive, args.sha256, args.destination)
    else:
        prepare(args.bundle, args.work)


if __name__ == "__main__":
    main()
