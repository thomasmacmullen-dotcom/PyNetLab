import unittest
from pathlib import Path
from copy import deepcopy
from pynetlab.models import Topology
from pynetlab.networking import NetworkSimulator
from pynetlab.commands import CommandProcessor
from pynetlab.ipv6 import configure_ipv6, link_local, solicited_node, multicast_mac
from pynetlab.education import matches, export_trace
from pynetlab.storage import load_topology
from pynetlab.vlans import assign_port

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def lab(n):
    topology = load_topology(next(EXAMPLES.glob(f"{n}_*.json")))
    return topology, NetworkSimulator(topology)


class IPv6Tests(unittest.TestCase):
    def test_ndp_multicast_address(self):
        from ipaddress import IPv6Address
        group=solicited_node(IPv6Address("2001:db8::abcd:1234"))
        self.assertEqual(str(group),"ff02::1:ffcd:1234")
        self.assertEqual(multicast_mac(group),"33:33:ff:cd:12:34")

    def test_neighbor_discovery_and_cache(self):
        t,s=lab(68);a,b=t.devices
        result=s.ping6(a.id,"2001:db8:1::11")
        self.assertTrue(result.success)
        self.assertTrue(any(e.kind=="ndp_ns" for e in result.events))
        self.assertTrue(any(e.kind=="ndp_na" for e in result.events))
        self.assertEqual(s.ndp_cache[a.interfaces[0].id]["2001:db8:1::11"],b.interfaces[0].mac_address)
        self.assertFalse(s.arp_cache)
        second=s.ping6(a.id,"2001:db8:1::11")
        self.assertTrue(second.success)
        self.assertFalse(any(e.kind=="ndp_ns" for e in second.events))
        self.assertTrue(any(e.kind=="ndp_cache" for e in second.events))

    def test_link_local_only(self):
        t,s=lab(68);a,b=t.devices
        for d in (a,b):
            configure_ipv6(d,{"interfaces":{d.interfaces[0].id:""}})
        self.assertTrue(s.ping6(a.id,str(link_local(b.interfaces[0]))).success)
        self.assertFalse(s.ping6(a.id,"2001:db8:1::11").success)

    def test_vlan_isolation_repair(self):
        t,s=lab(69);a,b,sw=t.devices
        self.assertFalse(s.ping6(a.id,"2001:db8:2::11").success)
        assign_port(sw,"port2",1)
        self.assertTrue(s.ping6(a.id,"2001:db8:2::11").success)

    def test_dual_stack_and_link_local_gateway(self):
        t,s=lab(70);a,r,b=t.devices
        self.assertTrue(s.ping6(a.id,"2001:db8:20::10").success)
        self.assertTrue(any(e.kind=="ipv6_hop" for e in s.events))
        self.assertTrue(s.ping(a.id,"192.168.2.10").success)
        self.assertFalse(s.ping6(a.id,str(link_local(r.interfaces[1]))).success)

    def test_static_path_and_return_route(self):
        t,s=lab(71);a,r,q,b=t.devices
        self.assertTrue(s.ping6(a.id,"2001:db8:20::10").success)
        self.assertEqual(sum(e.kind=="ipv6_hop" for e in s.events),4)
        configure_ipv6(q,{**q.ipv6,"routes":[]})
        self.assertFalse(s.ping6(a.id,"2001:db8:20::10").success)

    def test_hop_limit_and_link_failure(self):
        t,s=lab(71);a,r,q,b=t.devices
        result=s.ping6(a.id,"2001:db8:20::10",1)
        self.assertFalse(result.success)
        self.assertIn("Hop Limit exhausted",result.lines[0])
        self.assertTrue(s.ping6(a.id,"2001:db8:20::10").success)
        t.cables[1].enabled=False
        self.assertFalse(s.ping6(a.id,"2001:db8:20::10").success)

    def test_link_local_router_scope(self):
        t,s=lab(70);a,r,b=t.devices
        target=str(link_local(a.interfaces[0]))
        self.assertFalse(s.ping6(r.id,target).success)
        self.assertTrue(s.ping6(r.id,target,interface="eth0").success)

    def test_longest_prefix(self):
        from pynetlab.ipv6 import choose_route
        from ipaddress import IPv6Address
        t,s=lab(71);a,r,q,b=t.devices
        routes=r.ipv6["routes"]+[dict(network="2001:db8:20::10/128",next_hop="2001:db8:10::10",interface_id=r.interfaces[0].id,metric=99)]
        configure_ipv6(r,{**r.ipv6,"routes":routes})
        self.assertEqual(choose_route(r,IPv6Address("2001:db8:20::10"))[0].name,"eth0")

    def test_invalid_configuration_atomic(self):
        t,s=lab(70);a,r,b=t.devices
        old=deepcopy(a.ipv6)
        with self.assertRaises(ValueError):
            configure_ipv6(a,{**a.ipv6,"gateway":"2001:db8:ffff::1"})
        self.assertEqual(a.ipv6,old)
        with self.assertRaises(ValueError):
            configure_ipv6(a,{"interfaces":{a.interfaces[0].id:"ff02::1/64"}})
        self.assertEqual(a.ipv6,old)

    def test_console_config_and_show(self):
        t,s=lab(68);a,b=t.devices;c=CommandProcessor(s)
        self.assertIn("2001:db8:1::10", "\n".join(c.execute(a.id,"show ipv6 interface")[0]))
        self.assertIn("Reply from",c.execute(a.id,"ping6 2001:db8:1::11")[0][0])
        self.assertIn("2001:db8:1::11","\n".join(c.execute(a.id,"show ipv6 neighbors")[0]))
        c.execute(a.id,"clear ipv6 neighbors")
        self.assertNotIn(a.interfaces[0].id,s.ndp_cache)
        c.execute(a.id,"ipv6 address eth0 2001:db8:1::22/64")
        self.assertEqual(a.ipv6["interfaces"][a.interfaces[0].id],"2001:db8:1::22/64")

    def test_persistence_and_migration(self):
        t,s=lab(71);a=t.devices[0]
        self.assertTrue(s.ping6(a.id,"2001:db8:20::10").success)
        loaded=Topology.from_dict(t.to_dict())
        self.assertEqual(loaded.to_dict(),t.to_dict())
        self.assertFalse(NetworkSimulator(loaded).ndp_cache)
        old=t.to_dict();old["format_version"]=9
        migrated=Topology.from_dict(old)
        self.assertTrue(all(not d.ipv6 for d in migrated.devices))

    def test_filters_and_trace(self):
        t,s=lab(68);result=s.ping6(t.devices[0].id,"2001:db8:1::11")
        self.assertTrue(any(matches(e,"IPv6") for e in result.events))
        self.assertTrue(any(matches(e,"Neighbor Discovery") for e in result.events))
        self.assertTrue(any(matches(e,"ICMPv6") for e in result.events))
        self.assertFalse(any(matches(e,"ICMP") for e in result.events))
        self.assertIn("Hop Limit",export_trace("ping6",result.lines,result.trace,result.events))

    def test_duplicate_neighbor(self):
        t,s=lab(69);a,b,sw=t.devices
        assign_port(sw,"port2",1)
        duplicate=t.add_device("pc")
        t.connect(duplicate.id,sw.id)
        configure_ipv6(duplicate,{"interfaces":{duplicate.interfaces[0].id:"2001:db8:2::11/64"}})
        self.assertIn("duplicate",s.ping6(a.id,"2001:db8:2::11").lines[0])
