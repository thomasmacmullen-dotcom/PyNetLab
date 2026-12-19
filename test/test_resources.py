import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from pynetlab.resources import resource_path, resource_root
from pynetlab.lab_catalog import discover_labs, is_bundled_lab

class ResourceTests(unittest.TestCase):
    def test_source_resource_lookup_independent_of_working_directory(self):
        original = Path.cwd()
        with tempfile.TemporaryDirectory() as folder:
            try:
                os.chdir(folder)
                self.assertEqual(len(discover_labs()),76)
                self.assertTrue(resource_path("assets","pynetlab.png").is_file())
                self.assertTrue(resource_path("docs","PACKAGING_GUIDE.md").is_file())
                self.assertTrue(all(is_bundled_lab(lab.path) for lab in discover_labs()))
            finally:
                os.chdir(original)

    def test_frozen_resource_root(self):
        with tempfile.TemporaryDirectory() as folder:
            with patch.object(sys,"frozen",True,create=True), patch.object(sys,"_MEIPASS",folder,create=True):
                self.assertEqual(resource_root(),Path(folder).resolve())
                self.assertEqual(resource_path("examples"),Path(folder).resolve()/"examples")
