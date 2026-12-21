"""Validate a locally rebuilt compatible Qt stack in a disposable RC4 copy.

Never modifies the original installation. Windows x64 test machine only.
A functional smoke PASS is not legal clearance or proof of upstream provenance.
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from review_rc4_source_candidates import MAPPING

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def checked_file(root, relative):
    parts = relative.split("/")
    if not parts or any(p in ("", ".", "..") or ":" in p or "\\" in p for p in parts):
        raise ValueError(f"Invalid relative file path: {relative}")
    file = root.joinpath(*parts)
    if not file.resolve().is_relative_to(root.resolve()) or not file.is_file():
        raise ValueError(f"Missing or escaping file: {file}")
    return file


def verify_inputs(original, replacements, inventory):
    files = inventory["files"]
    expected = {row["path"]: row["sha256"] for row in files}
    if len(expected) != len(files) or len(files) != 26 or inventory["unmatched_origins"]:
        raise ValueError("Not the frozen RC4 native inventory")
    actual_qt = {path for path in expected if path.split("/")[-1] in MAPPING}
    if {p.split("/")[-1] for p in actual_qt} != set(MAPPING) or len(actual_qt) != 17:
        raise ValueError("Missing or unexpected RC4 Qt stack")
    for path, old in expected.items():
        if digest(checked_file(original, path)) != old:
            raise ValueError(f"Original native hash mismatch: {path}")
    new = {path: digest(checked_file(replacements, path)) for path in sorted(actual_qt)}
    # At least one genuinely changed binary from each source tree is required.
    for archive in {item[0] for item in MAPPING.values()}:
        if not any(new[p] != expected[p] for p in new if MAPPING[p.split("/")[-1]][0] == archive):
            raise ValueError(f"No changed binary from {archive}; stock-copy test is insufficient")
    return expected, new


def run_smoke(app, folder, platform):
    report = folder / f"smoke-{platform}.json"
    env = os.environ.copy()
    # Do not pick up a separately installed Qt tree via explicit overrides.
    for key in ("QT_PLUGIN_PATH", "QT_QPA_PLATFORM_PLUGIN_PATH", "PYTHONPATH", "PYTHONHOME"):
        env.pop(key, None)
    env["QT_QPA_PLATFORM"] = platform
    result = subprocess.run([str(app / "PyNetLab.exe"), "--smoke-test", str(report)],
                            cwd=folder, env=env, timeout=180, check=False)
    data = json.loads(report.read_text(encoding="utf-8"))
    if result.returncode or data.get("status") != "passed" or data.get("frozen") is not True or data.get("version") != "1.0.0" or data.get("labs") != 76:
        raise RuntimeError(f"{platform} smoke failed")
    return data


def validate(original, replacements, destination, inventory, provenance):
    original, replacements, destination = (p.resolve() for p in (original, replacements, destination))
    if destination.exists():
        raise ValueError("Choose a new, nonexistent destination")
    if any(destination.is_relative_to(p) or p.is_relative_to(destination) for p in (original, replacements)):
        raise ValueError("Destination must be separate from original and replacement trees")
    if not (original / "PyNetLab.exe").is_file():
        raise ValueError("Original must be the PyNetLab application folder, not installer root")
    if not provenance.is_file() or provenance.stat().st_size == 0:
        raise ValueError("Supply a nonempty provenance record describing actual source/build inputs")
    expected, new = verify_inputs(original, replacements, inventory)
    destination.mkdir(parents=True)
    staged = destination / "PyNetLab"
    shutil.copytree(original, staged)
    baseline_smoke = run_smoke(staged, destination, "windows")
    (destination / "smoke-windows.json").rename(destination / "baseline-windows.json")
    for path, hash_value in new.items():
        shutil.copy2(checked_file(replacements, path), checked_file(staged, path))
        if digest(checked_file(staged, path)) != hash_value:
            raise RuntimeError(f"Replacement copy hash mismatch: {path}")
    smoke = {platform: run_smoke(staged, destination, platform) for platform in ("offscreen", "windows")}
    for path, old_hash in expected.items():
        if digest(checked_file(original, path)) != old_hash:
            raise RuntimeError(f"Original changed: {path}")
        if digest(checked_file(staged, path)) != new.get(path, old_hash):
            raise RuntimeError(f"Unexpected staged modification: {path}")
    shutil.copy2(provenance, destination / "replacement-build-provenance.txt")
    evidence = {
        "status": "functional replacement smoke passed; reviewer and loaded-module verification pending",
        "baseline_smoke": baseline_smoke,
        "replacement_smoke": smoke,
        "replacement_files": [{"path": path, "original": expected[path], "replacement": hash_value} for path, hash_value in new.items()],
        "provenance_sha256": digest(provenance),
        "original_native_hashes_preserved": True,
        "manual_followup": "Launch staged GUI, verify loaded module paths and hashes, run representative labs, check visual rendering and record results. Review build provenance and license obligations."
    }
    (destination / "replacement-evidence.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    return evidence


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--original", required=True, type=Path)
    parser.add_argument("--replacements", required=True, type=Path)
    parser.add_argument("--destination", required=True, type=Path)
    parser.add_argument("--provenance", required=True, type=Path)
    args = parser.parse_args()
    if sys.platform != "win32":
        parser.exit(1, "Windows only; smoke tests require native Windows.\n")
    try:
        inventory = json.loads((ROOT / "docs/license-evidence/rc4-runtime-inventory.json").read_text())
        validate(args.original, args.replacements, args.destination, inventory, args.provenance)
    except (ValueError, OSError, RuntimeError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"FAIL: {exc}\n")
    print("PASS functional smoke only. Complete loaded-module and licensing review before release.")


if __name__ == "__main__":
    main()
