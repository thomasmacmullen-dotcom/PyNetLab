import unittest
from pathlib import Path
from pynetlab.models import Topology
from pynetlab.storage import load_topology
from pynetlab.networking import NetworkSimulator
from pynetlab.commands import CommandProcessor
from pynetlab.stp import calculate,apply_config

EXAMPLES=Path(__file__).resolve().parents[1]/"examples"

class StpTests(unittest.TestCase):
    def setUp(self):
        self.t=load_topology(EXAMPLES/"17_stp_triangle.json")
        self.s,self.u,self.v=[self.t.get_device(x) for x in ("s","u","v")]
        self.a,self.b=[self.t.get_device(x) for x in ("a","b")]
        self.sim=NetworkSimulator(self.t)
    def test_root_and_roles(self):
        tree=calculate(self.t)
        self.assertEqual(set(tree.roots.values()),{"s"})
        self.assertEqual(tree.blocked,{"c2"})
        self.assertEqual(tree.roles[("u","u-p22")],"Root")
        self.assertEqual(tree.roles[("v","v-p23")],"Alternate")
    def test_loop_free_forwarding(self):
        result=self.sim.ping(self.a.id,self.b.ip_address,1)
        self.assertTrue(result.success,result.lines)
        self.assertFalse(any(e.kind=="transmit" and e.cable_id=="c2" for e in result.events))
        self.assertTrue(any(e.kind=="stp_block" for e in result.events))
    def test_reconvergence(self):
        self.assertTrue(self.sim.ping(self.a.id,self.b.ip_address,1).success)
        self.t.cables[0].enabled=False
        result=self.sim.ping(self.a.id,self.b.ip_address,1)
        self.assertTrue(result.success,result.lines)
        self.assertTrue(any(e.kind=="transmit" and e.cable_id=="c2" for e in result.events))
        self.assertFalse(self.sim.spanning_tree().blocked)
        self.t.cables[0].enabled=True
        self.assertTrue(self.sim.ping(self.a.id,self.b.ip_address,1).success)
        self.assertEqual(self.sim.spanning_tree().blocked,{"c2"})
    def test_priority_and_cost(self):
        self.v.bridge_priority=0
        self.assertEqual(set(calculate(self.t).roots.values()),{"v"})
        self.v.bridge_priority=32768
        self.u.stp_costs["u-p22"]=100
        tree=calculate(self.t)
        self.assertEqual(tree.distances["u"],38)
        self.assertEqual(tree.blocked,{"c0"})
    def test_disabled_loop(self):
        self.u.stp_enabled=False
        self.assertFalse(self.sim.ping(self.a.id,self.b.ip_address,1).success)
        self.assertTrue(calculate(self.t).unsafe)
    def test_disconnected_components(self):
        self.t.cables[0].enabled=False
        self.t.cables[1].enabled=False
        tree=calculate(self.t)
        self.assertEqual(tree.roots["s"],"s")
        self.assertEqual(tree.roots["v"],"u")
    def test_console(self):
        c=CommandProcessor(self.sim)
        self.assertTrue(any("Root Bridge: Switch 1" in x for x in c.execute("v","show spanning-tree")[0]))
        self.assertIn("updated",c.execute("v","spanning-tree priority 0")[0][0])
        self.assertTrue(any("Root Bridge: Switch 3" in x for x in c.execute("u","show spanning-tree root")[0]))
        self.assertIn("error",c.execute("v","spanning-tree priority 3")[0][0])
    def test_validation_and_persistence(self):
        with self.assertRaises(ValueError):
            apply_config(self.s,True,True,{})
        with self.assertRaises(ValueError):
            apply_config(self.s,True,4096,{"s-p22":0})
        t=Topology.from_dict(self.t.to_dict())
        self.assertEqual(t.to_dict(),self.t.to_dict())
        self.assertEqual(calculate(t).blocked,{"c2"})
    def test_campus(self):
        t=load_topology(EXAMPLES/"20_segmented_campus.json")
        result=NetworkSimulator(t).ping("a","192.168.20.10",1)
        self.assertTrue(result.success,result.lines)
        self.assertTrue(any("TTL=127" in x for x in result.lines))
