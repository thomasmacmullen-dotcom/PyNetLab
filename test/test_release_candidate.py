"""Release-level persistence and combined-protocol regression tests."""
import tempfile
import unittest
from pathlib import Path

from pynetlab.acl import configure_acls, extended_rule
from pynetlab.firewall import configure_firewall
from pynetlab.networking import NetworkSimulator
from pynetlab.storage import load_topology, save_topology

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


class ReleaseCandidateTests(unittest.TestCase):
    def lab(self, number):
        return load_topology(next(EXAMPLES.glob(f"{number}_*.json")))

    def test_all_example_file_round_trips(self):
        examples = sorted(EXAMPLES.glob("*.json"))
        self.assertGreaterEqual(len(examples), 69)
        with tempfile.TemporaryDirectory() as directory:
            for path in examples:
                with self.subTest(example=path.name):
                    original = load_topology(path)
                    dest = Path(directory) / path.name
                    save_topology(original, dest)
                    reopened = load_topology(dest)
                    self.assertEqual(original.to_dict(), reopened.to_dict())
                    self.assertEqual(reopened.to_dict()["format_version"], 10)
                    self.assertFalse(dest.with_name(dest.name + ".tmp").exists())

    def test_pat_firewall_acl_and_reload(self):
        topology = self.lab(61)
        router = topology.get_device("r")
        configure_firewall(router, True, ["r-sub10", "r-sub20"])
        configure_acls(router, {100: [extended_rule("permit", "tcp"),
                                      extended_rule("deny", "ip")]},
                       {"r-sub10": {"in": 100}})
        sim = NetworkSimulator(topology)
        self.assertTrue(sim.tcp_connect("a", "192.168.30.2", 8080).success)
        self.assertTrue(sim.tcp_send("a", 1, "hello").success)
        self.assertTrue(sim.tcp_send("s", 1, "reply").success)
        self.assertFalse(sim.udp_send("a", "192.168.30.2", 9000, "blocked", 9001).success)
        self.assertTrue(sim.firewall_sessions["r"])
        self.assertTrue(sim.nat_tables["r"])
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "security.json"
            save_topology(topology, path)
            restored = load_topology(path)
        self.assertEqual(topology.to_dict(), restored.to_dict())
        new = NetworkSimulator(restored)
        self.assertFalse(new.nat_tables)
        self.assertFalse(new.firewall_sessions)
        self.assertFalse(new.acl_hits)
        self.assertFalse(new.tcp_connections)
        self.assertTrue(new.tcp_connect("a", "192.168.30.2", 8080).success)

    def test_ospf_failover_and_forwarded_acl(self):
        topology = self.lab(65)
        router = topology.get_device("r1")
        sim = NetworkSimulator(topology)
        dst = "192.168.30.10"
        self.assertTrue(sim.ping("pc1", dst, 1).success)
        self.assertEqual(sim.lookup_route(router, dst)[3], 11)
        primary = next(c for c in topology.cables if c.id == "r1-r2")
        primary.enabled = False
        route = sim.lookup_route(router, dst)
        self.assertEqual(route[3], 31)
        self.assertTrue(sim.ping("pc1", dst, 1).success)
        configure_acls(router, {100: [extended_rule("deny", "icmp")]},
                       {route[1].id: {"out": 100}})
        self.assertFalse(sim.ping("pc1", dst, 1).success)
        self.assertEqual(sim.lookup_route(router, dst)[3], 31)
        primary.enabled = True
        self.assertEqual(sim.lookup_route(router, dst)[3], 11)
        self.assertTrue(sim.ping("pc1", dst, 1).success)
