import unittest
from pynetlab.models import Topology
from pynetlab.networking import NetworkSimulator
from pynetlab.commands import CommandProcessor
from pynetlab.vlans import change_vlan,assign_port,delete_vlan

class VlanTests(unittest.TestCase):
    def setUp(self):
        self.t=Topology()
        self.pcs=[self.t.add_device("pc") for _ in range(4)]
        self.s=self.t.add_device("switch")
        for i,p in enumerate(self.pcs):
            self.t.connect(p.id,self.s.id,target_interface_id=self.s.interfaces[i].id)
        change_vlan(self.s,10,"Faculty")
        change_vlan(self.s,20,"Students")
        for i,vid in enumerate((10,10,20,20),1):
            assign_port(self.s,f"port{i}",vid)
        self.sim=NetworkSimulator(self.t)

    def test_isolation_and_broadcast(self):
        a,b,c,d=self.pcs
        result=self.sim.ping(a.id,b.ip_address,1)
        self.assertTrue(result.success,result.lines)
        self.assertFalse(any(e.kind=="transmit" and e.target_id in (c.id,d.id) for e in result.events))
        self.assertFalse(self.sim.ping(a.id,c.ip_address,1).success)
        self.assertTrue(self.sim.ping(c.id,d.ip_address,1).success)

    def test_tables(self):
        a,b,c,d=self.pcs
        self.sim.ping(a.id,b.ip_address,1)
        self.sim.ping(c.id,d.ip_address,1)
        tables=self.sim.vlan_mac_tables[self.s.id]
        self.assertEqual(set(tables[10]),{self.sim.mac_for(a),self.sim.mac_for(b)})
        self.assertEqual(set(tables[20]),{self.sim.mac_for(c),self.sim.mac_for(d)})

    def test_roundtrip(self):
        t=Topology.from_dict(self.t.to_dict())
        self.assertEqual(t.to_dict(),self.t.to_dict())
        self.assertFalse(NetworkSimulator(t).ping(self.pcs[0].id,self.pcs[2].ip_address,1).success)

    def test_v2_migration(self):
        data=self.t.to_dict()
        data["format_version"]=2
        for d in data["devices"]:
            d.pop("vlans")
            d.pop("access_vlans")
        t=Topology.from_dict(data)
        self.assertTrue(NetworkSimulator(t).ping(self.pcs[0].id,self.pcs[2].ip_address,1).success)

    def test_validation(self):
        for vid in (0,4095,True):
            with self.assertRaises(ValueError):
                change_vlan(self.s,vid,"Bad")
        with self.assertRaises(ValueError):
            assign_port(self.s,"port1",99)
        with self.assertRaises(ValueError):
            delete_vlan(self.s,10)
        with self.assertRaises(ValueError):
            delete_vlan(self.s,1)

    def test_console_reassignment_clears_cache(self):
        a,b,c,d=self.pcs
        self.sim.ping(a.id,b.ip_address,1)
        proc=CommandProcessor(self.sim)
        self.assertIn("updated",proc.execute(self.s.id,"switchport port2 access vlan 20")[0][0])
        self.assertFalse(self.sim.arp_cache)
        self.assertFalse(self.sim.ping(a.id,b.ip_address,1).success)
        self.assertTrue(self.sim.ping(b.id,c.ip_address,1).success)

    def test_access_link_classifies_locally(self):
        t=Topology()
        a,b=[t.add_device("pc") for _ in range(2)]
        s,u=[t.add_device("switch") for _ in range(2)]
        t.connect(a.id,s.id)
        t.connect(s.id,u.id)
        t.connect(u.id,b.id)
        change_vlan(s,10,"A")
        change_vlan(u,20,"B")
        for name in ("port1","port2"):
            assign_port(s,name,10)
            assign_port(u,name,20)
        self.assertTrue(NetworkSimulator(t).ping(a.id,b.ip_address,1).success)
        assign_port(u,"port2",1)
        self.assertFalse(NetworkSimulator(t).ping(a.id,b.ip_address,1).success)
