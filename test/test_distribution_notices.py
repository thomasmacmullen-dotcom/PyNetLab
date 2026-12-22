"""Regression for the metadata spelling that hid PySide6 Essentials notices."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location(
    "build_distribution", Path(__file__).resolve().parents[1] / "scripts" / "build_distribution.py")
build = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(build)


class Dist:
    def __init__(self, name, directory, version="6.8.3", files=()):
        self.metadata = {"Name": name}
        self.version = version
        self.files = files
        self.directory = directory

    def locate_file(self, entry):
        return self.directory / entry


class DistributionNoticesTests(unittest.TestCase):
    def test_normalizes_pyside_wheel_name(self):
        for name in ("PySide6_Essentials", "PySide6-Essentials", "PYSIDE6.ESSENTIALS"):
            self.assertEqual("pyside6-essentials", build.normalized_distribution_name(name))

    def test_matches_notice_and_sbom_paths(self):
        for path in ("pkg.dist-info/LicenseRef-Qt-Commercial.txt",
                     "pkg.dist-info/licenses/LGPL-3.0-only.txt",
                     "pkg/COPYRIGHT", "pkg/sbom/qtbase.json", "pkg/info.spdx.json"):
            self.assertTrue(build.is_notice_path(Path(path)), path)
        self.assertFalse(build.is_notice_path(Path("pkg/QtCore.pyd")))

    def test_excludes_source_and_cache_inside_license_named_package(self):
        for path in ("packaging/licenses/__init__.py", "packaging/licenses/_spdx.py",
                     "packaging/licenses/__pycache__/_spdx.cpython-311.pyc",
                     "pkg.dist-info/licenses/__pycache__/LICENSE.txt", "pkg/LICENSE.py"):
            self.assertFalse(build.is_notice_path(Path(path)), path)
        for path in ("pkg.dist-info/licenses/LICENSE", "pkg/licenses/NOTICE.txt",
                     "pkg/sbom/qtbase.json", "pkg/LICENSE.md"):
            self.assertTrue(build.is_notice_path(Path(path)), path)

    def test_copies_underscore_named_distribution_notices(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            notice = "pkg.dist-info/licenses/LGPL-3.0-only.txt"
            (root / notice).parent.mkdir(parents=True)
            (root / notice).write_text("test notice", encoding="utf-8")
            packages = [Dist("PySide6_Essentials", root, files=[notice]),
                        Dist("shiboken6", root), Dist("PyInstaller", root)]
            with patch.object(build.metadata, "distributions", return_value=packages):
                result = build.collect_notices(root / "out")
            self.assertIn("pyside6-essentials", result)
            self.assertEqual("test notice", (root / "out" / "pyside6-essentials" / notice)
                             .read_text(encoding="utf-8"))

    def test_rejects_missing_core_metadata(self):
        with tempfile.TemporaryDirectory() as temp:
            with patch.object(build.metadata, "distributions", return_value=[]):
                with self.assertRaisesRegex(RuntimeError, "Missing essential"):
                    build.collect_notices(Path(temp))


if __name__ == "__main__":
    unittest.main()

