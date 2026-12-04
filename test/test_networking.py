import unittest

from pynetlab.models import Topology
from pynetlab.networking import NetworkSimulator
from pynetlab.commands import CommandProcessor


class NetworkSimulationTests(unittest.TestCase):
    def setUp(self):
        self.topology = Topology()
        self.pc1 = self.topology.add_device("pc", 0, 0)
        self.switch = self.topology.add_device("switch", 180, 0)
        self.pc2 = self.topology.add_device("pc", 360, 0)
        self.topology.update_device(self.pc1.id, ip_address="192.168.1.10", subnet_mask="255.255.255.0")
        self.topology.update_device(self.pc2.id, ip_address="192.168.1.20", subnet_mask="255.255.255.0")
        self.topology.connect(self.pc1.id, self.switch.id)
        self.topology.connect(self.switch.id, self.pc2.id)
        self.simulator = NetworkSimulator(self.topology)

    def test_ping_through_switch_succeeds_and_shows_arp_and_icmp(self):
        result = self.simulator.ping(self.pc1.id, "192.168.1.20", count=1)
        self.assertTrue(result.success)
        self.assertTrue(any("ARP" in line for line in result.trace))
        self.assertTrue(any("Echo Request" in line for line in result.trace))
        self.assertTrue(any("Echo Reply" in line for line in result.trace))
        self.assertTrue(any("0% loss" in line for line in result.lines))

    def test_second_ping_uses_arp_cache(self):
        self.simulator.ping(self.pc1.id, "192.168.1.20", count=1)
        result = self.simulator.ping(self.pc1.id, "192.168.1.20", count=1)
        self.assertTrue(result.success)
        self.assertTrue(any("ARP cache hit" in line for line in result.trace))

    def test_unreachable_host_fails(self):
        result = self.simulator.ping(self.pc1.id, "192.168.1.99", count=1)
        self.assertFalse(result.success)
        self.assertTrue(any("ARP failed" in line for line in result.trace))
        self.assertTrue(any("100% loss" in line for line in result.lines))
        self.assertFalse(any(e.frame and e.frame.payload == "ICMP Echo Reply" for e in result.events))

    def test_different_subnet_without_reachable_gateway(self):
        self.topology.update_device(self.pc2.id, ip_address="192.168.2.20")
        result = NetworkSimulator(self.topology).ping(self.pc1.id, "192.168.2.20", count=1)
        self.assertFalse(result.success)
        self.assertTrue(any("ARP failed" in line and "192.168.1.1" in line for line in result.trace))
        self.assertTrue(any("100% loss" in line for line in result.lines))

    def test_command_processor_ipconfig_and_ping(self):
        processor = CommandProcessor(self.simulator)
        config, _ = processor.execute(self.pc1.id, "ipconfig")
        self.assertTrue(any("192.168.1.10" in line for line in config))
        ping, trace = processor.execute(self.pc1.id, "ping 192.168.1.20")
        self.assertTrue(any("Received = 4" in line for line in ping))
        self.assertTrue(trace)


if __name__ == "__main__":
    unittest.main()
