"""Stage D2: create, audit and test an unsigned RC5 controlled evaluation installer."""
from __future__ import annotations

import argparse
import importlib.util
import json
import marshal
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import sysconfig
import time
import zipfile

from build_rc5_controlled import APP_COMMIT, verify_frozen_native
from validate_qt_cpp_replacement import ROOT, Recorder, checked_file, digest, fresh_smoke, loaded_modules, write_json
from audit_rc4_frozen_python import compare_code, bootloader_check, digest_bytes

NAME = "PyNetLab-1.0.0-Windows-x64-Installer-RC5-Controlled-Evaluation"
GROUP = "PyNetLab RC5 Controlled Evaluation"
MSVC_IMPORTS = {"msvcp140.dll", "msvcp140_1.dll", "msvcp140_2.dll",
                "vcruntime140.dll", "vcruntime140_1.dll"}
INNO_VERSION = "6.7.1"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def runtime_version(value):
    # Use actual VCToolsVersion from the new build, not RC4's older minimum.
    match = re.fullmatch(r"14\.(\d+)\.(\d+)[\\/]?", value or "")
    if not match:
        raise ValueError(f"Unrecognized MSVC v14 compiler version: {value!r}")
    minor, build = (int(x) for x in match.groups())
    if (minor, build) < (44, 35207):
        raise ValueError("MSVC compiler older than reviewed D1 build")
    return minor, build, f"14.{minor}.{build}"


def file_map(root):
    rows = {}
    for p in sorted(root.rglob("*")):
        if p.is_symlink():
            raise ValueError(f"Unexpected symlink: {p}")
        if p.is_file():
            rows[p.relative_to(root).as_posix()] = digest(p)
    return rows


def manifest_map(record):
    rows = record["files"]
    if any(r["type"] != "file" for r in rows):
        raise ValueError("Unexpected non-file manifest member")
    result = {r["path"]: r["sha256"] for r in rows}
    if len(result)!=len(rows) or "PyNetLab.exe" not in result:
        raise ValueError("Unexpected manifest contents")
    return result


def verify_tree(root, expected):
    actual = file_map(root)
    if actual != expected:
        diff = sorted(set(actual)^set(expected) |
                      {k for k,v in actual.items() if k in expected and v != expected[k]})
        raise ValueError(f"Payload hash or file set mismatch: {diff[:20]}")
    return len(actual)


def validate_d1_input(app, evidence):
    result = read_json(evidence / "stage-d1-result.json")
    if (result["status"] != "controlled onedir validation passed" or
        result["application_source_commit"] != APP_COMMIT or
        result["native_qt_files"] != 17 or result["native_total"] != 26 or
        result["pyz_unresolved"] or result["labs_per_smoke"] != 76 or
        result["installer_created"] or result["public_redistribution"] != "HOLD"):
        raise ValueError("D1 gate not satisfied for current build")
    manifest_path = evidence / "controlled-manifest.json"
    if digest(manifest_path) != result["manifest_sha256"]:
        raise ValueError("D1 manifest hash changed")
    expected = manifest_map(read_json(manifest_path))
    if len(expected) != 141 or expected["PyNetLab.exe"] != result["exe_sha256"]:
        raise ValueError("Unexpected D1 application payload")
    verify_tree(app, expected)
    native = read_json(evidence / "controlled-native-map.json")
    inventory = read_json(ROOT / "docs/license-evidence/rc4-runtime-inventory.json")
    verify_frozen_native(app, native, inventory)
    pe = read_json(evidence / "controlled-pe-inventory.json")
    if (pe["count"] != 26 or pe["unmatched_origins"] or not pe["uses_os_ucrt"]
            or not pe["uses_system_msvc"] or set(pe["msvc_imports"]) != MSVC_IMPORTS):
        raise ValueError("Unexpected runtime inventory")
    return expected, native, inventory, result


