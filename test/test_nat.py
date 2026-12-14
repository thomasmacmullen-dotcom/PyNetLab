import unittest,json
from pathlib import Path
from pynetlab.storage import load_topology
from pynetlab.networking import NetworkSimulator
from pynetlab.models import Topology
from pynetlab.commands import CommandProcessor
from pynetlab.nat import configure_nat
from pynetlab.acl import configure_acls,extended_rule
from pynetlab.firewall import configure_firewall

class NATTests(unittest.TestCase):
    def lab(self,num):
        t=load_topology(next((Path(__file__).resolve().parents[1]/"examples").glob(str(num)+"_*.json")))
        return t,NetworkSimulator(t)
    def test_static_ping(self):
        t,s=self.lab(59)
        self.assertTrue(s.ping("a","192.168.30.2",1).success)
        self.assertTrue(any(e.kind=="nat_translate" and "destination" in e.message for e in s.events))
    def test_dynamic_exhaustion(self):
        t,s=self.lab(60)
        self.assertTrue(s.ping("a","192.168.30.2",1).success)
        self.assertFalse(s.ping("b","192.168.30.2",1).success)
        CommandProcessor(s).execute("r","clear ip nat translations")
        self.assertTrue(s.ping("b","192.168.30.2",1).success)
    def test_pat_udp(self):
        t,s=self.lab(61)
        self.assertTrue(s.udp_send("a","192.168.30.2",9000,"A",9001).success)
        self.assertTrue(s.udp_send("b","192.168.30.2",9000,"B",9001).success)
        a,b=s.udp_received["s"]
        self.assertEqual(a.source_ip,b.source_ip)
        self.assertNotEqual(a.source_port,b.source_port)
        t.get_device("a").udp_listeners=[9001]
        t.get_device("b").udp_listeners=[9001]
        self.assertTrue(s.udp_send("s",a.source_ip,a.source_port,"reply",9000).success)
        self.assertTrue(s.udp_send("s",b.source_ip,b.source_port,"reply",9000).success)
        self.assertEqual(s.udp_received["a"][0].text,"reply")
        self.assertEqual(s.udp_received["b"][0].text,"reply")
    def test_pat_tcp(self):
        t,s=self.lab(61)
        self.assertTrue(s.tcp_connect("a","192.168.30.2",8080).success)
        self.assertTrue(s.tcp_send("a",1,"hello").success)
        self.assertTrue(s.tcp_send("s",1,"reply").success)
        self.assertTrue(s.tcp_close("a",1).success)
    def test_firewall(self):
        t,s=self.lab(61)
        configure_firewall(t.get_device("r"),True,["r-sub10","r-sub20"])
        self.assertTrue(s.tcp_connect("a","192.168.30.2",8080).success)
    def test_acl_denial(self):
        t,s=self.lab(61)
        configure_acls(t.get_device("r"),{100:[extended_rule("deny","ip")]},{"r-p1":{"out":100}})
        self.assertFalse(s.tcp_connect("a","192.168.30.2",8080).success)
        self.assertFalse(s.nat_tables["r"])
    def test_persistence(self):
        t,s=self.lab(61)
        copy=Topology.from_dict(json.loads(json.dumps(t.to_dict())))
        self.assertEqual(copy.get_device("r").nat,t.get_device("r").nat)
    def test_invalid_config(self):
        t,s=self.lab(61)
        router=t.get_device("r")
        with self.assertRaises(ValueError): configure_nat(router,{**router.nat,"pool":["192.168.30.1"]})
    def test_pat_no_icmp(self):
        t,s=self.lab(61)
        self.assertFalse(s.ping("a","192.168.30.2",1).success)
    def test_unmatched_alias(self):
        t,s=self.lab(61)
        self.assertFalse(s.udp_send("s","192.168.30.100",40000,"unsolicited",9000).success)
