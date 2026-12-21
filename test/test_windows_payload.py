import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("windows_payload",
    Path(__file__).resolve().parents[1] / "packaging" / "windows_payload.py")
payload = importlib.util.module_from_spec(spec)
spec.loader.exec_module(payload)


class WindowsPayloadTests(unittest.TestCase):
    def test_excluded_components(self):
        for file in ["libcrypto-3.dll", "libcrypto-3-x64.dll", "libssl-3-x64.dll",
                     "PySide6/Qt6Network.dll", "PySide6/QtNetwork.pyd", "_hashlib.pyd",
                     "PySide6\\plugins\\tls\\qopensslbackend.dll",
                     "PySide6/plugins/imageformats/qwebp.dll",
                     "PySide6/opengl32sw.dll", "PySide6/translations/qt_help_fr.qm"]:
            self.assertTrue(payload.omit_windows_resource(file), file)

    def test_rc3_uses_system_ucrt_without_removing_supported_msvc_runtime(self):
        for file in ["ucrtbase.dll", "_internal/api-ms-win-crt-runtime-l1-1-0.dll",
                     "API-MS-WIN-CORE-FILE-L1-2-0.DLL"]:
            self.assertTrue(payload.omit_windows_resource(file, system_crt=True), file)
            self.assertFalse(payload.omit_windows_resource(file), file)
        for file in ["PySide6/MSVCP140.dll", "VCRUNTIME140_1.dll", "python311.dll"]:
            self.assertFalse(payload.omit_windows_resource(file, system_crt=True), file)

    def test_required_components(self):
        for file in ["PySide6/Qt6Core.dll", "PySide6/Qt6Gui.dll", "PySide6/Qt6Widgets.dll",
                     "_sha256.pyd", "PySide6/plugins/platforms/qwindows.dll",
                     "PySide6/plugins/platforms/qoffscreen.dll", "PySide6/plugins/styles/qmodernwindowsstyle.dll",
                     "assets/pynetlab.png", "examples/01.json"]:
            self.assertFalse(payload.omit_windows_resource(file), file)


if __name__ == "__main__":
    unittest.main()
