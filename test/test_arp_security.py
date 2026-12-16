import unittest
from pathlib import Path
from pynetlab.storage import load_topology
from pynetlab.models import Topology
from pynetlab.networking import NetworkSimulator
from pynetlab.commands import CommandProcessor
from pynetlab.arp_security import configure_arp_security, bindings, runtime
from pynetlab.education import matches
from pynetlab.vlans import change_vlan, assign_port

class ArpSecurityTests(unittest.TestCase):
    def lab(self, number=62):
        path=next((Path(__file__).resolve().parents[1]/"examples").glob(f"{number}_*.json"))
        topology=load_topology(path)
        return topology, NetworkSimulator(topology), topology.get_device("sw")

    def test_trusted_dhcp_and_inspection(self):
        t,s,sw=self.lab()
        self.assertTrue(s.dhcp_renew("a").success)
        self.assertTrue(s.dhcp_renew("b").success)
        a,b=t.get_device("a"),t.get_device("b")
        self.assertEqual(bindings(s,sw)[(1,a.ip_address)],(s.mac_for(a),"sw-p0","DHCP"))
        self.assertTrue(s.ping("a",b.ip_address,1).success)
        self.assertTrue(any(matches(e,"ARP security") for e in s.events))

    def test_untrusted_server_blocked(self):
        t,s,sw=self.lab()
        p=CommandProcessor(s)
        p.execute("sw","arp-trust port3 off")
        self.assertFalse(s.dhcp_renew("a").success)
        self.assertGreater(runtime(s,sw)["dhcp_drops"],0)
        self.assertFalse(bindings(s,sw))
        self.assertTrue(any(matches(e,"Warnings / errors") and e.kind=="dhcp_snooping_drop" for e in s.events))
        p.execute("sw","arp-trust port3 on")
        self.assertTrue(s.dhcp_renew("a").success)

    def test_release_removes_binding(self):
        t,s,sw=self.lab()
        self.assertTrue(s.dhcp_renew("a").success)
        self.assertTrue(bindings(s,sw))
        self.assertTrue(s.dhcp_release("a").success)
        self.assertFalse(bindings(s,sw))

    def test_wrong_claim_rejected(self):
        t,s,sw=self.lab(63)
        self.assertTrue(s.ping("a","192.168.1.2",1).success)
        original=s.arp_cache["a"]["192.168.1.2"]
        self.assertFalse(s.arp_demo_claim("b","192.168.1.2","192.168.1.10").success)
        self.assertEqual(s.arp_cache["a"]["192.168.1.2"],original)
        self.assertEqual(runtime(s,sw)["arp_drops"],1)
        self.assertTrue(s.ping("a","192.168.1.2",1).success)

    def test_unprotected_demo(self):
        t,s,sw=self.lab(63)
        p=CommandProcessor(s)
        p.execute("sw","arp-inspection vlan 1 disable")
        self.assertTrue(s.ping("a","192.168.1.2",1).success)
        lines,trace=p.execute("b","arp demo-claim 192.168.1.2 192.168.1.10")
        self.assertIn("cache updated",lines[0])
        self.assertEqual(s.arp_cache["a"]["192.168.1.2"],s.mac_for(t.get_device("b")))
        self.assertFalse(s.ping("a","192.168.1.2",1).success)
        p.execute("a","arp -d")
        self.assertTrue(s.ping("a","192.168.1.2",1).success)

    def test_static_binding_required(self):
        t,s,sw=self.lab(63)
        p=CommandProcessor(s)
        p.execute("sw","no arp-binding 1 192.168.1.10")
        self.assertFalse(s.ping("a","192.168.1.2",1).success)
        p.execute("sw","arp-binding 1 192.168.1.10 02:07:15:00:01:00 port1")
        self.assertTrue(s.ping("a","192.168.1.2",1).success)

    def test_persistence(self):
        t,s,sw=self.lab(62)
        self.assertTrue(s.dhcp_renew("a").success)
        copy=Topology.from_dict(t.to_dict())
        new=NetworkSimulator(copy)
        self.assertEqual(copy.get_device("sw").arp_security,sw.arp_security)
        self.assertFalse(bindings(new,copy.get_device("sw")))

    def test_vlan_move_rejected_for_static_binding(self):
        t,s,sw=self.lab(63)
        change_vlan(sw,10,"Other")
        with self.assertRaises(ValueError):
            assign_port(sw,"port1",10)

    def test_binding_validation(self):
        t,s,sw=self.lab(63)
        before=sw.arp_security
        with self.assertRaises(ValueError):
            configure_arp_security(sw,dict(inspection=[1],static=[dict(vlan=1,ip="bad",mac="02:00:00:00:00:01",port="sw-p0")]))
        self.assertEqual(sw.arp_security,before)

    def test_counter_clear(self):
        t,s,sw=self.lab(63)
        s.arp_demo_claim("b","192.168.1.2","192.168.1.10")
        p=CommandProcessor(s)
        self.assertIn("ARP drops: 1",str(p.execute("sw","show arp-security")[0]))
        p.execute("sw","clear arp-security counters")
        self.assertIn("ARP drops: 0",str(p.execute("sw","show arp-security")[0]))

    def test_relay_ack_binding(self):
        t,s,sw=self.lab(27)
        configure_arp_security(sw,dict(snooping=[1],inspection=[1],trusted=["sw-p23"]))
        self.assertTrue(s.dhcp_renew("a").success)
        self.assertEqual(bindings(s,sw)[(1,t.get_device("a").ip_address)][1],"sw-p0")
        self.assertTrue(s.ping("a","192.168.30.2",1).success)

    def test_policy_is_vlan_scoped(self):
        t,s,sw=self.lab(63)
        change_vlan(sw,10,"Protected")
        configure_arp_security(sw,dict(inspection=[10]))
        self.assertTrue(s.ping("a","192.168.1.2",1).success)
        self.assertTrue(s.arp_demo_claim("b","192.168.1.2","192.168.1.10").success)
        self.assertFalse(any(e.kind.startswith("arp_inspection") for e in s.events))
