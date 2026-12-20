"""Check instructional coverage and reproducibility of workbook examples."""
import re
import unittest
from pynetlab.lab_catalog import discover_labs
from pynetlab.resources import resource_path
from pynetlab.storage import load_topology
from pynetlab.networking import NetworkSimulator
from pynetlab.commands import CommandProcessor


class InstructionalTests(unittest.TestCase):
    def test_curriculum_index_covers_every_lab_once(self):
        content = resource_path("docs", "CURRICULUM_MAP.md").read_text(encoding="utf-8")
        rows = re.findall(r"^\| (\d+[a-z]?) \| \[.*?\]\(\.\./examples/([^)]*)\)", content, re.M)
        expected = [(lab.number, lab.path.name) for lab in discover_labs()]
        self.assertCountEqual(rows, expected)
        self.assertEqual(len(rows), 76)

    def test_matching_student_and_instructor_exercises(self):
        student = resource_path("docs", "STUDENT_WORKBOOK.md").read_text(encoding="utf-8")
        instructor = resource_path("docs", "INSTRUCTOR_WORKBOOK.md").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"^## Exercise (\d+):", student, re.M), [str(i) for i in range(1, 15)])
        self.assertEqual(re.findall(r"^### (\d+)\.", instructor, re.M), [str(i) for i in range(1, 15)])

    def commands(self, number, steps):
        topology = load_topology(next(l.path for l in discover_labs() if l.number == number))
        processor = CommandProcessor(NetworkSimulator(topology))
        for name, command, expected in steps:
            with self.subTest(lab=number, command=command, device=name):
                device = next(d for d in topology.devices if d.name == name)
                output, _ = processor.execute(device.id, command)
                self.assertIn(expected, "\n".join(output))

    def test_workbook_trunk_repair(self):
        self.commands("15", [
            ("PC 1", "ping 192.168.1.11", "Ping failed"),
            ("Switch 2", "switchport port24 trunk allowed vlan 10,20", "VLAN configuration updated"),
            ("PC 1", "ping 192.168.1.11", "0% loss"),
        ])

    def test_workbook_dhcp_exhaustion(self):
        self.commands("23", [
            ("PC 1", "ipconfig /renew", "DHCP lease granted"),
            ("PC 2", "ipconfig /renew", "DHCP failed"),
            ("PC 1", "ipconfig /release", "DHCP address released"),
            ("PC 2", "ipconfig /renew", "DHCP lease granted"),
        ])

    def test_workbook_dns_repair(self):
        self.commands("31", [
            ("PC 1", "nslookup web.campus.test", "DNS lookup failed"),
            ("PC 1", "dns-server 192.168.1.2", "DNS server: 192.168.1.2"),
            ("PC 1", "nslookup web.campus.test", "web.campus.test A 192.168.1.2"),
        ])

    def test_workbook_campus_capstone(self):
        self.commands("46", [
            ("PC 1", "ipconfig /renew", "192.168.10.100"),
            ("PC 2", "ipconfig /renew", "192.168.20.100"),
            ("PC 1", "nslookup web.campus.test", "web.campus.test A 192.168.30.2"),
            ("PC 1", 'udp send 192.168.30.2 9000 "hello"', "UDP message delivered"),
            ("PC 1", "tcp connect 192.168.30.2 8080", "TCP connection 1 established"),
            ("PC 1", 'tcp send 1 "ABCDEFGHIJKLMNOPQRSTUVWXYZ12345678901234"', "40 bytes acknowledged"),
            ("Server 1", "show tcp received", "ABCDEFGHIJKLMNOPQRSTUVWXYZ12345678901234"),
        ])
