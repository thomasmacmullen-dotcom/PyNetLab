"""Repair the single omitted hidden workflow file in the RC5 D2 source companion.

The installer and original source manifest are immutable. This creates a
complete, separately named source ZIP with exactly the original 44 manifest
members plus the manifest, or fails.
"""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

MANIFEST_SHA = "9ff5a394d9296198f7ae714dfaa95ed3c2c2f4c51eadc08cbb519f49d4584027"
OMITTED = "recipe/.github/workflows/windows-rc5-controlled-d2.yml"

def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

def restore(source, workflow, output):
    manifest=source/"companion-manifest.json"
    if digest(manifest)!=MANIFEST_SHA:
        raise ValueError("Original RC5 source companion manifest does not match")
    expected=json.loads(manifest.read_text(encoding="utf-8-sig"))
    if len(expected)!=44 or OMITTED not in expected:
        raise ValueError("Unexpected original manifest")
    present={p.relative_to(source).as_posix():digest(p) for p in source.rglob("*")
             if p.is_file() and p!=manifest}
    if present!={k:v for k,v in expected.items() if k!=OMITTED}:
        raise ValueError("Source companion differs beyond the one known omitted file")
    raw=workflow.read_bytes()
    lf=raw.replace(b"\r\n",b"\n")
    candidates=[raw,lf,lf.replace(b"\n",b"\r\n")]
    restored=next((v for v in candidates if hashlib.sha256(v).hexdigest()==expected[OMITTED]),None)
    if restored is None: raise ValueError("Pinned source checkout could not reproduce exact omitted file")
    output.mkdir(parents=True)
    zpath=output/"PyNetLab-RC5-Controlled-Evaluation-Source-Companion-Complete.zip"
    with zipfile.ZipFile(zpath,"w",compression=zipfile.ZIP_DEFLATED) as z:
        for rel in sorted(expected):
            if rel==OMITTED:z.writestr(rel,restored)
            else:z.write(source/rel,rel)
        z.write(manifest,manifest.name)
    with zipfile.ZipFile(zpath) as z:
        if set(z.namelist())!=set(expected)|{manifest.name} or len(z.namelist())!=45:
            raise ValueError("Unexpected ZIP members")
        for path,sha in expected.items():
            if hashlib.sha256(z.read(path)).hexdigest()!=sha:raise ValueError(f"Hash drift: {path}")
        if hashlib.sha256(z.read(manifest.name)).hexdigest()!=MANIFEST_SHA:raise ValueError("Manifest drift")
    checksum=digest(zpath)
    (output/(zpath.name+".sha256")).write_text(f"{checksum}  {zpath.name}\n",encoding="utf-8")
    (output/"source-companion-repair-report.json").write_text(json.dumps({
        "status":"passed","original_manifest_sha256":MANIFEST_SHA,
        "original_source_artifact":17572281700,"original_installer_sha256":"083d3a1b599030390c56abc4fb9532ce44c4cfffb9a8421006cfc0cb3ec54521",
        "installer_changed":False,"restored_path":OMITTED,"restored_path_sha256":expected[OMITTED],
        "verified_files":44,"zip_sha256":checksum,"public_redistribution":"HOLD"
    },indent=2)+"\n",encoding="utf-8")
    print(f"Complete source companion verified: {checksum}, 44 original manifest members")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("source","workflow","output"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    restore(a.source.resolve(),a.workflow.resolve(),a.output.resolve())
