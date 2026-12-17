"""Regression coverage for all supported persisted topology versions."""
import unittest
import json
from pynetlab.models import Topology
from pynetlab.networking import NetworkSimulator

class CompatibilityTests(unittest.TestCase):
    def test_formats_one_through_eleven(self):
        for version in range(1,12):
            with self.subTest(version=version):
                t=Topology()
                a,b=t.add_device("pc"),t.add_device("pc")
                s=t.add_device("switch")
                t.connect(a.id,s.id)
                t.connect(b.id,s.id)
                data=json.loads(json.dumps(t.to_dict()))
                data["format_version"]=version
                for d in data["devices"]:
                    if version<10:
                        d.pop("ipv6",None)
                    if version<9:
                        for key in ("access_lists","acl_bindings","firewall_enabled","firewall_inside","firewall_policy","port_security","nat","arp_security","ospf"):
                            d.pop(key,None)
                    if version<8:
                        for key in ("udp_listeners","udp_drop_every","tcp_listeners","tcp_mss","tcp_loss","tcp_ack_loss","tcp_send_window","tcp_receive_window","tcp_auto_read","tcp_congestion","tcp_initial_cwnd","tcp_ssthresh","tcp_drop_once"): d.pop(key,None)
                    if version<7:
                        for key in ("services","address_mode","dns_server","dhcp_pools","dhcp_helpers","dns_records"): d.pop(key,None)
                    if version<6:
                        for key in ("stp_enabled","bridge_priority","stp_costs"): d.pop(key,None)
                    if version<5:
                        for port in d["interfaces"]:
                            for key in ("parent_id","vlan_id","native"): port.pop(key,None)
                    if version<4: d.pop("trunks",None)
                    if version<3:
                        d.pop("vlans",None)
                        d.pop("access_vlans",None)
                    if version==1:
                        d.pop("interfaces",None)
                        d.pop("static_routes",None)
                if version==1:
                    for c in data["cables"]:
                        c.pop("source_interface_id",None)
                        c.pop("target_interface_id",None)
                loaded=Topology.from_dict(data)
                self.assertEqual(loaded.to_dict()["format_version"],11)
                self.assertTrue(NetworkSimulator(loaded).ping(a.id,b.ip_address,1).success)

