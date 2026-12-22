"""Stage E3A: exact RC5 source and notice evidence, not a distribution clearance."""
from __future__ import annotations
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path, PurePosixPath
import posixpath
import re
import tarfile
import zipfile

from validate_rc5_replacement import (COMPANION_SHA, INSTALLER_SHA, NAME,
    extract_companion, load_manifests, require_hash, read_json, digest)
from validate_qt_cpp_replacement import SOURCE_HASHES, ROOT, write_json

NOTICE_SHA="ff1d7e0768bad60f4c58132919742e0541658cda2be4243c0ef237d650499159"
REFERENCE_FIELDS=("LicenseFile","LicenseFiles","CopyrightFile","CopyrightFiles","NoticeFile","NoticeFiles")
LOG_HASHES={"qtbase-build.log":"afdb8cd6a49b7fff8486a4c149c2c0782270261e39bbbaa5f2598959f22b3524",
    "qtsvg-build.log":"4198a2a9799da3a2a807e7c4c0a0eb50e2d9772eeaf5b9100504757b8693d678",
    "bindings-build.log":"43794641f732a1a7056134624e748d12e8a33b26c81f18b8ab5ba1badc6a0a50"}
# These are actual compile/link log searches, not linker-member maps.
PATTERNS={
    "zlib":("Qt6BundledZLIB.lib",), "pcre2":("Qt6BundledPcre2.lib",),
    "pcre2-sljit":("pcre2_jit_compile.c.obj",),
    "libjpeg":("Qt6BundledLibjpeg.lib","plugins/imageformats/qjpeg.dll"),
    "libpng":("Qt6BundledLibpng.lib",), "freetype":("Qt6BundledFreetype.lib",),
    "harfbuzz-ng":("Qt6BundledHarfbuzz.lib",),
    "doubleconversion":("Core.dir/__/3rdparty/double-conversion/",),
    "md4c":("Gui.dir/__/3rdparty/md4c/md4c.c.obj",),
    "tika-mimetypes":("Generating .rcc/qmimeprovider_database.cpp",),
    "unicode-character-database":("Core.dir/text/qunicodetools.cpp.obj",),
    "unicode-cldr":("Core.dir/text/qlocale.cpp.obj","Core.dir/time/qtimezone.cpp.obj"),
    "smooth-scaling-algorithm":("Gui.dir/painting/qimagescale.cpp.obj",),
    "sqlite":("Qt6Sql.dll", "plugins/sqldrivers/qsqlite.dll"),
    "xsvg":("Svg.dir/qsvghandler.cpp.obj",),
}
def sha(data):return hashlib.sha256(data).hexdigest()

def references(name, entry):
    """Resolve named files inside the same source archive; retain field provenance."""
    archive=name.split("/",1)[0]
    result=[]
    for field in REFERENCE_FIELDS:
        vals=entry.get(field,[])
        if isinstance(vals,str): vals=[vals]
        if not isinstance(vals,list): raise ValueError(f"Invalid {field}: {name}")
        for value in vals:
            if not isinstance(value,str) or value.startswith("/") or "\\" in value:
                raise ValueError("Invalid descriptor file reference")
            path=posixpath.normpath(posixpath.join(posixpath.dirname(name),value))
            if not path.startswith(archive+"/"+archive.removesuffix(".tar.xz")+"/"):
                raise ValueError(f"Reference outside archive: {path}")
            result.append({"field":field,"reference":value,"archive_member":path})
    return result

