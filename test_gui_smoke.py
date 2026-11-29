"""Optional offscreen GUI smoke test; requires PySide6 to be installed."""

import os
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from pynetlab.main_window import MainWindow
from pynetlab.storage import load_topology, save_topology


class GuiSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.window = MainWindow()

    def tearDown(self):
        self.window.close()

    def test_add_move_connect_edit_and_save(self):
        self.window._add_device("pc")
        self.window._add_device("switch")
        devices = self.window.topology.devices
        pc, switch = devices

        self.window.node_items[pc.id].setPos(50, 75)
        self.assertEqual((pc.x, pc.y), (50.0, 75.0))

        self.window._create_connection(pc.id, switch.id)
        self.assertEqual(len(self.window.topology.cables), 1)
        self.assertEqual(len(self.window.cable_items), 1)

        self.window.scene.clearSelection()
        self.window.node_items[pc.id].setSelected(True)
        self.window.name_edit.setText("Edited PC")
        self.window.ip_edit.setText("10.1.1.10")
        self.window._apply_properties()
        self.assertEqual(pc.name, "Edited PC")
        self.assertEqual(pc.ip_address, "10.1.1.10")

        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "smoke.pynetlab.json")
            save_topology(self.window.topology, path)
            reopened = load_topology(path)
        self.assertEqual(len(reopened.devices), 2)
        self.assertEqual(len(reopened.cables), 1)


if __name__ == "__main__":
    unittest.main()
