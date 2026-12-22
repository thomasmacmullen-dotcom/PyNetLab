"""Audit frozen RC4 on a disposable Windows runner without publishing or rebuilding it."""
from __future__ import annotations

import argparse
import decimal
import hashlib
import importlib.util
import json
import marshal
import os
from pathlib import Path, PurePosixPath
import subprocess
import sys
import sysconfig
import types
import unicodedata
import zipfile
import zlib

INSTALLER = "60e729d18258545de8b605a8ed25c05bcd3aa88dde336ce8f40ce09e34f0245b"
MANIFEST = "c61d511815536c714f7cda5652294e8445c43a690c8b2d8b1c8e24b470ef63a9"
ROOT = Path(__file__).resolve().parents[1]


def digest_bytes(raw):
    return hashlib.sha256(raw).hexdigest()


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def safe_child(root, rel):
    parts = rel.split("/")
    if not parts or any(p in ("", ".", "..") or ":" in p or "\\" in p for p in parts):
        raise ValueError(f"Unsafe path: {rel}")
    result = root.joinpath(*parts)
    if not result.resolve().is_relative_to(root.resolve()) or not result.is_file():
        raise ValueError(f"Missing or escaping path: {rel}")
    return result


def manifest_for(path):
    if digest(path) != MANIFEST:
        raise ValueError("Frozen manifest SHA-256 mismatch")
    rows = json.loads(path.read_text(encoding="utf-8-sig"))["files"]
    manifest = {row["path"]: row["sha256"] for row in rows if row["type"] == "file"}
    if len(manifest) != 141 or len(rows) != 141:
        raise ValueError("Unexpected application manifest")
    return manifest


def verify_app(app, manifest):
    actual = {p.relative_to(app).as_posix(): digest(p) for p in app.rglob("*") if p.is_file()}
    if actual != manifest:
        raise ValueError("Frozen application tree differs from the reviewed 141-file manifest")
    return actual


def code_key(code):
    # Compare without executing; filenames are packaging-dependent. Keep bytecode,
    # nested constants, names, line and exception tables and other semantic fields.
    if not isinstance(code, types.CodeType):
        return code
    return (code.co_name, code.co_qualname, code.co_argcount, code.co_posonlyargcount,
            code.co_kwonlyargcount, code.co_nlocals, code.co_stacksize, code.co_flags,
            code.co_code, tuple(code_key(x) for x in code.co_consts), code.co_names,
            code.co_varnames, code.co_freevars, code.co_cellvars, code.co_firstlineno,
            code.co_linetable, code.co_exceptiontable)


def possible_sources(name, roots):
    parts = name.split(".")
    if not all(p.isidentifier() for p in parts):
        return []
    results = []
    for origin, root in roots:
        module = root.joinpath(*parts)
        for p in (module.with_suffix(".py"), module / "__init__.py"):
            if p.is_file():
                results.append((origin, p))
    return results


def compare_code(name, code, roots):
    if code is None:
        return {"module": name, "status": "namespace/no embedded code"}
    if not isinstance(code, types.CodeType):
        return {"module": name, "status": "unexpected embedded object"}
    candidates = []
    for origin, path in possible_sources(name, roots):
        src = path.read_bytes()
        matched = []
        for level in (0, 1, 2):
            try:
                if code_key(compile(src, name, "exec", dont_inherit=True, optimize=level)) == code_key(code):
                    matched.append(level)
            except (SyntaxError, ValueError):
                continue
        # Preserve the declared source header separately from the bytecode
        # comparison. A declaration is evidence, not an interpretation of
        # which license/exception applies to the frozen executable.
        spdx = [line.split("SPDX-License-Identifier:", 1)[1].strip()
                for line in src.decode("utf-8", errors="replace").splitlines()[:40]
                if "SPDX-License-Identifier:" in line]
        relpath = next(path.relative_to(root).as_posix() for label, root in roots
                       if label == origin and path.is_relative_to(root))
        candidates.append({"origin": origin, "source_path_within_origin": relpath,
                           "source_sha256": digest_bytes(src), "declared_spdx": spdx,
                           "matching_optimize_levels": matched})
    return {"module": name, "status": ("compiled source match" if any(
        c["matching_optimize_levels"] for c in candidates) else "unresolved source correspondence"),
        "candidates": candidates, "archive_code_sha256": digest_bytes(marshal.dumps(code))}


def wheel_records(wheels, expected):
    actual = {p.name: digest(p) for p in wheels.glob("*.whl")}
    if actual != {row["filename"]: row["sha256"] for row in expected}:
        raise ValueError("Downloaded wheels do not match all nine frozen RC4 wheel identities")
    return actual


