"""Stage A: independently rebuild Qt 6.8.3 C++ libraries and test frozen RC4.

This Windows-only evaluation preserves the original installer and bindings.
It collects build and replacement evidence only; no rebuilt binaries are
published and no claim of exact upstream wheel provenance is made.
"""
import argparse
import difflib
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import tarfile
import time

from review_rc4_source_candidates import MAPPING, QTBASE, QTSVG, PYSIDE
from validate_rc4_replacement import checked_file, digest, run_smoke

ROOT = Path(__file__).resolve().parents[1]
INSTALLER_HASH = "60e729d18258545de8b605a8ed25c05bcd3aa88dde336ce8f40ce09e34f0245b"
SOURCE_HASHES = {
    QTBASE: "56001b905601bb9023d399f3ba780d7fa940f3e4861e496a7c490331f49e0b80",
    QTSVG: "35eb516460f00f264eb504baa253432384351cf23fb9980a5857190e8deef438",
    PYSIDE: "d2c896f7f1a6a7ea4c9f98cfe317272fd139703ddf612b86999f09e48aeef0e6",
}
MARKERS = {
    QTBASE: ("src/corelib/global/qglobal.cpp", "Qt6Core.dll", "pynetlab_rc4_qtbase_marker"),
    QTSVG: ("src/svg/qsvghandler.cpp", "Qt6Svg.dll", "pynetlab_rc4_qtsvg_marker"),
}
REPLACE_NAMES = {name for name, (source, _) in MAPPING.items() if source in (QTBASE, QTSVG)}
EXPECTED_WHEELS = 9
QT_FLAGS = ["-opensource", "-confirm-license", "-release", "-shared", "-nomake", "tests",
            "-nomake", "examples", "-no-openssl", "-qt-zlib", "-qt-pcre",
            "-qt-libpng", "-qt-libjpeg", "-qt-freetype", "-qt-harfbuzz"]


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")


def wheel_keys(record):
    items = record["wheels"]
    keys = {(re.sub(r"[-_.]+", "-", row["package"]).lower(),
             row["version"], row["filename"], row["sha256"]) for row in items}
    if len(items) != EXPECTED_WHEELS or len(keys) != len(items) or any(
            not re.fullmatch(r"[a-f0-9]{64}", key[3]) for key in keys):
        raise ValueError("Invalid or unexpected wheel evidence")
    if len({row[0] for row in keys}) != len(keys):
        raise ValueError("Duplicate normalized package name")
    return keys


def parse_lock(text):
    rows = set()
    for line in text.splitlines():
        if not line.strip():
            continue
        match = re.fullmatch(r"([A-Za-z0-9_.-]+)==([^ ]+) --hash=sha256:([a-f0-9]{64})", line)
        if not match:
            raise ValueError("Unexpected wheel-lock format")
        name, version, sha = match.groups()
        key = (re.sub(r"[-_.]+", "-", name).lower(), version, sha)
        if key in rows:
            raise ValueError("Duplicate lock entry")
        rows.add(key)
    return rows


def compare_rc4_evidence(source_dir, report, rc3_wheels):
    for name, expected in SOURCE_HASHES.items():
        if digest(source_dir / name) != expected:
            raise ValueError(f"Frozen RC4 source archive mismatch: {name}")
    source_record = json.loads((source_dir / "SOURCE_CANDIDATES.json").read_text(encoding="utf-8-sig"))
    if source_record["archives"] != report["source_candidate_archives"]:
        raise ValueError("RC4 archive metadata differs from frozen report")
    if digest(source_dir / "UPSTREAM_NOTICE_CANDIDATES.zip") != source_record["notice_archive_sha256"]:
        raise ValueError("RC4 notice candidate archive mismatch")
    wheel_record = json.loads((source_dir / "BUILD_WHEELS.json").read_text(encoding="utf-8-sig"))
    keys = wheel_keys(wheel_record)
    if keys != wheel_keys(rc3_wheels):
        raise ValueError("RC4 vs RC3 wheel hashes differ; needs manual review")
    lock = parse_lock((source_dir / "WHEEL_LOCK.txt").read_text(encoding="utf-8-sig"))
    if lock != {(n, v, sha) for n, v, _, sha in keys}:
        raise ValueError("RC4 lock differs from wheel evidence")
    return {"status": "matched wheel metadata and lock; not upstream build correspondence",
            "archives": source_record["archives"],
            "notice_archive_sha256": source_record["notice_archive_sha256"],
            "wheels": [{"package": n, "version": v, "filename": f, "sha256": h}
                       for n, v, f, h in sorted(keys)]}


