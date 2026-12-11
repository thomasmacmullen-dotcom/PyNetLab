import unittest,json
from pathlib import Path
from pynetlab.storage import load_topology
from pynetlab.networking import NetworkSimulator
from pynetlab.models import Topology
from pynetlab.commands import CommandProcessor
from pynetlab.firewall import configure_firewall,session_lines
from pynetlab.acl import configure_acls,extended_rule
from pynetlab.education import matches

class FirewallTests(unittest.TestCase):
    def lab(self,num=55):
        t=load_topology(next((Path(__file__).resolve().parents[1]/"examples").glob(str(num)+"_*.json")))
        return t,NetworkSimulator(t)
    def test_inside_tcp_and_close(self):
        t,s=self.lab()
        self.assertTrue(s.tcp_connect("a","192.168.30.2",8080).success)
        self.assertEqual(next(iter(s.firewall_sessions["r"].values())).phase,"ESTABLISHED")
        self.assertTrue(s.tcp_send("a",1,"Hello").success)
        self.assertTrue(s.tcp_send("s",1,"Reply").success)
        self.assertTrue(s.tcp_close("a",1).success)
        self.assertFalse(s.firewall_sessions["r"])
    def test_server_initiated_close(self):
        t,s=self.lab()
        self.assertTrue(s.tcp_connect("a","192.168.30.2",8080).success)
        self.assertTrue(s.tcp_close("s",1).success)
        self.assertFalse(s.firewall_sessions["r"])
    def test_unsolicited_tcp(self):
        t,s=self.lab()
        t.get_device("a").tcp_listeners=[8080]
        self.assertFalse(s.tcp_connect("s","192.168.10.10",8080).success)
        self.assertTrue(any(matches(e,"Stateful firewall") and e.kind=="firewall_deny" for e in s.events))
    def test_closed_port_reset(self):
        t,s=self.lab()
        self.assertFalse(s.tcp_connect("a","192.168.30.2",8081).success)
        self.assertFalse(s.firewall_sessions["r"])
    def test_udp_return_and_unsolicited(self):
        t,s=self.lab()
        t.get_device("a").udp_listeners=[9001]
        self.assertTrue(s.udp_send("a","192.168.30.2",9000,"hello",9001).success)
        self.assertTrue(s.udp_send("s","192.168.10.10",9001,"reply",9000).success)
        self.assertFalse(s.udp_send("s","192.168.10.10",9001,"other",9002).success)
    def test_dns(self):
        t,s=self.lab()
        self.assertTrue(s.dns_lookup("a","web.campus.test")[0].success)
    def test_icmp(self):
        t,s=self.lab()
        self.assertTrue(s.ping("a","192.168.30.2",1).success)
        self.assertFalse(s.firewall_sessions["r"])
        self.assertFalse(s.ping("s","192.168.10.10",1).success)
    def test_inside_policy(self):
        t,s=self.lab(56)
        self.assertTrue(s.tcp_connect("a","192.168.30.2",8080).success)
        self.assertFalse(s.udp_send("a","192.168.30.2",9000,"blocked").success)
        self.assertFalse(s.ping("a","192.168.30.2",1).success)
    def test_acl_remains_authoritative(self):
        t,s=self.lab()
        router=t.get_device("r")
        configure_acls(router,{100:[extended_rule("deny","ip")]},{"r-p1":{"in":100}})
        self.assertFalse(s.tcp_connect("a","192.168.30.2",8080).success)
        self.assertTrue(any(e.kind=="acl_deny" for e in s.events))
    def test_outbound_denial_no_state(self):
        t,s=self.lab()
        router=t.get_device("r")
        configure_acls(router,{100:[extended_rule("deny","ip")]},{"r-p1":{"out":100}})
        self.assertFalse(s.tcp_connect("a","192.168.30.2",8080).success)
        self.assertFalse(s.firewall_sessions["r"])
    def test_clear_and_expire(self):
        t,s=self.lab()
        self.assertTrue(s.tcp_connect("a","192.168.30.2",8080).success)
        s.firewall_tick+=129
        self.assertFalse(s.tcp_send("s",1,"expired").success)
        self.assertGreater(s.firewall_stats["r"]["expired"],0)
        p=CommandProcessor(s)
        p.execute("r","clear firewall sessions")
        self.assertFalse(s.firewall_sessions.get("r",{}))
    def test_persistence_and_validation(self):
        t,s=self.lab(56)
        self.assertTrue(s.tcp_connect("a","192.168.30.2",8080).success)
        loaded=Topology.from_dict(json.loads(json.dumps(t.to_dict())))
        router=loaded.get_device("r")
        self.assertTrue(router.firewall_enabled)
        self.assertEqual(router.firewall_policy,100)
        self.assertFalse(NetworkSimulator(loaded).firewall_sessions)
        with self.assertRaises(ValueError): configure_firewall(router,True,[],100)
        with self.assertRaises(ValueError): configure_firewall(router,True,["missing"],100)
    def test_console(self):
        t,s=self.lab()
        p=CommandProcessor(s)
        p.execute("r","firewall disable")
        self.assertFalse(t.get_device("r").firewall_enabled)
        p.execute("r","firewall enable")
        self.assertTrue(t.get_device("r").firewall_enabled)
        self.assertTrue(s.tcp_connect("a","192.168.30.2",8080).success)
        self.assertIn("ESTABLISHED",p.execute("r","show firewall sessions")[0][0])
        p.execute("r","clear firewall counters")
        self.assertFalse(s.firewall_stats.get("r",{}))
    def test_inside_to_inside(self):
        t,s=self.lab()
        self.assertTrue(s.ping("a","192.168.20.10",1).success)
        self.assertFalse(s.firewall_sessions["r"])
