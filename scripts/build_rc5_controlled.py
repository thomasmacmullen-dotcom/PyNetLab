"""Stage D1: build a new controlled Windows onedir evaluation, never a public release."""
from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys
import sysconfig

from validate_qt_cpp_replacement import (
    ROOT, SOURCE_HASHES, QT_FLAGS, QTBASE, QTSVG, PYSIDE, MAPPING,
    Recorder, compare_rc4_evidence, safe_extract, collect_config,
    checked_file, digest, write_json, fresh_smoke, loaded_modules,
)
from validate_qt_bindings_replacement import (
    BINDING_INSTALL_PATHS, CLANG_SHA256,
    binding_build_command, binding_install_directory, install_clang,
)
from audit_rc4_frozen_python import compare_code

APP_COMMIT = "eec60b5df6b9e32b2a8880d6cccc90302dec9437"
PACKAGE_VERSION = "6.8.3"
NATIVE_SUFFIXES = {".dll", ".pyd", ".exe", ".lib", ".pdb"}
PACKAGE_DIRS = {"PySide6": "PySide6_Essentials", "shiboken6": "shiboken6"}


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def expected_native(inventory):
    """Relocate frozen native inventory paths to controlled package paths."""
    rows = {r["path"].removeprefix("_internal/"): r["sha256"]
            for r in inventory["files"] if PurePosixPath(r["path"]).name in MAPPING}
    if len(rows) != 17 or {PurePosixPath(r).name for r in rows} != set(MAPPING):
        raise ValueError("Unexpected RC4 native mapping")
    return rows


def map_native(prefix, bindings, frozen):
    """Select the exact 17 CMake installed outputs, not wheels/build-tree guesses."""
    result = {}
    for tail, old_hash in frozen.items():
        if tail in BINDING_INSTALL_PATHS:
            path = checked_file(bindings, BINDING_INSTALL_PATHS[tail])
        elif "/plugins/" in tail:
            path = checked_file(prefix, "plugins/" + tail.split("/plugins/", 1)[1])
        else:
            path = checked_file(prefix, "bin/" + PurePosixPath(tail).name)
        if digest(path) == old_hash:
            raise ValueError(f"Unexpected stock-identical binary: {tail}")
        result[tail] = path
    return result


def stage_packages(site, bind_install, native):
    """Copy generated Python support + selected native files, never a stock wheel."""
    rows, excluded = {}, []
    for package in PACKAGE_DIRS:
        src = bind_install / "Lib/site-packages" / package
        target = site / package
        if not src.is_dir() or target.exists():
            raise ValueError(f"Missing CMake package or existing install: {package}")
        for p in sorted(src.rglob("*")):
            if p.is_symlink():
                raise ValueError(f"Unexpected symlink: {p}")
            if not p.is_file():
                continue
            rel = p.relative_to(src)
            if p.suffix.lower() in NATIVE_SUFFIXES or "__pycache__" in rel.parts or p.suffix in (".pyc", ".pyo"):
                excluded.append(f"{package}/{rel.as_posix()}")
                continue
            dest = target / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, dest)
            rows[dest.relative_to(site).as_posix()] = {
                "source": p.relative_to(bind_install).as_posix(),
                "origin": "binding CMake install", "sha256": digest(dest)}
        checked_file(site, package + "/__init__.py")
    for tail, source in native.items():
        dest = site.joinpath(*PurePosixPath(tail).parts)
        if dest.exists():
            raise ValueError(f"Duplicate native destination: {tail}")
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, dest)
        if digest(dest) != digest(source):
            raise ValueError(f"Copy hash mismatch: {tail}")
        rows[tail] = {"source": str(source), "origin": "controlled CMake native install",
                      "sha256": digest(dest)}
    return {"files": rows, "excluded_install_members": excluded}


def local_metadata(site):
    """Register the locally assembled distributions for discovery, not official wheel identity."""
    for package, name in PACKAGE_DIRS.items():
        info = site / f"{name}-{PACKAGE_VERSION}.dist-info"
        if info.exists():
            raise ValueError(f"Metadata already present: {info}")
        info.mkdir()
        requires = "Requires-Dist: shiboken6==6.8.3\n" if package == "PySide6" else ""
        (info / "METADATA").write_text(
            f"Metadata-Version: 2.1\nName: {name}\nVersion: {PACKAGE_VERSION}\n"
            f"Summary: PyNetLab independent source-build evaluation assembly\n{requires}\n",
            encoding="utf-8")
        (info / "INSTALLER").write_text("pynetlab-controlled-cmake\n", encoding="utf-8")
        with (info / "RECORD").open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            for p in sorted(list((site / package).rglob("*")) + list(info.iterdir())):
                if p.is_file() and p.name != "RECORD":
                    h = base64.urlsafe_b64encode(bytes.fromhex(digest(p))).decode().rstrip("=")
                    writer.writerow([p.relative_to(site).as_posix(), "sha256=" + h, p.stat().st_size])
            writer.writerow([(info / "RECORD").relative_to(site).as_posix(), "", ""])