def safe_extract(archive, destination):
    root = archive.name.removesuffix(".tar.xz")
    with tarfile.open(archive, "r:xz") as tar:
        members = tar.getmembers()
        for m in members:
            p = PurePosixPath(m.name)
            if (p.is_absolute() or not p.parts or p.parts[0] != root
                    or ".." in p.parts or any(":" in x or "\\" in x for x in p.parts)
                    or not (m.isfile() or m.isdir())):
                raise ValueError(f"Unexpected archive member: {m.name}")
        # Only regular files and directories from hash-pinned archives.
        tar.extractall(destination, members=members, filter="data")
    return destination / root


def add_marker(source, marker, evidence, tag):
    path = source / marker[0]
    before = path.read_bytes()
    addition = (f'\n// PyNetLab RC4 independent replacement validation marker; no API change.\n'
                f'extern "C" __declspec(dllexport) const char *{marker[2]}() noexcept\n'
                f'{{ return "PyNetLab RC4 independent replacement validation 6.8.3"; }}\n')
    after = before + addition.encode("ascii")
    path.write_bytes(after)
    patch = "".join(difflib.unified_diff(before.decode("utf-8").splitlines(keepends=True),
                                         after.decode("utf-8").splitlines(keepends=True),
                                         fromfile="a/" + marker[0], tofile="b/" + marker[0]))
    (evidence / f"{tag}-marker.patch").write_text(patch, encoding="utf-8")
    return {"path": marker[0], "symbol": marker[2],
            "before": hashlib.sha256(before).hexdigest(), "after": hashlib.sha256(after).hexdigest()}


class Recorder:
    def __init__(self, evidence):
        self.evidence = evidence
        self.commands = []
        self.phase = "initialization"

    def run(self, name, args, cwd=None, timeout=None, accepted=(0,)):
        self.phase = name
        args = [str(x) for x in args]
        self.commands.append({"step": name, "argv": args, "cwd": str(cwd) if cwd else None})
        write_json(self.evidence / "commands.json", self.commands)
        print(f"Starting {name}: {subprocess.list2cmdline(args)}", flush=True)
        log = self.evidence / (name + ".log")
        with log.open("wb") as out:
            result = subprocess.run(args, cwd=cwd, stdout=out, stderr=subprocess.STDOUT,
                                    timeout=timeout, check=False)
        if result.returncode not in accepted:
            print(log.read_bytes()[-10000:].decode("utf-8", errors="replace"), flush=True)
            raise RuntimeError(f"{name} failed with exit code {result.returncode}; see {log.name}")
        print(f"Completed {name}", flush=True)
        return log

    def batch(self, name, script, args, cwd):
        # The short runner workspace has no spaces; invoke batch through CALL.
        return self.run(name, [os.environ.get("COMSPEC", "cmd.exe"), "/d", "/c",
                               "call", script, *args], cwd)


def collect_config(build, evidence, label):
    for name in ("CMakeCache.txt", "config.summary", "config.opt", "config.status"):
        for path in build.rglob(name):
            if path.is_file() and path.parent == build:
                shutil.copy2(path, evidence / f"{label}-{name}")
    if not (evidence / f"{label}-CMakeCache.txt").exists():
        raise RuntimeError(f"Missing {label} configuration evidence")


def native_hashes(app, inventory):
    result = {r["path"]: digest(checked_file(app, r["path"])) for r in inventory["files"]}
    expected = {r["path"]: r["sha256"] for r in inventory["files"]}
    if len(result) != len(expected) or len(result) != 26:
        raise ValueError("Unexpected native inventory")
    return result


def expect_frozen_native(app, inventory):
    actual = native_hashes(app, inventory)
    expected = {r["path"]: r["sha256"] for r in inventory["files"]}
    if actual != expected:
        raise ValueError("Frozen RC4 installed native bytes do not match reviewed inventory")
    return actual


def select_cpp_replacements(app, prefix, inventory):
    expected = {r["path"]: r["sha256"] for r in inventory["files"]}
    candidates = {}
    for rel in expected:
        name = PurePosixPath(rel).name
        if name not in REPLACE_NAMES:
            continue
        if "/plugins/" in rel:
            tail = rel.split("/plugins/", 1)[1]
            built = checked_file(prefix, "plugins/" + tail)
        else:
            built = checked_file(prefix, "bin/" + name)
        current = checked_file(app, rel)
        new = digest(built)
        if new == expected[rel]:
            raise ValueError(f"Rebuild output identical to frozen binary: {rel}")
        candidates[rel] = (current, built, new)
    if len(candidates) != 11 or {PurePosixPath(path).name for path in candidates} != REPLACE_NAMES:
        raise ValueError("Missing or unexpected Stage A replacement file")
    return candidates


