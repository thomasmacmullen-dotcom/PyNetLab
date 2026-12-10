import unittest
from pathlib import Path
from pynetlab.storage import load_topology
from pynetlab.models import Topology
from pynetlab.networking import NetworkSimulator
from pynetlab.reliable import configure_flow

class FlowTests(unittest.TestCase):
    def load(self,num):
        t=load_topology(next((Path(__file__).resolve().parents[1]/"examples").glob(str(num)+"_*.json")))
        sim=NetworkSimulator(t)
        self.assertTrue(sim.tcp_connect("a","192.168.1.2",8080).success)
        return t,sim
    def test_window_and_out_of_order(self):
        t,s=self.load(40)
        r=s.tcp_send("a",1,"Hello, Server!")
        self.assertTrue(r.success,r.lines)
        c=s.tcp_connections[1]
        self.assertEqual(bytes(c.server_received),b"Hello, Server!")
        self.assertEqual(c.peak_flight,14)
        self.assertTrue(any(e.kind=="tcp_buffer" for e in r.events))
        self.assertEqual(c.client_next,c.client_acked)
    def test_zero_window(self):
        t,s=self.load(41)
        r=s.tcp_send("a",1,"Hello, Server!")
        self.assertTrue(r.success,r.lines)
        c=s.tcp_connections[1]
        self.assertEqual(bytes(c.server_received),b"Hello, Ser")
        self.assertEqual(c.client_peer_window,0)
        self.assertEqual(len(c.client_pending),4)
        self.assertFalse(s.tcp_close("a",1).success)
        self.assertTrue(s.tcp_read("s",1,5).success)
        self.assertEqual(c.client_peer_window,5)
        self.assertTrue(s.tcp_resume("a",1).success)
        self.assertEqual(bytes(c.server_received),b"Hello, Server!")
        self.assertEqual(len(c.client_pending),0)
    def test_small_window(self):
        t,s=self.load(41)
        configure_flow(t.get_device("a"),3,65535,True)
        self.assertTrue(s.tcp_send("a",1,"hello").success)
        self.assertEqual(s.tcp_connections[1].peak_flight,3)
    def test_persistence(self):
        t,s=self.load(41)
        loaded=Topology.from_dict(t.to_dict())
        self.assertEqual(loaded.get_device("s").tcp_receive_window,10)
        self.assertFalse(loaded.get_device("s").tcp_auto_read)
        self.assertEqual(NetworkSimulator(loaded).tcp_connections,{})
    def test_validation(self):
        t,s=self.load(40)
        for args in ((-1,10,True),(0,0,True),(0,10,1)):
            with self.assertRaises(ValueError): configure_flow(t.get_device("a"),*args)
    def test_reverse_direction(self):
        t,s=self.load(40)
        self.assertTrue(s.tcp_send("s",1,"reply").success)
        self.assertEqual(bytes(s.tcp_connections[1].client_received),b"reply")
