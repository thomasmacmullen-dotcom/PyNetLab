import unittest
from pathlib import Path
from pynetlab.storage import load_topology
from pynetlab.models import Topology
from pynetlab.networking import NetworkSimulator
from pynetlab.commands import CommandProcessor
from pynetlab.tcp import configure_tcp,TCPSegment

class TCPTests(unittest.TestCase):
    def load(self,num=36):
        path=next((Path(__file__).resolve().parents[1]/"examples").glob(str(num)+"_*.json"))
        t=load_topology(path)
        return t,NetworkSimulator(t)
    def segments(self,result):
        return [e.frame.tcp for e in result.events if e.kind=="transmit" and e.frame and e.frame.tcp and e.source_id in ("a","s")]
    def test_handshake(self):
        t,sim=self.load()
        result=sim.tcp_connect("a","192.168.1.2",8080)
        self.assertTrue(result.success,result.lines)
        segs=self.segments(result)
        self.assertEqual([s.flags for s in segs],[("SYN",),("SYN","ACK"),("ACK",)])
        self.assertEqual([(s.sequence,s.acknowledgment) for s in segs],[(1000,0),(5000,1001),(1001,5001)])
        self.assertEqual(sim.tcp_connections[1].client_state,"ESTABLISHED")
        self.assertEqual(sim.tcp_connections[1].server_state,"ESTABLISHED")
    def test_refused(self):
        t,sim=self.load(37)
        result=sim.tcp_connect("a","192.168.1.2",8080)
        self.assertFalse(result.success)
        self.assertEqual(self.segments(result)[-1].flags,("RST","ACK"))
        self.assertEqual(sim.tcp_connections[1].client_state,"CLOSED")
    def test_close(self):
        t,sim=self.load(45)
        self.assertTrue(sim.tcp_connect("a","192.168.1.2",8080).success)
        result=sim.tcp_close("a",1)
        self.assertTrue(result.success,result.lines)
        self.assertEqual([s.flags for s in self.segments(result)],[("FIN","ACK"),("ACK",),("FIN","ACK"),("ACK",)])
        self.assertEqual((sim.tcp_connections[1].client_state,sim.tcp_connections[1].server_state),("CLOSED","CLOSED"))
        self.assertTrue(any("TIME-WAIT" in e.message for e in result.events))
    def test_server_initiated_close(self):
        t,sim=self.load()
        self.assertTrue(sim.tcp_connect("a","192.168.1.2",8080).success)
        self.assertTrue(sim.tcp_close("s",1).success)
    def test_multiple_connections(self):
        t,sim=self.load()
        for _ in range(2): self.assertTrue(sim.tcp_connect("a","192.168.1.2",8080).success)
        self.assertNotEqual(sim.tcp_connections[1].client_port,sim.tcp_connections[2].client_port)
    def test_link_failure(self):
        t,sim=self.load()
        t.cables[0].enabled=False
        self.assertFalse(sim.tcp_connect("a","192.168.1.2",8080).success)
        self.assertNotEqual(sim.tcp_connections[1].client_state,"ESTABLISHED")
    def test_routed(self):
        t=load_topology(Path(__file__).resolve().parents[1]/"examples"/"32_campus_network_services.json")
        sim=NetworkSimulator(t)
        self.assertTrue(sim.dhcp_renew("a").success)
        configure_tcp(t.get_device("s"),[8080])
        result=sim.tcp_connect("a","192.168.30.2",8080)
        self.assertTrue(result.success,result.lines)
        self.assertTrue(any(e.frame and e.frame.tcp and e.frame.ttl==127 for e in result.events))
        self.assertTrue(sim.dns_lookup("a","web.campus.test")[0].success)
    def test_persistence(self):
        t,sim=self.load()
        sim.tcp_connect("a","192.168.1.2",8080)
        loaded=Topology.from_dict(t.to_dict())
        self.assertEqual(loaded.get_device("s").tcp_listeners,[8080])
        self.assertEqual(NetworkSimulator(loaded).tcp_connections,{})
    def test_commands(self):
        t,sim=self.load(37)
        c=CommandProcessor(sim)
        c.execute("s","tcp listen 8080")
        self.assertTrue(any("established" in x for x in c.execute("a","tcp connect 192.168.1.2 8080")[0]))
        self.assertTrue(any("ESTABLISHED" in x for x in c.execute("s","show tcp connections")[0]))
        c.execute("s","tcp unlisten 8080")
        self.assertTrue(any("closed." in x for x in c.execute("a","tcp close 1")[0]))
        c.execute("a","tcp clear")
        self.assertEqual(sim.tcp_connections,{})
    def test_validation(self):
        t,sim=self.load()
        for ports in ([0],[True],[65536],[8080,8080]):
            with self.assertRaises(ValueError): configure_tcp(t.get_device("s"),ports)
        with self.assertRaises(ValueError): TCPSegment(1,2,("BAD",),0)
        self.assertFalse(sim.tcp_connect("a","192.168.1.2",0).success)