def full_archive_audit(app, app_source, evidence, d1):
    """Read the actual new candidate's bytecode without executing embedded code."""
    import PyInstaller
    from PyInstaller.archive.readers import CArchiveReader
    site = Path(sysconfig.get_path("purelib"))
    pi = Path(PyInstaller.__file__).parent
    roots = [
        ("CPython 3.11.9 stdlib",Path(sysconfig.get_path("stdlib"))),
        ("controlled CMake package site",site),
        ("pinned application source",app_source),
        ("verified PyInstaller fake-modules",pi/"fake-modules"),
    ]
    archive=CArchiveReader(str(app/"PyNetLab.exe"))
    crows=[]; pyz_rows=[]
    for name,entry in sorted(archive.toc.items()):
        raw=archive.extract(name)
        row={"name":name,"type":entry[-1],"size":len(raw),"sha256":digest_bytes(raw)}
        if entry[-1] in ("s","m","M"):
            row["source_screen"]=compare_code(name,marshal.loads(raw),
                roots+[("verified PyInstaller loader",pi/"loader"),
                       ("verified PyInstaller runtime hooks",pi/"hooks/rthooks")])
        elif entry[-1]=="z":
            pyz=archive.open_embedded_archive(name)
            for module in sorted(pyz.toc):
                m=compare_code(module,pyz.extract(module),roots)
                raw_code=pyz.extract(module,raw=True)
                m["raw_code_sha256"]=digest_bytes(raw_code) if raw_code is not None else None
                pyz_rows.append(m)
        else:
            raise ValueError(f"Unreviewed CArchive entry type: {entry[-1]}")
        crows.append(row)
    write_json(evidence/"embedded-modules.json",{"carchive":crows,"pyz":pyz_rows})
    base=[]
    with zipfile.ZipFile(app/"_internal/base_library.zip") as z:
        if z.testzip() is not None:
            raise ValueError("Corrupt Python base library")
        for name in sorted(z.namelist()):
            if name.endswith("/"): continue
            raw=z.read(name)
            if not name.endswith(".pyc") or raw[:4]!=importlib.util.MAGIC_NUMBER or len(raw)<16:
                raise ValueError(f"Unexpected base library member: {name}")
            mod=name.removesuffix(".pyc").replace("/",".").removesuffix(".__init__")
            row=compare_code(mod,marshal.loads(raw[16:]),roots)
            row.update(member=name,sha256=digest_bytes(raw));base.append(row)
    write_json(evidence/"base-library.json",base)
    boot=bootloader_check(app/"PyNetLab.exe")
    write_json(evidence/"bootloader.json",boot)
    if (len(crows)!=10 or len(pyz_rows)!=159 or len(base)!=155 or
        any(r["status"]!="compiled source match" for r in pyz_rows+base) or
        any(r.get("source_screen",{}).get("status")!="compiled source match" for r in crows if r["type"]!="z") or
        not any(r["text_matches"] for r in boot["candidates"])):
        raise RuntimeError("Full embedded source screen requires review before installer assembly")
    d1_rows=read_json(d1/"controlled-pyz-source-screen.json")
    # Re-marshalling a code object in another process is not a raw-byte
    # identity check; compare the source match records. The EXE/manifest
    # hash check already binds both audits to this exact application.
    def screen(rows):
        return [{k:v for k,v in r.items() if k not in
                 ("raw_code_sha256","archive_code_sha256")} for r in rows]
    if screen(pyz_rows)!=screen(d1_rows):
        raise RuntimeError("PYZ source screen differs from D1 evidence of this build")
    return {"pyz":len(pyz_rows),"base_library":len(base),"carchive_script_modules":9,
            "pyz_unresolved":0,"base_library_unresolved":0,
            "bootloader_scope":"PE section matching only"}


def source_inputs(source_dir, d1):
    cross=read_json(d1/"rc4-source-crosscheck.json")
    record=read_json(source_dir/"SOURCE_CANDIDATES.json")
    if record["archives"]!=cross["archives"]:
        raise ValueError("Source candidate records differ")
    for r in cross["archives"]:
        if digest(checked_file(source_dir,r["file"]))!=r["sha256"]:
            raise ValueError("Source archive changed after D1")
    candidate=checked_file(source_dir,"UPSTREAM_NOTICE_CANDIDATES.zip")
    if digest(candidate)!=cross["notice_archive_sha256"]:
        raise ValueError("Source notice candidate archive changed")
    return candidate