def verify_frozen_native(app, expected, original):
    actual = {p.relative_to(app).as_posix().removeprefix("_internal/"): digest(p)
              for p in (app / "_internal").rglob("*")
              if p.is_file() and p.suffix.lower() in (".dll", ".pyd")}
    selected = {k: v for k, v in actual.items() if k.startswith(("PySide6/", "shiboken6/"))}
    if selected != expected:
        raise ValueError("Frozen Qt stack differs from controlled 17-file source map: "
                         f"{sorted(set(selected)^set(expected))}")
    expected_python = {r["path"].removeprefix("_internal/"): r["sha256"]
                       for r in original["files"]
                       if not r["path"].startswith(("_internal/PySide6/", "_internal/shiboken6/"))}
    if {k:v for k,v in actual.items() if k not in selected} != expected_python:
        raise ValueError("New non-Qt native payload differs from nine reviewed CPython files")
    return actual


def freeze(lock, py, work, rec, label):
    wheelhouse = work / (label + "-wheels")
    wheelhouse.mkdir()
    rec.run(label + "-download", [py, "-m", "pip", "download", "--no-deps",
            "--only-binary=:all:", "--require-hashes", "-r", lock, "-d", wheelhouse])
    rec.run(label + "-install", [py, "-m", "pip", "install", "--no-index", "--find-links",
            wheelhouse, "--no-deps", "--force-reinstall", "--require-hashes", "--report",
            rec.evidence / (label + "-pip-report.json"), "-r", lock])
    write_json(rec.evidence / (label + "-wheel-hashes.json"),
               {p.name: digest(p) for p in sorted(wheelhouse.glob("*.whl"))})
    rec.run(label + "-freeze", [py, "-m", "pip", "freeze", "--all"])
    rec.run(label + "-pip-check", [py, "-m", "pip", "check"])