def loaded_modules(app, work, inventory):
    # Native process check is separate from the app's built-in smoke command.
    # Plugins that are lazily loaded may be absent; only required startup libraries
    # are mandatory here. All observed audited native modules must load locally.
    env = os.environ.copy()
    for key in ("QT_PLUGIN_PATH", "QT_QPA_PLATFORM_PLUGIN_PATH", "PYTHONPATH", "PYTHONHOME"):
        env.pop(key, None)
    env["QT_QPA_PLATFORM"] = "windows"
    expected = {PurePosixPath(row["path"]).name.lower(): row["path"] for row in inventory["files"]}
    required = {"qt6core.dll", "qt6gui.dll", "qt6widgets.dll", "qwindows.dll",
                "pyside6.abi3.dll", "shiboken6.abi3.dll", "qtcore.pyd"}
    proc = subprocess.Popen([str(app / "PyNetLab.exe")], cwd=work, env=env)
    try:
        for _ in range(30):
            if proc.poll() is not None:
                raise RuntimeError(f"Native GUI exited early: {proc.returncode}")
            command = (f"@( (Get-Process -Id {proc.pid} -ErrorAction Stop).Modules | "
                       "Select-Object ModuleName,FileName ) | ConvertTo-Json -Compress")
            ps = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
                                capture_output=True, text=True, timeout=20)
            if ps.returncode == 0 and ps.stdout.strip():
                raw = json.loads(ps.stdout)
                rows = [raw] if isinstance(raw, dict) else raw
                observed = {}
                for row in rows:
                    name = row["ModuleName"].lower()
                    if name not in expected:
                        continue
                    actual = Path(row["FileName"]).resolve()
                    intended = checked_file(app, expected[name]).resolve()
                    if actual != intended:
                        raise RuntimeError(f"Audited module loaded from unexpected path: {name}")
                    observed[name] = {"path": expected[name], "sha256": digest(actual)}
                if required <= set(observed):
                    return {"status": "native startup module paths verified",
                            "required": sorted(required), "observed": observed,
                            "not_observed": sorted(set(expected) - set(observed))}
            time.sleep(2)
        raise RuntimeError("Did not observe all required startup native modules")
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=15)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


def fresh_smoke(app, work, platform):
    # A baseline report must never mask a replacement run that wrote no report.
    (work / f"smoke-{platform}.json").unlink(missing_ok=True)
    return run_smoke(app, work, platform)


