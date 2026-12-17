import unittest

from pynetlab import __version__, display_version


class VersionTests(unittest.TestCase):
    def test_prerelease_labels(self):
        for version,label in [
            ("0.9.0a7","0.9 Alpha 7"),
            ("0.9.0b2","0.9 Beta 2"),
            ("1.0.0rc1","1.0 RC 1"),
            ("1.0.0a1.post1","1.0 Alpha 1 Update 1"),
            ("1.2.3a4","1.2.3 Alpha 4"),
            ("1.0.0","1.0.0"),
        ]:
            with self.subTest(version=version):
                self.assertEqual(display_version(version),label)

    def test_default_uses_package_version(self):
        self.assertEqual(display_version(),display_version(__version__))
