import unittest
from pathlib import Path
from pynetlab.storage import load_topology
from pynetlab.networking import NetworkSimulator
from pynetlab.reliable import configure_reliability

class TransportRCTests(unittest.TestCase):
    def lab(self,num):
        t=load_topology(next((Path(__file__).resolve().parents[1]/"examples").glob(str(num)+"_*.json")))
        s=NetworkSimulator(t)
        self.assertTrue(s.tcp_connect("a","192.168.1.2",8080).success)
        return t,s
    def test_reno_mss_change(self):
        t,s=self.lab(42)
        a=t.get_device("a")
        configure_reliability(a,6)
        self.assertFalse(s.tcp_send("a",1,"hello").success)
        self.assertEqual(len(s.tcp_connections[1].client_pending),0)
        configure_reliability(a,5)
        self.assertTrue(s.tcp_send("a",1,"hello").success)
    def test_failed_window_update_can_retry(self):
        t,s=self.lab(41)
        self.assertTrue(s.tcp_send("a",1,"Hello, Server!").success)
        for link in t.cables: link.enabled=False
        r=s.tcp_read("s",1,5)
        self.assertFalse(r.success)
        self.assertIn("Application read 5 bytes",r.lines[0])
        c=s.tcp_connections[1]
        self.assertEqual(c.server_unread,5)
        self.assertEqual(c.client_peer_window,0)
        for link in t.cables: link.enabled=True
        self.assertTrue(s.tcp_read("s",1,1).success)
        self.assertTrue(s.tcp_resume("a",1).success)
        self.assertEqual(bytes(c.server_received),b"Hello, Server!")
    def test_repeated_bidirectional_streams(self):
        t,s=self.lab(42)
        for msg in ("hello","world","🌍"):
            self.assertTrue(s.tcp_send("a",1,msg).success)
            self.assertTrue(s.tcp_send("s",1,msg).success)
        c=s.tcp_connections[1]
        self.assertEqual(bytes(c.server_received),"helloworld🌍".encode())
        self.assertEqual(bytes(c.client_received),bytes(c.server_received))
    def test_zero_window_rejects_new_message(self):
        t,s=self.lab(41)
        self.assertTrue(s.tcp_send("a",1,"Hello, Server!").success)
        self.assertFalse(s.tcp_send("a",1,"new").success)
        self.assertEqual(bytes(s.tcp_connections[1].client_pending),b"ver!")
