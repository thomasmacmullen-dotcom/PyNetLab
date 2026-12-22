"""Build, smoke-test and archive a native, unsigned PyNetLab portable package."""
from pathlib import Path
import argparse
import hashlib
import importlib.metadata as metadata
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import sysconfig
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pynetlab import __version__, display_version


def platform_target():
    machine = platform.machine().lower()
    arch = {"amd64":"x86_64", "x86_64":"x86_64", "arm64":"arm64", "aarch64":"arm64"}.get(machine, machine)
    system = {"win32":"windows", "darwin":"macos", "linux":"linux"}.get(sys.platform)
    if not system:
        raise RuntimeError(f"Unsupported build platform: {sys.platform}")
    return system, arch


def sha256_file(path):
    with open(path, "rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


NOTICE_DISTRIBUTIONS = {
    "pyside6", "pyside6-essentials", "pyside6-addons", "shiboken6",
    "pyinstaller", "pyinstaller-hooks-contrib", "altgraph",
    "packaging", "pefile", "pywin32-ctypes", "setuptools",
}


def normalized_distribution_name(name):
    """PEP 503 normalization: wheels may use underscores or periods."""
    return re.sub(r"[-_.]+", "-", name).lower()


def is_notice_path(relative):
    parts = [part.lower() for part in relative.parts]
    # A package called "licenses" can contain executable Python modules and
    # caches rather than license texts (e.g. packaging.licenses._spdx).
    # Keep actual notice/SBOM candidates, not unrelated implementation code.
    # Embedded copyright headers require separate component/source review.
    if not parts or "__pycache__" in parts or Path(parts[-1]).suffix in {".py", ".pyc", ".pyo"}:
        return False
    return (parts[-1].startswith(("license", "licence", "copying", "notice",
                                   "copyright", "lgpl", "gpl", "authors"))
            or any(part in {"licenses", "licences", "sbom", "copyrights"}
                   for part in parts[:-1])
            or parts[-1].endswith((".spdx", ".spdx.json")))


def collect_notices(destination):
    """Inventory installed wheel evidence; not proof of redistribution rights."""
    destination.mkdir(parents=True, exist_ok=True)
    inventory = {}
    for dist in metadata.distributions():
        name = normalized_distribution_name(dist.metadata.get("Name") or "unknown")
        if name not in NOTICE_DISTRIBUTIONS:
            continue
        inventory[name] = dist.version
        for entry in dist.files or ():
            relative = Path(str(entry))
            if relative.is_absolute() or ".." in relative.parts or not is_notice_path(relative):
                continue
            source = Path(dist.locate_file(entry))
            if not source.is_file():
                continue
            target = destination / name / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
    python_license = next((p for base in (Path(sys.base_prefix), Path(sysconfig.get_path("stdlib")))
                           for name in ("LICENSE.txt", "LICENSE")
                           if (p := base / name).is_file()), None)
    if python_license:
        shutil.copy2(python_license, destination / "Python-LICENSE.txt")
    # Fail on missing essential dependency inventory; missing license texts
    # are exposed by review and must never be interpreted as approval.
    if not {"pyside6-essentials", "shiboken6", "pyinstaller"} <= inventory.keys():
        raise RuntimeError("Missing essential build dependency metadata")
    return inventory


def bundle_manifest(root):
    """Inventory actual application files, not merely installed dependencies."""
    entries = []
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root).as_posix()
        if path.is_symlink():
            entries.append({"path": relative, "type": "symlink", "target": os.readlink(path)})
        elif path.is_file():
            entries.append({"path": relative, "type": "file", "bytes": path.stat().st_size,
                            "sha256": sha256_file(path)})
    return entries


