import unittest
from pynetlab.models import Topology
from pynetlab.networking import NetworkSimulator

class Layer2Tests(unittest.TestCase):
    def test_workstation_does_not_forward(self):
        t = Topology()
        a, b, c = [t.add_device("pc") for _ in range(3)]
        t.connect(a.id, b.id)
        # A legacy multi-connected PC is retained by migration, but never forwards.
        data = t.to_dict()
        data["format_version"] = 1
        for device in data["devices"]:
            device.pop("interfaces")
        for cable in data["cables"]:
            cable.pop("source_interface_id")
            cable.pop("target_interface_id")
        data["cables"].append({"id":"legacy-extra","source_id":b.id,"target_id":c.id})
        t = Topology.from_dict(data)
        self.assertFalse(NetworkSimulator(t).ping(a.id, c.ip_address).success)

    def test_learning_and_link_failure(self):
        t = Topology()
        a, b, c = [t.add_device("pc") for _ in range(3)]
        s = t.add_device("switch")
        p = t.connect(a.id, s.id)
        q = t.connect(b.id, s.id)
        t.connect(c.id, s.id)
        sim = NetworkSimulator(t)
        result = sim.ping(a.id, b.ip_address, 1)
        self.assertTrue(result.success)
        self.assertTrue(any(c.name + ": receives ARP request" in x for x in result.trace))
        self.assertEqual(sim.mac_tables[s.id][sim.mac_for(a)], p.id)
        self.assertEqual(sim.mac_tables[s.id][sim.mac_for(b)], q.id)
        self.assertIn(a.ip_address, sim.arp_cache[b.id])
        q.enabled = False
        self.assertFalse(sim.ping(a.id, b.ip_address).success)
        t.remove_device(b.id)
        self.assertEqual(len(t.cables), 2)

    def test_compatible_different_masks(self):
        t = Topology()
        a, b = [t.add_device("pc") for _ in range(2)]
        b.subnet_mask = "255.255.255.128"
        t.connect(a.id, b.id)
        self.assertTrue(NetworkSimulator(t).ping(a.id, b.ip_address).success)

    def test_old_project_compatibility(self):
        t = Topology()
        a, b = [t.add_device("pc") for _ in range(2)]
        t.connect(a.id, b.id)
        data = t.to_dict()
        del data["cables"][0]["enabled"]
        self.assertTrue(Topology.from_dict(data).cables[0].enabled)

    def test_loop_rejected(self):
        t = Topology()
        a, b = [t.add_device("pc") for _ in range(2)]
        s, u, v = [t.add_device("switch") for _ in range(3)]
        for x, y in [(a,s),(s,u),(u,v),(v,s),(v,b)]:
            t.connect(x.id,y.id)
        for sw in (s,u,v):
            sw.stp_enabled=False
        self.assertIn("loop", NetworkSimulator(t).ping(a.id,b.ip_address).lines[0].lower())
