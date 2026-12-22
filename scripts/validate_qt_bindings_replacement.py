"""Stage B: controlled Qt and native binding replacement on frozen RC4.

Evaluation only. Frozen Python archive/support code is not rewritten. The
result does not establish source correspondence or authorize distribution.
"""
from validate_qt_cpp_replacement import (
    ROOT, INSTALLER_HASH, SOURCE_HASHES, MARKERS, QT_FLAGS, PYSIDE, QTBASE, QTSVG,
    MAPPING, Recorder, write_json, safe_extract, add_marker, collect_config,
    compare_rc4_evidence, expect_frozen_native, native_hashes,
    select_cpp_replacements, fresh_smoke, loaded_modules, checked_file, digest,
)
import argparse
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import sys
import urllib.request

MANIFEST_HASH = "c61d511815536c714f7cda5652294e8445c43a690c8b2d8b1c8e24b470ef63a9"
CLANG_URL = ("https://download.qt.io/development_releases/prebuilt/libclang/"
             "libclang-release_18.1.5-based-windows-vs2019_64.7z")
CLANG_SHA256 = "d525ae2410d0aefc9233a0ebdca42b9ba1309eda5501cfc5a7d6beefdc74bbe9"
BINDING_NAMES = {name for name, (source, _) in MAPPING.items() if source == PYSIDE}
# PySide 6.8.3's Windows CMake install puts module extensions in
# site-packages and the shared libraries in bin. The upstream wheel
# assembly step would copy the latter into the package directories.
# Use only these explicit install paths, never wheel or build-tree fallbacks.
BINDING_INSTALL_PATHS = {
    "PySide6/pyside6.abi3.dll": "bin/pyside6.abi3.dll",
    "PySide6/QtCore.pyd": "Lib/site-packages/PySide6/QtCore.pyd",
    "PySide6/QtGui.pyd": "Lib/site-packages/PySide6/QtGui.pyd",
    "PySide6/QtWidgets.pyd": "Lib/site-packages/PySide6/QtWidgets.pyd",
    "shiboken6/Shiboken.pyd": "Lib/site-packages/shiboken6/Shiboken.pyd",
    "shiboken6/shiboken6.abi3.dll": "bin/shiboken6.abi3.dll",
}
BINDING_MARKERS = (
    ("sources/pyside6/libpyside/pyside.cpp", "pyside6.abi3.dll", "pynetlab_rc4_pyside_marker"),
    ("sources/shiboken6/libshiboken/basewrapper.cpp", "shiboken6.abi3.dll", "pynetlab_rc4_shiboken_marker"),
)


def load_manifest(path):
    if digest(path) != MANIFEST_HASH:
        raise ValueError("Frozen RC4 payload manifest SHA-256 mismatch")
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    files = data["files"]
    result = {row["path"]: row["sha256"] for row in files if row["type"] == "file"}
    if len(files) != 141 or len(result) != 141 or "PyNetLab.exe" not in result:
        raise ValueError("Unexpected frozen manifest")
    return result


def payload_hashes(root, manifest):
    return {rel: digest(checked_file(root, rel)) for rel in manifest}


def select_binding_replacements(app, install_root, inventory):
    candidates = {}
    for row in inventory["files"]:
        rel, old = row["path"], row["sha256"]
        name = PurePosixPath(rel).name
        if name not in BINDING_NAMES:
            continue
        tail = PurePosixPath(rel).relative_to("_internal").as_posix()
        if tail not in BINDING_INSTALL_PATHS or rel in candidates:
            raise ValueError(f"Unexpected or duplicate frozen binding path: {rel}")
        built = checked_file(install_root, BINDING_INSTALL_PATHS[tail])
        sha = digest(built)
        if sha == old:
            raise ValueError(f"Stock binary or identical rebuild: {rel}")
        candidates[rel] = (checked_file(app, rel), built, sha)
    if len(candidates) != 6 or {PurePosixPath(rel).name for rel in candidates} != BINDING_NAMES:
        raise ValueError("Missing or unexpected native binding path")
    return candidates


def binding_install_directory(source):
    # Upstream BuildInfoCollector creates build/<environment-name>/install.
    # The fresh extracted source tree must have a single such prefix.
    candidates = [p for p in source.glob("build/*/install") if p.is_dir()]
    if len(candidates) != 1:
        raise RuntimeError(f"Expected one CMake binding install prefix; found {len(candidates)}")
    install_root = candidates[0]
    if not install_root.resolve().is_relative_to(source.resolve()):
        raise ValueError("Binding install prefix escapes controlled source tree")
    return install_root


