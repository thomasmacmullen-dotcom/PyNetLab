"""Screen the frozen RC4 runtime inventory against verified RC3 source candidates.

This is evidence collection, never a corresponding-source or release clearance.
Run from repository root with the privately retained RC3 ZIP.
"""
import argparse
import hashlib
import io
import json
import tarfile
import zipfile
from pathlib import Path

from verify_rc3_source_archive import verify, ZIP_HASH

ROOT = Path(__file__).resolve().parents[1]
QTBASE = "qtbase-everywhere-src-6.8.3.tar.xz"
QTSVG = "qtsvg-everywhere-src-6.8.3.tar.xz"
PYSIDE = "pyside-setup-everywhere-src-6.8.3.tar.xz"
# These are starting points, not exhaustive compilation inputs.
MAPPING = {
    "Qt6Core.dll": (QTBASE, "src/corelib"),
    "Qt6Gui.dll": (QTBASE, "src/gui"),
    "Qt6Widgets.dll": (QTBASE, "src/widgets"),
    "qico.dll": (QTBASE, "src/plugins/imageformats/ico"),
    "qminimal.dll": (QTBASE, "src/plugins/platforms/minimal"),
    "qoffscreen.dll": (QTBASE, "src/plugins/platforms/offscreen"),
    "qwindows.dll": (QTBASE, "src/plugins/platforms/windows"),
    "qmodernwindowsstyle.dll": (QTBASE, "src/plugins/styles/modernwindows"),
    "Qt6Svg.dll": (QTSVG, "src/svg"),
    "qsvg.dll": (QTSVG, "src/plugins/imageformats/svg"),
    "qsvgicon.dll": (QTSVG, "src/plugins/iconengines/svgiconengine"),
    "pyside6.abi3.dll": (PYSIDE, "sources/pyside6/libpyside"),
    "QtCore.pyd": (PYSIDE, "sources/pyside6/PySide6/QtCore"),
    "QtGui.pyd": (PYSIDE, "sources/pyside6/PySide6/QtGui"),
    "QtWidgets.pyd": (PYSIDE, "sources/pyside6/PySide6/QtWidgets"),
    "Shiboken.pyd": (PYSIDE, "sources/shiboken6/shibokenmodule"),
    "shiboken6.abi3.dll": (PYSIDE, "sources/shiboken6/libshiboken"),
}
CPYTHON = {
    "_bz2.pyd": "Modules/_bz2module.c; PCbuild/_bz2.vcxproj; linked bzip2",
    "_decimal.pyd": "Modules/_decimal; PCbuild/_decimal.vcxproj; libmpdec",
    "_lzma.pyd": "Modules/_lzmamodule.c; PCbuild/_lzma.vcxproj; liblzma",
    "_socket.pyd": "Modules/socketmodule.c; PCbuild/_socket.vcxproj",
    "_uuid.pyd": "Modules/_uuidmodule.c; PCbuild/_uuid.vcxproj",
    "select.pyd": "Modules/selectmodule.c; PCbuild/select.vcxproj",
    "unicodedata.pyd": "Modules/unicodedata.c; PCbuild/unicodedata.vcxproj",
    "python3.dll": "PC/python3dll.c; PCbuild/python3dll.vcxproj",
    "python311.dll": "Python; Objects; Modules; PCbuild/pythoncore.vcxproj",
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def screen(archive, inventory, report):
    verify(archive)
    source_rows = []
    attributions = []
    with zipfile.ZipFile(archive) as outer:
        source_report = json.loads(outer.read("SOURCE_CANDIDATES.json"))
        if source_report["archives"] != report["source_candidate_archives"]:
            raise ValueError("RC4 source-candidate records differ from retained RC3 records")
        names_by_archive = {}
        with zipfile.ZipFile(io.BytesIO(outer.read("UPSTREAM_NOTICE_CANDIDATES.zip"))) as notices:
            indexed = set(notices.namelist())
            if len(indexed) != len(notices.namelist()):
                raise ValueError("Duplicate notice candidate names")
            verified_notices = set()
            # Stream members; do not extract source paths to disk.
            for item in source_report["archives"]:
                fname = item["file"]
                names = set()
                with outer.open(fname) as src, tarfile.open(fileobj=src, mode="r|xz") as tar:
                    for member in tar:
                        names.add(member.name)
                        key = fname + "/" + member.name
                        if key not in indexed:
                            continue
                        if not member.isfile():
                            raise ValueError(f"Notice is not a regular file: {key}")
                        data = tar.extractfile(member).read()
                        if data != notices.read(key):
                            raise ValueError(f"Notice mismatch: {key}")
                        verified_notices.add(key)
                        if not member.name.endswith("/qt_attribution.json"):
                            continue
                        try:
                            parsed = json.loads(data)
                            parse_status = "strict"
                        except json.JSONDecodeError:
                            # Some upstream descriptors contain raw control characters.
                            # Do not silently rewrite the verified original.
                            parsed = json.loads(data, strict=False)
                            parse_status = "lenient; review original"
                        entries = parsed if isinstance(parsed, list) else [parsed]
                        for entry in entries:
                            attributions.append({
                                "archive_member": key, "sha256": sha(data),
                                "parse": parse_status, "id": entry.get("Id"),
                                "name": entry.get("Name"), "module": entry.get("QDocModule"),
                                "version": entry.get("Version"),
                                "license_id": entry.get("LicenseId"),
                                "license_file": entry.get("LicenseFile"),
                                "usage": entry.get("QtUsage"),
                                "parts": entry.get("QtParts"),
                                "review_status": "candidate; build inclusion unverified",
                            })
                names_by_archive[fname] = names
            if verified_notices != indexed:
                raise ValueError("Notice archive has entries absent from the source tarballs")
    files = inventory["files"]
    if (inventory["count"] != len(files) or len(files) != report["native_files"]
            or len({r["path"] for r in files}) != len(files)
            or inventory["unmatched_origins"] or report["unmatched_native_origins"]):
        raise ValueError("Inventory inconsistent or has unknown origins")
    if (not inventory["uses_os_ucrt"] or not report["uses_os_ucrt"]
            or not inventory["uses_system_msvc"] or not report["uses_system_msvc"]
            or report["app_local_msvc_dlls"] != 0
            or sorted(inventory["msvc_imports"]) != sorted(report["msvc_imports"])):
        raise ValueError("Unexpected RC4 runtime inventory")
    for binary in files:
        name = binary["path"].split("/")[-1]
        origins = binary["matched_installed_origins"]
        if len(origins) != 1:
            raise ValueError(f"Ambiguous origin: {name}")
        origin = origins[0]
        row = {"path": binary["path"], "sha256": binary["sha256"], "origin": origin}
        if name in MAPPING:
            expected = "shiboken6" if name in {"Shiboken.pyd", "shiboken6.abi3.dll"} else "PySide6_Essentials"
            if origin != {"package": expected, "version": "6.8.3"}:
                raise ValueError(f"Unexpected Qt origin: {name}")
            candidate, directory = MAPPING[name]
            root = candidate.removesuffix(".tar.xz")
            marker = f"{root}/{directory}/CMakeLists.txt"
            if marker not in names_by_archive[candidate]:
                raise ValueError(f"Missing source marker: {marker}")
            row.update(source_archive=candidate, source_marker=marker,
                       status="version-matched source tree present; exact build inputs unverified")
        elif name in CPYTHON and origin == {"package": "CPython installation", "version": "3.11.9"}:
            row.update(source_archive="CPython 3.11.9 (not in candidate ZIP)",
                       source_marker=CPYTHON[name],
                       status="source path hypothesis; external libraries and Microsoft terms open")
        else:
            raise ValueError(f"Unmapped binary: {binary['path']}")
        source_rows.append(row)
    return {
        "status": "candidate screening passed; public distribution HOLD",
        "source_commit": report["source_commit"],
        "verified_private_zip_sha256": ZIP_HASH,
        "native_count": len(source_rows),
        "qt_source_markers_verified": sum("version-matched" in r["status"] for r in source_rows),
        "notice_files_matched_to_source": len(verified_notices),
        "attribution_entries": len(attributions),
        "attribution_files_lenient_parse": sorted({a["archive_member"] for a in attributions if a["parse"] != "strict"}),
        "native_mapping": source_rows,
        "attribution_candidates": sorted(attributions, key=lambda a: (a["archive_member"], str(a["id"]))),
        "limits": [
            "RC4 inventory and report are recorded CI evidence, not freshly unpacked installer bytes.",
            "RC3 retained wheel lock is not independently compared to RC4 wheel lock.",
            "No proof of exact compilation inputs, patches, linked third-party code, or complete notices.",
            "Native inventory excludes executable, Python bytecode, data, installer engine and other non-DLL/PYD files.",
            "Private archive is not equivalent public access. No replacement test or legal approval."
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--inventory", type=Path, default=ROOT / "docs/license-evidence/rc4-runtime-inventory.json")
    parser.add_argument("--report", type=Path, default=ROOT / "docs/license-evidence/rc4-report.json")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = screen(args.archive, json.loads(args.inventory.read_text()), json.loads(args.report.read_text()))
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    print(f"PASS candidate screening: {result['qt_source_markers_verified']} Qt markers, "
          f"{result['notice_files_matched_to_source']} notice files; public release HOLD")


if __name__ == "__main__":
    main()