def stage_payload(payload, app, app_source, d1, evidence, source_dir, runtime, result):
    payload.mkdir()
    shutil.copytree(app,payload/"PyNetLab")
    for n in ("README.md","LICENSE","RELEASE_NOTES.md","CHANGELOG.md","CITATION.cff"):
        p=app_source/n
        if p.is_file():shutil.copy2(p,payload/n)
    shutil.copytree(app_source/"docs",payload/"docs")
    for n in ("INSTALLER_RC5_EVALUATION.txt","THIRD_PARTY_NOTICES.md"):
        shutil.copy2(ROOT/"packaging"/n,payload)
    notices=payload/"dependency-notices"
    shutil.copytree(d1/"dependency-notice-candidates",notices)
    candidate=source_inputs(source_dir,d1)
    shutil.copy2(candidate,notices)
    inno=ROOT/"packaging/upstream-notices/Inno-Setup-6.7.1-LICENSE.txt"
    shutil.copy2(inno,notices/inno.name)
    # Preserve original Qt source notice candidates rather than treating a small
    # list of extracted notices as a complete attribution finding.
    with zipfile.ZipFile(candidate) as z:
        for n in ("GPL-3.0-only.txt","LGPL-3.0-only.txt"):
            choices=[x for x in z.namelist() if x.startswith("qtbase-") and x.endswith("/LICENSES/"+n)]
            if len(choices)!=1: raise ValueError(f"Missing or ambiguous Qt license: {n}")
            (notices/n).write_bytes(z.read(choices[0]))
    if not (notices/"Python-LICENSE.txt").is_file() or not (payload/"LICENSE").is_file():
        raise RuntimeError("Required original project or Python license candidate missing")
    shutil.copy2(source_dir/"SOURCE_CANDIDATES.json",payload)
    shutil.copy2(ROOT/"packaging/rc5-binding-build-lock.txt",payload)
    shutil.copy2(ROOT/"packaging/rc5-freezer-lock.txt",payload)
    for n in ("controlled-manifest.json","controlled-native-map.json","controlled-pe-inventory.json",
              "controlled-embedded-bindings.json","controlled-package-inventory.json","toolchain.json"):
        shutil.copy2(d1/n,payload)
    for n in ("embedded-modules.json","base-library.json","bootloader.json"):
        shutil.copy2(evidence/n,payload)
    shutil.copy2(ROOT/"docs/license-evidence/rc4-qt-notice-triage.json",
                 payload/"rc4-qt-notice-triage.json")
    info={"channel":"unsigned maintainer evaluation only","public_redistribution":"HOLD",
          "application_source_commit":APP_COMMIT,"build_commit":os.getenv("GITHUB_SHA"),
          "compiler_runtime_minimum":runtime,"application_manifest_sha256":result["manifest_sha256"],
          "application_exe_sha256":result["exe_sha256"],
          "source_archives":"three hash-verified Qt/PySide/Shiboken inputs; separate evaluation companion",
          "scope":"candidate notice/source inventory only; final terms, applicable attributions, and durable source delivery pending"}
    write_json(payload/"CONTROLLED_BUILD_INFO.json",info)
    shutil.copy2(ROOT/"packaging/RC5_SOURCE_AND_NOTICE_REVIEW.md",payload)
    sys.path.insert(0,str(ROOT/"packaging"))
    from windows_payload import is_msvc_runtime,is_windows_system_crt
    forbidden=[p.relative_to(payload).as_posix() for p in payload.rglob("*") if p.is_file() and
               (is_msvc_runtime(p.name) or is_windows_system_crt(p.name))]
    if forbidden: raise ValueError(f"Bundled system runtime DLLs: {forbidden}")
    return file_map(payload)


def source_companion(destination, source_dir, d1):
    """Retain exact native source inputs and build recipe for evaluation review."""
    destination.mkdir()
    source_inputs(source_dir,d1)
    cross=read_json(d1/"rc4-source-crosscheck.json")
    for name in [r["file"] for r in cross["archives"]]+[
            "SOURCE_CANDIDATES.json","UPSTREAM_NOTICE_CANDIDATES.zip"]:
        shutil.copy2(checked_file(source_dir,name),destination/name)
    recipes=destination/"recipe"
    for rel in ("scripts/build_rc5_controlled.py","scripts/build_rc5_installer.py",
                "scripts/validate_qt_cpp_replacement.py","scripts/validate_qt_bindings_replacement.py",
                "scripts/review_rc4_source_candidates.py","scripts/validate_rc4_replacement.py",
                "scripts/audit_rc4_frozen_python.py","scripts/verify_rc3_source_archive.py",
                "scripts/build_distribution.py","scripts/windows_runtime_inventory.py",
                "packaging/pynetlab_rc5_controlled.spec","packaging/rc5-binding-build-lock.txt",
                "packaging/rc5-freezer-lock.txt","packaging/windows_installer_rc5.iss",
                "packaging/INSTALLER_RC5_EVALUATION.txt",
                "packaging/upstream-notices/Inno-Setup-6.7.1-LICENSE.txt",
                "packaging/RC5_SOURCE_AND_NOTICE_REVIEW.md","packaging/windows_payload.py",
                "docs/license-evidence/rc4-report.json","docs/license-evidence/rc3-wheel-provenance.json",
                "docs/license-evidence/rc4-runtime-inventory.json","docs/license-evidence/rc4-qt-notice-triage.json",
                ".github/workflows/windows-rc5-controlled-d2.yml"):
        p=recipes/rel;p.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(checked_file(ROOT,rel),p)
    for n in ("toolchain.json","commands.json","controlled-native-map.json",
              "controlled-package-inventory.json","binding-wheel-hashes.json",
              "freezer-wheel-hashes.json","libclang-provenance.json"):
        shutil.copy2(d1/n,destination/n)
    for glob in ("*CMakeCache.txt","*config.summary","*config.opt"):
        for p in d1.glob(glob):
            shutil.copy2(p,destination/p.name)
    write_json(destination/"companion-manifest.json",file_map(destination))
    # Exact archives must again match after the copy.
    for row in cross["archives"]:
        if digest(destination/row["file"])!=row["sha256"]:
            raise ValueError("Companion source copy hash mismatch")