def binding_build_command(py, prefix, jobs):
    # Supported by PySide 6.8.3: build_extension and CMake install still run
    # before the SKIP_PACKAGING branch in PysideBuild.run().
    return [py, "setup.py", "build", f"--qtpaths={prefix / 'bin/qtpaths.exe'}",
            "--ignore-git", "--module-subset=Core,Gui,Widgets", "--limited-api=yes",
            "--make-spec=ninja", "--skip-mypy-test", "--skip-packaging", f"--parallel={jobs}"]


def install_clang(work, rec):
    archive = work / "libclang.7z"
    rec.phase = "retrieve hash-pinned Qt libclang 18.1.5"
    with urllib.request.urlopen(CLANG_URL, timeout=120) as src, archive.open("wb") as out:
        shutil.copyfileobj(src, out)
    if digest(archive) != CLANG_SHA256:
        raise ValueError("Qt libclang archive hash mismatch")
    sevenzip = shutil.which("7z.exe") or str(Path(os.environ["ProgramFiles"]) / "7-Zip" / "7z.exe")
    target = work / "clang"
    target.mkdir()
    rec.run("libclang-extract", [sevenzip, "x", "-y", f"-o{target}", archive])
    configs = list(target.rglob("ClangConfig.cmake"))
    roots = []
    for config in configs:
        for parent in config.parents:
            if parent.is_relative_to(target) and (parent / "bin/libclang.dll").is_file():
                roots.append(parent)
                break
    roots = list(set(roots))
    if len(roots) != 1:
        raise RuntimeError("Unable to identify a unique Qt clang SDK with CMake configuration")
    root = roots[0]
    write_json(rec.evidence / "libclang-provenance.json",
               {"url": CLANG_URL, "sha256": CLANG_SHA256,
                "sdk_root": str(root), "libclang_dll_sha256": digest(root / "bin/libclang.dll")})
    return root


def build_bindings(source, prefix, work, rec, jobs):
    # The clean venv and dependency report capture actual resolved build inputs.
    clang = install_clang(work, rec)
    old_env = os.environ.copy()
    try:
        os.environ["LLVM_INSTALL_DIR"] = str(clang)
        os.environ["PATH"] = os.pathsep.join([str(clang / "bin"), str(prefix / "bin"), old_env["PATH"]])
        venv = work / "venv"
        rec.run("bindings-venv", [sys.executable, "-m", "venv", venv])
        py = venv / "Scripts/python.exe"
        os.environ["PATH"] = str(venv / "Scripts") + os.pathsep + os.environ["PATH"]
        os.environ["VIRTUAL_ENV"] = str(venv)
        rec.run("binding-build-dependencies", [py, "-m", "pip", "install", "--report",
                rec.evidence / "bindings-pip-report.json", "-r", source / "requirements.txt"])
        rec.run("binding-build-freeze", [py, "-m", "pip", "freeze", "--all"])
        rec.run("bindings-build", binding_build_command(py, prefix, jobs), source)
    finally:
        os.environ.clear()
        os.environ.update(old_env)
        # Retain caches on failure too.
        for index, cache in enumerate(sorted(source.rglob("CMakeCache.txt"))):
            shutil.copy2(cache, rec.evidence / f"binding-{index}-{cache.parent.name}-CMakeCache.txt")
    rec.phase = "collect six native outputs from CMake binding install prefix"
    install_root = binding_install_directory(source)
    collected = {tail: checked_file(install_root, rel)
                 for tail, rel in BINDING_INSTALL_PATHS.items()}
    write_json(rec.evidence / "binding-install-provenance.json", {
        "method": "upstream build --skip-packaging; native CMake installed outputs only",
        "install_root": str(install_root),
        "files": [{"target": "_internal/" + tail,
                   "source": BINDING_INSTALL_PATHS[tail], "sha256": digest(path)}
                  for tail, path in sorted(collected.items())],
    })
    for _, dll, symbol in BINDING_MARKERS:
        package = "PySide6" if dll.startswith("pyside") else "shiboken6"
        log = rec.run(dll + "-exports", ["dumpbin.exe", "/EXPORTS", collected[package + "/" + dll]])
        if symbol.encode("ascii") not in log.read_bytes():
            raise ValueError(f"Independent binding DLL lacks deliberate marker: {dll}")
    return install_root


