"""Narrow the Windows evaluation bundle to the widgets-based simulator."""
from pathlib import PurePosixPath


def is_windows_system_crt(name):
    base = PurePosixPath(name.replace("\\", "/").lower()).name
    return base == "ucrtbase.dll" or (base.startswith("api-ms-win-") and base.endswith(".dll"))


def is_msvc_runtime(name):
    base = PurePosixPath(name.replace("\\", "/").lower()).name
    return base.endswith(".dll") and base.startswith(("msvcp", "vcruntime", "concrt", "vccorlib", "vcomp", "msvcr", "mfc", "mfcm", "vcamp"))


def omit_windows_resource(name, system_crt=False, system_msvc=False):
    path = name.replace("\\", "/").lower()
    base = PurePosixPath(path).name
    if system_msvc and is_msvc_runtime(base):
        return True
    if system_crt and is_windows_system_crt(base):
        return True
    if base.startswith(("libcrypto-", "libssl-")) or base in {
        "_hashlib.pyd", "_ssl.pyd", "qt6network.dll", "qtnetwork.pyd", "opengl32sw.dll"
    }:
        return True
    if "/translations/" in "/" + path:
        return True  # No QTranslator is installed by PyNetLab.
    if "/plugins/" in "/" + path:
        # Preserve the actual desktop platform, headless validation platforms,
        # the Windows style, and common icon/SVG formats.
        keep = {"qwindows.dll", "qoffscreen.dll", "qminimal.dll",
                "qmodernwindowsstyle.dll", "qico.dll", "qsvg.dll", "qsvgicon.dll"}
        return base.endswith(".dll") and base not in keep
    return False


def filter_windows_toc(entries, system_crt=False, system_msvc=False):
    return [entry for entry in entries if not omit_windows_resource(entry[0], system_crt, system_msvc)]
