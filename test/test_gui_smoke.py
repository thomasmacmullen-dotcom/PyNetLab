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

    def test_teaching_views_and_filtered_playback(self):
        from pathlib import Path
        from pynetlab.networking import NetworkSimulator
        from pynetlab.commands import CommandProcessor
        from pynetlab.education import MODES
        window=self.window
        window.topology=load_topology(Path(__file__).resolve().parents[1]/"examples"/"20_segmented_campus.json")
        window.simulator=NetworkSimulator(window.topology)
        window.command_processor=CommandProcessor(window.simulator)
        window._rebuild_scene()
        window._refresh_console_devices()
        before=window.topology.to_dict()
        for mode in MODES:
            window.view_mode.setCurrentText(mode)
            self.assertTrue(window.legend.text())
        self.assertEqual(before,window.topology.to_dict())
        window.console_device.setCurrentIndex(window.console_device.findData("a"))
        window.command_edit.setText("ping 192.168.20.10")
        window._run_command()
        self.assertIn("EVENTS",window.last_trace)
        full=len(window.playback.all_events)
        self.assertGreater(full,0)
        window.playback.filter.setCurrentText("802.1Q")
        self.assertGreater(len(window.playback.events),0)
        self.assertLessEqual(len(window.playback.events),full)
        window.playback.step()
        window.playback.filter.setCurrentText("All events")
        self.assertEqual(len(window.playback.events),full)
        window._fit_topology()

    def test_router_console_context_persists(self):
        self.window._add_device("router")
        router=self.window.topology.devices[0]
        self.window.console_device.setCurrentIndex(self.window.console_device.findData(router.id))
        for command in ("interface eth0.10","encapsulation dot1q 10","ip address 192.168.10.1 255.255.255.0","exit"):
            self.window.command_edit.setText(command)
            self.window._run_command()
        self.assertTrue(any(p.name=="eth0.10" and p.ip_address=="192.168.10.1" for p in router.interfaces))


if __name__ == "__main__":
    unittest.main()