def notice_records(installed, evidence):
    """Check every retained notice against the independently installed file."""
    result = []
    for candidate in sorted(evidence.rglob("*")):
        if not candidate.is_file():
            continue
        rel = candidate.relative_to(evidence).as_posix()
        installed_file = safe_child(installed / "dependency-notices", rel)
        if digest(candidate) != digest(installed_file):
            raise ValueError(f"Installed notice differs from retained bytes: {rel}")
        suffix = candidate.suffix.lower()
        result.append({"path": rel, "sha256": digest(candidate),
                       "classification": "code/non-notice candidate" if suffix in (".py", ".pyc") else "notice candidate"})
    actual = {p.relative_to(installed / "dependency-notices").as_posix()
              for p in (installed / "dependency-notices").rglob("*") if p.is_file()}
    if actual != {row["path"] for row in result}:
        raise ValueError("Unexpected installed notice candidate paths")
    return result


def bootloader_check(exe):
    # PE resource edits and archive append mean whole file identity is not expected.
    import PyInstaller
    import pefile
    def sections(path):
        pe = pefile.PE(str(path), fast_load=True)
        try:
            return {s.Name.rstrip(b"\x00").decode("ascii", "replace"): digest_bytes(s.get_data())
                    for s in pe.sections}
        finally:
            pe.close()
    packaged = sections(exe)
    candidates = []
    for file in sorted((Path(PyInstaller.__file__).parent / "bootloader").rglob("runw.exe")):
        expected = sections(file)
        candidates.append({"wheel_bootloader": file.parent.name + "/" + file.name,
                           "sha256": digest(file), "text_matches": expected.get(".text") is not None and
                           expected.get(".text") == packaged.get(".text"),
                           "matching_sections": sorted(k for k, v in expected.items() if v == packaged.get(k))})
    return {"frozen_pe_section_hashes": packaged, "candidates": candidates,
            "limits": "section matching is partial evidence, not exact compiler or complete installer-engine provenance"}


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def audit(args):
    import PyInstaller
    from PyInstaller.archive.readers import CArchiveReader
    if sys.platform != "win32" or sys.version_info[:3] != (3, 11, 9) or PyInstaller.__version__ != "6.16.0":
        raise RuntimeError("Windows CPython 3.11.9 and PyInstaller 6.16.0 required")
    if digest(args.installer) != INSTALLER:
        raise ValueError("Frozen RC4 installer SHA-256 mismatch")
    manifest = manifest_for(args.manifest)
    expected = json.loads((ROOT / "docs/license-evidence/rc4-stage-a-rc4-wheel-source-crosscheck.json").read_text())["wheels"]
    wheel_hashes = wheel_records(args.wheels, expected)
    installed, out = args.install.resolve(), args.evidence.resolve()
    if installed.exists() or out.exists() or installed.is_relative_to(out) or out.is_relative_to(installed):
        raise ValueError("Choose fresh separate install and evidence directories")
    out.mkdir(parents=True)
    report = {"status": "failed", "public_redistribution": "HOLD", "installer_sha256": INSTALLER,
              "manifest_sha256": MANIFEST, "wheel_hashes": wheel_hashes}
    try:
        subprocess.run([str(args.installer.resolve()), "/VERYSILENT", "/SUPPRESSMSGBOXES",
                        "/NORESTART", "/SP-", f"/DIR={installed}", "/TASKS=",
                        f"/LOG={out / 'install.log'}"], check=True, timeout=300)
        app = installed / "PyNetLab"
        verify_app(app, manifest)
        report["verified_app_files"] = len(manifest)
        notices = notice_records(installed, args.retained_notices)
        write_json(out / "installed-notices.json", notices)
        report["matched_notice_files"] = len(notices)
        stdlib = Path(sysconfig.get_path("stdlib"))
        site = Path(sysconfig.get_path("purelib"))
        # PyInstaller exposes these runtime helpers through its fake-modules
        # analysis path, not the ordinary site-packages import root. They are
        # embedded in the PYZ under _pyi_rth_utils, without the PyInstaller
        # package prefix. Search this exact wheel-owned directory too.
        fake_modules = Path(PyInstaller.__file__).parent / "fake-modules"
        if not fake_modules.is_dir():
            raise ValueError("Verified PyInstaller wheel missing fake-modules directory")
        roots = [("CPython 3.11.9 stdlib", stdlib), ("verified wheel installation", site),
                 ("pinned frozen PyNetLab source checkout", args.app_source.resolve()),
                 ("verified PyInstaller fake-modules", fake_modules)]
        archive = CArchiveReader(str(app / "PyNetLab.exe"))
        carchive = []
        pyz_rows = []
        for name, entry in sorted(archive.toc.items()):
            raw = archive.extract(name)
            record = {"name": name, "type": entry[-1], "sha256": digest_bytes(raw), "size": len(raw)}
            if entry[-1] in ("s", "m", "M"):
                script_roots = roots + [("verified PyInstaller loader", Path(PyInstaller.__file__).parent / "loader"),
                                        ("verified PyInstaller runtime hooks", Path(PyInstaller.__file__).parent / "hooks/rthooks")]
                record["source_screen"] = compare_code(name, marshal.loads(raw), script_roots)
            carchive.append(record)
            if entry[-1] == "z":
                pyz = archive.open_embedded_archive(name)
                for module in sorted(pyz.toc):
                    row = compare_code(module, pyz.extract(module), roots)
                    raw_code = pyz.extract(module, raw=True)
                    row["raw_code_sha256"] = digest_bytes(raw_code) if raw_code is not None else None
                    pyz_rows.append(row)
        if not pyz_rows:
            raise RuntimeError("No PYZ modules found")
        write_json(out / "embedded-modules.json", {"carchive": carchive, "pyz": pyz_rows})
        base_rows = []
        with zipfile.ZipFile(app / "_internal/base_library.zip") as z:
            if z.testzip() is not None:
                raise ValueError("Corrupt base_library.zip")
            for name in sorted(z.namelist()):
                if name.endswith("/"):
                    continue
                raw = z.read(name)
                if name.endswith(".pyc") and raw[:4] == importlib.util.MAGIC_NUMBER and len(raw) >= 16:
                    module = name.removesuffix(".pyc").replace("/", ".").removesuffix(".__init__")
                    row = compare_code(module, marshal.loads(raw[16:]), roots)
                else:
                    row = {"status": "non-pyc or unrecognized bytecode"}
                row.update(member=name, sha256=digest_bytes(raw))
                base_rows.append(row)
        write_json(out / "base-library.json", base_rows)
        native = []
        for rel in manifest:
            if not rel.endswith((".dll", ".pyd")) or "/PySide6/" in rel or "/shiboken6/" in rel:
                continue
            name = PurePosixPath(rel).name
            options = [Path(sys.base_prefix) / name, Path(sys.base_prefix) / "DLLs" / name]
            matches = [str(p.relative_to(sys.base_prefix).as_posix()) for p in options
                       if p.is_file() and digest(p) == manifest[rel]]
            native.append({"path": rel, "sha256": manifest[rel], "matching_audit_python_paths": matches})
        write_json(out / "cpython-native.json", {"files": native,
            "audit_python": sys.version, "zlib_runtime": zlib.ZLIB_RUNTIME_VERSION,
            "libmpdec_version": decimal.__libmpdec_version__, "unicode_version": unicodedata.unidata_version,
            "note": "Runtime version markers belong to audit Python. Interpret for RC4 only when relevant native hash matches."})
        write_json(out / "bootloader.json", bootloader_check(app / "PyNetLab.exe"))
        report.update(status="audit completed; unresolved candidates require review",
                      pyz_module_count=len(pyz_rows), base_library_files=len(base_rows),
                      pyz_unresolved=[r["module"] for r in pyz_rows if r["status"] not in ("compiled source match", "namespace/no embedded code")],
                      cpython_native_count=len(native), cpython_native_matched=sum(bool(r["matching_audit_python_paths"]) for r in native),
                      copyright_notice_candidates=len(notices),
                      explicit_limit="no source completeness, replacement, or legal approval asserted")
        verify_app(app, manifest)
    except Exception as e:
        report["error"] = repr(e)
        raise
    finally:
        try:
            if installed.exists():
                for p in sorted(installed.glob("unins*.exe"))[:1]:
                    subprocess.run([str(p), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART",
                                    f"/LOG={out / 'uninstall.log'}"], check=True, timeout=300)
                report["application_removed"] = not (installed / "PyNetLab/PyNetLab.exe").exists()
                if not report["application_removed"]:
                    raise RuntimeError("Frozen RC4 uninstall did not remove the app")
        except Exception as e:
            report.update(status="failed", uninstall_error=repr(e))
            raise
        finally:
            write_json(out / "audit-report.json", report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("installer", "manifest", "wheels", "retained-notices", "install", "evidence", "app-source"):
        p.add_argument("--" + key, type=Path, required=True)
    audit(p.parse_args())