def build(args, rec):
    work, source_dir = args.work, args.source_dir
    original = read_json(ROOT / "docs/license-evidence/rc4-runtime-inventory.json")
    ref = subprocess.check_output(["git", "-C", str(args.app_source), "rev-parse", "HEAD"],
                                  text=True).strip()
    if ref != APP_COMMIT:
        raise ValueError("Application source checkout differs from RC4 reviewed baseline")
    rec.phase = "verify three source archives and frozen lock"
    write_json(rec.evidence / "rc4-source-crosscheck.json", compare_rc4_evidence(
        source_dir, read_json(ROOT / "docs/license-evidence/rc4-report.json"),
        read_json(ROOT / "docs/license-evidence/rc3-wheel-provenance.json")))
    write_json(rec.evidence / "toolchain.json", {
        "application_source_commit": ref, "build_commit": os.getenv("GITHUB_SHA"),
        "python": sys.version, "msvc": os.getenv("VCToolsVersion"),
        "sdk": os.getenv("WindowsSDKVersion"), "flags": QT_FLAGS,
        "sources": SOURCE_HASHES, "clang_sha256": CLANG_SHA256,
        "markers_applied": False, "channel": "evaluation only"})
    for tool, argv in (("cl", ["/Bv"]), ("cmake", ["--version"]), ("ninja", ["--version"])):
        rec.run(tool + "-version", [tool + ".exe", *argv], accepted=(0, 2) if tool=="cl" else (0,))
    src = work / "src"
    src.mkdir()
    base, svg, bindings = (safe_extract(source_dir / name, src) for name in (QTBASE,QTSVG,PYSIDE))
    prefix, b, s = work / "qt", work / "b", work / "s"
    b.mkdir(); s.mkdir()
    rec.batch("qtbase-configure", base / "configure.bat", ["-prefix", prefix, *QT_FLAGS], b)
    collect_config(b, rec.evidence, "qtbase")
    rec.run("qtbase-build", ["cmake.exe", "--build", ".", "--parallel", str(args.jobs)], b)
    rec.run("qtbase-install", ["cmake.exe", "--install", "."], b)
    rec.batch("qtsvg-configure", prefix / "bin/qt-configure-module.bat", [svg], s)
    collect_config(s, rec.evidence, "qtsvg")
    rec.run("qtsvg-build", ["cmake.exe", "--build", ".", "--parallel", str(args.jobs)], s)
    rec.run("qtsvg-install", ["cmake.exe", "--install", "."], s)
    clang = install_clang(work, rec)
    clean = os.environ.copy()
    try:
        venv = work/"venv"
        rec.run("binding-venv", [sys.executable, "-m", "venv", venv])
        py = venv/"Scripts/python.exe"
        os.environ["VIRTUAL_ENV"] = str(venv)
        os.environ["LLVM_INSTALL_DIR"] = str(clang)
        os.environ["PATH"] = os.pathsep.join(map(str,[venv/"Scripts",clang/"bin",prefix/"bin",clean["PATH"]]))
        freeze(ROOT/"packaging/rc5-binding-build-lock.txt", py, work, rec, "binding")
        rec.run("bindings-build", binding_build_command(py, prefix, args.jobs), bindings)
    finally:
        os.environ.clear(); os.environ.update(clean)
        for i, p in enumerate(sorted(bindings.rglob("CMakeCache.txt"))):
            shutil.copy2(p, rec.evidence / f"binding-{i}-{p.parent.name}-CMakeCache.txt")
    install = binding_install_directory(bindings)
    native = map_native(prefix, install, expected_native(original))
    freezer = work/"freeze"
    rec.run("freeze-venv", [sys.executable, "-m", "venv", freezer])
    py = freezer/"Scripts/python.exe"
    freeze(ROOT/"packaging/rc5-freezer-lock.txt", py, work, rec, "freezer")
    site = freezer/"Lib/site-packages"
    rec.phase = "assemble controlled package from CMake outputs"
    assembled = stage_packages(site, install, native)
    local_metadata(site)
    write_json(rec.evidence/"controlled-package-inventory.json", assembled)
    mapping = {rel: digest(path) for rel,path in native.items()}
    write_json(rec.evidence/"controlled-native-map.json", mapping)
    # Never make the next process install or import stock Qt wheels.
    try:
        os.environ["PATH"] = os.pathsep.join(map(str,[freezer/"Scripts",site/"PySide6",site/"shiboken6",prefix/"bin",clean["PATH"]]))
        os.environ["VIRTUAL_ENV"] = str(freezer)
        os.environ["QT_PLUGIN_PATH"] = str(site/"PySide6/plugins")
        os.environ["PYNETLAB_RC5_APP_SOURCE"] = str(args.app_source)
        os.environ["PYNETLAB_RC5_SITE"] = str(site)
        os.environ["PYNETLAB_RC5_NATIVE_MAP"] = str(rec.evidence/"controlled-native-map.json")
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
        rec.run("controlled-import-screen", [py, "-c",
            "import json,sysconfig; from pathlib import Path; import PySide6,shiboken6; "
            "from PySide6 import QtCore,QtGui,QtWidgets; "
            "site=Path(sysconfig.get_path('purelib')).resolve(); "
            "mods=[PySide6,shiboken6,QtCore,QtGui,QtWidgets]; "
            "assert all(Path(m.__file__).resolve().is_relative_to(site) for m in mods); "
            "assert PySide6.__version__==shiboken6.__version__==QtCore.qVersion()=='6.8.3'; "
            "print(json.dumps({'modules':{m.__name__:m.__file__ for m in mods},"
            "'qt_version':QtCore.qVersion(),'qt_prefix':QtCore.QLibraryInfo.path(QtCore.QLibraryInfo.LibraryPath.PrefixPath)}))"],
            args.app_source)
        rec.run("controlled-source-tests", [py,"-m","unittest","discover","-s","test","-v"], args.app_source)
        rec.run("new-onedir-freeze", [py,"-m","PyInstaller","--noconfirm","--clean",
                "--distpath",work/"dist","--workpath",work/"freeze-build",
                ROOT/"packaging/pynetlab_rc5_controlled.spec"], args.app_source)
    finally:
        os.environ.clear(); os.environ.update(clean)
    # Run verification using the freezer's interpreter and only OS runtime paths.
    system = Path(os.environ["SystemRoot"])
    try:
        os.environ["PATH"] = os.pathsep.join(map(str,[system/"System32", system,
                                      system/"System32/WindowsPowerShell/v1.0"]))
        for name in ("PYTHONHOME","PYTHONPATH","QT_PLUGIN_PATH","QT_QPA_PLATFORM_PLUGIN_PATH","VIRTUAL_ENV"):
            os.environ.pop(name,None)
        rec.run("verify-new-onedir", [py, __file__, "--verify-only", "--work", work,
                "--evidence", rec.evidence, "--app-source", args.app_source])
    finally:
        os.environ.clear(); os.environ.update(clean)
    return read_json(rec.evidence/"controlled-onedir-result.json")