def locate_iscc():
    candidates=[os.getenv("ISCC"),shutil.which("ISCC.exe")]
    for var in ("ProgramFiles(x86)","ProgramFiles","LOCALAPPDATA"):
        if os.getenv(var): candidates.append(str(Path(os.environ[var])/"Inno Setup 6/ISCC.exe"))
    for s in candidates:
        if s and Path(s).is_file():return Path(s).resolve()
    raise RuntimeError("Inno Setup 6 compiler unavailable")


def verify_installed(payload_map, install, app_manifest):
    for name,sha in payload_map.items():
        if digest(checked_file(install,name))!=sha:
            raise ValueError(f"Installed payload differs: {name}")
    verify_tree(install/"PyNetLab",app_manifest)
    # Allow only Inno-generated uninstall data outside the payload.
    extra=set(file_map(install))-set(payload_map)
    if not extra or any(not re.fullmatch(r"unins\d+\.(?:exe|dat|msg)",x) for x in extra):
        raise ValueError(f"Unexpected installer-generated files: {sorted(extra)}")
    return len(payload_map)


def run(args):
    work,d1,ev=args.work,args.d1_evidence,args.evidence
    ev.mkdir(parents=True);args.output.mkdir(parents=True)
    rec=Recorder(ev)
    result={"status":"failed","public_redistribution":"HOLD","installer_created":False}
    installed=work/"rc5-installed"
    app=work/"dist/PyNetLab"
    sentinel=work/"student-project-sentinel.json"
    shortcut=Path(os.environ["APPDATA"])/"Microsoft/Windows/Start Menu/Programs"/GROUP/"PyNetLab.lnk"
    try:
        rec.phase="validate build and application manifest"
        expected,native,orig,controlled=validate_d1_input(app,d1)
        toolchain=read_json(d1/"toolchain.json")
        minor,build,runtime=runtime_version(toolchain["msvc"])
        if toolchain["build_commit"]!=os.getenv("GITHUB_SHA"):
            raise ValueError("Not the current workflow's D1 build")
        rec.phase="read-only full embedded-content audit"
        audit=full_archive_audit(app,args.app_source,ev,d1)
        rec.phase="stage new RC5 installer payload"
        payload=work/"rc5-payload"
        payload_map=stage_payload(payload,app,args.app_source,d1,ev,args.source_dir,runtime,controlled)
        verify_tree(payload/"PyNetLab",expected)
        write_json(ev/"installed-payload-manifest.json",payload_map)
        compiler=locate_iscc()
        rec.phase="compile version-bound Inno Setup evaluation"
        log=rec.run("inno-compile",[compiler,f"/DPayloadDir={payload}",
               f"/DInstallerOutputDir={args.output}",f"/DRuntimeMinor={minor}",f"/DRuntimeBuild={build}",
               f"/DRuntimeVersion={runtime}",ROOT/"packaging/windows_installer_rc5.iss"],ROOT,timeout=300)
        if f"Compiler engine version: Inno Setup {INNO_VERSION}".encode() not in log.read_bytes():
            raise ValueError("Unexpected Inno compiler version; review exact compiler/notice")
        installer=checked_file(args.output,NAME+".exe")
        installer_sha=digest(installer)
        write_json(ev/"inno-toolchain.json",{"compiler_version":INNO_VERSION,
            "compiler_sha256":digest(compiler),"runtime_floor":runtime,
            "license_candidate_sha256":digest(payload/"dependency-notices"/"Inno-Setup-6.7.1-LICENSE.txt")})
        if installed.exists() or shortcut.exists() or sentinel.exists():raise ValueError("Install test path not clean")
        sentinel.write_text("preserve",encoding="utf-8")
        # Do not permit the test to use the compiler or source build's DLL paths.
        old=os.environ.copy()
        system=Path(os.environ["SystemRoot"])
        os.environ["PATH"]=os.pathsep.join(map(str,[system/"System32",system,system/"System32/WindowsPowerShell/v1.0"]))
        for key in ("PYTHONHOME","PYTHONPATH","QT_PLUGIN_PATH","QT_QPA_PLATFORM_PLUGIN_PATH","VIRTUAL_ENV"):
            os.environ.pop(key,None)
        try:
            rec.run("rc5-install",[installer,"/VERYSILENT","/SUPPRESSMSGBOXES","/NORESTART","/SP-",
                       f"/DIR={installed}","/TASKS=",f"/LOG={ev/'installer.log'}"],timeout=300)
            rec.phase="installed payload verification"
            count=verify_installed(payload_map,installed,expected)
            if not shortcut.is_file():raise RuntimeError("Start Menu shortcut missing")
            smoke_work=work/"rc5-smoke";smoke_work.mkdir()
            for platform in ("offscreen","windows"):
                rec.phase=f"installed {platform} smoke"
                write_json(ev/f"installed-{platform}-smoke.json",fresh_smoke(installed/"PyNetLab",smoke_work,platform))
            rec.phase="installed loaded module provenance"
            inv={"files":[{"path":r["path"],"sha256":expected[r["path"]]} for r in orig["files"]]}
            mods=loaded_modules(installed/"PyNetLab",smoke_work,inv)
            write_json(ev/"installed-loaded-modules.json",mods)
            observed={r["path"]:r["sha256"] for r in mods["observed"].values()}
            if any(expected[k]!=v for k,v in observed.items()) or not {
                "_internal/"+k for k in native if k.endswith((".pyd",".abi3.dll"))}<=set(observed):
                raise RuntimeError("Installed module path/hash verification failed")
            verify_installed(payload_map,installed,expected)
            verify_tree(app,expected)
        finally:
            try:
                uninstallers=sorted(installed.glob("unins*.exe"))
                if uninstallers:
                    if len(uninstallers)!=1: raise RuntimeError("Ambiguous uninstaller")
                    rec.run("rc5-uninstall",[uninstallers[0],"/VERYSILENT","/SUPPRESSMSGBOXES","/NORESTART",
                            f"/LOG={ev/'uninstall.log'}"],timeout=300)
            finally:
                os.environ.clear();os.environ.update(old)
        for _ in range(30):
            if not any((installed / n).exists() for n in payload_map) and not shortcut.exists():break
            time.sleep(1)
        else:raise RuntimeError("Uninstall did not remove app and shortcut")
        if sentinel.read_text(encoding="utf-8")!="preserve":raise RuntimeError("Uninstall altered outside sentinel")
        if digest(installer)!=installer_sha:raise ValueError("Installer changed during acceptance")
        rec.phase="assemble exact controlled source companion"
        source_companion(args.companion,args.source_dir,d1)
        (args.output/(NAME+".exe.sha256")).write_text(f"{installer_sha}  {NAME}.exe\n",encoding="utf-8")
        result.update(status="passed",installer_created=True,installer_sha256=installer_sha,
            application_manifest_sha256=controlled["manifest_sha256"],application_sha256=controlled["exe_sha256"],
            native_files=26,controlled_qt_files=17,installed_payload_files=count,labs_each=76,
            archive_screen=audit,runtime_minimum=runtime,inno_version=INNO_VERSION,
            app_removed=True,shortcut_removed=True,outside_project_preserved=True,
            channel="unsigned evaluation only",notice_review="pending",source_delivery="evaluation companion only",
            source_companion_manifest_sha256=digest(args.companion/"companion-manifest.json"),
            manual_clean_windows_acceptance="pending",public_redistribution="HOLD")
    except Exception as exc:
        result.update(error=str(exc),failed_phase=rec.phase)
        raise
    finally:
        write_json(ev/"stage-d2-result.json",result)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("work","d1-evidence","evidence","output","source-dir","app-source","companion"):
        p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    if sys.platform!="win32" or sys.version_info[:3]!=(3,11,9):p.error("Windows CPython 3.11.9 required")
    for name in ("work","d1_evidence","evidence","output","source_dir","app_source","companion"):
        setattr(a,name,getattr(a,name).resolve())
    if a.evidence.exists() or a.output.exists() or a.companion.exists():p.error("Use fresh output/evidence/companion directories")
    run(a)

if __name__=="__main__":main()
