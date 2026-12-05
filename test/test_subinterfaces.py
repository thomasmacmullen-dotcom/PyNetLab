import unittest
from pathlib import Path
from pynetlab.models import Topology
from pynetlab.storage import load_topology
from pynetlab.networking import NetworkSimulator
from pynetlab.commands import CommandProcessor
from pynetlab.subinterfaces import configure_subinterface,remove_subinterface
from pynetlab.vlans import set_trunk

EXAMPLES=Path(__file__).resolve().parents[1]/"examples"

class SubinterfaceTests(unittest.TestCase):
    def setUp(self):
        self.t=load_topology(EXAMPLES/"16_router_on_a_stick.json")
        self.a,self.b,self.r,self.s=[next(d for d in self.t.devices if d.name==name) for name in ("PC 1","PC 2","Router 1","Switch 1")]
        self.sim=NetworkSimulator(self.t)
    def test_routing_and_tags(self):
        result=self.sim.ping(self.a.id,self.b.ip_address,1)
        self.assertTrue(result.success,result.lines)
        self.assertTrue(any("TTL=127" in line for line in result.lines))
        tx=[e for e in result.events if e.kind=="transmit" and e.frame.payload=="ICMP Echo Request"]
        self.assertEqual([e.frame.vlan_tag for e in tx],[None,10,20,None])
        self.assertEqual([e.frame.ttl for e in tx],[128,128,127,127])
        self.assertTrue(all(e.frame.source_ip==self.a.ip_address and e.frame.destination_ip==self.b.ip_address for e in tx))
    def test_arp_and_connected_routes(self):
        self.assertTrue(self.sim.ping(self.a.id,self.b.ip_address,1).success)
        self.assertEqual(set(self.sim.router_arp),{"r-sub10","r-sub20"})
        self.assertEqual({str(net) for net,p in self.sim.connected_routes(self.r)},{"192.168.10.0/24","192.168.20.0/24"})
    def test_disabled_parent(self):
        self.r.interfaces[0].enabled=False
        self.assertFalse(self.sim.connected_routes(self.r))
        self.assertFalse(self.sim.ping(self.a.id,self.b.ip_address,1).success)
    def test_native(self):
        configure_subinterface(self.r,"eth0",10,"192.168.10.1","255.255.255.0",True)
        set_trunk(self.s,"port24",native=10)
        result=self.sim.ping(self.a.id,self.b.ip_address,1)
        self.assertTrue(result.success,result.lines)
        tx=[e for e in result.events if e.kind=="transmit" and e.frame.payload=="ICMP Echo Request"]
        self.assertEqual([e.frame.vlan_tag for e in tx],[None,None,20,None])
    def test_no_logical_cable_endpoint(self):
        self.assertFalse(any(p.parent_id for p in self.t.available_interfaces(self.r.id)))
    def test_persistence(self):
        t=Topology.from_dict(self.t.to_dict())
        self.assertEqual(t.to_dict(),self.t.to_dict())
        self.assertTrue(NetworkSimulator(t).ping(self.a.id,self.b.ip_address,1).success)
    def test_console(self):
        c=CommandProcessor(self.sim)
        for cmd in ("interface eth0.30","encapsulation dot1q 30","ip address 192.168.30.1 255.255.255.0","exit"):
            self.assertFalse(any("error" in x.lower() for x in c.execute(self.r.id,cmd)[0]))
        self.assertTrue(any("eth0.30" in x for x in c.execute(self.r.id,"show ip route")[0]))
        c.execute(self.r.id,"no interface eth0.30")
        self.assertFalse(any(p.name=="eth0.30" for p in self.r.interfaces))
    def test_validation(self):
        with self.assertRaises(ValueError):
            configure_subinterface(self.r,"eth0",30,"192.168.10.1","255.255.255.0")
        configure_subinterface(self.r,"eth0",10,"192.168.10.1","255.255.255.0",True)
        with self.assertRaises(ValueError):
            configure_subinterface(self.r,"eth0",20,"192.168.20.1","255.255.255.0",True)
    def test_static_route_through_subinterface(self):
        self.t.add_static_route(self.r.id,"10.5.0.0/16","192.168.10.2","r-sub10")
        self.assertEqual(self.sim.lookup_route(self.r,"10.5.2.1")[1].id,"r-sub10")
        with self.assertRaises(ValueError):
            remove_subinterface(self.r,"eth0.10")
    def test_traceroute(self):
        result=self.sim.trace_route(self.a.id,self.b.ip_address)
        self.assertTrue(result.success,result.lines)
        self.assertTrue(any("192.168.10.1" in line for line in result.lines))
