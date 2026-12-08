import unittest
from pathlib import Path
from pynetlab.storage import load_topology
from pynetlab.networking import NetworkSimulator
from pynetlab.commands import CommandProcessor

EXAMPLES=Path(__file__).resolve().parents[1]/"examples"

class DiagnosticsTests(unittest.TestCase):
    def setUp(self):
        self.t=load_topology(EXAMPLES/"04_static_routing.json")
        self.sim=NetworkSimulator(self.t)
        self.a=next(d for d in self.t.devices if d.name=="PC 1")
        self.r=next(d for d in self.t.devices if d.name=="Router 1")

    def test_traceroute_actual_probes(self):
        result=self.sim.trace_route(self.a.id,"192.168.2.10")
        self.assertTrue(result.success,result.lines)
        self.assertTrue(any("192.168.1.1" in x for x in result.lines))
        self.assertTrue(any("10.0.0.2" in x for x in result.lines))
        errors=[e.frame for e in result.events if e.kind=="transmit" and e.frame.payload=="ICMP Time Exceeded"]
        self.assertTrue(errors)
        self.assertTrue(all(f.icmp_code==0 and f.destination_ip==self.a.ip_address for f in errors))
        self.assertEqual({e.frame.ttl for e in result.events if e.kind=="transmit" and e.frame.payload=="ICMP Echo Request" and e.source_id==self.a.id},{1,2,3})

    def test_router_ping(self):
        result=self.sim.ping(self.r.id,"192.168.2.10",1)
        self.assertTrue(result.success,result.lines)

    def test_ping_router_interface(self):
        self.assertTrue(self.sim.ping(self.a.id,"192.168.1.1",1).success)

    def test_ttl_error(self):
        result=self.sim.ping(self.a.id,"192.168.2.10",1,ttl=1)
        self.assertFalse(result.success)
        self.assertTrue(any("TTL expired" in x for x in result.lines))

    def test_unreachable_error(self):
        self.r.static_routes.clear()
        result=self.sim.ping(self.a.id,"192.168.2.10",1)
        self.assertFalse(result.success)
        self.assertTrue(any(e.frame and e.frame.payload=="ICMP Destination Unreachable" and e.frame.icmp_code==0 for e in result.events))

    def test_commands(self):
        c=CommandProcessor(self.sim)
        self.assertTrue(any("0.0.0.0/0" in x for x in c.execute(self.a.id,"route print")[0]))
        self.assertIn("Trace complete.",c.execute(self.a.id,"tracert 192.168.2.10 -h 4")[0])

    def test_examples(self):
        for path in sorted(EXAMPLES.glob("*.json")):
            if int(path.name[:2])>=21:
                continue  # DHCP projects have protocol-specific acceptance tests.
            with self.subTest(path=path.name):
                t=load_topology(path)
                a=next(d for d in t.devices if d.name=="PC 1")
                b=next(d for d in t.devices if d.name=="PC 2")
                result=NetworkSimulator(t).ping(a.id,b.ip_address,1,ttl=8 if path.name.startswith("08") else 128)
                self.assertEqual(result.success,not path.name.startswith(("07","08","09","15","16b")),result.lines)