def smoke_test(executable, destination, qt_platform="offscreen"):
    env = os.environ.copy()
    env["QT_QPA_PLATFORM"] = qt_platform
    with tempfile.TemporaryDirectory(prefix="pynetlab-launch-") as folder:
        report = Path(folder) / "report.json"
        process = subprocess.run([str(executable.resolve()), "--smoke-test", str(report)],
                                 cwd=folder, env=env, timeout=120, check=False)
        if not report.is_file():
            raise RuntimeError(f"Packaged executable returned {process.returncode} without a smoke-test report")
        result = json.loads(report.read_text(encoding="utf-8"))
        print(json.dumps(result, indent=2), flush=True)
        if process.returncode or result.get("status") != "passed" or not result.get("frozen"):
            raise RuntimeError("Packaged smoke test failed")
        if result["version"] != __version__ or result["labs"] != 76:
            raise RuntimeError("Packaged version or lab count mismatch")
        shutil.copy2(report, destination)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "release")
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    system, arch = platform_target()
    name = f"PyNetLab-{__version__}-{system}-{arch}"
    with tempfile.TemporaryDirectory(prefix="pynetlab-build-") as folder:
        work = Path(folder)
        dist = work / "dist"
        subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
                        "--distpath", str(dist), "--workpath", str(work/"build"),
                        str(ROOT / "packaging" / "pynetlab.spec")], cwd=ROOT, check=True)
        stage = work / name
        stage.mkdir()
        if system == "macos":
            shutil.copytree(dist/"PyNetLab.app", stage/"PyNetLab.app", symlinks=True)
            exe = stage/"PyNetLab.app"/"Contents"/"MacOS"/"PyNetLab"
        else:
            shutil.copytree(dist/"PyNetLab", stage/"PyNetLab", symlinks=True)
            exe = stage/"PyNetLab"/("PyNetLab.exe" if system=="windows" else "PyNetLab")
        system_msvc = system == "windows" and os.environ.get("PYNETLAB_RC4_SYSTEM_MSVC") == "1"
        system_crt = system == "windows" and (system_msvc or os.environ.get("PYNETLAB_RC3_SYSTEM_CRT") == "1")
        lean = system == "windows" and (system_crt or os.environ.get("PYNETLAB_RC2_LEAN") == "1")
        if lean:
            from windows_runtime_inventory import audit_windows_runtime
            audit_windows_runtime(stage/"PyNetLab", stage/"WINDOWS_RUNTIME_INVENTORY.json", system_crt=system_crt, system_msvc=system_msvc)
        smoke_test(exe, stage/"SMOKE_TEST.json")
        shutil.copytree(ROOT/"docs", stage/"docs")
        for item in ("README.md", "RELEASE_NOTES.md", "CHANGELOG.md", "CITATION.cff", "LICENSE", "LICENSE.md"):
            if (ROOT/item).is_file():
                shutil.copy2(ROOT/item, stage/item)
        shutil.copy2(ROOT/"packaging"/"START_HERE.txt", stage/"START_HERE.txt")
        shutil.copy2(ROOT/"packaging"/"THIRD_PARTY_NOTICES.md", stage/"THIRD_PARTY_NOTICES.md")
        dependencies = collect_notices(stage/"dependency-notices")
        notice_files = sorted(p.relative_to(stage).as_posix()
                              for p in (stage/"dependency-notices").rglob("*") if p.is_file())
        app_root = stage/("PyNetLab.app" if system == "macos" else "PyNetLab")
        (stage/"BUNDLE_MANIFEST.json").write_text(json.dumps({
            "application_root": app_root.name,
            "scope": "application payload only; excluding outer documentation and audit reports",
            "files": bundle_manifest(app_root)
        },indent=2)+"\n",encoding="utf-8")
        if not (stage/"LICENSE").is_file():
            raise RuntimeError("Original project license missing from distribution")
        (stage/"BUILD_INFO.json").write_text(json.dumps({
            "application":"PyNetLab","version":__version__,"display_version":display_version(),
            "platform":system,"architecture":arch,"python":platform.python_version(),
            "dependencies":dependencies,"notice_files":notice_files,
            "source_license":"MIT",
            "source_commit":os.environ.get("GITHUB_SHA","local checkout"),
            "dependency_review_status":"inventory only; public binary redistribution review pending",
            "distribution":"unsigned native evaluation build"
        },indent=2)+"\n",encoding="utf-8")
        archive = Path(shutil.make_archive(str(output/name), "zip" if system=="windows" else "gztar",
                                            root_dir=work, base_dir=name))
        (output/(archive.name+".sha256")).write_text(f"{sha256_file(archive)}  {archive.name}\n",encoding="utf-8")
        for report, suffix in (("SMOKE_TEST.json", "-smoke.json"),
                               ("BUILD_INFO.json", "-build-info.json"),
                               ("BUNDLE_MANIFEST.json", "-bundle-manifest.json")):
            shutil.copy2(stage/report,output/(name+suffix))
        if lean:
            shutil.copy2(stage/"WINDOWS_RUNTIME_INVENTORY.json", output/(name+"-runtime-inventory.json"))
        print(f"Created {archive} ({archive.stat().st_size:,} bytes)",flush=True)


if __name__ == "__main__":
    main()

