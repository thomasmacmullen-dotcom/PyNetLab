"""Validate a separately rebuilt Qt stack on a disposable copy of PyNetLab."""
import argparse
import json
from pathlib import Path, PurePosixPath
import shutil
import tempfile

from build_distribution import platform_target, sha256_file, smoke_test


def required_replacements(inventory):
    """Select only Qt/PySide/Shiboken DLLs and bindings, not MSVC or Python."""
    result = {}
    for entry in inventory["files"]:
        name = PurePosixPath(entry["path"])
        if name.is_absolute() or ".." in name.parts or "\\" in str(name) or ":" in str(name):
            raise ValueError("Unsafe inventory path")
        if len(name.parts) < 3 or name.parts[:2] not in {
            ("_internal", "PySide6"), ("_internal", "shiboken6")
        }:
            continue
        if name.name.lower().startswith(("msvcp", "vcruntime")):
            continue
        if name.suffix.lower() in {".dll", ".pyd"}:
            if name in result:
                raise ValueError("Duplicate inventory path")
            result[name] = entry["sha256"]
    if not result or not any(p.name == "Qt6Core.dll" for p in result):
        raise ValueError("Qt runtime inventory incomplete")
    return result


def stage_replacements(app, rebuilt, copy, inventory):
    expected = required_replacements(inventory)
    for rel, digest in expected.items():
        original = app / rel
        candidate = rebuilt / rel
        if not original.is_file() or sha256_file(original) != digest:
            raise ValueError(f"Original does not match inventory: {rel}")
        if not candidate.is_file() or candidate.is_symlink() or not candidate.resolve().is_relative_to(rebuilt):
            raise ValueError(f"Missing or unsafe rebuilt file: {rel}")
    shutil.copytree(app, copy)
    records = []
    for rel, digest in expected.items():
        candidate = rebuilt / rel
        shutil.copy2(candidate, copy / rel)
        new_hash = sha256_file(copy / rel)
        records.append({"path": str(rel), "original_sha256": digest, "replacement_sha256": new_hash})
    if not any(r["original_sha256"] != r["replacement_sha256"] for r in records):
        raise ValueError("All replacement files are byte-identical; no modified compatible library demonstrated")
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app", type=Path, required=True, help="Original app folder containing PyNetLab.exe")
    parser.add_argument("--rebuilt", type=Path, required=True, help="Rebuilt libraries laid out as in app folder")
    parser.add_argument("--inventory", type=Path, required=True, help="Original WINDOWS_RUNTIME_INVENTORY.json")
    parser.add_argument("--build-record", type=Path, required=True, help="JSON evidence describing source, patches, toolchain, configuration and commands")
    parser.add_argument("--output", type=Path, required=True, help="New report directory")
    args = parser.parse_args()
    if platform_target() != ("windows", "x86_64"):
        parser.error("Native Windows x64 is required")
    app, rebuilt, output = args.app.resolve(), args.rebuilt.resolve(), args.output.resolve()
    if app == rebuilt or rebuilt.is_relative_to(app) or app.is_relative_to(rebuilt):
        parser.error("Original and rebuilt directories must be separate")
    if output.is_relative_to(app) or output.is_relative_to(rebuilt):
        parser.error("Report directory must be separate from both inputs")
    source_record = json.loads(args.build_record.read_text(encoding="utf-8"))
    for key in ("source_revisions", "source_archive_hashes", "patches", "toolchain", "configuration", "commands"):
        if key not in source_record:
            parser.error(f"Missing build record field: {key}")
    inventory = json.loads(args.inventory.read_text(encoding="utf-8"))
    output.mkdir(parents=True, exist_ok=False)
    shutil.copy2(args.build_record, output / "BUILD_RECORD.json")
    with tempfile.TemporaryDirectory(prefix="pynetlab-qt-replacement-") as temp:
        copy = Path(temp) / "PyNetLab"
        records = stage_replacements(app, rebuilt, copy, inventory)
        report = {"status": "started", "replaced": records, "build_record_sha256":
                  sha256_file(output / "BUILD_RECORD.json"),
                  "scope": "Compatible replacement smoke test only; not source correspondence or legal clearance"}
        path = output / "REPLACEMENT_REPORT.json"
        path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        try:
            smoke_test(copy / "PyNetLab.exe", output / "offscreen.json")
            smoke_test(copy / "PyNetLab.exe", output / "windows.json", qt_platform="windows")
            report["status"] = "passed"
        except Exception as exc:
            report.update(status="failed", error=str(exc))
            raise
        finally:
            path.write_text(json.dumps(report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
