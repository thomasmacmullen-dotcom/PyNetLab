import tempfile
import unittest
from pathlib import Path

from pynetlab.edit_history import EditHistory
from pynetlab.models import Topology
from pynetlab.recovery import RecoveryStore
from pynetlab.storage import load_topology


class EditHistoryTests(unittest.TestCase):
    def test_undo_redo_and_clean_state(self):
        history = EditHistory({"value": 0})
        self.assertFalse(history.dirty)
        self.assertFalse(history.record({"value": 0}))
        history.record({"value": 1})
        self.assertTrue(history.dirty)
        history.mark_saved({"value": 1})
        self.assertFalse(history.dirty)
        self.assertEqual(history.undo(), {"value": 0})
        self.assertTrue(history.dirty)
        self.assertEqual(history.redo(), {"value": 1})
        self.assertFalse(history.dirty)

    def test_branch_truncation_limit_and_copy_isolation(self):
        history = EditHistory({"values": []}, limit=3)
        value = {"values": [1]}
        history.record(value)
        value["values"].append(2)
        history.record(value)
        history.record({"values": [3]})
        self.assertEqual(history.undo(), {"values": [1, 2]})
        prior = history.undo()
        prior["values"].append(5)
        self.assertFalse(history.can_undo)
        self.assertEqual(history.redo(), {"values": [1, 2]})
        history.record({"values": [4]})
        self.assertFalse(history.can_redo)

    def test_recovered_state_dirty_without_undo(self):
        history = EditHistory({})
        history.reset({"recovered": True}, clean=False)
        self.assertTrue(history.dirty)
        self.assertFalse(history.can_undo)
        history.mark_saved({"recovered": True})
        self.assertFalse(history.dirty)

    def test_recovery_store_round_trip_and_isolation(self):
        with tempfile.TemporaryDirectory() as folder:
            a, b = RecoveryStore(folder), RecoveryStore(folder)
            topology = Topology()
            topology.add_device("pc")
            a.write(topology)
            self.assertEqual(b.candidates(), [a.path])
            self.assertEqual(load_topology(a.path).to_dict(), topology.to_dict())
            topology.add_device("server")
            b.write(topology)
            self.assertEqual(a.candidates(), [b.path])
            a.clear()
            self.assertFalse(a.path.exists())
            self.assertTrue(b.path.exists())
            self.assertFalse(b.candidates())
