"""Collect immutable version-specific source candidates for review (not a public release)."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile

from validate_rc5_replacement import load_manifests, require_hash, digest, read_json

# Independently resolved version tags to full upstream commit IDs.
PINS=[
    ("cpython-3.11.9","python/cpython","v3.11.9","de54cf5be371a6f5e2e9f208c38def5f81d3ef02",
     ["LICENSE","Doc/license.rst","PCbuild/get_externals.bat","PCbuild/pythoncore.vcxproj",
      "PCbuild/_bz2.vcxproj","PCbuild/_lzma.vcxproj","PCbuild/_decimal.vcxproj",
      "Modules/_decimal/libmpdec/mpdecimal.h","Modules/unicodedata_db.h"]),
    ("cpython-bzip2-1.0.8","python/cpython-source-deps","bzip2-1.0.8","05301997b2f9590f49c672cf3dfd3d3dfa7ad521",["LICENSE"]),
    ("cpython-xz-5.2.5","python/cpython-source-deps","xz-5.2.5","c6bc0c612605622aaef101a33a751f9de2ecc193",["COPYING"]),
    ("cpython-zlib-1.3.1","python/cpython-source-deps","zlib-1.3.1","4dc98e1909830e2bdc2a9cc2236e3c5d5037335b",["LICENSE"]),
    ("pyinstaller-6.16.0","pyinstaller/pyinstaller","v6.16.0","7f2ae63f703ae27955722eac4891678b546d513a",["COPYING.txt"]),
    ("inno-setup-6.7.1","jrsoftware/issrc","is-6_7_1","cfdf48923178df4b4f040e038b423aa555a61ffc",
     ["license.txt","README.md",".gitmodules","Projects/Src/Shared.Struct.pas"]),
]
APP_COMMIT="eec60b5df6b9e32b2a8880d6cccc90302dec9437"

def git(repo,*args):
    return subprocess.check_output(["git","-C",str(repo),*args],stderr=subprocess.PIPE)

def fetch(path, repo, commit):
    path.mkdir()
    git(path,"init","-q")
    git(path,"remote","add","origin","https://github.com/"+repo+".git")
    git(path,"fetch","--no-tags","--depth=1","origin",commit)
    if git(path,"rev-parse","FETCH_HEAD").decode().strip()!=commit:
        raise ValueError("Fetched commit differs from exact source pin")

def read_blob(path, commit, name):
    return git(path,"show",commit+":"+name)

def archive_record(path, name, repo, tag, commit, anchors, output):
    actual=git(path,"cat-file","-t",commit).decode().strip()
    if actual!="commit":raise ValueError(f"Source ref is not a commit: {name}")
    archive=output/(name+".tar.gz")
    git(path,"archive","--format=tar.gz","--prefix="+name+"/","--output="+str(archive),commit)
    # Git archives do not expand submodules. Capture exact gitlinks for review.
    links={}
    for row in git(path,"ls-tree","-r",commit).decode().splitlines():
        m=re.fullmatch(r"160000 commit ([0-9a-f]{40})\t(.+)",row)
        if m:links[m[2]]=m[1]
    anchor_rows={}
    for a in anchors:
        raw=read_blob(path,commit,a)
        anchor_rows[a]={"git_blob":git(path,"rev-parse",commit+":"+a).decode().strip(),
                         "sha256":hashlib.sha256(raw).hexdigest()}
    return {"name":name,"repository":"https://github.com/"+repo,"tag":tag,"commit":commit,
            "tree":git(path,"rev-parse",commit+"^{tree}").decode().strip(),"file":archive.name,
            "sha256":digest(archive),"bytes":archive.stat().st_size,"anchors":anchor_rows,
            "submodule_gitlinks":links,"scope":"version-specific source snapshot candidate; not complete binary correspondence"}

def run(args):
    output=args.output.resolve();output.mkdir()
    _,payload=load_manifests(args.d1,args.d2)
    require_hash(args.d2/"embedded-modules.json",payload["embedded-modules.json"])
    embeds=read_json(args.d2/"embedded-modules.json")
    candidates=[]
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp)
        for name,repo,tag,commit,anchors in PINS:
            path=work/name
            print("Fetch",name,commit,flush=True)
            fetch(path,repo,commit)
            record=archive_record(path,name,repo,tag,commit,anchors,output)
            if name=="pyinstaller-6.16.0":
                # Compare actual embedded source-screen hashes: two Apache helper
                # modules, two Apache runtime hooks, and five loader modules.
                artifact_rows=[]
                for r in embeds["pyz"]+[r["source_screen"] for r in embeds["carchive"] if "source_screen" in r]:
                    c=r["candidates"][0]
                    prefix={"verified PyInstaller fake-modules":"PyInstaller/fake-modules/",
                            "verified PyInstaller runtime hooks":"PyInstaller/hooks/rthooks/",
                            "verified PyInstaller loader":"PyInstaller/loader/"}.get(c["origin"])
                    if not prefix:continue
                    rel=prefix+c["source_path_within_origin"]
                    raw=read_blob(path,commit,rel)
                    h=hashlib.sha256(raw).hexdigest()
                    artifact_rows.append({"module":r["module"],"path":rel,"tag_sha256":h,
                        "D2_source_sha256":c["source_sha256"],"exact_source_bytes_match":h==c["source_sha256"],
                        "declared_spdx":c["declared_spdx"]})
                if len(artifact_rows)!=9:raise ValueError("Unexpected PyInstaller source record count")
                record["embedded_source_comparison"]=artifact_rows
                record["installed_COPYING_sha256_matches"]=record["anchors"]["COPYING.txt"]["sha256"]==payload["dependency-notices/pyinstaller/pyinstaller-6.16.0.dist-info/licenses/COPYING.txt"]
            if name=="inno-setup-6.7.1":
                record["installed_license_sha256_matches"]=record["anchors"]["license.txt"]["sha256"]==payload["dependency-notices/Inno-Setup-6.7.1-LICENSE.txt"]
                # Capture the exact known upstream PascalScript gitlink, without
                # executing upstream code or arbitrary submodule configuration.
                links=record["submodule_gitlinks"]
                if "Components/UniPs" not in links:raise ValueError("Expected Inno PascalScript submodule missing")
                subcommit=links["Components/UniPs"]
                sub=work/"inno-pascalscript"
                fetch(sub,"remobjects/pascalscript",subcommit)
                candidates.append(archive_record(sub,"inno-pascalscript","remobjects/pascalscript",
                    "Inno 6.7.1 recorded gitlink",subcommit,[],output))
            candidates.append(record)
        if git(args.app_source,"rev-parse","HEAD").decode().strip()!=APP_COMMIT:
            raise ValueError("Application source checkout is not exact D2 baseline")
        candidates.append(archive_record(args.app_source,"pynetlab-1.0.0-app-source",
            "thomasmacmullen-dotcom/PyNetLab","D2 pinned application baseline",APP_COMMIT,["LICENSE","run.py"],output))
    report={"status":"source candidates collected; notice, binary correspondence, and legal review pending",
        "public_redistribution":"HOLD","candidates":candidates,
        "limitations":["Candidate archives are git snapshots; their full archive SHA-256 is recorded after retrieval. Gitlink trees are separate.",
        "Version pin and source-anchor equality do not establish exact binary build correspondence.",
        "PyInstaller bootloader and Inno Setup engine still require component-specific investigation; no independent compiler reproduction.",
        "CPython Unicode 14.0 data-specific notice/rights review remains open; original source archive is a starting point.",
        "No public release or durable recipient delivery has been authorized."]}
    (output/"stage-e3b-external-source-candidates.json").write_text(json.dumps(report,indent=2)+"\n")
    print("Collected",len(candidates),"version-pinned source snapshots; review pending",flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("d1","d2","app-source","output"):p.add_argument("--"+n,required=True,type=Path)
    run(p.parse_args())
