import unittest
from pynetlab.models import Topology
from pynetlab.networking import NetworkSimulator

class RoutingTests(unittest.TestCase):
    def setUp(self):
        self.t = Topology()
        self.a,self.b,self.s,self.u,self.r = [self.t.add_device(k) for k in ("pc","pc","switch","switch","router")]
        self.t.update_device(self.b.id,ip_address="192.168.2.10",default_gateway="192.168.2.1")
        self.t.update_interface(self.r.id,self.r.interfaces[1].id,"192.168.2.1","255.255.255.0",True)
        self.t.connect(self.a.id,self.s.id)
        self.t.connect(self.s.id,self.r.id,target_interface_id=self.r.interfaces[0].id)
        self.t.connect(self.r.id,self.u.id,source_interface_id=self.r.interfaces[1].id)
        self.t.connect(self.u.id,self.b.id)
        self.sim = NetworkSimulator(self.t)

    def test_routed_ping_and_headers(self):
        result = self.sim.ping(self.a.id,self.b.ip_address,1)
        self.assertTrue(result.success,result.lines)
        self.assertIn("TTL=127",result.lines[1])
        tx = [e.frame for e in result.events if e.kind=="transmit" and e.frame.payload=="ICMP Echo Request"]
        self.assertEqual({(f.source_ip,f.destination_ip) for f in tx},{(self.a.ip_address,self.b.ip_address)})
        self.assertEqual({f.ttl for f in tx},{127,128})
        self.assertEqual(tx[0].destination_mac,self.r.interfaces[0].mac_address)
        self.assertEqual(tx[-1].source_mac,self.r.interfaces[1].mac_address)
        self.assertIn(self.b.ip_address,self.sim.router_arp[self.r.interfaces[1].id])

    def test_missing_return_gateway(self):
        self.b.default_gateway = ""
        self.assertFalse(self.sim.ping(self.a.id,self.b.ip_address,1).success)

    def test_disabled_router_interface(self):
        self.r.interfaces[1].enabled = False
        self.assertFalse(self.sim.ping(self.a.id,self.b.ip_address,1).success)

    def test_gateway_not_on_link(self):
        self.a.default_gateway = "192.168.2.1"
        self.assertFalse(self.sim.ping(self.a.id,self.b.ip_address,1).success)

    def test_warm_router_arp_cache(self):
        self.assertTrue(self.sim.ping(self.a.id,self.b.ip_address,1).success)
        result = self.sim.ping(self.a.id,self.b.ip_address,1)
        self.assertTrue(result.success)
        self.assertFalse(any(e.frame and e.frame.payload.startswith("ARP") for e in result.events))
