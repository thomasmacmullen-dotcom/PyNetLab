"""Verify the frozen RC3 evaluation source-candidate evidence (not compliance)."""
import argparse
import hashlib
from pathlib import Path
import zipfile

ZIP_HASH = "c4d8a8aa0cd82fe0beb2dcd58f00679be3d87bbf66d9732375ee692000142e90"
MEMBERS = {
    "qtbase-everywhere-src-6.8.3.tar.xz": "56001b905601bb9023d399f3ba780d7fa940f3e4861e496a7c490331f49e0b80",
    "qtsvg-everywhere-src-6.8.3.tar.xz": "35eb516460f00f264eb504baa253432384351cf23fb9980a5857190e8deef438",
    "pyside-setup-everywhere-src-6.8.3.tar.xz": "d2c896f7f1a6a7ea4c9f98cfe317272fd139703ddf612b86999f09e48aeef0e6",
    "UPSTREAM_NOTICE_CANDIDATES.zip": "aa683898122593e36cb7ea7261fdea6041e91ea515257211d4c9b439e0425b09",
}
EXPECTED = set(MEMBERS) | {"BUILD_WHEELS.json", "SOURCE_CANDIDATES.json", "WHEEL_LOCK.txt"}


def digest(stream):
    h = hashlib.sha256()
    for block in iter(lambda: stream.read(1024 * 1024), b""):
        h.update(block)
    return h.hexdigest()


def verify(path):
    with path.open("rb") as stream:
        if digest(stream) != ZIP_HASH:
            raise ValueError("Frozen RC3 ZIP SHA-256 mismatch")
    with zipfile.ZipFile(path) as archive:
        if sorted(archive.namelist()) != sorted(EXPECTED):
            raise ValueError("Unexpected or duplicate archive members")
        if archive.testzip() is not None:
            raise ValueError("ZIP CRC check failed")
        for name, expected in MEMBERS.items():
            with archive.open(name) as stream:
                if digest(stream) != expected:
                    raise ValueError(f"SHA-256 mismatch: {name}")
            print(f"PASS {name}")
    print("PASS RC3 evaluation source-candidate archive integrity only")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    try:
        verify(args.archive)
    except (ValueError, OSError, zipfile.BadZipFile) as exc:
        parser.exit(1, f"FAIL {exc}\n")


if __name__ == "__main__":
    main()
