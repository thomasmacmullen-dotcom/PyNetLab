"""Record exact downloaded wheels against PyPI release metadata and lock install."""
from pathlib import Path
import argparse
from email import policy
from email.parser import BytesParser
import hashlib
import json
import urllib.parse
import urllib.request
import zipfile


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wheel-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    records = []
    lock = []
    wheels = sorted(args.wheel_dir.glob("*.whl"))
    if len(wheels) != 8:
        raise RuntimeError(f"Expected eight pinned wheels, got {len(wheels)}")
    for path in wheels:
        with zipfile.ZipFile(path) as z:
            metadata_path = next(n for n in z.namelist() if n.endswith(".dist-info/METADATA"))
            metadata = BytesParser(policy=policy.default).parsebytes(z.read(metadata_path))
            name, version = str(metadata["Name"]), str(metadata["Version"])
            wheel_metadata = z.read(metadata_path.rsplit("/", 1)[0] + "/WHEEL").decode("utf-8")
        api = "https://pypi.org/pypi/" + urllib.parse.quote(name) + "/" + urllib.parse.quote(version) + "/json"
        with urllib.request.urlopen(api, timeout=30) as response:
            release = json.load(response)
        hit = next((x for x in release["urls"] if x["filename"] == path.name), None)
        sha = digest(path)
        if not hit or hit["digests"]["sha256"] != sha:
            raise RuntimeError("Wheel SHA-256 differs from PyPI release metadata: " + path.name)
        records.append({"package": name, "version": version, "filename": path.name, "sha256": sha,
                        "url": hit["url"], "metadata_url": api, "wheel_metadata": wheel_metadata,
                        "license_expression": metadata.get("License-Expression"),
                        "license_classifiers": [str(x) for x in metadata.get_all("Classifier", []) if x.startswith("License ::")]})
        lock.append(f"{name}=={version} --hash=sha256:{sha}")
    (args.output/"BUILD_WHEELS.json").write_text(json.dumps({
        "status": "Downloaded wheels matched PyPI release hashes; upstream build correspondence pending",
        "wheels": records}, indent=2)+"\n", encoding="utf-8")
    (args.output/"WHEEL_LOCK.txt").write_text("\n".join(lock)+"\n", encoding="utf-8")
    print("Verified", len(records), "wheel hashes against PyPI", flush=True)


if __name__ == "__main__":
    main()
