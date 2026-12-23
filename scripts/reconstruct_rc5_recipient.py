"""E3C: rebuild a compatible disposable PyNetLab onedir using the source package.

No installer, tag, release, or rebuilt executable is uploaded. The code markers
are opt-in test modifications only, not product features.
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import marshal
import os
from pathlib import Path
import sys
import sysconfig
import subprocess
import shutil

# Import the original D2 recipes and reviewed E1 replacement helpers from the
# extracted source companion, not from the evaluation branch's checkout.
from validate_rc5_replacement import (
    rebuild, verify_support, load_manifests, system_runtime_only,
    APP_SHA, INSTALLER_SHA, require_hash,
)
from build_rc5_controlled import (
    freeze, stage_packages, map_native, expected_native, local_metadata,
    verify_frozen_native,
)
from validate_qt_cpp_replacement import ROOT, Recorder, digest, write_json, fresh_smoke
from build_rc5_installer import manifest_map
from assemble_rc5_recipient import APP_SOURCE, PINS

MARKERS = {"PySide6": "PyNetLab E3C modified PySide6 support",
           "shiboken6": "PyNetLab E3C modified shiboken6 support"}
MARKER_ENV = "PYNETLAB_E3C_MARKER_DIRECTORY"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


# The original D2 recipes lived beside the application checkout. In the
# recipient package, recipe and app source are separate. Explicitly bind the
# verifier interpreter to both extracted directories without PYTHONPATH or
# importing from the runner checkout. The frozen smoke subprocesses still
# run with the system-runtime-only environment.
VERIFICATION_BOOTSTRAP = (
    "import runpy, sys; from pathlib import Path; "
    "script = Path(sys.argv[1]).resolve(); source = Path(sys.argv[2]).resolve(); "
    "sys.path[:0] = [str(script.parent), str(source)]; "
    "import pynetlab; "
    "assert Path(pynetlab.__file__).resolve().is_relative_to(source), 'Unexpected PyNetLab import'; "
    "sys.argv = [str(script), *sys.argv[3:]]; "
    "runpy.run_path(str(script), run_name='__main__')"
)


def verification_command(py, script, app_source, *argv):
    return [py, "-I", "-c", VERIFICATION_BOOTSTRAP, script, app_source, *argv]


def marker_addition(module, value):
    return (
        "\n# PyNetLab E3C recipient test: only active during an explicit frozen smoke test.\n"
        "import os as _pnl_e3c_os\n"
        "import sys as _pnl_e3c_sys\n"
        f"if getattr(_pnl_e3c_sys, 'frozen', False) and _pnl_e3c_os.environ.get({MARKER_ENV!r}):\n"
        f"    with open(_pnl_e3c_os.path.join(_pnl_e3c_os.environ[{MARKER_ENV!r}], {module + '.marker'!r}), 'w', encoding='utf-8') as _pnl_e3c_f:\n"
        f"        _pnl_e3c_f.write({value!r})\n"
    ).encode("ascii")


def matching_modified_code(module, source, code):
    """Match the exact modified source without inheriting verifier future flags."""
    from audit_rc4_frozen_python import code_key
    levels = [n for n in (0, 1, 2) if code_key(code) == code_key(
        compile(source, module, "exec", dont_inherit=True, optimize=n))]
    if not levels:
        raise ValueError(f"Frozen modified module not matched: {module}")
    return {"module": module, "source_sha256": hashlib.sha256(source).hexdigest(),
            "archive_code_sha256": hashlib.sha256(marshal.dumps(code)).hexdigest(),
            "matching_optimize_levels": levels}


def require_markers(folder, expected):
    observed = {p.name: p.read_text(encoding="utf-8") for p in folder.iterdir()}
    if observed != {k + ".marker": v for k,v in expected.items()}:
        raise ValueError(f"Modified embedded code did not execute: {observed}")
    return observed


PROBE_MARKERS = {"e3c_probe_one":"E3C preflight marker one",
                 "e3c_probe_two":"E3C preflight marker two"}


def build_marker_probe(py, work, app_source, bundle, ev, rec):
    """Exercise the identical compiler check and opt-in markers before Qt builds."""
    probe = work / "marker-probe"
    probe.mkdir()
    for module, value in PROBE_MARKERS.items():
        (probe / (module + ".py")).write_bytes(
            b"def sample(n: int) -> str:\n    return str(n)\n" + marker_addition(module, value))
    (probe / "probe_app.py").write_text("import e3c_probe_one, e3c_probe_two\n", encoding="utf-8")
    with system_runtime_only():
        rec.run("preflight-freeze-marker-probe", [py,"-m","PyInstaller","--noconfirm","--clean",
                "--onedir","--name","E3CMarkerProbe","--distpath",probe/"dist",
                "--workpath",probe/"build","--specpath",probe,probe/"probe_app.py"], probe)
        rec.run("preflight-verify-marker-probe",
                verification_command(py, __file__, app_source, "--verify-marker-probe",
                    "--work",work,"--bundle",bundle,"--evidence",ev))


def verify_marker_probe(args):
    from PyInstaller.archive.readers import CArchiveReader
    probe = args.work / "marker-probe"
    exe = probe / "dist/E3CMarkerProbe" / ("E3CMarkerProbe.exe" if sys.platform=="win32" else "E3CMarkerProbe")
    pyz = CArchiveReader(str(exe)).open_embedded_archive("PYZ.pyz")
    matches = [matching_modified_code(module, (probe/(module+".py")).read_bytes(),
                   pyz.extract(module)) for module in PROBE_MARKERS]
    markers = probe / "markers"
    markers.mkdir()
    env = os.environ.copy()
    env.pop(MARKER_ENV, None)
    subprocess.run([str(exe)], cwd=probe, env=env, check=True, timeout=60)
    if list(markers.iterdir()):
        raise ValueError("Probe wrote markers without explicit opt-in")
    env[MARKER_ENV] = str(markers)
    subprocess.run([str(exe)], cwd=probe, env=env, check=True, timeout=60)
    observed = require_markers(markers, PROBE_MARKERS)
    write_json(args.evidence/"marker-probe-result.json", {"status":"passed",
               "compiled_source_matches":matches,"markers":observed,
               "writes_without_opt_in":False})
    print("Frozen preflight matched and executed both modified source markers")


def modify_support(site, baseline_rows, evidence):
    """Append a harmless opt-in import marker to both exact generated sources."""
    matches = verify_support(site.parent.parent, baseline_rows)
    rows = []
    for row in matches:
        module = row["module"]
        src = site / row["source"]
        before = src.read_bytes()
        after = before + marker_addition(module, MARKERS[module])
        compile(after, str(src), "exec", dont_inherit=True)
        src.write_bytes(after)
        patch = "".join(difflib.unified_diff(before.decode("utf-8").splitlines(keepends=True),
                      after.decode("utf-8").splitlines(keepends=True),
                      fromfile="a/" + row["source"], tofile="b/" + row["source"]))
        (evidence / f"{module}-embedded-support.patch").write_text(patch, encoding="utf-8")
        rows.append({**row, "modified_source_sha256": digest(src), "marker": MARKERS[module]})
        if rows[-1]["modified_source_sha256"] == row["original_source_sha256"]:
            raise ValueError("Embedded source was not changed")
    write_json(evidence / "support-modification.json", rows)
    return rows


def verify_markers(args):
    """Run with the freezer interpreter after normal D1 onedir verification."""
    from PyInstaller.archive.readers import CArchiveReader
    from build_distribution import bundle_manifest

    ev, work = args.evidence, args.work
    app = work / "dist/PyNetLab"
    site = Path(sysconfig.get_path("purelib"))
    exact = read_json(ev / "support-modification.json")
    archive = CArchiveReader(str(app / "PyNetLab.exe"))
    pyz = archive.open_embedded_archive("PYZ.pyz")
    matches = []
    if len(exact) != 2 or {r["module"] for r in exact} != set(MARKERS):
        raise ValueError("Unexpected modified binding set")
    for row in exact:
        path = site / row["source"]
        require_hash(path, row["modified_source_sha256"])
        code = pyz.extract(row["module"])
        matches.append(matching_modified_code(row["module"], path.read_bytes(), code))
    write_json(ev / "modified-embedded-code-matches.json", matches)
    baseline, _ = load_manifests(args.bundle / "baseline", args.bundle / "baseline")
    result = read_json(ev / "controlled-onedir-result.json")
    current = manifest_map(read_json(ev / "controlled-manifest.json"))
    if result["pyz_unresolved"] or result["pyz_modules"] != 159 or result["native_total"] != 26:
        raise ValueError("Unexpected reconstructed inventory or unresolved embedded source")
    if set(current) != set(baseline) or current["PyNetLab.exe"] == APP_SHA:
        raise ValueError("Reconstructed path set differs or executable did not change")
    native = read_json(ev / "controlled-native-map.json")
    if len(native) != 17 or any(current["_internal/" + rel] == baseline["_internal/" + rel] for rel in native):
        raise ValueError("Expected all 17 reconstructed Qt/binding files to differ from RC5")
    smoke = work / "marker-smoke"
    smoke.mkdir()
    reports = {}
    for platform in ("offscreen", "windows"):
        markers = smoke / platform
        markers.mkdir()
        os.environ[MARKER_ENV] = str(markers)
        try:
            reports[platform] = fresh_smoke(app, smoke, platform)
        finally:
            os.environ.pop(MARKER_ENV, None)
        observed = require_markers(markers, MARKERS)
        write_json(ev / f"modified-{platform}-smoke.json", reports[platform])
        write_json(ev / f"modified-{platform}-markers.json", observed)
    if manifest_map({"files":bundle_manifest(app)}) != current:
        raise ValueError("Application files changed during marker tests")
    write_json(ev / "reconstruction-verification.json", {
        "status":"passed", "rc5_installer_sha256":INSTALLER_SHA,
        "original_exe_sha256":APP_SHA, "new_exe_sha256":current["PyNetLab.exe"],
        "reconstructed_files":len(current), "modified_native_files":len(native),
        "embedded_source_matches":len(exact), "both_markers_executed_in_each_smoke":True,
        "modified_smoke_labs":{k:v["labs"] for k,v in reports.items()},
        "other_native_files_verified":9, "original_installer_used_or_changed":False,
        "public_redistribution":"HOLD", "installer_created":False,
    })


def run(args):
    work, ev, bundle = args.work, args.evidence, args.bundle
    source, app_source = work / "source", work / APP_SOURCE
    ev.mkdir(parents=True)
    rec = Recorder(ev)
    status = {"status":"failed","public_redistribution":"HOLD","installer_created":False}
    try:
        rec.phase = "verify prepared package and baseline manifests"
        baseline, _ = load_manifests(bundle / "baseline", bundle / "baseline")
        require_hash(bundle / "baseline/controlled-embedded-bindings.json",
                     PINS["baseline/controlled-embedded-bindings.json"])
        old_rows = read_json(bundle / "baseline/controlled-embedded-bindings.json")
        with system_runtime_only():
            rec.run("preflight-extracted-recipe-imports",
                    verification_command(sys.executable, __file__, app_source,
                        "--check-verification-imports", "--work", work,
                        "--bundle", bundle, "--evidence", ev))
        freezer = work / "freeze"
        rec.run("freeze-venv", [sys.executable, "-m", "venv", freezer])
        py = freezer / "Scripts/python.exe"
        freeze(ROOT/"packaging/rc5-freezer-lock.txt", py, work, rec, "freezer")
        if read_json(ev/"freezer-wheel-hashes.json") != read_json(source/"freezer-wheel-hashes.json"):
            raise ValueError("Freezer wheel provenance differs")
        build_marker_probe(py, work, app_source, bundle, ev, rec)
        prefix, installed = rebuild(source, work, rec, args.jobs)
        verify_support(installed, old_rows)
        original = read_json(ROOT / "docs/license-evidence/rc4-runtime-inventory.json")
        selected = map_native(prefix, installed, expected_native(original))
        native = {rel:digest(path) for rel,path in selected.items()}
        if any(h == baseline["_internal/" + rel] for rel,h in native.items()):
            raise ValueError("Unmodified native RC5 file in replacement build")
        if read_json(ev/"binding-wheel-hashes.json") != read_json(source/"binding-wheel-hashes.json"):
            raise ValueError("Binding wheel provenance differs")
        site = freezer / "Lib/site-packages"
        rec.phase = "stage native outputs and modify exact embedded support source"
        staged = stage_packages(site, installed, selected)
        modified = modify_support(site, old_rows, ev)
        for row in modified:
            staged["files"][row["source"]]["sha256"] = row["modified_source_sha256"]
            staged["files"][row["source"]]["origin"] = "recipient-modified CMake support"
        write_json(ev/"controlled-package-inventory.json", staged)
        local_metadata(site)
        write_json(ev/"controlled-native-map.json", native)
        original_env = os.environ.copy()
        try:
            os.environ.pop(MARKER_ENV, None)
            os.environ["PATH"] = os.pathsep.join(map(str,[freezer/"Scripts",site/"PySide6",site/"shiboken6",prefix/"bin",original_env["PATH"]]))
            os.environ["VIRTUAL_ENV"] = str(freezer)
            os.environ["QT_PLUGIN_PATH"] = str(site/"PySide6/plugins")
            os.environ["QT_QPA_PLATFORM"] = "offscreen"
            os.environ["PYNETLAB_RC5_APP_SOURCE"] = str(app_source)
            os.environ["PYNETLAB_RC5_SITE"] = str(site)
            os.environ["PYNETLAB_RC5_NATIVE_MAP"] = str(ev/"controlled-native-map.json")
            rec.run("recipient-app-source-tests", [py,"-m","unittest","discover","-s","test","-v"], app_source)
            rec.run("recipient-refreeze", [py,"-m","PyInstaller","--noconfirm","--clean",
                    "--distpath", work/"dist", "--workpath", work/"freeze-build",
                    ROOT/"packaging/pynetlab_rc5_controlled.spec"], app_source)
        finally:
            os.environ.clear()
            os.environ.update(original_env)
        with system_runtime_only():
            os.environ.pop(MARKER_ENV, None)
            rec.run("verify-reconstructed-onedir",
                    verification_command(py, ROOT/"scripts/build_rc5_controlled.py", app_source,
                        "--verify-only","--work",work,"--evidence",ev,"--app-source",app_source))
            rec.run("verify-modified-embedded-execution",
                    verification_command(py, __file__, app_source, "--verify-markers",
                        "--work",work,"--bundle",bundle,"--evidence",ev))
        status = read_json(ev/"reconstruction-verification.json")
    except Exception as ex:
        status.update(failed_phase=rec.phase,error=str(ex))
        raise
    finally:
        write_json(ev/"stage-e3c-result.json",status)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for n in ("work","bundle","evidence"):
        p.add_argument("--"+n, type=Path, required=True)
    p.add_argument("--jobs", type=int, default=4)
    p.add_argument("--verify-markers",action="store_true")
    p.add_argument("--verify-marker-probe",action="store_true")
    p.add_argument("--check-verification-imports",action="store_true")
    a=p.parse_args()
    for n in ("work","bundle","evidence"):
        setattr(a,n,getattr(a,n).resolve())
    if a.check_verification_imports:
        from build_distribution import bundle_manifest
        from pynetlab import __version__, display_version
        if not callable(bundle_manifest) or __version__ != "1.0.0":
            raise ValueError("Unexpected extracted application or recipe import")
        print(f"Extracted recipe imports and application metadata verified: {display_version()}")
        return
    if sys.platform!="win32" or sys.version_info[:3]!=(3,11,9):
        p.error("Windows CPython 3.11.9 x64 required")
    if a.verify_marker_probe:
        verify_marker_probe(a)
        return
    if a.verify_markers:
        verify_markers(a)
        return
    if (" " in str(a.work) or a.evidence.exists() or a.jobs<1 or
        a.work.is_relative_to(a.evidence) or a.evidence.is_relative_to(a.work) or
        (a.work/"src").exists() or not (a.work/"source/recipe").is_dir()):
        p.error("Use a newly prepared short work path and separate new evidence path")
    run(a)


if __name__ == "__main__":
    main()
