import unittest
from pynetlab.models import Topology
from pynetlab.services import UDPDatagram,configure_services,configure_client
from pynetlab.networking import NetworkSimulator
from pynetlab.commands import CommandProcessor

class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.t=Topology()
        self.pc=self.t.add_device("pc")
        self.server=self.t.add_device("server")
        self.sw=self.t.add_device("switch")
        self.t.connect(self.pc.id,self.sw.id)
        self.t.connect(self.server.id,self.sw.id)
        self.sim=NetworkSimulator(self.t)
    def test_server_endpoint(self):
        self.assertEqual(len(self.server.interfaces),1)
        self.assertTrue(self.sim.ping(self.pc.id,self.server.ip_address,1).success)
        self.assertTrue(self.sim.ping(self.server.id,self.pc.ip_address,1).success)
    def test_config_round_trip(self):
        configure_services(self.server,{"dhcp":True,"dns":True})
        configure_client(self.pc,"static",self.server.ip_address)
        t=Topology.from_dict(self.t.to_dict())
        self.assertEqual(t.to_dict(),self.t.to_dict())
    def test_invalid_configuration(self):
        with self.assertRaises(ValueError): configure_services(self.server,{"dhcp":1})
        with self.assertRaises(ValueError): configure_services(self.pc,{"dns":True})
        with self.assertRaises(ValueError): configure_client(self.server,"dhcp","")
    def test_udp_validation(self):
        for port in (0,65536,True):
            with self.assertRaises(ValueError): UDPDatagram(port,53,"probe")
    def test_udp_delivery_and_link_failure(self):
        data=UDPDatagram(49152,53,"UDP probe",123)
        result=self.sim.udp_probe(self.pc.id,self.server.ip_address,data)
        self.assertTrue(result.success,result.lines)
        self.assertTrue(any(e.frame and e.frame.udp==data for e in result.events))
        self.t.cables[1].enabled=False
        self.assertFalse(self.sim.udp_probe(self.pc.id,self.server.ip_address,data).success)
    def test_routed_udp(self):
        t=Topology()
        a=t.add_device("pc")
        r=t.add_device("router")
        b=t.add_device("server")
        t.update_device(b.id,ip_address="192.168.2.2",default_gateway="192.168.2.1")
        t.update_interface(r.id,r.interfaces[1].id,"192.168.2.1","255.255.255.0",True)
        t.connect(a.id,r.id,a.interfaces[0].id,r.interfaces[0].id)
        t.connect(r.id,b.id,r.interfaces[1].id,b.interfaces[0].id)
        sim=NetworkSimulator(t)
        result=sim.udp_probe(a.id,b.ip_address,UDPDatagram(49152,53,"UDP probe"))
        self.assertTrue(result.success,result.lines)
        self.assertTrue(any(e.frame and e.frame.udp and e.frame.ttl==127 for e in result.events))
        self.assertTrue(sim.ping(b.id,a.ip_address,1).success)
    def test_console(self):
        c=CommandProcessor(self.sim)
        self.assertTrue(any("DNS (UDP 53): enabled" in s for s in c.execute(self.server.id,"service dns enable")[0]))
        self.assertTrue(any("delivered" in s for s in c.execute(self.pc.id,f"udp-probe {self.server.ip_address} 49152 53")[0]))
        self.assertIn("DHCP addressing mode",c.execute(self.pc.id,"ipconfig /renew")[0][0])
