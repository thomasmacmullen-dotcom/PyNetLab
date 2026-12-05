import unittest
from pathlib import Path
from pynetlab.storage import load_topology
from pynetlab.networking import NetworkSimulator,SimulationEvent,EthernetFrame
from pynetlab.education import cable_description,node_description,matches,export_trace,network_summary,MODES

EXAMPLES=Path(__file__).resolve().parents[1]/"examples"

class EducationTests(unittest.TestCase):
    def test_vlan_labels_and_nonmutation(self):
        t=load_topology(EXAMPLES/"13_vlan_trunk.json")
        sim=NetworkSimulator(t)
        before=t.to_dict()
        tree=sim.spanning_tree()
        trunk=next(c for c in t.cables if c.source_id=="s" and c.target_id=="u")
        self.assertIn("Trunk 10,20",cable_description(t,trunk,tree,"VLAN")[2])
        for mode in MODES:
            for c in t.cables: cable_description(t,c,tree,mode)
            for d in t.devices: node_description(t,d,tree,mode)
        self.assertEqual(before,t.to_dict())
    def test_stp_overlay(self):
        t=load_topology(EXAMPLES/"17_stp_triangle.json")
        tree=NetworkSimulator(t).spanning_tree()
        self.assertEqual(node_description(t,t.get_device("s"),tree,"STP")[0],"ROOT BRIDGE")
        c=next(c for c in t.cables if c.id=="c2")
        self.assertTrue(cable_description(t,c,tree,"STP")[1])
        self.assertIn("Blocked",cable_description(t,c,tree,"STP")[2])
    def test_filter_and_export(self):
        event=SimulationEvent("transmit","Tagged ARP",frame=EthernetFrame("a","b","ARP request",vlan_tag=10))
        self.assertTrue(matches(event,"ARP"))
        self.assertTrue(matches(event,"802.1Q"))
        self.assertFalse(matches(event,"ICMP"))
        self.assertIn("VID 10",export_trace("PC> ping",["output"],["trace"],[event]))
    def test_summary(self):
        t=load_topology(EXAMPLES/"20_segmented_campus.json")
        summary=network_summary(t,NetworkSimulator(t))
        self.assertIn("eth0.10",summary)
        self.assertIn("192.168.10.0/24",summary)
        self.assertIn("STP blocked links: 1",summary)
    def test_pending_stp_after_view_refresh(self):
        t=load_topology(EXAMPLES/"17_stp_triangle.json")
        sim=NetworkSimulator(t)
        sim.spanning_tree()
        result=sim.ping("a","192.168.1.11",1)
        self.assertTrue(result.success,result.lines)
        self.assertTrue(any(e.kind=="stp_block" for e in result.events))
