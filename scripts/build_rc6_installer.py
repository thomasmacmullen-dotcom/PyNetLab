"""RC6 controlled candidate, invokable only after the exact review gate passes.

Use the existing D1 controlled source build and D2 embedded/payload audits.
No source or installer from RC5 is modified; there is no release API call.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import sys
import time

from prepare_rc6_build import (
    ROOT, APPROVAL, RC5_SHA, APP_COMMIT, BASELINE, approval_check, event_context,
    verify_bundle, require, sha,
)
from build_rc5_installer import (
    validate_d1_input, full_archive_audit, source_inputs, locate_iscc,
    file_map, manifest_map, verify_tree, verify_installed, runtime_version,
)
from validate_qt_cpp_replacement import Recorder, checked_file, fresh_smoke, loaded_modules, write_json

NAME = "PyNetLab-1.0.0-Windows-x64-Installer-RC6-Controlled-Evaluation"
GROUP = "PyNetLab RC6 Controlled Evaluation"
MSVC = "14.44.35207"
SDK = "10.0.26100.0"
INNO_SHA = "a4a721f88c20b99ccbc7da08225370198bd8565973cb63462172e957702b87ad"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def compiler_check():
    require(os.getenv("VCToolsVersion", "").rstrip("\\/") == MSVC and
            os.getenv("WindowsSDKVersion", "").rstrip("\\/") == SDK,
            "Toolchain differs from approved RC5 pins; stop for review")
    compiler = locate_iscc()
    require(sha(compiler) == INNO_SHA, "Inno Setup compiler does not match reviewed RC5 hash")
    return compiler


def approved_delivery(args, approved):
    files = verify_bundle(args.inputs / "approved-recipient-source.zip", approved, ROOT)
    originals = {k.removeprefix("delivery/"): v for k, v in files.items() if k.startswith("delivery/")}
    delivery = args.inputs / "reviewed" / "delivery"
    verify_tree(delivery, originals)
    return delivery, originals


def stage_payload(args, app, expected, controlled, approved, delivery, notices):
    payload = args.work / "rc6-payload"
    payload.mkdir()
    shutil.copytree(app, payload / "PyNetLab")
    for n in ("README.md", "LICENSE", "RELEASE_NOTES.md", "CHANGELOG.md", "CITATION.cff"):
        shutil.copy2(checked_file(args.app_source, n), payload / n)
    shutil.copytree(args.app_source / "docs", payload / "docs")
    for rel, h in notices.items():
        p = payload / rel
        require(not p.exists(), f"Approved notice collides with payload: {rel}")
        p.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(delivery / rel, p)
        require(sha(p) == h, f"Notice changed during staging: {rel}")
    source_dir = args.inputs / "prepared" / "source"
    source_inputs(source_dir, args.d1_evidence)
    shutil.copy2(source_dir / "SOURCE_CANDIDATES.json", payload)
    for n in ("rc5-binding-build-lock.txt", "rc5-freezer-lock.txt"):
        shutil.copy2(ROOT / "packaging" / n, payload)
    for n in ("controlled-manifest.json", "controlled-native-map.json", "controlled-pe-inventory.json",
              "controlled-embedded-bindings.json", "controlled-package-inventory.json", "toolchain.json"):
        shutil.copy2(args.d1_evidence / n, payload)
    for n in ("embedded-modules.json", "base-library.json", "bootloader.json"):
        shutil.copy2(args.evidence / n, payload)
    write_json(payload / "RC6_BUILD_INFO.json", {
        "candidate": "RC6 controlled evaluation", "application_source_commit": APP_COMMIT,
        "build_commit": os.environ["GITHUB_SHA"], "rc5_baseline_installer_sha256": RC5_SHA,
        "application_manifest_sha256": controlled["manifest_sha256"],
        "application_exe_sha256": controlled["exe_sha256"],
        "reviewed_recipient_source": approved["recipient_source"],
        "approved_notice_sha256": notices, "runtime_minimum": MSVC,
        "public_redistribution": "HOLD", "unsigned_evaluation": True,
    })
    sys.path.insert(0, str(ROOT / "packaging"))
    from windows_payload import is_msvc_runtime, is_windows_system_crt
    require(not any(is_msvc_runtime(p.name) or is_windows_system_crt(p.name)
                    for p in payload.rglob("*") if p.is_file()), "Bundled system runtime detected")
    verify_tree(payload / "PyNetLab", expected)
    return payload, file_map(payload)


def compare_baseline(args, expected, payload_map):
    baseline = args.inputs / "baseline" / "baseline"
    require(sha(baseline / "controlled-manifest.json") ==
            "4baf41d1cefb72a8dfa7575017e02c08830ec30f8971846bcaef75f307ec5a16",
            "RC5 application manifest mismatch")
    require(sha(baseline / "installed-payload-manifest.json") ==
            "5167d17efe1c823d34e4fd8d3036527ba12625bf4c5c67ef1c13a44093e4862f",
            "RC5 installed manifest mismatch")
    old = manifest_map(read_json(baseline / "controlled-manifest.json"))
    require(set(old) == set(expected), "Application file set changed from RC5")
    def delta(a, b):
        return {k: {"rc5_sha256": a.get(k), "rc6_sha256": b.get(k)}
                for k in sorted(set(a) | set(b)) if a.get(k) != b.get(k)}
    write_json(args.evidence / "rc6-vs-rc5-manifest-delta.json", {
        "application": delta(old, expected),
        "installed_payload": delta(read_json(baseline / "installed-payload-manifest.json"), payload_map),
        "status": "review required for each changed byte; no bit-identical claim",
    })


def run(args, approved):
    work, ev, d1 = args.work, args.evidence, args.d1_evidence
    ev.mkdir(parents=True, exist_ok=False)
    args.output.mkdir(parents=True, exist_ok=False)
    rec = Recorder(ev)
    result = {"status": "failed", "installer_created": False, "public_redistribution": "HOLD"}
    app = work / "dist/PyNetLab"
    installed = work / "rc6-installed"
    sentinel = work / "rc6-outside-student-project.json"
    shortcut = Path(os.environ["APPDATA"]) / "Microsoft/Windows/Start Menu/Programs" / GROUP / "PyNetLab.lnk"
    try:
        rec.phase = "revalidate approved recipient and notice inputs"
        delivery, notices = approved_delivery(args, approved)
        rec.phase = "validate onedir and actual frozen source"
        expected, native, original, controlled = validate_d1_input(app, d1)
        toolchain = read_json(d1 / "toolchain.json")
        require(toolchain["build_commit"] == os.environ["GITHUB_SHA"] and toolchain["markers_applied"] is False
                and toolchain["msvc"] == MSVC and toolchain["sdk"].rstrip("\\/") == SDK,
                "Onedir not built from unmodified reviewed inputs")
        minor, build, runtime = runtime_version(toolchain["msvc"])
        # Verify exact locked build inputs, not merely dependency version labels.
        for name in ("binding-wheel-hashes.json", "freezer-wheel-hashes.json"):
            require(read_json(d1 / name) == read_json(args.inputs / "prepared" / "source" / name),
                    f"Wheel input drift: {name}")
        audit = full_archive_audit(app, args.app_source, ev, d1)
        rec.phase = "stage exact approved RC6 payload"
        payload, payload_map = stage_payload(args, app, expected, controlled, approved, delivery, notices)
        compare_baseline(args, expected, payload_map)
        write_json(ev / "installed-payload-manifest.json", payload_map)
        # Require byte-identical reviewed texts immediately before compilation.
        for name, h in notices.items():
            require(sha(payload / name) == h, f"Reviewed notice changed: {name}")
        require(not installed.exists() and not shortcut.exists() and not sentinel.exists(), "Install path not clean")
        compiler = locate_iscc()
        require(sha(compiler) == INNO_SHA, "Inno compiler hash changed")
        rec.phase = "compile isolated RC6 candidate"
        log = rec.run("inno-compile", [compiler, f"/DPayloadDir={payload}",
            f"/DInstallerOutputDir={args.output}", f"/DRuntimeMinor={minor}", f"/DRuntimeBuild={build}",
            f"/DRuntimeVersion={runtime}", f"/DRC6ReviewedInput={sha(ROOT/APPROVAL)}",
            ROOT / "packaging/windows_installer_rc6.iss"], ROOT, timeout=300)
        require(b"Compiler engine version: Inno Setup 6.7.1" in log.read_bytes(), "Inno engine version drift")
        installer = checked_file(args.output, NAME + ".exe")
        installer_sha = sha(installer)
        result["installer_created"] = True
        sentinel.write_text("preserve", encoding="utf-8")
        smoke = work / "rc6-smoke"
        smoke.mkdir()
        old = os.environ.copy()
        system = Path(os.environ["SystemRoot"])
        os.environ["PATH"] = os.pathsep.join(map(str, [system/"System32", system, system/"System32/WindowsPowerShell/v1.0"]))
        for key in ("PYTHONHOME", "PYTHONPATH", "QT_PLUGIN_PATH", "QT_QPA_PLATFORM_PLUGIN_PATH", "VIRTUAL_ENV", "PYNETLAB_E3C_MARKER_DIRECTORY"):
            os.environ.pop(key, None)
        try:
            rec.phase = "install and verify exact approved payload"
            rec.run("rc6-install", [installer, "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/SP-",
                                    f"/DIR={installed}", "/TASKS=", f"/LOG={ev/'installer.log'}"], timeout=300)
            count = verify_installed(payload_map, installed, expected)
            require(shortcut.is_file(), "Start Menu shortcut missing")
            for platform in ("offscreen", "windows"):
                rec.phase = f"installed {platform} smoke"
                write_json(ev/f"installed-{platform}-smoke.json", fresh_smoke(installed / "PyNetLab", smoke, platform))
            inv = {"files": [{"path": r["path"], "sha256": expected[r["path"]]} for r in original["files"]]}
            mods = loaded_modules(installed/"PyNetLab", smoke, inv)
            write_json(ev/"installed-loaded-modules.json", mods)
            observed = {r["path"]: r["sha256"] for r in mods["observed"].values()}
            require(all(expected.get(k) == v for k, v in observed.items()) and
                    {"_internal/" + k for k in native if k.endswith((".pyd", ".abi3.dll"))} <= set(observed),
                    "Loaded module paths or hashes differ")
            verify_installed(payload_map, installed, expected)
            verify_tree(app, expected)
        finally:
            try:
                uninstallers = sorted(installed.glob("unins*.exe"))
                if uninstallers:
                    require(len(uninstallers) == 1, "Ambiguous uninstaller")
                    rec.run("rc6-uninstall", [uninstallers[0], "/VERYSILENT", "/SUPPRESSMSGBOXES",
                           "/NORESTART", f"/LOG={ev/'uninstall.log'}"], timeout=300)
            finally:
                os.environ.clear(); os.environ.update(old)
        for _ in range(30):
            if not any((installed/n).exists() for n in payload_map) and not shortcut.exists():
                break
            time.sleep(1)
        else:
            raise ValueError("Uninstall did not remove app and shortcut")
        require(sentinel.read_text(encoding="utf-8") == "preserve" and sha(installer) == installer_sha,
                "External project or installer altered")
        (args.output/(NAME+".exe.sha256")).write_text(f"{installer_sha}  {NAME}.exe\n", encoding="utf-8")
        result.update(status="passed", installer_sha256=installer_sha, installed_payload_files=count,
                      runtime_minimum=runtime, archive_screen=audit, labs_each=76,
                      approved_recipient_source=approved["recipient_source"], approval_sha256=sha(ROOT/APPROVAL),
                      inno_sha256=INNO_SHA, public_redistribution="HOLD", unsigned=True,
                      manual_windows_acceptance="pending", replacement_and_reconstruction="pending",
                      final_manifest_delta_review="pending")
    except Exception as exc:
        result.update(error=str(exc), failed_phase=rec.phase)
        raise
    finally:
        write_json(ev/"rc6-result.json", result)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check-toolchain", action="store_true")
    for name in ("work", "d1-evidence", "evidence", "output", "inputs", "app-source"):
        p.add_argument("--"+name, type=Path)
    args = p.parse_args()
    require(sys.platform == "win32" and sys.version_info[:3] == (3,11,9), "Requires Windows CPython 3.11.9")
    approved = approval_check(ROOT, *event_context())
    if args.check_toolchain:
        compiler_check()
        print("Exact prior MSVC, SDK and Inno compiler verified.")
        return
    require(all(getattr(args, n) is not None for n in ("work","d1_evidence","evidence","output","inputs","app_source")),
            "All RC6 input/output arguments are required")
    for name in ("work","d1_evidence","evidence","output","inputs","app_source"):
        setattr(args, name, getattr(args, name).resolve())
    run(args, approved)


if __name__ == "__main__":
    main()
