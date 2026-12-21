"""Compile, install, verify and uninstall an unsigned Windows evaluation build."""
from pathlib import Path
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile

from build_distribution import ROOT, __version__, sha256_file, smoke_test, platform_target

NAME = "PyNetLab-1.0.0-Windows-x64-Installer-RC4-Evaluation"


def locate_iscc():
    candidates = [os.environ.get("ISCC"), shutil.which("ISCC.exe")]
    for var in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA"):
        if os.environ.get(var):
            candidates.append(str(Path(os.environ[var]) / "Inno Setup 6" / "ISCC.exe"))
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return Path(candidate).resolve()
    raise RuntimeError("Inno Setup 6 compiler not found. Set ISCC to its full path.")


def run(args, **kwargs):
    subprocess.run([str(a) for a in args], check=True, timeout=300, **kwargs)


def verify_payload(payload, installed):
    count = 0
    for source in payload.rglob("*"):
        if not source.is_file():
            continue
        target = installed / source.relative_to(payload)
        if not target.is_file() or sha256_file(source) != sha256_file(target):
            raise RuntimeError(f"Installed file missing or altered: {source.relative_to(payload)}")
        count += 1
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "release")
    parser.add_argument("--source-dir", type=Path, required=True,
                        help="Verified Qt upstream source candidate evidence directory")
    args = parser.parse_args()
    source_dir = args.source_dir.resolve()
    source_info = json.loads((source_dir / "SOURCE_CANDIDATES.json").read_text(encoding="utf-8"))
    for item in source_info["archives"]:
        if sha256_file(source_dir / item["file"]) != item["sha256"]:
            raise RuntimeError("Source candidate hash mismatch")
    if sha256_file(source_dir / "UPSTREAM_NOTICE_CANDIDATES.zip") != source_info["notice_archive_sha256"]:
        raise RuntimeError("Notice archive hash mismatch")
    if platform_target() != ("windows", "x86_64") or __version__ != "1.0.0":
        raise RuntimeError("Installer RC4 targets PyNetLab 1.0.0 on Windows x64.")
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    archive = output / f"PyNetLab-{__version__}-windows-x86_64.zip"
    checksum = output / (archive.name + ".sha256")
    if sha256_file(archive) != checksum.read_text(encoding="utf-8").split()[0]:
        raise RuntimeError("Portable package checksum mismatch")
    compiler = locate_iscc()
    with tempfile.TemporaryDirectory(prefix="pynetlab-installer-") as folder:
        work = Path(folder)
        with zipfile.ZipFile(archive) as bundle:
            bundle.extractall(work)
        payload = work / archive.stem
        info = json.loads((payload / "BUILD_INFO.json").read_text(encoding="utf-8"))
        if (info["version"], info["platform"], info["architecture"]) != (__version__, "windows", "x86_64"):
            raise RuntimeError("Incorrect installer payload")
        shutil.copy2(ROOT / "packaging" / "INSTALLER_RC4_EVALUATION.txt", payload)
        # Preserve notices and hash-verified source candidate records.
        notices = payload / "dependency-notices"
        inno_license = ROOT / "packaging" / "upstream-notices" / "Inno-Setup-6.7.1-LICENSE.txt"
        shutil.copy2(inno_license, notices / inno_license.name)
        shutil.copy2(source_dir / "UPSTREAM_NOTICE_CANDIDATES.zip", notices)
        shutil.copy2(source_dir / "SOURCE_CANDIDATES.json", payload)
        shutil.copy2(source_dir / "BUILD_WHEELS.json", payload)
        shutil.copy2(source_dir / "WHEEL_LOCK.txt", payload)
        for license_name in ("GPL-3.0-only.txt", "LGPL-3.0-only.txt"):
            with zipfile.ZipFile(notices / "UPSTREAM_NOTICE_CANDIDATES.zip") as z:
                candidates = [n for n in z.namelist() if n.startswith("qtbase-") and n.endswith("/LICENSES/" + license_name)]
                if not candidates:
                    raise RuntimeError("Missing expected Qt license text: " + license_name)
                (notices / license_name).write_bytes(z.read(candidates[0]))
        if not (payload / "WINDOWS_RUNTIME_INVENTORY.json").is_file():
            raise RuntimeError("RC4 requires a narrowed and audited runtime payload")
        runtime = json.loads((payload / "WINDOWS_RUNTIME_INVENTORY.json").read_text(encoding="utf-8"))
        if not runtime.get("uses_os_ucrt") or not runtime.get("uses_system_msvc") or runtime.get("unmatched_origins") != []:
            raise RuntimeError("RC4 requires system UCRT and MSVC runtime and reviewed native origins")
        # Verify the entire installer staging area has no app-local Microsoft runtime DLLs.
        sys.path.insert(0, str(ROOT / "packaging"))
        from windows_payload import is_msvc_runtime, is_windows_system_crt
        forbidden = [str(p.relative_to(payload)) for p in payload.rglob("*")
                     if p.is_file() and (is_msvc_runtime(p.name) or is_windows_system_crt(p.name))]
        if forbidden:
            raise RuntimeError(f"RC4 installer staging contains forbidden runtime DLLs: {forbidden}")
        shutil.copytree(notices, output / "RC4-notice-evidence", dirs_exist_ok=True)
        shutil.copy2(source_dir / "SOURCE_CANDIDATES.json", output / (NAME + "-source-candidates.json"))
        shutil.copy2(source_dir / "BUILD_WHEELS.json", output / (NAME + "-wheel-provenance.json"))
        compiled = subprocess.run([str(compiler), f"/DPayloadDir={payload}",
                                   f"/DInstallerOutputDir={output}",
                                   str(ROOT / "packaging" / "windows_installer_rc4.iss")],
                                  cwd=ROOT, capture_output=True, text=True,
                                  errors="replace", timeout=300)
        print(compiled.stdout, flush=True)
        print(compiled.stderr, flush=True)
        compiled.check_returncode()
        if "Compiler engine version: Inno Setup 6.7.1" not in compiled.stdout + compiled.stderr:
            raise RuntimeError("RC4 notice evidence is specifically for Inno Setup 6.7.1; verify compiler")
        installer = output / (NAME + ".exe")
        installed = work / "installed PyNetLab"
        assert not installed.exists()
        sentinel = work / "student-project.json"
        sentinel.write_text("preserve", encoding="utf-8")
        try:
            run([installer, "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART",
                 "/SP-", f"/DIR={installed}", "/TASKS=", f"/LOG={output / (NAME + '-install.log')}"])
            count = verify_payload(payload, installed)
            smoke_test(installed / "PyNetLab" / "PyNetLab.exe", output / (NAME + "-smoke.json"))
            smoke_test(installed / "PyNetLab" / "PyNetLab.exe", output / (NAME + "-windows-gui-smoke.json"),
                       qt_platform="windows")
            shortcut = Path(os.environ["APPDATA"]) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "PyNetLab RC4 Evaluation" / "PyNetLab.lnk"
            if not shortcut.is_file():
                raise RuntimeError("Start Menu shortcut missing")
        finally:
            uninstallers = sorted(installed.glob("unins*.exe"))
            if uninstallers:
                run([uninstallers[0], "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART",
                     f"/LOG={output / (NAME + '-uninstall.log')}"])
        for _ in range(30):
            if not (installed / "PyNetLab" / "PyNetLab.exe").exists() and not shortcut.exists():
                break
            time.sleep(1)
        else:
            raise RuntimeError("Uninstall did not remove the app or Start Menu shortcut")
        if sentinel.read_text(encoding="utf-8") != "preserve":
            raise RuntimeError("Uninstall changed a file outside the install directory")
        (output / (NAME + "-report.json")).write_text(json.dumps({
            "status": "passed", "version": __version__, "installer": "RC4",
            "channel": "unsigned evaluation only", "source_commit": info["source_commit"],
            "portable_zip_sha256": sha256_file(archive), "installed_files_verified": count,
            "checks": ["compile", "silent per-user install", "payload file hashes",
                       "installed offscreen and Windows GUI smoke tests", "Start Menu shortcut", "silent uninstall",
                       "outside-install sentinel preserved"],
            "uses_os_ucrt": True, "uses_system_msvc": True, "app_local_msvc_dlls": 0,
            "msvc_imports": runtime["msvc_imports"], "native_files": runtime["count"],
            "unmatched_native_origins": runtime["unmatched_origins"],
            "inno_license_copied": True, "inno_compiler_version": "6.7.1",
            "source_candidate_archives": source_info["archives"],
            "public_redistribution_review": "pending"
        }, indent=2) + "\n", encoding="utf-8")
        (output / (installer.name + ".sha256")).write_text(
            f"{sha256_file(installer)}  {installer.name}\n", encoding="utf-8")
        print(f"Installer evaluation passed: {installer}", flush=True)


if __name__ == "__main__":
    main()
