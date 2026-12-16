import unittest,json
from pathlib import Path
from pynetlab.storage import load_topology
from pynetlab.networking import NetworkSimulator
from pynetlab.models import Topology
from pynetlab.commands import CommandProcessor
from pynetlab.acl import rule,evaluate,configure_acls
from pynetlab.education import matches

class ACLTests(unittest.TestCase):
    def lab(self,num=47):
        t=load_topology(next((Path(__file__).resolve().parents[1]/"examples").glob(str(num)+"_*.json")))
        return t,NetworkSimulator(t)
    def test_host_deny(self):
        t,s=self.lab()
        r=s.ping("a","192.168.20.10",1)
        self.assertFalse(r.success)
        self.assertEqual(s.acl_hits[("r",10,1)],1)
        self.assertTrue(any(matches(e,"IPv4 ACL") and e.kind=="acl_deny" for e in r.events))
    def test_wildcard(self):
        rows=[rule("deny","192.168.10.0","0.0.0.255"),rule("permit")]
        self.assertEqual(evaluate(rows,"192.168.10.200"),(False,1))
        self.assertEqual(evaluate(rows,"192.168.20.1"),(True,2))
        self.assertFalse(self.lab(48)[1].ping("a","192.168.20.10",1).success)
    def test_noncontiguous_wildcard(self):
        rows=[rule("permit","10.0.1.0","0.255.0.255")]
        self.assertEqual(evaluate(rows,"10.2.1.42"),(True,1))
        self.assertEqual(evaluate(rows,"10.2.2.42"),(False,0))
    def test_first_match(self):
        self.assertEqual(evaluate([rule("permit"),rule("deny","192.168.10.10")],"192.168.10.10"),(True,1))
    def test_implicit_deny(self):
        t,s=self.lab(49)
        self.assertFalse(s.ping("a","192.168.20.10",1).success)
        self.assertEqual(s.acl_hits[("r",10,0)],1)
    def test_outbound(self):
        t,s=self.lab(50)
        self.assertFalse(s.ping("a","192.168.20.10",1).success)
        self.assertTrue(any(e.kind=="acl_deny" and "out" in e.message for e in s.events))
    def test_unbind_and_permit(self):
        t,s=self.lab()
        p=CommandProcessor(s)
        p.execute("r","interface eth0.10")
        p.execute("r","no ip access-group 10 in")
        self.assertTrue(s.ping("a","192.168.20.10",1).success)
        p.execute("r","no access-list 10")
        p.execute("r","access-list 10 permit any")
        p.execute("r","ip access-group 10 in eth0.10")
        self.assertTrue(s.ping("a","192.168.20.10",1).success)
        self.assertEqual(s.acl_hits[("r",10,1)],1)
        p.execute("r","clear access-list counters")
        self.assertFalse(s.acl_hits)
    def test_persistence(self):
        t,s=self.lab()
        loaded=Topology.from_dict(json.loads(json.dumps(t.to_dict())))
        self.assertEqual(loaded.get_device("r").access_lists,t.get_device("r").access_lists)
        self.assertFalse(NetworkSimulator(loaded).ping("a","192.168.20.10",1).success)
        self.assertEqual(NetworkSimulator(loaded).acl_hits,{})
    def test_validation(self):
        t,s=self.lab()
        router=t.get_device("r")
        with self.assertRaises(ValueError): configure_acls(router,{100:[rule("permit")]},{})
        with self.assertRaises(ValueError): configure_acls(router,{},{"r-sub10":{"in":10}})
        with self.assertRaises(ValueError): configure_acls(t.get_device("a"),{10:[rule("permit")]},{})
        p=CommandProcessor(s)
        self.assertIn("error",p.execute("r","no access-list 10")[0][0].lower())
        self.assertIn("error",p.execute("r","no interface eth0.10")[0][0].lower())
    def test_physical_context(self):
        t,s=self.lab()
        p=CommandProcessor(s)
        self.assertIn("Selected eth0",p.execute("r","interface eth0")[0][0])
        p.execute("r","ip access-group 10 in")
        self.assertEqual(t.get_device("r").acl_bindings["r-p0"],{"in":10})
        self.assertIn("error",p.execute("r","ip address 1.2.3.4 255.255.255.0")[0][0].lower())
    def test_transport_enforced(self):
        t=load_topology(Path(__file__).resolve().parents[1]/"examples"/"46_campus_transport_services.json")
        s=NetworkSimulator(t)
        self.assertTrue(s.dhcp_renew("a").success)
        router=t.get_device("r")
        configure_acls(router,{10:[rule("deny")]},{"r-sub10":{"in":10}})
        self.assertFalse(s.udp_send("a","192.168.30.2",9000,"hello").success)
        self.assertFalse(s.tcp_connect("a","192.168.30.2",8080).success)
