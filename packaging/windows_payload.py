"""Narrow the Windows evaluation bundle to the widgets-based simulator."""
from pathlib import PurePosixPath


def omit_windows_resource(name):
    path = name.replace("\\", "/").lower()
    base = PurePosixPath(path).name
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


def filter_windows_toc(entries):
    return [entry for entry in entries if not omit_windows_resource(entry[0])]
