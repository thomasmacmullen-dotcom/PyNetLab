"""Generate a review-only notice supplement from the exact E3C source package.

Never builds, signs or publishes an installer. Candidate text is not a
determination that the component was distributed or its obligations satisfied.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import tarfile
import zipfile

SOURCE_SHA = "f2133d6b06fe77cf895e3ca908d6814606e6f9fa136b243bef23015a3d7d487d"
RC5_SHA = "083d3a1b599030390c56abc4fb9532ce44c4cfffb9a8421006cfc0cb3ec54521"
PYTHON_NOTICE_SHA = "e502c6b880ff58d614901495a9009c136539cd0b1e2a2abb8fc00b934c203419"

# Archive stem, member, role; header extraction retains the exact first C comment.
RECORDS = {
    "cpython-3.11.9": [
        ("LICENSE", "notice"), ("Doc/license.rst", "review-context"),
        ("Python/dtoa.c", "header"), ("Modules/_decimal/libmpdec/mpdecimal.h", "header"),
        ("Modules/_sha3/LICENSE", "notice"),
        ("Modules/_blake2/blake2module.c", "header"),
        ("Modules/_blake2/blake2b_impl.c", "header"),
        ("Modules/_blake2/blake2s_impl.c", "header"),
        ("PC/config.c", "source-anchor"), ("PCbuild/pythoncore.vcxproj", "source-anchor"),
        ("PCbuild/_decimal.vcxproj", "source-anchor"), ("PCbuild/_lzma.vcxproj", "source-anchor"),
        ("PCbuild/liblzma.vcxproj", "source-anchor"),
        ("Tools/unicode/makeunicodedata.py", "source-anchor"),
        ("Modules/unicodedata_db.h", "source-anchor"),
    ],
    "cpython-bzip2-1.0.8": [("LICENSE", "notice")],
    "cpython-zlib-1.3.1": [("LICENSE", "notice")],
    "cpython-xz-5.2.5": [("COPYING", "notice")],
    "pyinstaller-6.16.0": [("COPYING.txt", "notice"), ("bootloader/zlib/LICENSE", "notice")],
    "inno-setup-6.7.1": [("license.txt", "notice"), ("Projects/Setup.dpr", "source-anchor"),
                        ("Projects/SetupLdr.dpr", "source-anchor"),
                        ("Projects/Src/Setup.ScriptRunner.pas", "source-anchor")],
    "inno-pascalscript": [("LICENSE.md", "notice")],
    "pynetlab-1.0.0-app-source": [("LICENSE", "notice")],
}
SCREEN_TERMS = {
    "bzip2": ["bzip2"], "zlib": ["zlib"], "libmpdec": ["libmpdec", "stefan krah", "mpdecimal"],
    "XZ/liblzma": ["liblzma", "xz utils"], "Unicode": ["unicode"],
    "Keccak/SHA3": ["saarinen", "keccak"], "BLAKE2": ["blake2", "chestnykh"],
    "dtoa": ["lucent", "david m. gay"],
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify_review(source, python_notice, output):
    require(sha(source) == SOURCE_SHA, "Not the pinned E3C source ZIP")
    require(sha(python_notice) == PYTHON_NOTICE_SHA, "Not the pinned RC5 Python notice")
    with zipfile.ZipFile(io.BytesIO(source)) as z:
        names = z.namelist()
        require(len(names) == len(set(names)), "Duplicate ZIP members")
        manifest = json.loads(z.read("recipient-manifest.json"))
        require(manifest["rc5_installer_sha256"] == RC5_SHA, "Wrong RC5")
        require(set(names) == set(manifest["files"]) | {"recipient-manifest.json"},
                "ZIP/manifest member mismatch")
        for name, expected in manifest["files"].items():
            require(sha(z.read(name)) == expected, f"Member digest mismatch: {name}")
        original = json.loads(z.read("review/rc5-e3a-notice-audit.json"))
        qt = json.loads(z.read("review/rc5-e3a-qt-attribution-reference-review.json"))
        require(len(qt) == 65 and original["installed_notice_candidate_records"] == 30,
                "Unexpected prior inventory")
        qt_name = "notices/RC5-Qt-Notice-Candidates-Expanded.zip"
        qt_bytes = z.read(qt_name)
        with zipfile.ZipFile(io.BytesIO(qt_bytes)) as q:
            require(len(q.namelist()) == 190, "Unexpected Qt notice count")
            require(q.testzip() is None, "Invalid Qt supplement ZIP")
        records, files = [], {}
        for stem, items in RECORDS.items():
            archive = f"external/{stem}.tar.gz"
            archive_data = z.read(archive)
            with tarfile.open(fileobj=io.BytesIO(archive_data), mode="r:gz") as t:
                for relpath, role in items:
                    member = f"{stem}/{relpath}"
                    matches = [m for m in t.getmembers() if m.name == member]
                    require(len(matches) == 1 and matches[0].isfile(), f"Unexpected member: {member}")
                    data = t.extractfile(matches[0]).read()
                    record = {
                        "archive": archive, "archive_sha256": sha(archive_data),
                        "member": member, "member_sha256": sha(data), "role": role,
                        "disposition": "REVIEW REQUIRED",
                    }
                    if role in {"notice", "header"}:
                        if role == "header":
                            require(data.startswith(b"/*") and b"*/" in data, f"No leading header: {member}")
                            candidate = data[:data.index(b"*/") + 2]
                        else:
                            candidate = data
                        name = f"supplements/{member}" + (".notice.txt" if role == "header" else "")
                        files[name] = candidate
                        record.update(candidate_path=name, candidate_sha256=sha(candidate))
                    records.append(record)
        files["baseline/Python-LICENSE.txt"] = python_notice
        files[qt_name] = qt_bytes
        matrix = {
            "status": "engineering candidate screening; qualified review pending",
            "public_redistribution": "HOLD", "rc5_installer_sha256": RC5_SHA,
            "e3c_source_zip_sha256": SOURCE_SHA, "verified_source_zip_members": len(names),
            "baseline_python_notice_sha256": PYTHON_NOTICE_SHA,
            "baseline_python_notice_text_screen": {
                key: [term for term in terms if term in python_notice.decode("utf-8", errors="replace").lower()]
                for key, terms in SCREEN_TERMS.items()
            },
            "original_installed_notice_candidate_records": original["installed_notice_candidate_records"],
            "original_installed_notice_sha256": original["installed_notice_sha256"],
            "qt_descriptor_count": len(qt), "qt_expanded_notice_members": 190,
            "qt_expanded_notice_sha256": sha(qt_bytes),
            "qt_build_activity_candidates": [
                {"id": row["id"], "descriptor": row["descriptor"],
                 "evidence_keys": sorted(row["build_log_evidence"]),
                 "disposition": "REVIEW REQUIRED; build activity is not proof of final incorporation"}
                for row in qt if row["build_log_evidence"]
            ],
            "records": records,
            "supplement_files": {name: sha(data) for name, data in sorted(files.items())},
            "unresolved": [
                "Historical Unicode 14.0.0 and 3.2.0 data and exact applicable terms",
                "Actual component and per-file license applicability, including all linked/static/generated inputs",
                "Inno installer-engine source correspondence and third-party terms",
                "PyInstaller bootloader exact source correspondence and per-file notices",
                "Qualified LGPL/GPL and source-delivery review; final notices not approved",
            ],
        }
        # Refuse overwrite and create output only after all inputs passed screening.
        output.mkdir(parents=True, exist_ok=False)
        for name, data in files.items():
            p = output / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
        (output / "rc5-e3d-review-notice-matrix.json").write_text(
            json.dumps(matrix, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        return matrix


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--python-notice", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    matrix = verify_review(args.source.read_bytes(), args.python_notice.read_bytes(), args.output)
    print(f"Verified {matrix['verified_source_zip_members']} E3C members; "
          f"{len(matrix['records'])} source records; "
          f"{len(matrix['supplement_files'])} review files. Public redistribution HOLD.")


if __name__ == "__main__":
    main()
