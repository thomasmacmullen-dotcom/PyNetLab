import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from validate_qt_replacement import required_replacements, stage_replacements


class QtReplacementValidationTests(unittest.TestCase):
    def test_disposable_copy_and_msvc_exclusion(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            app, rebuilt, copied = [root / name for name in ("app", "rebuilt", "copy")]
            path = "_internal/PySide6/Qt6Core.dll"
            runtime = "_internal/PySide6/MSVCP140.dll"
            for folder, content in ((app, b"original"), (rebuilt, b"modified")):
                target = folder / path
                target.parent.mkdir(parents=True)
                target.write_bytes(content)
            (app / runtime).write_bytes(b"msvc")
            inventory = {"files": [
                {"path": path, "sha256": hashlib.sha256(b"original").hexdigest()},
                {"path": runtime, "sha256": hashlib.sha256(b"msvc").hexdigest()},
            ]}
            self.assertEqual(len(required_replacements(inventory)), 1)
            self.assertEqual(len(stage_replacements(app, rebuilt, copied, inventory)), 1)
            self.assertEqual((copied / path).read_bytes(), b"modified")
            self.assertEqual((app / path).read_bytes(), b"original")
            self.assertEqual((copied / runtime).read_bytes(), b"msvc")

    def test_reject_invalid_inventory(self):
        for path in ("../Qt6Core.dll", "/Qt6Core.dll", "C:/Qt6Core.dll"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                required_replacements({"files": [{"path": path, "sha256": "invalid"}]})


if __name__ == "__main__":
    unittest.main()
