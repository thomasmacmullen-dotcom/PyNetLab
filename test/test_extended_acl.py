import unittest,json
from pathlib import Path
from pynetlab.storage import load_topology
from pynetlab.models import Topology
from pynetlab.networking import NetworkSimulator
from pynetlab.commands import CommandProcessor
from pynetlab.acl import extended_rule,rule,evaluate,parse_extended,configure_acls,port_matches
from pynetlab.education import matches

class ExtendedACLTests(unittest.TestCase):
    def lab(self,num=52):
        t=load_topology(next((Path(__file__).resolve().parents[1]/"examples").glob(str(num)+"_*.json")))
        return t,NetworkSimulator(t)
    def test_destination(self):
        r=extended_rule("permit","ip",destination="192.168.30.0",destination_wildcard="0.0.0.255")
        self.assertEqual(evaluate([r],"192.168.10.10","192.168.30.2","icmp"),(True,1))
        self.assertEqual(evaluate([r],"192.168.10.10","192.168.20.2","icmp"),(False,0))
    def test_protocol_and_order(self):
        rows=[extended_rule("deny","icmp"),extended_rule("permit","ip")]
        self.assertEqual(evaluate(rows,"10.0.0.1","10.0.0.2","icmp"),(False,1))
        self.assertEqual(evaluate(rows,"10.0.0.1","10.0.0.2","tcp",1234,80),(True,2))
    def test_port_operators(self):
        for op,ports,yes,no in [("eq",[80],80,81),("neq",[80],81,80),("gt",[80],81,80),("lt",[80],79,80),("range",[80,90],90,91)]:
            with self.subTest(op=op):
                c={"op":op,"ports":ports}
                self.assertTrue(port_matches(yes,c))
                self.assertFalse(port_matches(no,c))
                self.assertFalse(port_matches(None,c))
    def test_source_and_destination_ports(self):
        r=parse_extended("permit","tcp any gt 1023 host 192.168.30.2 range 8080 8081".split())
        self.assertEqual(evaluate([r],"10.0.0.1","192.168.30.2","tcp",49152,8081),(True,1))
        self.assertEqual(evaluate([r],"10.0.0.1","192.168.30.2","tcp",80,8081),(False,0))
        self.assertEqual(evaluate([r],"10.0.0.1","192.168.30.2","udp",49152,8081),(False,0))
    def test_validation(self):
        for text in ["icmp any eq 1 any","tcp any any range 90 80","tcp any any eq 65536","tcp any any eq","ip any any trailing","igmp any any"]:
            with self.subTest(text=text),self.assertRaises(ValueError):
                parse_extended("permit",text.split())
        t,s=self.lab()
        with self.assertRaises(ValueError):
            configure_acls(t.get_device("r"),{10:[extended_rule("permit","ip")]},{})
    def test_console_and_persistence(self):
        t,s=self.lab()
        p=CommandProcessor(s)
        p.execute("r","no ip access-group 100 in eth0.10")
        p.execute("r","no access-list 100")
        p.execute("r","access-list 101 permit tcp any host 192.168.30.2 eq 8080")
        p.execute("r","ip access-group 101 in eth0.10")
        router=t.get_device("r")
        self.assertEqual(router.acl_bindings["r-sub10"]["in"],101)
        self.assertIn("Extended ACL 101",p.execute("r","show access-lists")[0])
        copy=Topology.from_dict(json.loads(json.dumps(t.to_dict())))
        self.assertEqual(copy.get_device("r").access_lists,router.access_lists)
    def test_tcp_permitted_data(self):
        t,s=self.lab()
        self.assertTrue(s.tcp_connect("a","192.168.30.2",8080).success)
        self.assertTrue(s.tcp_send("a",1,"Hello").success)
        self.assertTrue(s.tcp_close("a",1).success)
        self.assertGreater(s.acl_hits[("r",100,1)],1)
    def test_tcp_wrong_port_denied(self):
        t,s=self.lab()
        t.get_device("s").tcp_listeners.append(8081)
        self.assertFalse(s.tcp_connect("a","192.168.30.2",8081).success)
        self.assertTrue(any(matches(e,"ACL denials") and ":8081" in e.message for e in s.events))
    def test_udp_dns(self):
        t,s=self.lab(53)
        self.assertTrue(s.dns_lookup("a","web.campus.test")[0].success)
        self.assertFalse(s.udp_send("a","192.168.30.2",9000,"hello").success)
        self.assertFalse(s.tcp_connect("a","192.168.30.2",8080).success)
    def test_icmp_denied_tcp_allowed(self):
        t,s=self.lab(54)
        self.assertFalse(s.ping("a","192.168.30.2",1).success)
        self.assertTrue(s.tcp_connect("a","192.168.30.2",8080).success)
    def test_outbound_port_enforcement(self):
        t,s=self.lab(52)
        router=t.get_device("r")
        configure_acls(router,router.access_lists,{"r-p1":{"out":100}})
        self.assertTrue(s.tcp_connect("a","192.168.30.2",8080).success)
        self.assertFalse(s.udp_send("a","192.168.30.2",9000,"hello").success)
        self.assertTrue(any(e.kind=="acl_deny" and "out" in e.message for e in s.events))
    def test_extended_destination_lab(self):
        t,s=self.lab(51)
        self.assertFalse(s.ping("a","192.168.30.2",1).success)
        self.assertTrue(s.ping("a","192.168.20.10",1).success)
        self.assertTrue(s.ping("b","192.168.30.2",1).success)
    def test_stateless_reverse_path(self):
        t,s=self.lab()
        router=t.get_device("r")
        configure_acls(router,{100:[extended_rule("permit","tcp",destination="192.168.30.2",destination_port={"op":"eq","ports":[8080]})]},{"r-p1":{"out":100,"in":100}})
        self.assertFalse(s.tcp_connect("a","192.168.30.2",8080).success)
        self.assertGreater(s.acl_hits[("r",100,0)],0)
    def test_invalid_command_is_atomic(self):
        t,s=self.lab()
        router=t.get_device("r")
        old=json.dumps(router.access_lists,sort_keys=True)
        p=CommandProcessor(s)
        self.assertIn("error",p.execute("r","access-list 100 permit icmp any any eq 80")[0][0].lower())
        self.assertEqual(json.dumps(router.access_lists,sort_keys=True),old)