def read_notice_rows(original, logs):
    rows=[]
    for name,data in sorted(original.items()):
        if not name.endswith("/qt_attribution.json"):continue
        try: entries=json.loads(data);parse="strict"
        except json.JSONDecodeError:entries=json.loads(data,strict=False);parse="lenient; retain original"
        if isinstance(entries,dict):entries=[entries]
        for entry in entries:
            matches={}
            for pattern in PATTERNS.get(entry.get("Id"),()):
                hits=[{"log":fname,"line":i+1,"text":line}
                      for fname,lines in logs.items() for i,line in enumerate(lines)
                      if pattern.lower() in line.lower()]
                if hits:matches[pattern]={"count":len(hits),"examples":hits[:2]}
            rows.append({"id":entry.get("Id"),"name":entry.get("Name"),"module":entry.get("QDocModule"),
                "version":entry.get("Version"),"license_id":entry.get("LicenseId"),
                "license_label":entry.get("License"),"descriptor":name,"descriptor_sha256":sha(data),
                "parse":parse,"usage":entry.get("QtUsage"),"parts":entry.get("QtParts"),
                "copyright":entry.get("Copyright"),"file_references":references(name,entry),
                "build_log_evidence":matches,"final_inclusion":"REVIEW REQUIRED",
                "limitation":"Compile/link activity does not prove final static member inclusion; no absence-based exclusion."})
    return rows

