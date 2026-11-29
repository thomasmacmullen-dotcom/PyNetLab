import tempfile
import unittest
from pathlib import Path

from pynetlab.models import Topology
from pynetlab.storage import load_topology, save_topology


class TopologyTests(unittest.TestCase):
    def setUp(self):
        self.topology = Topology()
        self.pc = self.topology.add_device("pc", 10, 20)
        self.switch = self.topology.add_device("switch", 180, 20)

    def test_add_and_move_device(self):
        self.topology.move_device(self.pc.id, 45, 65)
        self.assertEqual((self.pc.x, self.pc.y), (45.0, 65.0))
        self.assertEqual(self.pc.name, "PC 1")

    def test_connect_and_reject_duplicate(self):
        cable = self.topology.connect(self.pc.id, self.switch.id)
        self.assertEqual(cable.source_id, self.pc.id)
        with self.assertRaisesRegex(ValueError, "already connected"):
            self.topology.connect(self.switch.id, self.pc.id)

    def test_reject_self_connection(self):
        with self.assertRaisesRegex(ValueError, "itself"):
            self.topology.connect(self.pc.id, self.pc.id)

    def test_update_properties(self):
        self.topology.update_device(self.pc.id, name="Lab PC", ip_address="10.0.0.10")
        self.assertEqual(self.pc.name, "Lab PC")
        self.assertEqual(self.pc.ip_address, "10.0.0.10")
        with self.assertRaisesRegex(ValueError, "cannot be empty"):
            self.topology.update_device(self.pc.id, name="  ")

    def test_save_and_load_round_trip(self):
        self.topology.connect(self.pc.id, self.switch.id)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "test.pynetlab.json"
            save_topology(self.topology, path)
            loaded = load_topology(path)
        self.assertEqual(len(loaded.devices), 2)
        self.assertEqual(len(loaded.cables), 1)
        self.assertEqual(loaded.devices[0].name, "PC 1")
        self.assertEqual(loaded.devices[0].x, 10.0)

    def test_reject_cable_with_missing_device(self):
        data = self.topology.to_dict()
        data["cables"] = [{"id": "c1", "source_id": self.pc.id, "target_id": "missing"}]
        with self.assertRaisesRegex(ValueError, "does not exist"):
            Topology.from_dict(data)


if __name__ == "__main__":
    unittest.main()
