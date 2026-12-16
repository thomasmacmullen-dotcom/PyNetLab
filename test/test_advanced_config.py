import unittest
from pathlib import Path
from pynetlab.storage import load_topology
from pynetlab.networking import NetworkSimulator
from pynetlab.models import Topology
from pynetlab.commands import CommandProcessor
from pynetlab.advanced_config import snapshot,stage,apply,status_sections

EXAMPLES=Path(__file__).resolve().parents[1]/"examples"

class AdvancedConfigTests(unittest.TestCase):
    def lab(self,num):
        t=load_topology(next(EXAMPLES.glob(f"{num}_*.json")))
        return t,NetworkSimulator(t)

    def test_every_example_round_trip(self):
        for path in EXAMPLES.glob("*.json"):
            t=load_topology(path)
            sim=NetworkSimulator(t)
            for d in t.devices:
                if d.device_type in ("router","switch"):
                    with self.subTest(path=path.name,device=d.name):
                        self.assertEqual(apply(sim,d,snapshot(d)),set())

    def test_stage_does_not_mutate(self):
        t,s=self.lab(64);d=t.get_device("r1")
        before=t.to_dict();v=snapshot(d)
        v["ospf_interfaces"][2][1]="5"
        staged=stage(d,v,t)
        self.assertNotEqual(d.ospf,staged.ospf)
        self.assertEqual(t.to_dict(),before)

    def test_invalid_combo_is_atomic(self):
        t,s=self.lab(55);d=t.get_device("r")
        self.assertTrue(s.tcp_connect("a","192.168.30.2",8080).success)
        before=t.to_dict();sessions=dict(s.firewall_sessions["r"])
        v=snapshot(d);v["firewall_enabled"]=False
        v["ospf_enabled"]=True;v["router_id"]="bad"
        with self.assertRaises(ValueError): apply(s,d,v)
        self.assertEqual(t.to_dict(),before)
        self.assertEqual(s.firewall_sessions["r"],sessions)

    def test_acl_edit_and_console_equivalence(self):
        t,s=self.lab(52);d=t.get_device("r")
        v=snapshot(d)
        v["rules"]=[["101","deny","icmp","any","","","any","",""],
                    ["101","permit","tcp","any","","","192.168.30.2","","eq 8080"]]
        v["bindings"]=[["eth0.10","in","101"]]
        self.assertEqual(apply(s,d,v),{"access_lists","acl_bindings"})
        self.assertTrue(s.tcp_connect("a","192.168.30.2",8080).success)
        self.assertFalse(s.ping("a","192.168.30.2",1).success)
        self.assertIn("Extended ACL 101",CommandProcessor(s).execute("r","show access-lists")[0])

    def test_firewall_change_only_clears_sessions(self):
        t,s=self.lab(55);d=t.get_device("r")
        self.assertTrue(s.tcp_connect("a","192.168.30.2",8080).success)
        self.assertFalse(apply(s,d,snapshot(d)))
        self.assertIn("r",s.firewall_sessions)
        v=snapshot(d);v["firewall_enabled"]=False
        self.assertEqual(apply(s,d,v),{"firewall_enabled"})
        self.assertNotIn("r",s.firewall_sessions)

    def test_nat_pool_and_live_monitor(self):
        t,s=self.lab(61);d=t.get_device("r")
        v=snapshot(d);v["nat_pool"]=[["192.168.30.101"]]
        self.assertEqual(apply(s,d,v),{"nat"})
        self.assertTrue(s.udp_send("a","192.168.30.2",9000,"test",9001).success)
        self.assertIn("192.168.30.101",str(status_sections(s,d)["NAT/PAT"]))
        self.assertIn("Active mappings: 1",str(status_sections(s,d)["NAT/PAT"]))
        self.assertFalse(apply(s,d,snapshot(d)))
        self.assertIn("r",s.nat_tables)

    def test_switch_arp_toggle(self):
        t,s=self.lab(63);d=t.get_device("sw")
        v=snapshot(d);v["inspection"]=[]
        self.assertEqual(apply(s,d,v),{"arp_security"})
        self.assertTrue(s.arp_demo_claim("b","192.168.1.2","192.168.1.10").success)
        v["inspection"]=["1"];apply(s,d,v)
        self.assertFalse(s.arp_demo_claim("b","192.168.1.2","192.168.1.10").success)
        self.assertIn("ARP drops: 1",str(status_sections(s,d)["ARP security"]))

    def test_port_security_policy_and_monitor(self):
        t,s=self.lab(58);d=t.get_device("d3")
        v=snapshot(d);v["port_security"]=[["port1","1","restrict","no","02:00:00:00:99:00"]]
        apply(s,d,v)
        self.assertFalse(s.ping("d1","192.168.1.11",1).success)
        self.assertIn("violations 1",str(status_sections(s,d)["Port security"]))

    def test_ospf_change_and_persistence(self):
        t,s=self.lab(64);d=t.get_device("r1")
        v=snapshot(d)
        for row in v["ospf_interfaces"]:
            if row[0]=="eth2": row[1]="5"
        self.assertEqual(apply(s,d,v),{"ospf"})
        self.assertEqual(s.lookup_route(d,"192.168.30.10")[3],6)
        self.assertIn("metric 6",str(status_sections(s,d)["Routes"]))
        reopened=Topology.from_dict(t.to_dict())
        self.assertEqual(reopened.get_device("r1").ospf,d.ospf)

    def test_monitor_does_not_replace_events(self):
        t,s=self.lab(64)
        result=s.ping("pc1","192.168.30.10",1)
        status_sections(s,t.get_device("r1"))
        self.assertEqual(s.events,result.events)

    def test_duplicate_rows_rejected(self):
        t,s=self.lab(64);d=t.get_device("r1")
        v=snapshot(d);v["ospf_interfaces"].append(v["ospf_interfaces"][0][:])
        with self.assertRaises(ValueError): apply(s,d,v)