def run(args):
    work, evidence = args.work.resolve(), args.evidence.resolve()
    if " " in str(work) or work.exists() or evidence.exists():
        raise ValueError("Use new short work and evidence paths (work path without spaces)")
    if evidence.is_relative_to(work) or work.is_relative_to(evidence):
        raise ValueError("Keep work and evidence paths separate")
    work.mkdir(parents=True)
    evidence.mkdir(parents=True)
    rec = Recorder(evidence)
    result = {"status": "failed", "scope": "all 17 external Qt/PySide/Shiboken native files; frozen Python code unchanged",
              "public_redistribution": "HOLD"}
    installed = work / "rc4"
    try:
        report = json.loads((ROOT / "docs/license-evidence/rc4-report.json").read_text())
        inventory = json.loads((ROOT / "docs/license-evidence/rc4-runtime-inventory.json").read_text())
        rc3 = json.loads((ROOT / "docs/license-evidence/rc3-wheel-provenance.json").read_text())
        rec.phase = "verify frozen source, wheel and payload evidence"
        write_json(evidence / "rc4-wheel-source-crosscheck.json",
                   compare_rc4_evidence(args.source_dir.resolve(), report, rc3))
        manifest = load_manifest(args.manifest.resolve())
        installer = args.installer.resolve()
        if digest(installer) != INSTALLER_HASH:
            raise ValueError("Frozen RC4 installer SHA-256 mismatch")
        result.update(installer_sha256=INSTALLER_HASH, manifest_sha256=MANIFEST_HASH)
        write_json(evidence / "toolchain.json", {
            "msvc_tools_version": os.environ.get("VCToolsVersion"),
            "windows_sdk_version": os.environ.get("WindowsSDKVersion"),
            "python": sys.version, "qt_configure_flags": QT_FLAGS,
            "source_hashes": SOURCE_HASHES, "clang_sha256": CLANG_SHA256,
            "scope": "compatible controlled replacement; not upstream wheel build correspondence"})
        for tool in ("cl.exe", "cmake.exe", "ninja.exe", "dumpbin.exe"):
            if not shutil.which(tool):
                raise RuntimeError(f"Toolchain dependency missing: {tool}")
        rec.run("compiler-version", ["cl.exe", "/Bv"], accepted=(0, 2))
        rec.run("cmake-version", ["cmake.exe", "--version"])
        rec.run("ninja-version", ["ninja.exe", "--version"])
        rec.phase = "extract and mark all three verified source archives"
        src = work / "src"
        src.mkdir()
        base = safe_extract(args.source_dir / QTBASE, src)
        svg = safe_extract(args.source_dir / QTSVG, src)
        bindings = safe_extract(args.source_dir / PYSIDE, src)
        markers = [add_marker(base, MARKERS[QTBASE], evidence, "qtbase"),
                   add_marker(svg, MARKERS[QTSVG], evidence, "qtsvg")]
        for marker in BINDING_MARKERS:
            markers.append(add_marker(bindings, marker, evidence, marker[2]))
        write_json(evidence / "marker-provenance.json", markers)
        prefix, basebuild, svgbuild = work / "qt", work / "b", work / "s"
        basebuild.mkdir()
        svgbuild.mkdir()
        rec.batch("qtbase-configure", base / "configure.bat", ["-prefix", prefix, *QT_FLAGS], basebuild)
        collect_config(basebuild, evidence, "qtbase")
        rec.run("qtbase-build", ["cmake.exe", "--build", ".", "--parallel", str(args.jobs)], basebuild)
        rec.run("qtbase-install", ["cmake.exe", "--install", "."], basebuild)
        rec.batch("qtsvg-configure", prefix / "bin/qt-configure-module.bat", [svg], svgbuild)
        collect_config(svgbuild, evidence, "qtsvg")
        rec.run("qtsvg-build", ["cmake.exe", "--build", ".", "--parallel", str(args.jobs)], svgbuild)
        rec.run("qtsvg-install", ["cmake.exe", "--install", "."], svgbuild)
        for _, (_, dll, symbol) in MARKERS.items():
            log = rec.run(dll + "-exports", ["dumpbin.exe", "/EXPORTS", prefix / "bin" / dll])
            if symbol.encode("ascii") not in log.read_bytes():
                raise ValueError(f"Rebuilt Qt DLL lacks marker: {dll}")
        binding_install_root = build_bindings(bindings, prefix, work, rec, args.jobs)
        rec.run("rc4-install", [installer, "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART",
                                "/SP-", f"/DIR={installed}", "/TASKS=", f"/LOG={evidence / 'installer.log'}"],
                timeout=300)
        original = installed / "PyNetLab"
        rec.phase = "verify complete frozen payload and stage disposable copy"
        baseline = expect_frozen_native(original, inventory)
        if payload_hashes(original, manifest) != manifest:
            raise RuntimeError("Frozen application manifest differs")
        staged = work / "replacement"
        shutil.copytree(original, staged)
        smoke_work = work / "smoke"
        smoke_work.mkdir()
        result["baseline_smoke"] = fresh_smoke(staged, smoke_work, "windows")
        shutil.copy2(smoke_work / "smoke-windows.json", evidence / "baseline-windows.json")
        candidates = {**select_cpp_replacements(staged, prefix, inventory),
                      **select_binding_replacements(staged, binding_install_root, inventory)}
        if len(candidates) != 17 or not set(candidates) <= set(manifest):
            raise ValueError("Native replacement set differs from expected manifest")
        rec.phase = "replace 17 external native binaries in disposable copy"
        new = {}
        for rel, (target, built, sha) in candidates.items():
            shutil.copy2(built, target)
            if digest(target) != sha:
                raise RuntimeError(f"Replacement hash mismatch: {rel}")
            new[rel] = sha
        write_json(evidence / "replacement-hashes.json", [
            {"path": rel, "before": baseline[rel], "after": new[rel]} for rel in sorted(new)])
        # RC4 has no external Python binding support files in its payload manifest.
        # PYZ modules and embedded support inside the executable are deliberately
        # untouched; future controlled packaging must review these separately.
        write_json(evidence / "support-boundary.json", {
            "frozen_executable_sha256": manifest["PyNetLab.exe"],
            "external_binding_non_native_paths": [p for p in manifest
                if p.startswith(("_internal/PySide6/", "_internal/shiboken6/")) and p not in new],
            "embedded_python_support": "unchanged; not validated as independently rebuilt",
            "next": "inspect PYZ and package against controlled build before release"})
        rec.phase = "native and offscreen replacement GUI smoke"
        for platform in ("offscreen", "windows"):
            result[f"replacement_{platform}"] = fresh_smoke(staged, smoke_work, platform)
            shutil.copy2(smoke_work / f"smoke-{platform}.json", evidence / f"replacement-{platform}.json")
        rec.phase = "loaded-module provenance and payload verification"
        observed = loaded_modules(staged, smoke_work, inventory)
        write_json(evidence / "loaded-modules.json", observed)
        observed_paths = {row["path"] for row in observed["observed"].values()}
        if not {rel for rel in new if PurePosixPath(rel).name in BINDING_NAMES} <= observed_paths:
            raise RuntimeError("Not all six rebuilt native binding modules observed at startup")
        for item in observed["observed"].values():
            if item["sha256"] != new.get(item["path"], baseline[item["path"]]):
                raise RuntimeError("Observed module hash differs from staged bytes")
        if payload_hashes(original, manifest) != manifest or expect_frozen_native(original, inventory) != baseline:
            raise RuntimeError("Original app changed")
        if payload_hashes(staged, manifest) != {**manifest, **new} or native_hashes(staged, inventory) != {**baseline, **new}:
            raise RuntimeError("Unexpected payload change")
        result.update(status="stage B native functional replacement passed; not license clearance",
                      replaced_cpp_binaries=11, replaced_binding_binaries=6,
                      original_payload_unchanged=True, unchanged_manifest_entries=len(manifest)-17,
                      embedded_python_support="unchanged; controlled packaging pending")
    except Exception as exc:
        result.update(error=str(exc), failed_phase=rec.phase)
        raise
    finally:
        try:
            if installed.exists():
                for uninstaller in installed.glob("unins*.exe"):
                    rec.run("rc4-uninstall", [uninstaller, "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART"],
                            timeout=300)
        except Exception as exc:
            result.update(status="failed", uninstall_error=str(exc))
            raise
        finally:
            write_json(evidence / "stage-b-result.json", result)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("installer", "source-dir", "manifest", "work", "evidence"):
        p.add_argument("--" + name, required=True, type=Path)
    p.add_argument("--jobs", type=int, default=4)
    args = p.parse_args()
    if sys.platform != "win32":
        p.error("Native Windows build and test required")
    if args.jobs < 1:
        p.error("--jobs must be positive")
    run(args)
