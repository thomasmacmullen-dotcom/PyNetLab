import unittest
from pynetlab.models import Topology
from pynetlab.networking import NetworkSimulator
from pynetlab.commands import CommandProcessor

class StaticRoutingTests(unittest.TestCase):
    def setUp(self):
        t = self.t = Topology()
        self.a,self.b,self.r,self.s = [t.add_device(k) for k in ("pc","pc","router","router")]
        t.update_device(self.b.id,ip_address="192.168.2.10",default_gateway="192.168.2.1")
        for router,index,ip,mask in [(self.r,0,"192.168.1.1","24"),(self.r,1,"10.0.0.1","30"),(self.s,0,"192.168.2.1","24"),(self.s,1,"10.0.0.2","30")]:
            t.update_interface(router.id,router.interfaces[index].id,ip,mask,True)
        t.connect(self.a.id,self.r.id,target_interface_id=self.r.interfaces[0].id)
        t.connect(self.r.id,self.s.id,self.r.interfaces[1].id,self.s.interfaces[1].id)
        t.connect(self.s.id,self.b.id,source_interface_id=self.s.interfaces[0].id)
        t.add_static_route(self.r.id,"192.168.2.0/24","10.0.0.2",self.r.interfaces[1].id)
        t.add_static_route(self.s.id,"192.168.1.0/24","10.0.0.1",self.s.interfaces[1].id)
        self.sim = NetworkSimulator(t)

    def test_two_hops(self):
        result = self.sim.ping(self.a.id,self.b.ip_address,1)
        self.assertTrue(result.success,result.lines)
        self.assertIn("TTL=126",result.lines[1])
        self.assertEqual(len([e for e in result.events if e.kind=="route"]),4)

    def test_return_route_missing(self):
        self.s.static_routes.clear()
        self.assertFalse(self.sim.ping(self.a.id,self.b.ip_address,1).success)

    def test_longest_prefix_and_default(self):
        self.t.add_static_route(self.r.id,"0.0.0.0/0","10.0.0.2",self.r.interfaces[1].id)
        self.t.add_static_route(self.r.id,"192.168.2.10/32","10.0.0.2",self.r.interfaces[1].id,99)
        self.assertEqual(str(self.sim.lookup_route(self.r,"192.168.2.10")[0]),"192.168.2.10/32")
        self.assertEqual(str(self.sim.lookup_route(self.r,"8.8.8.8")[0]),"0.0.0.0/0")

    def test_persistence(self):
        t = Topology.from_dict(self.t.to_dict())
        self.assertEqual(t.to_dict(), self.t.to_dict())
        self.assertTrue(NetworkSimulator(t).ping(self.a.id,self.b.ip_address,1).success)

    def test_invalid_next_hop(self):
        with self.assertRaises(ValueError):
            self.t.add_static_route(self.r.id,"172.16.0.0/16","192.168.5.1",self.r.interfaces[1].id)

    def test_console(self):
        c = CommandProcessor(self.sim)
        self.assertIn("Static route added",c.execute(self.r.id,"ip route 0.0.0.0/0 10.0.0.2 eth1")[0][0])
        self.assertTrue(any("S*" in line for line in c.execute(self.r.id,"show ip route")[0]))
        self.assertIn("removed",c.execute(self.r.id,"no ip route 0.0.0.0/0 10.0.0.2 eth1")[0][0])

    def test_ttl_loop(self):
        self.s.static_routes.clear()
        self.t.add_static_route(self.s.id,"192.168.2.10/32","10.0.0.1",self.s.interfaces[1].id)
        result=self.sim.ping(self.a.id,self.b.ip_address,1)
        self.assertFalse(result.success)
        self.assertTrue(any("TTL expired" in line for line in result.lines))
