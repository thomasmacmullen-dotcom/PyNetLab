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

NAME = "PyNetLab-1.0.0-Windows-x64-Installer-RC1-Evaluation"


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
    args = parser.parse_args()
    if platform_target() != ("windows", "x86_64") or __version__ != "1.0.0":
        raise RuntimeError("Installer RC1 targets PyNetLab 1.0.0 on Windows x64.")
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
        shutil.copy2(ROOT / "packaging" / "INSTALLER_EVALUATION.txt", payload)
        # Preserve the original license, all dependency notices, and native audit files.
        inno_license = next((p for p in compiler.parent.iterdir()
                             if p.name.lower() in {"license.txt", "license"} and p.is_file()), None)
        if inno_license:
            shutil.copy2(inno_license, payload / "dependency-notices" / "Inno-Setup-LICENSE.txt")
        run([compiler, f"/DPayloadDir={payload}", f"/DInstallerOutputDir={output}",
             ROOT / "packaging" / "windows_installer.iss"], cwd=ROOT)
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
            shortcut = Path(os.environ["APPDATA"]) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "PyNetLab Evaluation" / "PyNetLab.lnk"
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
            "status": "passed", "version": __version__, "installer": "RC1",
            "channel": "unsigned evaluation only", "source_commit": info["source_commit"],
            "portable_zip_sha256": sha256_file(archive), "installed_files_verified": count,
            "checks": ["compile", "silent per-user install", "payload file hashes",
                       "installed GUI smoke test", "Start Menu shortcut", "silent uninstall",
                       "outside-install sentinel preserved"],
            "inno_license_copied": bool(inno_license),
            "public_redistribution_review": "pending"
        }, indent=2) + "\n", encoding="utf-8")
        (output / (installer.name + ".sha256")).write_text(
            f"{sha256_file(installer)}  {installer.name}\n", encoding="utf-8")
        print(f"Installer evaluation passed: {installer}", flush=True)


if __name__ == "__main__":
    main()
