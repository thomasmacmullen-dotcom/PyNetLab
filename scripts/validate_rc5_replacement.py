"""Stage E1: independently rebuild and replace the actual RC5 evaluation externals.

Only a disposable Windows runner installation and copy are touched. No new
installer, frozen EXE, or release is produced. This is technical evidence,
not a final corresponding-source or license-compliance determination.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import sys
import time
import zipfile

from build_rc5_controlled import freeze, verify_frozen_native, expected_native
from build_rc5_installer import (NAME, GROUP, manifest_map, verify_installed,
                                 verify_tree, runtime_version)
from repair_rc5_source_companion import MANIFEST_SHA
from validate_qt_cpp_replacement import (
    ROOT, SOURCE_HASHES, QT_FLAGS, QTBASE, QTSVG, PYSIDE, MARKERS,
    Recorder, add_marker, safe_extract, collect_config, checked_file, digest,
    select_cpp_replacements, fresh_smoke, loaded_modules, write_json,
)
from validate_qt_bindings_replacement import (
    BINDING_MARKERS, BINDING_INSTALL_PATHS, binding_build_command,
    binding_install_directory, install_clang, select_binding_replacements,
)

INSTALLER_SHA = "083d3a1b599030390c56abc4fb9532ce44c4cfffb9a8421006cfc0cb3ec54521"
APP_SHA = "0a4f8a46142f63edb72ae64de8e2d0cb7cb203bd754697bc5eb66666e4f9710a"
APP_MANIFEST_SHA = "4baf41d1cefb72a8dfa7575017e02c08830ec30f8971846bcaef75f307ec5a16"
PAYLOAD_MANIFEST_SHA = "5167d17efe1c823d34e4fd8d3036527ba12625bf4c5c67ef1c13a44093e4862f"
COMPANION_SHA = "9ca9fe5eb3d61e401c4d63759265a3d39307abf744296c8c051f51d7ad1fffad"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def require_hash(path, sha):
    if digest(path) != sha:
        raise ValueError(f"SHA-256 mismatch: {path.name}")


def extract_companion(archive, destination):
    require_hash(archive, COMPANION_SHA)
    destination.mkdir()
    with zipfile.ZipFile(archive) as z:
        name = "companion-manifest.json"
        raw = z.read(name)
        if hashlib.sha256(raw).hexdigest() != MANIFEST_SHA:
            raise ValueError("Original companion manifest mismatch")
        expected = json.loads(raw)
        if len(expected) != 44 or len(z.namelist()) != 45 or set(z.namelist()) != set(expected) | {name}:
            raise ValueError("Companion member set mismatch")
        for rel, sha in expected.items():
            parts = rel.split("/")
            if any(x in ("", ".", "..") or ":" in x or "\\" in x for x in parts):
                raise ValueError(f"Unsafe companion path: {rel}")
            target = destination.joinpath(*parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            with z.open(rel) as src, target.open("xb") as dst:
                shutil.copyfileobj(src, dst)
            require_hash(target, sha)
        (destination/name).write_bytes(raw)
    for rel, sha in SOURCE_HASHES.items():
        require_hash(destination/rel, sha)
    return expected


def load_manifests(d1, d2):
    require_hash(d1/"controlled-manifest.json", APP_MANIFEST_SHA)
    require_hash(d2/"installed-payload-manifest.json", PAYLOAD_MANIFEST_SHA)
    app = manifest_map(read_json(d1/"controlled-manifest.json"))
    payload = read_json(d2/"installed-payload-manifest.json")
    if len(app)!=141 or len(payload)!=227 or app["PyNetLab.exe"]!=APP_SHA:
        raise ValueError("Unexpected RC5 manifest cardinality or EXE")
    if {k.removeprefix("PyNetLab/"): v for k,v in payload.items()
            if k.startswith("PyNetLab/")} != app:
        raise ValueError("RC5 app and installed payload manifests disagree")
    return app, payload


def validated_inventory(app_map, native_map, original):
    # Retain the RC4-reviewed path names, but use only RC5 hashes as baseline.
    qt = {"_internal/"+rel: sha for rel,sha in native_map.items()}
    if set(native_map) != set(expected_native(original)):
        raise ValueError("RC5-native path set differs from reviewed 17-file mapping")
    native = {r["path"]: app_map[r["path"]] for r in original["files"]}
    if len(native)!=26 or any(native[k]!=v for k,v in qt.items()):
        raise ValueError("RC5-native map and app manifest disagree")
    if any(native[r["path"]]!=r["sha256"] for r in original["files"] if r["path"] not in qt):
        raise ValueError("Nine CPython native identities differ from reviewed baseline")
    return {"files":[{"path":k,"sha256":v} for k,v in native.items()]}


def verify_support(install_root, embedded_rows):
    rows=[]
    for row in embedded_rows:
        if row["status"]!="compiled source match" or len(row["candidates"])!=1:
            raise ValueError("Embedded support cannot be matched uniquely")
        c=row["candidates"][0]
        if c["origin"]!="controlled CMake package site":
            raise ValueError("Unexpected embedded support origin")
        source=checked_file(install_root/"Lib/site-packages",c["source_path_within_origin"])
        require_hash(source,c["source_sha256"])
        rows.append({"module":row["module"],"source":c["source_path_within_origin"],
                     "rebuilt_support_sha256":digest(source),"original_source_sha256":c["source_sha256"]})
    if {r["module"] for r in rows}!={"PySide6","shiboken6"} or len(rows)!=2:
        raise ValueError("Unexpected embedded binding support set")
    return rows


@contextmanager
def system_runtime_only():
    old=os.environ.copy()
    system=Path(os.environ["SystemRoot"])
    os.environ["PATH"]=os.pathsep.join(map(str,[system/"System32",system,system/"System32/WindowsPowerShell/v1.0"]))
    for key in ("PYTHONHOME","PYTHONPATH","QT_PLUGIN_PATH","QT_QPA_PLATFORM_PLUGIN_PATH",
                "VIRTUAL_ENV","QML_IMPORT_PATH","QML2_IMPORT_PATH","QTDIR"):
        os.environ.pop(key,None)
    try:
        yield
    finally:
        os.environ.clear()
        os.environ.update(old)


def rebuild(source, work, rec, jobs):
    ev=rec.evidence
    rec.phase="validate recorded D2 build configuration"
    toolchain=read_json(source/"toolchain.json")
    actual=runtime_version(os.getenv("VCToolsVersion"))[2]
    if actual!=toolchain["msvc"] or toolchain["flags"]!=QT_FLAGS or toolchain["sources"]!=SOURCE_HASHES:
        raise ValueError("RC5 compiler, source or Qt configuration differs; review before replacement")
    write_json(ev/"toolchain.json",{"msvc":actual,"sdk":os.getenv("WindowsSDKVersion"),
        "python":sys.version,"flags":QT_FLAGS,"source_hashes":SOURCE_HASHES,
        "companion_sha256":COMPANION_SHA,"scope":"marked compatible replacement; not bit reproducibility"})
    for tool, argv in (("cl",["/Bv"]),("cmake",["--version"]),("ninja",["--version"])):
        rec.run(tool+"-version",[tool+".exe",*argv],accepted=(0,2) if tool=="cl" else (0,))
    src=work/"src"
    src.mkdir()
    base,svg,bindings=(safe_extract(source/n,src) for n in (QTBASE,QTSVG,PYSIDE))
    # Reuse the four previously successful Stage A/B marker patches, now
    # against the verified unmarked RC5 baseline; no API changes.
    markers=[add_marker(base,MARKERS[QTBASE],ev,"qtbase"),
             add_marker(svg,MARKERS[QTSVG],ev,"qtsvg")]
    for marker in BINDING_MARKERS:
        markers.append(add_marker(bindings,marker,ev,marker[2]))
    write_json(ev/"marker-provenance.json",markers)
    prefix,b,s=work/"qt",work/"b",work/"s"
    b.mkdir();s.mkdir()
    rec.batch("qtbase-configure",base/"configure.bat",["-prefix",prefix,*QT_FLAGS],b)
    collect_config(b,ev,"qtbase")
    rec.run("qtbase-build",["cmake.exe","--build",".","--parallel",str(jobs)],b)
    rec.run("qtbase-install",["cmake.exe","--install","."],b)
    rec.batch("qtsvg-configure",prefix/"bin/qt-configure-module.bat",[svg],s)
    collect_config(s,ev,"qtsvg")
    rec.run("qtsvg-build",["cmake.exe","--build",".","--parallel",str(jobs)],s)
    rec.run("qtsvg-install",["cmake.exe","--install","."],s)
    clang=install_clang(work,rec)
    clean=os.environ.copy()
    try:
        venv=work/"venv"
        rec.run("binding-venv",[sys.executable,"-m","venv",venv])
        py=venv/"Scripts/python.exe"
        os.environ["VIRTUAL_ENV"]=str(venv)
        os.environ["LLVM_INSTALL_DIR"]=str(clang)
        os.environ["PATH"]=os.pathsep.join(map(str,[venv/"Scripts",clang/"bin",prefix/"bin",clean["PATH"]]))
        freeze(checked_file(source,"recipe/packaging/rc5-binding-build-lock.txt"),py,work,rec,"binding")
        rec.run("bindings-build",binding_build_command(py,prefix,jobs),bindings)
    finally:
        os.environ.clear()
        os.environ.update(clean)
        for i,p in enumerate(sorted(bindings.rglob("CMakeCache.txt"))):
            shutil.copy2(p,ev/f"binding-{i}-{p.parent.name}-CMakeCache.txt")
    installed=binding_install_directory(bindings)
    for _,dll,symbol in list(MARKERS.values())+list(BINDING_MARKERS):
        loc=installed/"bin"/dll if dll in {m[1] for m in BINDING_MARKERS} else prefix/"bin"/dll
        log=rec.run(dll+"-exports",["dumpbin.exe","/EXPORTS",loc])
        if symbol.encode("ascii") not in log.read_bytes():
            raise ValueError(f"Rebuilt library lacks marker export: {dll}")
    return prefix,installed


def run(args):
    work,ev=args.work,args.evidence
    work.mkdir();ev.mkdir()
    rec=Recorder(ev)
    result={"status":"failed","public_redistribution":"HOLD","installer_changed":False}
    installed=work/"rc5-installed"
    sentinel=work/"outside-project.json"
    shortcut=Path(os.environ["APPDATA"])/"Microsoft/Windows/Start Menu/Programs"/GROUP/"PyNetLab.lnk"
    try:
        rec.phase="verify immutable installer, source companion and D2 manifests"
        require_hash(args.installer,INSTALLER_SHA)
        source=work/"source"
        extract_companion(args.companion,source)
        manifest,payload=load_manifests(args.d1,args.d2)
        original=read_json(ROOT/"docs/license-evidence/rc4-runtime-inventory.json")
        native=read_json(source/"controlled-native-map.json")
        inventory=validated_inventory(manifest,native,original)
        result.update(installer_sha256=INSTALLER_SHA,application_sha256=APP_SHA,
                      application_manifest_sha256=APP_MANIFEST_SHA,payload_manifest_sha256=PAYLOAD_MANIFEST_SHA,
                      source_companion_sha256=COMPANION_SHA)
        prefix,bind_install=rebuild(source,work,rec,args.jobs)
        # Install the immutable D2 candidate only after the independent build.
        with system_runtime_only():
            if installed.exists() or shortcut.exists() or sentinel.exists():
                raise ValueError("Use a clean disposable runner; existing RC5 installation detected")
            sentinel.write_text("preserve",encoding="utf-8")
            try:
                rec.run("rc5-install",[args.installer,"/VERYSILENT","/SUPPRESSMSGBOXES","/NORESTART","/SP-",
                        f"/DIR={installed}","/TASKS=",f"/LOG={ev/'installer.log'}"],timeout=300)
                rec.phase="verify actual installed payload and baseline native files"
                app=installed/"PyNetLab"
                verify_installed(payload,installed,manifest)
                verify_frozen_native(app,native,original)
                if not shortcut.is_file():
                    raise ValueError("RC5 Start Menu shortcut missing")
                support=verify_support(bind_install,read_json(installed/"controlled-embedded-bindings.json"))
                write_json(ev/"embedded-support-source-match.json",support)
                copy=work/"replacement"
                shutil.copytree(app,copy)
                smoke=work/"smoke";smoke.mkdir()
                for platform in ("windows","offscreen"):
                    write_json(ev/f"baseline-{platform}.json",fresh_smoke(copy,smoke,platform))
                verify_tree(copy,manifest)
                rec.phase="replace exactly 17 native files in disposable copy"
                candidates={**select_cpp_replacements(copy,prefix,inventory),
                            **select_binding_replacements(copy,bind_install,inventory)}
                paths={"_internal/"+k for k in native}
                if set(candidates)!=paths:
                    raise ValueError("Replacement path set differs from RC5 controlled native map")
                new={}
                for rel,(target,built,sha) in candidates.items():
                    if sha==manifest[rel]:
                        raise ValueError(f"Not a changed replacement: {rel}")
                    shutil.copy2(built,target)
                    require_hash(target,sha)
                    new[rel]=sha
                write_json(ev/"replacement-hashes.json",[
                    {"path":rel,"before":manifest[rel],"after":sha} for rel,sha in sorted(new.items())])
                rec.phase="replacement native and offscreen smoke"
                for platform in ("windows","offscreen"):
                    write_json(ev/f"replacement-{platform}.json",fresh_smoke(copy,smoke,platform))
                rec.phase="replacement loaded-module paths and hashes"
                observed=loaded_modules(copy,smoke,inventory)
                write_json(ev/"loaded-modules.json",observed)
                found={r["path"]:r["sha256"] for r in observed["observed"].values()}
                merged={**manifest,**new}
                if not {"_internal/"+rel for rel in BINDING_INSTALL_PATHS}<=set(found) or any(merged[k]!=v for k,v in found.items()):
                    raise ValueError("Six binding modules not observed or loaded-module hash differs")
                verify_tree(copy,merged)
                verify_installed(payload,installed,manifest)
                require_hash(args.installer,INSTALLER_SHA)
                write_json(ev/"support-boundary.json",{
                    "frozen_exe_sha256":APP_SHA,"embedded_binding_support_sources_compared":support,
                    "embedded_executable_not_relinked":True,"all_nonreplacement_app_files_preserved":124})
                result.update(replaced_files=17,unchanged_application_files=124,
                    original_payload_unchanged=True,observed_modules=len(found),all_six_bindings_observed=True,
                    baseline_labs_each=76,replacement_labs_each=76,embedded_support_source_matches=2,
                    embedded_exe_unchanged=True)
            finally:
                uninstallers=list(installed.glob("unins*.exe"))
                if uninstallers:
                    if len(uninstallers)!=1: raise ValueError("Ambiguous uninstaller")
                    rec.run("rc5-uninstall",[uninstallers[0],"/VERYSILENT","/SUPPRESSMSGBOXES","/NORESTART",
                            f"/LOG={ev/'uninstall.log'}"],timeout=300)
            for _ in range(30):
                if not any((installed/rel).exists() for rel in payload) and not shortcut.exists():break
                time.sleep(1)
            else:raise RuntimeError("Uninstall left payload or shortcut")
            if sentinel.read_text(encoding="utf-8")!="preserve":
                raise ValueError("Outside project was modified")
        result.update(status="passed",outside_project_preserved=True,app_removed=True,
                      shortcut_removed=True,manual_windows_acceptance="pending",
                      scope="native compatible replacement; embedded executable not relinked; licensing review pending")
    except Exception as exc:
        result.update(error=str(exc),failed_phase=rec.phase)
        raise
    finally:
        write_json(ev/"stage-e1-result.json",result)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("installer","companion","d1","d2","work","evidence"):
        p.add_argument("--"+name,required=True,type=Path)
    p.add_argument("--jobs",type=int,default=4)
    args=p.parse_args()
    for name in ("installer","companion","d1","d2","work","evidence"):
        setattr(args,name,getattr(args,name).resolve())
    if sys.platform!="win32" or sys.version_info[:3]!=(3,11,9):
        p.error("Windows CPython 3.11.9 required")
    if args.work.exists() or args.evidence.exists() or " " in str(args.work) or args.jobs<1:
        p.error("Use fresh short work and evidence directories")
    if args.work.is_relative_to(args.evidence) or args.evidence.is_relative_to(args.work):
        p.error("Work and evidence must be separate")
    run(args)

if __name__=="__main__":
    main()