def run(args):
    out=args.output.resolve()
    out.mkdir(parents=True)
    require_hash(args.installer,INSTALLER_SHA)
    app,payload=load_manifests(args.d1,args.d2)
    source=out/"verified-companion"
    extract_companion(args.companion,source)
    require_hash(source/"UPSTREAM_NOTICE_CANDIDATES.zip",NOTICE_SHA)
    if payload["dependency-notices/UPSTREAM_NOTICE_CANDIDATES.zip"]!=NOTICE_SHA:
        raise ValueError("Installed notice archive differs from companion")
    logs={}
    for name,h in LOG_HASHES.items():
        f=args.d1/name;require_hash(f,h);logs[name]=f.read_text(encoding="utf-8-sig",errors="replace").replace("\\","/").splitlines()
    with zipfile.ZipFile(source/"UPSTREAM_NOTICE_CANDIDATES.zip") as old:
        if len(old.namelist())!=168 or len(set(old.namelist()))!=168:raise ValueError("Original notice archive member set differs")
        original={n:old.read(n) for n in old.namelist()}
    rows=read_notice_rows(original,logs)
    if len(rows)!=65:raise ValueError("Expected exactly 65 descriptors")
    refs={r["archive_member"] for row in rows for r in row["file_references"]}
    wanted=set(original)|refs
    verified={}
    for filename,expected in SOURCE_HASHES.items():
        require_hash(source/filename,expected)
        with tarfile.open(source/filename,"r|xz") as tar:
            for member in tar:
                name=filename+"/"+member.name
                if name not in wanted:continue
                if not member.isfile() or name in verified:raise ValueError(f"Nonregular or duplicate source member: {name}")
                raw=tar.extractfile(member).read()
                if name in original and raw!=original[name]:raise ValueError(f"Notice archive differs from exact source: {name}")
                verified[name]=raw
    if set(verified)!=wanted:raise ValueError(f"Unresolved explicit referenced files: {sorted(wanted-set(verified))}")
    missing=refs-set(original)
    if len(refs)!=55 or len(missing)!=22:raise ValueError("Unexpected reference reconciliation count")
    for row in rows:
        for ref in row["file_references"]:
            name=ref["archive_member"]
            ref.update(sha256=sha(verified[name]),original_notice_zip=name in original,supplement_required=name in missing)
    # Keep all original notice candidates plus recovered members, unchanged.
    notice_zip=out/"RC5-Qt-Notice-Candidates-Expanded.zip"
    with zipfile.ZipFile(notice_zip,"w",zipfile.ZIP_DEFLATED) as z:
        for path in sorted(verified):
            z.writestr(zipfile.ZipInfo(path,date_time=(2020,1,1,0,0,0)),verified[path],compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(notice_zip) as z:
        if {k:sha(z.read(k)) for k in z.namelist()}!={k:sha(v) for k,v in verified.items()}:
            raise ValueError("Expanded ZIP failed byte reconciliation")
    # Validate all retained freezing-environment notice candidate bytes against D2 installed manifest.
    cand=args.d1/"dependency-notice-candidates"
    installed_notices={k:v for k,v in payload.items() if k.startswith("dependency-notices/")}
    candidates={}
    for f in sorted(cand.rglob("*")):
        if not f.is_file():continue
        k="dependency-notices/"+f.relative_to(cand).as_posix()
        require_hash(f,installed_notices[k])
        candidates[k]=digest(f)
    for label in ("GPL-3.0-only.txt","LGPL-3.0-only.txt"):
        name=next(k for k in original if k.startswith("qtbase-") and k.endswith("/LICENSES/"+label))
        assert sha(original[name])==installed_notices["dependency-notices/"+label]
        candidates["dependency-notices/"+label]=sha(original[name])
    for label,path in (("UPSTREAM_NOTICE_CANDIDATES.zip",source/"UPSTREAM_NOTICE_CANDIDATES.zip"),
          ("Inno-Setup-6.7.1-LICENSE.txt",source/"recipe/packaging/upstream-notices/Inno-Setup-6.7.1-LICENSE.txt")):
        k="dependency-notices/"+label;require_hash(path,installed_notices[k]);candidates[k]=digest(path)
    if candidates!=installed_notices:raise ValueError("Not all installed notice candidates reconciled")
    for filename in ("embedded-modules.json","base-library.json","bootloader.json"):
        require_hash(args.d2/filename,payload[filename])
    require_hash(args.d1/"controlled-pe-inventory.json",payload["controlled-pe-inventory.json"])
    embeds=read_json(args.d2/"embedded-modules.json")
    base=read_json(args.d2/"base-library.json")
    def origins(rows):
        if any(r["status"]!="compiled source match" or len(r["candidates"])!=1 for r in rows):
            raise ValueError("Ambiguous or unresolved embedded source record")
        return dict(Counter(r["candidates"][0]["origin"] for r in rows))
    pyz=origins(embeds["pyz"]);carchive=origins([r["source_screen"] for r in embeds["carchive"] if "source_screen" in r]);std=origins(base)
    pe=read_json(args.d1/"controlled-pe-inventory.json")
    if len(pe["files"])!=26 or any(app[r["path"]]!=r["sha256"] for r in pe["files"]):raise ValueError("Native inventory mismatch")
    if any("vc_redist" in k.lower() or PurePosixPath(k).name.lower() in {n.lower() for n in pe["msvc_imports"]} for k in payload):
        raise ValueError("Unexpected redistributed Microsoft runtime candidate")
    write_json(out/"qt-attribution-reference-review.json",rows)
    write_json(out/"stage-e3a-notice-audit.json",{
        "status":"technical evidence reconciled; final notice and legal review pending","public_redistribution":"HOLD",
        "installer_sha256":INSTALLER_SHA,"source_companion_sha256":COMPANION_SHA,
        "installed_notice_candidate_records":len(candidates),"installed_notice_sha256":candidates,
        "original_qt_notice_members":168,"descriptor_entries":len(rows),"unique_explicit_file_references":len(refs),
        "omitted_reference_files_recovered":len(missing),"expanded_qt_notice_members":len(verified),
        "expanded_notice_zip_sha256":digest(notice_zip),
        "recovered_references":{k:sha(verified[k]) for k in sorted(missing)},
        "pyz_source_origins":pyz,"base_library_source_origins":std,"carchive_source_origins":carchive,
        "native_records":26,"native_files":pe["files"],"msvc_imports":pe["msvc_imports"],
        "limits":["Original RC5 remains unchanged. Expanded archive is separate evaluation evidence.",
            "All explicit descriptor references were recovered; this is not complete identification of every required copyright/notice.",
            "Static libraries compiled for unshipped targets are not evidence of redistribution; no final inclusion/exclusion assigned.",
            "PyInstaller section match does not establish bootloader source correspondence.",
            "CPython and Inno build origins, external source notices, durable delivery and relinking remain under review."]})
    # The temporary extracted companion is only for the input audit, not an extra artifact.
    import shutil
    shutil.rmtree(source)
    print("E3A technical notice review: 30 installed notices, 65 descriptor entries, 55 references, 22 recovered, 190 expanded candidates; HOLD")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("installer","companion","d1","d2","output"):p.add_argument("--"+n,required=True,type=Path)
    run(p.parse_args())
if __name__=="__main__":main()