def execute(args):
    work = args.work.resolve()
    evidence = args.evidence.resolve()
    if " " in str(work):
        raise ValueError("Use a short Windows build path without spaces")
    if work.exists() or evidence.exists():
        raise ValueError("Use new work and evidence directories")
    if evidence.is_relative_to(work) or work.is_relative_to(evidence):
        raise ValueError("Keep work and evidence directories separate")
    work.mkdir(parents=True)
    evidence.mkdir(parents=True)
    rec = Recorder(evidence)
    installed = work / "rc4"
    result_path = evidence / "stage-a-result.json"
    status = {"status": "failed", "scope": "Qt C++ replacement only; evaluation evidence",
              "public_redistribution": "HOLD"}
    try:
        report = json.loads((ROOT / "docs/license-evidence/rc4-report.json").read_text())
        inventory = json.loads((ROOT / "docs/license-evidence/rc4-runtime-inventory.json").read_text())
        rc3 = json.loads((ROOT / "docs/license-evidence/rc3-wheel-provenance.json").read_text())
        rec.phase = "verify frozen source and wheel evidence"
        write_json(evidence / "rc4-wheel-source-crosscheck.json",
                   compare_rc4_evidence(args.source_dir.resolve(), report, rc3))
        installer = args.installer.resolve()
        if digest(installer) != INSTALLER_HASH:
            raise ValueError("Frozen RC4 installer SHA-256 mismatch")
        status["installer_sha256"] = INSTALLER_HASH
        write_json(evidence / "toolchain.json", {
            "msvc_tools_version": os.environ.get("VCToolsVersion"),
            "windows_sdk_version": os.environ.get("WindowsSDKVersion"),
            "python": sys.version, "runner_os": os.environ.get("RUNNER_OS"),
            "qt_configure_flags": QT_FLAGS, "source_hashes": SOURCE_HASHES,
            "scope": "controlled compatible build, not upstream wheel recipe",
        })
        for tool in ("cl.exe", "cmake.exe", "ninja.exe", "dumpbin.exe"):
            if not shutil.which(tool):
                raise RuntimeError(f"Toolchain dependency not found: {tool}")
        rec.run("compiler-version", ["cl.exe", "/Bv"], accepted=(0, 2))
        rec.run("cmake-version", ["cmake.exe", "--version"])
        rec.run("ninja-version", ["ninja.exe", "--version"])
        rec.phase = "extract verified archives and apply markers"
        src = work / "src"
        src.mkdir()
        base = safe_extract(args.source_dir / QTBASE, src)
        svg = safe_extract(args.source_dir / QTSVG, src)
        markers = [add_marker(base, MARKERS[QTBASE], evidence, "qtbase"),
                   add_marker(svg, MARKERS[QTSVG], evidence, "qtsvg")]
        write_json(evidence / "marker-provenance.json", markers)
        prefix = work / "qt"
        basebuild = work / "b"
        svgbuild = work / "s"
        basebuild.mkdir()
        svgbuild.mkdir()
        rec.batch("qtbase-configure", base / "configure.bat", ["-prefix", prefix, *QT_FLAGS], basebuild)
        collect_config(basebuild, evidence, "qtbase")
        rec.run("qtbase-build", ["cmake.exe", "--build", ".", "--parallel", str(args.jobs)], basebuild)
        rec.run("qtbase-install", ["cmake.exe", "--install", "."], basebuild)
        rec.batch("qtsvg-configure", prefix / "bin" / "qt-configure-module.bat", [svg], svgbuild)
        collect_config(svgbuild, evidence, "qtsvg")
        rec.run("qtsvg-build", ["cmake.exe", "--build", ".", "--parallel", str(args.jobs)], svgbuild)
        rec.run("qtsvg-install", ["cmake.exe", "--install", "."], svgbuild)
        for _, (_, dll, symbol) in MARKERS.items():
            log = rec.run(dll + "-exports", ["dumpbin.exe", "/EXPORTS", prefix / "bin" / dll])
            if symbol.encode("ascii") not in log.read_bytes():
                raise ValueError(f"Rebuilt DLL lacks deliberate marker: {dll}")
        rec.run("rc4-install", [installer, "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART",
                                "/SP-", f"/DIR={installed}", "/TASKS=", f"/LOG={evidence / 'installer.log'}"],
                timeout=300)
        original = installed / "PyNetLab"
        rec.phase = "verify and copy frozen RC4 payload"
        baseline = expect_frozen_native(original, inventory)
        staged = work / "replacement"
        shutil.copytree(original, staged)
        smoke_work = work / "smoke"
        smoke_work.mkdir()
        status["baseline_smoke"] = fresh_smoke(staged, smoke_work, "windows")
        shutil.copy2(smoke_work / "smoke-windows.json", evidence / "baseline-windows.json")
        candidates = select_cpp_replacements(staged, prefix, inventory)
        rec.phase = "replace 11 Qt C++ binaries"
        new = {}
        for rel, (target, built, sha) in candidates.items():
            shutil.copy2(built, target)
            if digest(target) != sha:
                raise RuntimeError(f"Staged DLL copy hash mismatch: {rel}")
            new[rel] = sha
        write_json(evidence / "replacement-hashes.json", [
            {"path": rel, "before": baseline[rel], "after": new[rel]} for rel in sorted(new)])
        rec.phase = "replacement smoke"
        for platform in ("offscreen", "windows"):
            status[f"replacement_{platform}"] = fresh_smoke(staged, smoke_work, platform)
            shutil.copy2(smoke_work / f"smoke-{platform}.json", evidence / f"replacement-{platform}.json")
        rec.phase = "native loaded-module audit"
        observed = loaded_modules(staged, smoke_work, inventory)
        write_json(evidence / "loaded-modules.json", observed)
        for item in observed["observed"].values():
            if item["sha256"] != new.get(item["path"], baseline[item["path"]]):
                raise RuntimeError("Observed module hash differs from staged replacement/original")
        if expect_frozen_native(original, inventory) != baseline:
            raise RuntimeError("Original installation changed")
        staged_hashes = native_hashes(staged, inventory)
        if staged_hashes != {**baseline, **new}:
            raise RuntimeError("Unexpected staged native modification")
        status.update(status="stage A functional replacement passed; not license clearance",
                      replaced_cpp_binaries=len(new), original_native_files_unchanged=True,
                      original_pyside_shiboken_unchanged=True,
                      stage_b="independent bindings and support-file replacement still pending")
    except Exception as exc:
        status.update(error=str(exc), failed_phase=rec.phase)
        raise
    finally:
        try:
            if installed.exists():
                for uninstaller in installed.glob("unins*.exe"):
                    rec.run("rc4-uninstall", [uninstaller, "/VERYSILENT", "/SUPPRESSMSGBOXES",
                                              "/NORESTART"], timeout=300)
        except Exception as exc:
            status.update(status="failed", uninstall_error=str(exc))
            raise
        finally:
            write_json(result_path, status)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installer", required=True, type=Path)
    parser.add_argument("--source-dir", required=True, type=Path)
    parser.add_argument("--work", required=True, type=Path)
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    if sys.platform != "win32":
        parser.exit(1, "Native Windows build and test required.\n")
    if args.jobs < 1:
        parser.error("--jobs must be positive")
    execute(args)


if __name__ == "__main__":
    main()
