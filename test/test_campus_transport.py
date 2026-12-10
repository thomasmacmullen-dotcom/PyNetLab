import unittest
from pathlib import Path
from pynetlab.storage import load_topology
from pynetlab.networking import NetworkSimulator
from pynetlab.commands import CommandProcessor

class CampusTransportTests(unittest.TestCase):
    def test_integrated_campus(self):
        t=load_topology(Path(__file__).resolve().parents[1]/"examples"/"46_campus_transport_services.json")
        s=NetworkSimulator(t)
        for client in ("a","b"):
            self.assertTrue(s.dhcp_renew(client).success)
            self.assertTrue(s.dns_lookup(client,"web.campus.test")[0].success)
            self.assertTrue(s.udp_send(client,"192.168.30.2",9000,"hello").success)
            self.assertTrue(s.tcp_connect(client,"192.168.30.2",8080).success)
        self.assertTrue(s.tcp_send("a",1,"x"*40).success)
        self.assertEqual(s.tcp_connections[1].client_reno.fast_retransmits,1)
        self.assertTrue(s.tcp_send("b",2,"campus").success)
        self.assertTrue(s.tcp_close("a",1).success)
        self.assertTrue(s.tcp_close("b",2).success)
