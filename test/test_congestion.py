import unittest
from pathlib import Path
from pynetlab.storage import load_topology
from pynetlab.networking import NetworkSimulator
from pynetlab.models import Topology
from pynetlab.commands import CommandProcessor
from pynetlab.congestion import configure_congestion,Reno

class CongestionTests(unittest.TestCase):
    def load(self,num=42):
        t=load_topology(next((Path(__file__).resolve().parents[1]/"examples").glob(str(num)+"_*.json")))
        return t,NetworkSimulator(t)
    def run_lab(self,num,text):
        t,s=self.load(num)
        self.assertTrue(s.tcp_connect("a","192.168.1.2",8080).success)
        r=s.tcp_send("a",1,text)
        self.assertTrue(r.success,r.lines)
        c=s.tcp_connections[1]
        self.assertEqual(bytes(c.server_received),text.encode())
        return t,s,c,r
    def test_slow_start(self):
        t,s,c,r=self.run_lab(42,"x"*35)
        self.assertEqual(c.client_reno.cwnd,40)
        self.assertEqual(c.peak_flight,20)
        self.assertTrue(any(e.kind=="tcp_congestion" for e in r.events))
    def test_avoidance(self):
        t,s,c,r=self.run_lab(43,"x"*40)
        self.assertGreater(c.client_reno.cwnd,20)
        self.assertLess(c.client_reno.cwnd,30)
        self.assertEqual(c.client_reno.phase,"congestion avoidance")
    def test_fast_retransmit(self):
        t,s,c,r=self.run_lab(44,"x"*40)
        self.assertEqual(c.client_reno.fast_retransmits,1)
        self.assertEqual(c.retransmissions,1)
        self.assertEqual(c.timeouts,0)
        self.assertEqual(c.client_reno.cwnd,c.client_reno.ssthresh)
        self.assertFalse(c.client_reno.recovery)
    def test_timeout(self):
        t,s=self.load()
        configure_congestion(t.get_device("a"),"reno",1,16,1)
        self.assertTrue(s.tcp_connect("a","192.168.1.2",8080).success)
        self.assertTrue(s.tcp_send("a",1,"hello").success)
        c=s.tcp_connections[1]
        self.assertEqual(c.timeouts,1)
        self.assertTrue(any(x[1]=="retransmission timeout" and x[2]==5 for x in c.client_reno.history))
    def test_csv(self):
        t,s,c,r=self.run_lab(42,"x"*15)
        import csv,io
        rows=list(csv.DictReader(io.StringIO(s.tcp_congestion_csv())))
        self.assertGreater(len(rows),1)
        self.assertEqual(rows[0]["cwnd_bytes"],"5.0")
        self.assertEqual(rows[0]["direction"],"client")
    def test_config_persistence(self):
        t,s=self.load(44)
        loaded=Topology.from_dict(t.to_dict())
        a=loaded.get_device("a")
        self.assertEqual((a.tcp_congestion,a.tcp_initial_cwnd,a.tcp_drop_once),("reno",8,1))
        self.assertEqual(NetworkSimulator(loaded).tcp_connections,{})
    def test_console(self):
        t,s=self.load()
        p=CommandProcessor(s)
        p.execute("a","tcp cwnd 2")
        p.execute("a","tcp ssthresh 4")
        self.assertTrue(s.tcp_connect("a","192.168.1.2",8080).success)
        self.assertEqual(s.tcp_connections[1].client_reno.cwnd,10)
        self.assertTrue(any("Reno" in line for line in p.execute("a","show tcp congestion")[0]))
    def test_validation(self):
        t,s=self.load()
        for args in (("bad",1,16,0),("reno",0,16,0),("reno",1,129,0),("reno",1,16,-1)):
            with self.assertRaises(ValueError): configure_congestion(t.get_device("a"),*args)
