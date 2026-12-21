"""Fetch and hash-check upstream source candidates; collect notice evidence."""
from pathlib import Path, PurePosixPath
import argparse
import hashlib
import json
import shutil
import tarfile
import time
import urllib.request
import zipfile

QT = "https://download.qt.io/archive/qt/6.8/6.8.3/submodules/"
PYSIDE = "https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.8.3-src/"
SOURCES = {
    "qtbase-everywhere-src-6.8.3.tar.xz": (QT, "56001b905601bb9023d399f3ba780d7fa940f3e4861e496a7c490331f49e0b80"),
    "qtsvg-everywhere-src-6.8.3.tar.xz": (QT, "35eb516460f00f264eb504baa253432384351cf23fb9980a5857190e8deef438"),
    "pyside-setup-everywhere-src-6.8.3.tar.xz": (PYSIDE, "d2c896f7f1a6a7ea4c9f98cfe317272fd139703ddf612b86999f09e48aeef0e6"),
}


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def download(destination, url, expected):
    if destination.is_file() and digest(destination) == expected:
        return
    temporary = destination.with_suffix(".part")
    for attempt in range(3):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "PyNetLab/1.0 license review"})
            with urllib.request.urlopen(request, timeout=90) as response, temporary.open("wb") as out:
                shutil.copyfileobj(response, out)
            if digest(temporary) != expected:
                raise ValueError("Hash mismatch for " + destination.name)
            temporary.replace(destination)
            return
        except (OSError, ValueError):
            temporary.unlink(missing_ok=True)
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def notice_member(name):
    path = PurePosixPath(name)
    parts = [p.lower() for p in path.parts]
    if path.is_absolute() or ".." in path.parts or not parts:
        return False
    return (parts[-1].startswith(("license", "licence", "copying", "copyright", "notice"))
            or parts[-1] == "qt_attribution.json" or "licenses" in parts[:-1])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    records = []
    archive_path = output / "UPSTREAM_NOTICE_CANDIDATES.zip"
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as notices:
        for filename, (base, expected) in SOURCES.items():
            path = output / filename
            download(path, base + filename, expected)
            count = 0
            with tarfile.open(path, "r:xz") as tar:
                for member in tar:
                    if member.isfile() and notice_member(member.name) and member.size <= 5_000_000:
                        with tar.extractfile(member) as f:
                            notices.writestr(filename + "/" + member.name, f.read())
                        count += 1
            if not count:
                raise RuntimeError("No license evidence in " + filename)
            records.append({"file": filename, "url": base + filename, "sha256": expected,
                            "bytes": path.stat().st_size, "notice_candidates": count})
            print(filename, count, "notice candidates", flush=True)
    (output / "SOURCE_CANDIDATES.json").write_text(json.dumps({
        "status": "verified upstream archive hashes; exact wheel build provenance pending",
        "source_delivery": "evaluation artifact only; public equivalent access not established",
        "archives": records,
        "notice_archive_sha256": digest(archive_path)
    }, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
