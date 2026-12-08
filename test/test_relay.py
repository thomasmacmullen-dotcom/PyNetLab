import unittest
from pathlib import Path
from pynetlab.storage import load_topology
from pynetlab.models import Topology
from pynetlab.networking import NetworkSimulator
from pynetlab.commands import CommandProcessor
from pynetlab.relay import configure_helpers

class RelayTests(unittest.TestCase):
    def load(self,campus=False):
        t=load_topology(Path(__file__).resolve().parents[1]/"examples"/("28_dhcp_campus.json" if campus else "27_dhcp_relay.json"))
        return t,NetworkSimulator(t)
    def test_physical_relay(self):
        t,sim=self.load()
        result=sim.dhcp_renew("a")
        self.assertTrue(result.success,result.lines)
        self.assertEqual(t.get_device("a").ip_address,"192.168.10.100")
        frames=[e.frame for e in result.events if e.kind=="transmit" and e.frame and e.frame.udp and e.frame.udp.source_port==67 and e.frame.udp.destination_port==67]
        self.assertTrue(frames)
        self.assertTrue(all(dict(x.udp.data)["giaddr"]=="192.168.10.1" for x in frames))
        self.assertTrue(sim.ping("a","192.168.30.2",1).success)
    def test_campus_scopes(self):
        t,sim=self.load(True)
        for cid,ip in (("a","192.168.10.100"),("b","192.168.20.100")):
            result=sim.dhcp_renew(cid)
            self.assertTrue(result.success,result.lines)
            self.assertEqual(t.get_device(cid).ip_address,ip)
            self.assertTrue(any(e.frame and e.frame.udp and e.frame.vlan_tag in (10,20) for e in result.events))
    def test_missing_helper(self):
        t,sim=self.load()
        t.get_device("r").dhcp_helpers.clear()
        self.assertFalse(sim.dhcp_renew("a").success)
        self.assertEqual(t.get_device("a").ip_address,"")
    def test_missing_return_route(self):
        t,sim=self.load()
        t.get_device("s").default_gateway=""
        self.assertFalse(sim.dhcp_renew("a").success)
    def test_wrong_scope(self):
        t,sim=self.load()
        t.get_device("s").dhcp_pools.clear()
        self.assertFalse(sim.dhcp_renew("a").success)
    def test_disabled_link(self):
        t,sim=self.load()
        t.cables[-1].enabled=False
        self.assertFalse(sim.dhcp_renew("a").success)
    def test_release(self):
        t,sim=self.load()
        self.assertTrue(sim.dhcp_renew("a").success)
        result=sim.dhcp_release("a")
        self.assertTrue(result.success)
        self.assertTrue(any(e.frame and e.frame.payload=="DHCP Release" and e.target_id=="s" for e in result.events))
        self.assertEqual(t.get_device("a").ip_address,"")
    def test_config_persistence_and_console(self):
        t,sim=self.load(True)
        router=t.get_device("r")
        self.assertEqual(Topology.from_dict(t.to_dict()).get_device("r").dhcp_helpers,router.dhcp_helpers)
        c=CommandProcessor(sim)
        c.execute("r","no ip helper-address eth0.10")
        self.assertNotIn("r-sub10",router.dhcp_helpers)
        c.execute("r","ip helper-address eth0.10 192.168.30.2")
        self.assertEqual(router.dhcp_helpers["r-sub10"],"192.168.30.2")
        with self.assertRaises(ValueError): configure_helpers(router,{"unknown":"192.168.30.2"})
