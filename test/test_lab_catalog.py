import tempfile
import unittest
from pathlib import Path
from pynetlab.lab_catalog import discover_labs, filter_labs, recent_paths, is_bundled_lab


class LabCatalogTests(unittest.TestCase):
    def test_all_examples_discovered_and_ordered(self):
        labs = discover_labs()
        self.assertEqual(len(labs), 76)
        self.assertEqual([l.number for l in labs[15:19]], ["16", "16b", "16c", "17"])
        self.assertEqual(labs[-1].number, "74")
        self.assertTrue(all(is_bundled_lab(l.path) for l in labs))

    def test_search_by_topic_and_number(self):
        labs = discover_labs()
        self.assertEqual([l.number for l in filter_labs(labs, "67")], ["67"])
        self.assertEqual([l.number for l in filter_labs(labs, "1")], ["01"])
        self.assertIn("67", [l.number for l in filter_labs(labs, "dijkstra")])
        self.assertEqual([l.number for l in filter_labs(labs, "tcp handshake")], ["36"])
        self.assertFalse(filter_labs(labs, "nonexistent-protocol"))

    def test_category_filter(self):
        labs = discover_labs()
        self.assertEqual([l.number for l in filter_labs(labs, category="NAT and PAT")],
                         ["59", "60", "61"])
        self.assertFalse(filter_labs(labs, "67", "Ethernet and ARP"))

    def test_recent_paths_missing_duplicate_and_bundled(self):
        with tempfile.TemporaryDirectory() as folder:
            a, b = (Path(folder) / x for x in ("a.json", "b.json"))
            a.touch()
            b.touch()
            paths = [a, b, a, Path(folder)/"missing.json", discover_labs()[0].path]
            self.assertEqual(recent_paths(paths), [a.resolve(), b.resolve()])
            self.assertEqual(recent_paths(paths, limit=1), [a.resolve()])
            self.assertEqual(recent_paths(str(a)), [a.resolve()])
