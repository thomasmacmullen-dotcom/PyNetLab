import unittest
from pathlib import Path
from pynetlab.storage import load_topology
from pynetlab.models import Topology
from pynetlab.networking import NetworkSimulator
from pynetlab.commands import CommandProcessor
from pynetlab.reliable import configure_reliability

class ReliableTests(unittest.TestCase):
    def load(self,num=38):
        path=next((Path(__file__).resolve().parents[1]/"examples").glob(str(num)+"_*.json"))
        t=load_topology(path)
        sim=NetworkSimulator(t)
        self.assertTrue(sim.tcp_connect("a","192.168.1.2",8080).success)
        return t,sim
    def test_segmentation(self):
        t,sim=self.load()
        r=sim.tcp_send("a",1,"Hello, Server!")
        self.assertTrue(r.success,r.lines)
        c=sim.tcp_connections[1]
        self.assertEqual(bytes(c.server_received),b"Hello, Server!")
        self.assertEqual(c.client_next,1015)
        self.assertEqual(c.client_acked,1015)
        self.assertEqual(c.data_attempts,3)
        segs=[e.frame.tcp for e in r.events if e.kind=="transmit" and e.source_id=="a" and e.frame and e.frame.tcp]
        self.assertEqual([(x.sequence,len(x.payload)) for x in segs],[(1001,5),(1006,5),(1011,4)])
    def test_data_loss(self):
        t,sim=self.load(39)
        r=sim.tcp_send("a",1,"Hello, Server!")
        self.assertTrue(r.success,r.lines)
        c=sim.tcp_connections[1]
        self.assertEqual(bytes(c.server_received),b"Hello, Server!")
        self.assertEqual((c.data_dropped,c.retransmissions,c.timeouts),(2,2,2))
        self.assertTrue(any(e.kind=="tcp_timeout" for e in r.events))
    def test_ack_loss_duplicate(self):
        t,sim=self.load()
        configure_reliability(t.get_device("s"),5,0,2)
        self.assertTrue(sim.tcp_send("a",1,"1234567890").success)
        c=sim.tcp_connections[1]
        self.assertEqual(bytes(c.server_received),b"1234567890")
        self.assertEqual((c.ack_dropped,c.duplicates,c.retransmissions),(1,1,1))
    def test_bidirectional_unicode(self):
        t,sim=self.load()
        text="Hello 🌍 café"
        self.assertTrue(sim.tcp_send("a",1,text).success)
        self.assertTrue(sim.tcp_send("s",1,"reply").success)
        c=sim.tcp_connections[1]
        self.assertEqual(bytes(c.server_received),text.encode())
        self.assertEqual(bytes(c.client_received),b"reply")
        self.assertEqual(c.server_acked,5006)
        self.assertTrue(sim.tcp_close("a",1).success)
    def test_retry_exhaustion(self):
        t,sim=self.load()
        configure_reliability(t.get_device("a"),5,1,0)
        r=sim.tcp_send("a",1,"hello")
        self.assertFalse(r.success)
        c=sim.tcp_connections[1]
        self.assertEqual(c.client_state,"ERROR")
        self.assertEqual(c.data_attempts,5)
        self.assertFalse(sim.tcp_send("a",1,"again").success)
        self.assertEqual(bytes(c.server_received),b"")
    def test_console(self):
        t,sim=self.load()
        c=CommandProcessor(sim)
        c.execute("a","tcp mss 3")
        self.assertTrue(any("acknowledged" in x for x in c.execute("a",'tcp send 1 "hello"')[0]))
        self.assertTrue(any("hello" in x for x in c.execute("s","show tcp received")[0]))
        self.assertTrue(any("data attempts 2" in x for x in c.execute("a","show tcp statistics")[0]))
    def test_config_persistence(self):
        t,sim=self.load(39)
        configure_reliability(t.get_device("s"),100,0,3)
        reloaded=Topology.from_dict(t.to_dict())
        self.assertEqual(reloaded.get_device("a").tcp_loss,2)
        self.assertEqual(reloaded.get_device("s").tcp_ack_loss,3)
        self.assertEqual(NetworkSimulator(reloaded).tcp_connections,{})
    def test_validation(self):
        t,sim=self.load()
        for args in ((0,0,0),(1461,0,0),(5,-1,0),(5,0,10001)):
            with self.assertRaises(ValueError): configure_reliability(t.get_device("a"),*args)
        self.assertFalse(sim.tcp_send("a",1,"").success)
        self.assertFalse(sim.tcp_send("b",1,"hello").success)
    def test_routed_transfer(self):
        t=load_topology(Path(__file__).resolve().parents[1]/"examples"/"32_campus_network_services.json")
        sim=NetworkSimulator(t)
        self.assertTrue(sim.dhcp_renew("a").success)
        from pynetlab.tcp import configure_tcp
        configure_tcp(t.get_device("s"),[8080])
        self.assertTrue(sim.tcp_connect("a","192.168.30.2",8080).success)
        r=sim.tcp_send("a",1,"campus")
        self.assertTrue(r.success,r.lines)
        self.assertTrue(any(e.frame and e.frame.tcp and e.frame.tcp.payload and e.frame.ttl==127 for e in r.events))
    def test_link_failure(self):
        t,sim=self.load()
        t.cables[0].enabled=False
        self.assertFalse(sim.tcp_send("a",1,"hello").success)
        self.assertEqual(sim.tcp_connections[1].client_state,"ERROR")

    def test_all_example_projects_load(self):
        for path in sorted((Path(__file__).resolve().parents[1]/"examples").glob("*.json")):
            with self.subTest(project=path.name):
                t=load_topology(path)
                Topology.from_dict(t.to_dict())
