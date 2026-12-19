"""Build, smoke-test and archive a native, unsigned PyNetLab portable package."""
from pathlib import Path
import argparse
import hashlib
import importlib.metadata as metadata
import json
import os
import platform
import shutil
import subprocess
import sys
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


def collect_notices(destination):
    """Inventory installed component notices, not a compliance audit."""
    destination.mkdir(parents=True, exist_ok=True)
    inventory = {}
    for dist in metadata.distributions():
        name = dist.metadata.get("Name") or "unknown"
        if name.lower() not in {"pyside6", "pyside6-essentials", "pyside6-addons", "shiboken6",
                                "pyinstaller", "pyinstaller-hooks-contrib", "altgraph"}:
            continue
        inventory[name] = dist.version
        for entry in dist.files or ():
            relative = Path(str(entry))
            base = relative.name.lower()
            if not (base.startswith(("license", "licence", "copying", "notice")) or
                    "licenses" in [p.lower() for p in relative.parts]):
                continue
            source = Path(dist.locate_file(entry))
            if not source.is_file() or ".." in relative.parts or relative.is_absolute():
                continue
            target = destination / name / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
    for name in ("LICENSE.txt", "LICENSE"):
        source = Path(sys.base_prefix) / name
        if source.is_file():
            shutil.copy2(source, destination / "Python-LICENSE.txt")
            break
    return inventory


def smoke_test(executable, destination):
    env = os.environ.copy()
    env["QT_QPA_PLATFORM"] = "offscreen"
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
        smoke_test(exe, stage/"SMOKE_TEST.json")
        shutil.copytree(ROOT/"docs", stage/"docs")
        for item in ("README.md", "RELEASE_NOTES.md", "CHANGELOG.md", "CITATION.cff", "LICENSE", "LICENSE.md"):
            if (ROOT/item).is_file():
                shutil.copy2(ROOT/item, stage/item)
        shutil.copy2(ROOT/"packaging"/"START_HERE.txt", stage/"START_HERE.txt")
        shutil.copy2(ROOT/"packaging"/"THIRD_PARTY_NOTICES.md", stage/"THIRD_PARTY_NOTICES.md")
        dependencies = collect_notices(stage/"dependency-notices")
        (stage/"BUILD_INFO.json").write_text(json.dumps({
            "application":"PyNetLab","version":__version__,"display_version":display_version(),
            "platform":system,"architecture":arch,"python":platform.python_version(),
            "dependencies":dependencies,"source_commit":os.environ.get("GITHUB_SHA","local checkout"),
            "distribution":"unsigned test build"
        },indent=2)+"\n",encoding="utf-8")
        archive = Path(shutil.make_archive(str(output/name), "zip" if system=="windows" else "gztar",
                                            root_dir=work, base_dir=name))
        (output/(archive.name+".sha256")).write_text(f"{sha256_file(archive)}  {archive.name}\n",encoding="utf-8")
        shutil.copy2(stage/"SMOKE_TEST.json",output/(name+"-smoke.json"))
        print(f"Created {archive} ({archive.stat().st_size:,} bytes)",flush=True)


if __name__ == "__main__":
    main()
