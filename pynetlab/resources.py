"""Read-only application resources in source checkouts and frozen distributions."""
from pathlib import Path
import sys


def resource_root():
    # PyInstaller mirrors the source tree inside its runtime resource directory.
    # Never depend on the launch directory or save user data into the bundle.
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS).resolve()
    return Path(__file__).resolve().parents[1]


def resource_path(*parts):
    return resource_root().joinpath(*parts)
