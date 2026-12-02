import unittest
from pynetlab.models import Topology
from pynetlab.networking import NetworkSimulator
from pynetlab.commands import CommandProcessor

class EventTests(unittest.TestCase):
    def setUp(self):
        self.t = Topology()
        self.a, self.b, self.c = [self.t.add_device("pc") for _ in range(3)]
        self.s = self.t.add_device("switch")
        for pc in (self.a, self.b, self.c):
            self.t.connect(pc.id, self.s.id)
        self.sim = NetworkSimulator(self.t)

    def test_broadcast_and_unicast_events(self):
        result = self.sim.ping(self.a.id, self.b.ip_address, 1)
        self.assertTrue(result.success)
        tx = [e for e in result.events if e.kind == "transmit"]
        self.assertEqual(len(tx), 9)
        self.assertTrue(any(e.target_id == self.c.id and e.frame.payload == "ARP request" for e in tx))
        self.assertFalse(any(e.target_id == self.c.id and e.frame.payload.startswith("ICMP") for e in tx))
        for e in tx:
            cable = next(c for c in self.t.cables if c.id == e.cable_id)
            self.assertEqual({e.source_id,e.target_id}, {cable.source_id,cable.target_id})
        self.assertEqual(result.events[-1].kind, "complete")

    def test_warm_cache_and_independent_results(self):
        first = self.sim.ping(self.a.id, self.b.ip_address, 1)
        second = self.sim.ping(self.a.id, self.b.ip_address, 1)
        self.assertTrue(any(e.frame and e.frame.payload.startswith("ARP") for e in first.events))
        self.assertFalse(any(e.frame and e.frame.payload.startswith("ARP") for e in second.events))
        CommandProcessor(self.sim).execute(self.a.id, "ipconfig")
        self.assertEqual(self.sim.events, [])

    def test_disabled_link_records_failure(self):
        self.t.cables[1].enabled = False
        result = self.sim.ping(self.a.id,self.b.ip_address,1)
        self.assertFalse(result.success)
        self.assertEqual(result.events[-1].kind,"drop")
        self.assertFalse(any(e.cable_id == self.t.cables[1].id for e in result.events))
