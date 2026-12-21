import csv
import io
import unittest
from pathlib import Path
from copy import deepcopy
from pynetlab.diagnostics import inspect_event, protocol_label, timeline_summary, timeline_csv, event_matches_search, subnet_details
from pynetlab.networking import NetworkSimulator, EthernetFrame, SimulationEvent
from pynetlab.storage import load_topology
from pynetlab.tcp import TCPSegment
from pynetlab.services import UDPDatagram


def lab(number):
    return load_topology(next(Path("examples").glob(f"{number}_*.json")))


def frame(payload, **kwargs):
    return EthernetFrame("02:00:00:00:00:01", "02:00:00:00:00:02", payload,
                         "192.168.1.1", "192.168.1.2", **kwargs)


def fields(f):
    return {r.name:r for r in inspect_event(SimulationEvent("transmit", "test", cable_id="c",frame=f))}


class PacketDiagnosticTests(unittest.TestCase):
    def test_arp_has_no_ipv4_header(self):
        d = fields(frame("ARP request"))
        self.assertEqual(d["EtherType"].hexadecimal, "0x0806")
        self.assertEqual(d["Operation"].binary, "00000000 00000001")
        self.assertNotIn("TTL", d)
        self.assertEqual(d["Sender protocol address"].hexadecimal,"0xC0A80101")

    def test_tagged_tcp(self):
        d = fields(frame("TCP SYN", vlan_tag=20, tcp=TCPSegment(12345,80,("SYN","ACK"),100,200,4096,b"abc")))
        self.assertEqual(d["Inner EtherType"].hexadecimal,"0x0800")
        self.assertEqual(d["VLAN ID"].binary,"00000001 0100")
        self.assertEqual(d["Flags"].hexadecimal,"0x12")
        self.assertEqual(d["Window"].number,4096)
        self.assertEqual(d["Recorded payload (hex)"].value,"61 62 63")
        self.assertNotIn("Checksum",d)
        self.assertNotIn("PCP",d)

    def test_udp_application_and_dns(self):
        d=fields(frame("DNS query",udp=UDPDatagram(49152,53,"query",42,(("name","example.test"),))))
        self.assertEqual(d["Destination port"].hexadecimal,"0x0035")
        self.assertEqual(d["Transaction ID (model)"].hexadecimal,"0x002A")
        self.assertEqual(d["name"].layer,"7 Application")
        self.assertNotIn("Length",d)

    def test_ipv6_neighbor_discovery(self):
        f=EthernetFrame("02:00:00:00:00:01","33:33:ff:00:00:02","NDP Neighbor Solicitation",
                        "fe80::1","ff02::1:ff00:2",ttl=255,ip_version=6,ndp_target="2001:db8::2")
        d=fields(f)
        self.assertEqual(d["EtherType"].hexadecimal,"0x86DD")
        self.assertEqual(d["Hop Limit"].hexadecimal,"0xFF")
        self.assertEqual(d["Type"].number,135)
        self.assertEqual(d["Target address"].width,128)
        self.assertEqual(d["Source address"].binary.count(" "),15)

    def test_timeline_search_filter_summary_and_csv(self):
        t=lab("01")
        s=NetworkSimulator(t)
        result=s.ping(t.devices[0].id,t.devices[1].ip_address,1)
        events=result.events
        before=deepcopy(events)
        names={d.id:d.name for d in t.devices}
        selected=[(i,e) for i,e in enumerate(events,1) if event_matches_search(e,"ARP request",names,i)]
        self.assertTrue(selected)
        self.assertEqual(timeline_summary(events)["total"],len(events))
        self.assertGreater(timeline_summary(events)["transmissions"],0)
        report=list(csv.DictReader(io.StringIO(timeline_csv(selected,names))))
        self.assertEqual([int(r["Event order"]) for r in report],[i for i,e in selected])
        self.assertEqual(events,before)
        self.assertTrue(all("ARP" in r["Protocol"] for r in report))

    def test_frame_less_and_safe_csv(self):
        e=SimulationEvent("drop","=1+1",source_id="d")
        self.assertEqual(inspect_event(e),())
        self.assertEqual(protocol_label(e),"No frame")
        self.assertEqual(timeline_summary([e])["warnings"],1)
        row=next(csv.DictReader(io.StringIO(timeline_csv([(4,e)],{"d":"=malicious"}))))
        self.assertEqual(row["Message"],"'=1+1")
        self.assertEqual(row["Source device"],"'=malicious")

    def test_real_ipv6_and_tcp_trace_inspection_is_read_only(self):
        for number in ("68","36"):
            t=lab(number)
            sim=NetworkSimulator(t)
            source=t.devices[0]
            if number=="68":
                result=sim.ping6(source.id,"2001:db8:1::11")
            else:
                result=sim.tcp_connect(source.id,"192.168.1.2",8080)
            self.assertTrue(result.success)
            before=deepcopy(t)
            self.assertTrue(any(inspect_event(e) for e in result.events))
            for e in result.events:
                for f in inspect_event(e):
                    if f.number is not None:
                        self.assertEqual(int(f.hexadecimal,16),f.number)
                        self.assertEqual(int(f.binary.replace(" ",""),2),f.number)
            self.assertEqual(t,before)


class SubnetTests(unittest.TestCase):
    def test_ipv4_normal(self):
        d=subnet_details("192.168.1.70/26","192.168.1.126")
        self.assertEqual(d["network"],"192.168.1.64/26")
        self.assertEqual(d["broadcast"],"192.168.1.127")
        self.assertEqual(d["usable_count"],62)
        self.assertEqual(d["wildcard"],"0.0.0.63")
        self.assertTrue(d["comparison"])
        self.assertEqual(len(d["network_bits"]),26)
        self.assertFalse(subnet_details("192.168.1.70/255.255.255.192","192.168.1.128")["comparison"])

    def test_ipv4_edges(self):
        for prefix,count in ((0,2**32-2),(31,2),(32,1)):
            d=subnet_details(f"10.0.0.1/{prefix}")
            self.assertEqual(d["usable_count"],count)
        self.assertIsNone(subnet_details("10.0.0.1/31")["broadcast"])

    def test_ipv6_large_range_and_edges(self):
        d=subnet_details("2001:db8::10/64","2001:db8::ff")
        self.assertEqual(d["network"],"2001:db8::/64")
        self.assertEqual(d["count"],2**64)
        self.assertIsNone(d["broadcast"])
        self.assertEqual(d["last"],"2001:db8::ffff:ffff:ffff:ffff")
        self.assertEqual(subnet_details("::/0")["count"],2**128)
        self.assertEqual(subnet_details("2001:db8::1/127")["count"],2)
        self.assertEqual(subnet_details("2001:db8::1/128")["count"],1)

    def test_invalid_input(self):
        for address,peer in (("10.0.0.1",""),("10.0.0.1/33",""),("2001:db8::1/129",""),
                             ("10.0.0.1/24","::1"),("fe80::1%eth0/64",""),("10.0.0.1/24","bad")):
            with self.subTest(address=address,peer=peer), self.assertRaises(ValueError):
                subnet_details(address,peer)
