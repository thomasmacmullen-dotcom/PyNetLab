import unittest
from pathlib import Path
from pynetlab.storage import load_topology
from pynetlab.models import Topology
from pynetlab.networking import NetworkSimulator
from pynetlab.commands import CommandProcessor
from pynetlab.transport import configure_transport

class TransportTests(unittest.TestCase):
    def load(self,num=33):
        path=next((Path(__file__).resolve().parents[1]/"examples").glob(str(num)+"_*.json"))
        t=load_topology(path)
        return t,NetworkSimulator(t)
    def test_delivery(self):
        t,sim=self.load()
        result=sim.udp_send("a","192.168.1.2",9000,"hello",50000)
        self.assertTrue(result.success,result.lines)
        self.assertEqual(sim.udp_received["s"][0].text,"hello")
        self.assertEqual(sim.udp_received["s"][0].source_port,50000)
        self.assertTrue(any(e.kind=="transmit" and e.frame.udp and e.frame.udp.destination_port==9000 for e in result.events))
    def test_closed_port(self):
        t,sim=self.load(34)
        result=sim.udp_send("a","192.168.1.2",9000,"hello")
        self.assertFalse(result.success)
        self.assertTrue(any(e.frame and e.frame.payload=="ICMP Destination Unreachable" and e.frame.icmp_code==3 for e in result.events))
        self.assertNotIn("s",sim.udp_received)
    def test_controlled_loss(self):
        t,sim=self.load(35)
        self.assertEqual([sim.udp_send("a","192.168.1.2",9000,str(i)).success for i in range(4)],[True,False,True,False])
        self.assertEqual([x.text for x in sim.udp_received["s"]],["0","2"])
    def test_listener_console(self):
        t,sim=self.load(34)
        c=CommandProcessor(sim)
        c.execute("s","udp listen 9000")
        self.assertTrue(sim.udp_send("a","192.168.1.2",9000,"hello").success)
        self.assertTrue(any("hello" in x for x in c.execute("s","show udp received")[0]))
        c.execute("s","udp close 9000")
        self.assertFalse(sim.udp_send("a","192.168.1.2",9000,"hello").success)
        c.execute("s","udp clear")
        self.assertNotIn("s",sim.udp_received)
    def test_persistence(self):
        t,sim=self.load(35)
        sim.udp_send("a","192.168.1.2",9000,"hello")
        reopened=Topology.from_dict(t.to_dict())
        self.assertEqual(reopened.get_device("s").udp_listeners,[9000])
        self.assertEqual(reopened.get_device("a").udp_drop_every,2)
        self.assertEqual(NetworkSimulator(reopened).udp_received,{})
    def test_validation(self):
        t,sim=self.load()
        for invalid in ([0],[65536],[53],[67],[68],[True],[9000,9000]):
            with self.assertRaises(ValueError): configure_transport(t.get_device("s"),invalid)
        self.assertFalse(sim.udp_send("a","192.168.1.2",9000,"é"*737).success)
    def test_link_failure(self):
        t,sim=self.load()
        t.cables[0].enabled=False
        self.assertFalse(sim.udp_send("a","192.168.1.2",9000,"hello").success)
    def test_routed_udp(self):
        t=load_topology(Path(__file__).resolve().parents[1]/"examples"/"32_campus_network_services.json")
        sim=NetworkSimulator(t)
        self.assertTrue(sim.dhcp_renew("a").success)
        configure_transport(t.get_device("s"),[9000])
        result=sim.udp_send("a","192.168.30.2",9000,"campus")
        self.assertTrue(result.success,result.lines)
        self.assertTrue(any(e.frame and e.frame.udp and e.frame.ttl==127 for e in result.events))
        self.assertTrue(sim.dns_lookup("a","web.campus.test")[0].success)
