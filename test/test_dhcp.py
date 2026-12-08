import unittest
from pathlib import Path
from pynetlab.models import Topology
from pynetlab.networking import NetworkSimulator
from pynetlab.services import configure_client,configure_services
from pynetlab.dhcp import configure_pools
from pynetlab.storage import load_topology

class DHCPTests(unittest.TestCase):
    def setUp(self):
        self.t=Topology()
        self.a=self.t.add_device("pc")
        self.b=self.t.add_device("pc")
        self.s=self.t.add_device("server")
        self.sw=self.t.add_device("switch")
        for d in (self.a,self.b,self.s): self.t.connect(d.id,self.sw.id)
        for d in (self.a,self.b): configure_client(d,"dhcp","")
        configure_services(self.s,{"dhcp":True})
        self.pool=dict(name="LAN",network="192.168.1.0/24",start="192.168.1.100",end="192.168.1.101",gateway="192.168.1.1",dns=self.s.ip_address)
        configure_pools(self.s,[self.pool])
        self.sim=NetworkSimulator(self.t)
    def test_dora(self):
        result=self.sim.dhcp_renew(self.a.id)
        self.assertTrue(result.success,result.lines)
        self.assertEqual(self.a.ip_address,"192.168.1.100")
        self.assertEqual([e.frame.payload for e in result.events if e.kind=="dhcp"],["DHCP Discover","DHCP Offer","DHCP Request","DHCP ACK"])
        self.assertTrue(self.sim.ping(self.a.id,self.s.ip_address,1).success)
    def test_exhaustion_release(self):
        configure_pools(self.s,[{**self.pool,"end":"192.168.1.100"}])
        self.assertTrue(self.sim.dhcp_renew(self.a.id).success)
        self.assertFalse(self.sim.dhcp_renew(self.b.id).success)
        self.assertTrue(self.sim.dhcp_release(self.a.id).success)
        self.assertEqual(self.a.ip_address,"")
        self.assertTrue(self.sim.dhcp_renew(self.b.id).success)
    def test_reservation(self):
        configure_pools(self.s,[{**self.pool,"reservations":{self.a.interfaces[0].mac_address:"192.168.1.101"}}])
        self.assertTrue(self.sim.dhcp_renew(self.a.id).success)
        self.assertEqual(self.a.ip_address,"192.168.1.101")
    def test_exclusion(self):
        configure_pools(self.s,[{**self.pool,"exclusions":[["192.168.1.100","192.168.1.100"]]}])
        self.assertTrue(self.sim.dhcp_renew(self.a.id).success)
        self.assertEqual(self.a.ip_address,"192.168.1.101")
    def test_renew_retains_address(self):
        self.assertTrue(self.sim.dhcp_renew(self.a.id).success)
        self.assertTrue(self.sim.dhcp_renew(self.a.id).success)
        self.assertEqual(len(self.sim.dhcp_leases),1)
        self.assertEqual(self.a.ip_address,"192.168.1.100")
    def test_persistence(self):
        self.assertTrue(self.sim.dhcp_renew(self.a.id).success)
        t=Topology.from_dict(self.t.to_dict())
        self.assertEqual(t.get_device(self.a.id).ip_address,"")
        self.assertEqual(t.get_device(self.a.id).address_mode,"dhcp")
        self.assertEqual(t.get_device(self.s.id).dhcp_pools,self.s.dhcp_pools)
        self.assertEqual(self.a.ip_address,"192.168.1.100")
    def test_vlan_isolation(self):
        self.sw.vlans={1:"Default",10:"Clients",20:"Servers"}
        self.sw.access_vlans={self.t.cables[0].target_interface_id:10,self.t.cables[2].target_interface_id:20}
        self.assertFalse(self.sim.dhcp_renew(self.a.id).success)
    def test_invalid_pool(self):
        with self.assertRaises(ValueError): configure_pools(self.s,[{**self.pool,"end":"192.168.2.1"}])
    def test_examples(self):
        for path in sorted((Path(__file__).resolve().parents[1]/"examples").glob("2[1-6]_*.json")):
            with self.subTest(path=path.name):
                t=load_topology(path)
                sim=NetworkSimulator(t)
                a=next(d for d in t.devices if d.name=="PC 1")
                self.assertEqual(sim.dhcp_renew(a.id).success,not path.name.startswith("26"))
                if path.name.startswith("23"):
                    b=next(d for d in t.devices if d.name=="PC 2")
                    self.assertFalse(sim.dhcp_renew(b.id).success)