def verify(args):
    """Executed with freezer interpreter to inspect embedded contents."""
    from PyInstaller.archive.readers import CArchiveReader
    from windows_runtime_inventory import audit_windows_runtime
    from build_distribution import bundle_manifest, collect_notices
    app = args.work/"dist/PyNetLab"
    ev = args.evidence
    orig = read_json(ROOT/"docs/license-evidence/rc4-runtime-inventory.json")
    native = read_json(ev/"controlled-native-map.json")
    actual = verify_frozen_native(app,native,orig)
    audit_windows_runtime(app, ev/"controlled-pe-inventory.json", system_crt=True,system_msvc=True)
    site = Path(sysconfig.get_path("purelib"))
    archive=CArchiveReader(str(app/"PyNetLab.exe"))
    pyz=archive.open_embedded_archive("PYZ.pyz")
    rows=[]
    import PyInstaller
    roots=[("CPython 3.11.9 stdlib",Path(sysconfig.get_path("stdlib"))),
           ("controlled CMake package site", site),
           ("pinned application source",args.app_source),
           ("verified PyInstaller fake-modules",Path(PyInstaller.__file__).parent/"fake-modules")]
    all_rows=[]
    for name in sorted(pyz.toc):
        row=compare_code(name,pyz.extract(name),roots)
        all_rows.append(row)
        if name=="PySide6" or name.startswith("PySide6.") or name=="shiboken6" or name.startswith("shiboken6."):
            rows.append(row)
    write_json(ev/"controlled-pyz-source-screen.json",all_rows)
    write_json(ev/"controlled-embedded-bindings.json",rows)
    if not {"PySide6","shiboken6"} <= {r["module"] for r in rows} or any(
        r["status"] not in ("compiled source match","namespace/no embedded code") for r in rows):
        raise ValueError("Unable to match frozen binding support code to controlled installation")
    before=bundle_manifest(app)
    smoke=args.work/"smoke"
    smoke.mkdir()
    for platform in ("offscreen","windows"):
        result=fresh_smoke(app,smoke,platform)
        write_json(ev/f"controlled-{platform}-smoke.json",result)
    inv={"files":[{"path":"_internal/"+k,"sha256":v} for k,v in actual.items()]}
    modules=loaded_modules(app,smoke,inv)
    observed={x["path"].removeprefix("_internal/"):x["sha256"] for x in modules["observed"].values()}
    if not set(BINDING_INSTALL_PATHS)<=observed.keys() or any(v!=actual[k] for k,v in observed.items()):
        raise ValueError("Unexpected startup native hashes or missing binding modules")
    write_json(ev/"controlled-loaded-modules.json",modules)
    manifest=bundle_manifest(app)
    if before!=manifest:
        raise ValueError("New onedir manifest changed during smoke tests")
    write_json(ev/"controlled-manifest.json",{"files":manifest,"scope":"new onedir application only"})
    # Collect candidates for review, not a final third-party notice package.
    dependencies=collect_notices(ev/"dependency-notice-candidates")
    write_json(ev/"controlled-dependencies.json",dependencies)
    write_json(ev/"controlled-onedir-result.json",{
        "status":"controlled onedir validation passed","application_source_commit":APP_COMMIT,
        "native_qt_files":len(native),"native_total":len(actual),"binding_support_modules":len(rows),
        "app_files":len(manifest),"exe_sha256":digest(app/"PyNetLab.exe"),
        "manifest_sha256":digest(ev/"controlled-manifest.json"),
        "source_code_checks":"controlled binding embedded matches; full PYZ screen retained for review",
        "pyz_modules":len(all_rows),"pyz_unresolved":[r["module"] for r in all_rows
            if r["status"] not in ("compiled source match","namespace/no embedded code")],
        "labs_per_smoke":76,"public_redistribution":"HOLD","installer_created":False})


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--work",type=Path,required=True)
    p.add_argument("--evidence",type=Path,required=True)
    p.add_argument("--app-source",type=Path,required=True)
    p.add_argument("--source-dir",type=Path)
    p.add_argument("--jobs",type=int,default=4)
    p.add_argument("--verify-only",action="store_true")
    a=p.parse_args()
    if sys.platform!="win32" or sys.version_info[:3]!=(3,11,9):
        p.error("Windows CPython 3.11.9 required")
    for name in ("work","evidence","app_source","source_dir"):
        path=getattr(a,name)
        if path is not None: setattr(a,name,path.resolve())
    if a.verify_only:
        verify(a); return
    if a.source_dir is None or a.jobs<1 or " " in str(a.work) or a.work.exists() or a.evidence.exists() or a.work.is_relative_to(a.evidence) or a.evidence.is_relative_to(a.work):
        p.error("Choose fresh separate short work and evidence paths, source directory and positive jobs")
    a.work.mkdir(parents=True); a.evidence.mkdir(parents=True)
    rec=Recorder(a.evidence)
    result={"status":"failed","public_redistribution":"HOLD","installer_created":False}
    try: result=build(a,rec)
    except Exception as ex:
        result.update(error=str(ex),failed_phase=rec.phase); raise
    finally:
        write_json(a.evidence/"stage-d1-result.json",result)


if __name__=="__main__": main()
