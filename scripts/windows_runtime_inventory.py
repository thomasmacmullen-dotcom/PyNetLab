"""Check the narrowed Windows PE payload and record native component versions."""
from pathlib import Path
import json


def audit_windows_runtime(root, destination, system_crt=False, system_msvc=False):
    import pefile
    from importlib.metadata import distributions
    from build_distribution import sha256_file
    import sys
    root = Path(root)
    internal = root / "_internal"
    files = sorted(p for p in internal.rglob("*") if p.suffix.lower() in {".dll", ".pyd"})
    names = {p.name.lower() for p in files}
    prohibited = sorted(n for n in names if n.startswith(("libcrypto-", "libssl-"))
                        or n in {"_hashlib.pyd", "_ssl.pyd", "opengl32sw.dll", "qt6network.dll", "qtnetwork.pyd"})
    if system_crt:
        prohibited.extend(sorted(n for n in names if n == "ucrtbase.dll" or n.startswith("api-ms-win-")))
    if system_msvc:
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "packaging"))
        from windows_payload import is_msvc_runtime
        # Scan the entire application root, not just the expected _internal layout.
        prohibited.extend(str(p.relative_to(root)) for p in root.rglob("*")
                          if p.is_file() and is_msvc_runtime(p.name))
    if prohibited:
        raise RuntimeError(f"Lean Windows package still contains {prohibited}")
    if not {"qwindows.dll", "qoffscreen.dll", "qt6core.dll", "qt6gui.dll", "qt6widgets.dll"} <= names:
        raise RuntimeError("Windows desktop runtime incomplete")
    found = []
    # Hash match wheel files (actual wheel copy) and Python DLLs when possible.
    candidates = {}
    for dist in distributions():
        package = dist.metadata.get("Name", "")
        for item in dist.files or ():
            path = Path(dist.locate_file(item))
            if path.name.lower() in names and path.is_file():
                candidates.setdefault(path.name.lower(), []).append((str(path), package, dist.version))
    for folder in [Path(sys.base_prefix), Path(sys.base_prefix) / "DLLs"]:
        if folder.is_dir():
            for path in folder.iterdir():
                if path.is_file() and path.name.lower() in names:
                    candidates.setdefault(path.name.lower(), []).append((str(path), "CPython installation", sys.version.split()[0]))
    for path in files:
        digest = sha256_file(path)
        origins = [{"package": pkg, "version": ver} for loc,pkg,ver in candidates.get(path.name.lower(), [])
                   if sha256_file(loc) == digest]
        pe = pefile.PE(str(path), fast_load=True)
        try:
            pe.parse_data_directories(directories=[
                pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"],
                pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_DELAY_IMPORT"],
                pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_RESOURCE"]])
            imports = sorted({item.dll.decode("ascii", errors="replace") for item in
                              list(getattr(pe, "DIRECTORY_ENTRY_IMPORT", [])) +
                              list(getattr(pe, "DIRECTORY_ENTRY_DELAY_IMPORT", []))})
            blocked = [n for n in imports if n.lower().startswith(("libcrypto-", "libssl-"))
                       or n.lower() in {"qt6network.dll", "opengl32sw.dll"}]
            if blocked:
                raise RuntimeError(f"{path.name} imports removed DLL(s): {blocked}")
            fixed = getattr(pe, "VS_FIXEDFILEINFO", [])
            version = None
            if fixed:
                a,b = fixed[0].FileVersionMS, fixed[0].FileVersionLS
                version = ".".join(str(i) for i in (a >> 16, a & 65535, b >> 16, b & 65535))
            found.append({"path": path.relative_to(root).as_posix(), "sha256": digest,
                          "pe_file_version": version, "matched_installed_origins": origins,
                          "imports": imports})
        finally:
            pe.close()
    unmatched = [item["path"] for item in found if not item["matched_installed_origins"]]
    if system_crt and unmatched:
        raise RuntimeError(f"RC3 unrecognized bundled PE origins: {unmatched}")
    system_imports = sorted({n for entry in found for n in entry["imports"]
                             if n.lower() == "ucrtbase.dll" or n.lower().startswith("api-ms-win-")})
    msvc_imports = sorted({n.lower() for entry in found for n in entry["imports"]
                           if system_msvc and is_msvc_runtime(n)})
    if system_msvc and set(msvc_imports) - {"msvcp140.dll", "msvcp140_1.dll", "msvcp140_2.dll", "vcruntime140.dll", "vcruntime140_1.dll"}:
        raise RuntimeError(f"Unexpected MSVC runtime import: {msvc_imports}")
    destination.write_text(json.dumps({"count": len(found), "files": found,
        "unmatched_origins": unmatched, "uses_os_ucrt": system_crt, "system_crt_imports": system_imports,
        "uses_system_msvc": system_msvc, "msvc_imports": msvc_imports,
        "scope": "Native PE inventory; unmatched origins and all redistribution terms need review."},
        indent=2) + "\n", encoding="utf-8")
