import json
import unittest
from copy import deepcopy
from pathlib import Path
from pynetlab.activity import assess, completion_report, validate_activity, configuration_snapshot, fingerprint
from pynetlab.models import Topology, make_static_route
from pynetlab.networking import NetworkSimulator
from pynetlab.storage import load_topology
from pynetlab.edit_history import EditHistory

def lab(number):
    return load_topology(next(Path("examples").glob(f"{number}_*.json")))

class ActivityTests(unittest.TestCase):
    def test_lan_repair_partial_and_full(self):
        t=lab(72)
        self.assertEqual(assess(t)["earned"],0)
        t.devices[1].ip_address="192.168.1.11"
        self.assertEqual(assess(t)["earned"],100)
        t.cables[0].enabled=False
        self.assertEqual(assess(t)["earned"],40)

    def test_route_repair(self):
        t=lab(73)
        self.assertEqual(assess(t)["earned"],0)
        r=t.get_device("d6")
        r.static_routes.append(make_static_route(r,"192.168.1.0/24","10.0.0.1",r.interfaces[1].id))
        self.assertEqual(assess(t)["earned"],100)

    def test_dual_stack_repair(self):
        t=lab(74)
        self.assertEqual(assess(t)["earned"],0)
        t.devices[2].access_vlans.clear()
        self.assertEqual(assess(t)["earned"],100)

    def test_removal_does_not_prevent_reload(self):
        t=lab(72)
        t.remove_device(t.devices[1].id)
        t=Topology.from_dict(t.to_dict())
        self.assertEqual(assess(t)["earned"],0)

    def test_isolation_from_live_state(self):
        t=lab(74)
        t.devices[2].access_vlans.clear()
        sim=NetworkSimulator(t)
        before=deepcopy(t)
        self.assertEqual(assess(t)["earned"],100)
        self.assertEqual(t,before)
        self.assertFalse(sim.events)
        self.assertFalse(sim.arp_cache)
        self.assertFalse(sim.ndp_cache)

    def test_metadata_round_trip_and_history(self):
        t=lab(72)
        history=EditHistory(t.to_dict())
        t.activity["title"]="New title"
        history.record(t.to_dict())
        self.assertTrue(history.dirty)
        self.assertNotEqual(Topology.from_dict(history.undo()).activity["title"],"New title")
        self.assertEqual(Topology.from_dict(history.redo()).activity["title"],"New title")
        self.assertEqual(Topology.from_dict(json.loads(json.dumps(t.to_dict()))).activity,t.activity)
        legacy=t.to_dict();legacy["format_version"]=10;legacy.pop("activity")
        self.assertIsNone(Topology.from_dict(legacy).activity)

    def test_reject_invalid_objectives(self):
        source=lab(72).activity
        for key,value in (("kind","exec"),("points",True),("points",0),("value","not an IP"),("device",""),("interface","")):
            with self.subTest(key=key,value=value):
                bad=deepcopy(source);bad["objectives"][0][key]=value
                with self.assertRaises(ValueError):
                    validate_activity(bad)
        with self.assertRaises(ValueError):
            validate_activity(dict(title="x",instructions="x",objectives=[]))

    def test_report_contains_no_check_value_and_matches_snapshot(self):
        t=lab(72)
        r=assess(t)
        report=completion_report(r,"Student A")
        self.assertIn("Score: 0/100",report)
        self.assertIn("Student A",report)
        self.assertIn(fingerprint(configuration_snapshot(t)),report)
        self.assertNotIn("192.168.1.11",report)
        self.assertNotIn("ipv4_address",report)

    def test_dhcp_checks_in_fresh_simulation(self):
        t=lab(21)
        d=t.devices[0]
        t.activity=validate_activity(dict(title="DHCP",instructions="Request an address.",objectives=[
            dict(label="Lease",kind="dhcp_lease",device=d.id,interface="",value="192.168.1.0/24",points=10),
            dict(label="Mode",kind="dhcp_mode",device=d.id,interface="",value="dhcp",points=10)]))
        self.assertEqual(assess(t)["earned"],20)
        self.assertEqual(d.ip_address,"")

    def test_configuration_checks_and_missing_target(self):
        t=lab(71)
        d=t.devices[0]
        p=d.interfaces[0]
        rows=[]
        for kind,value,port in (("ipv4_gateway",d.default_gateway,""),
                                ("ipv6_address",d.ipv6["interfaces"][p.id],p.id),
                                ("ipv6_gateway",d.ipv6["gateway"],""),
                                ("interface_up","true",p.id)):
            rows.append(dict(label=kind,kind=kind,device=d.id,interface=port,value=value,points=10))
        t.activity=validate_activity(dict(title="Config",instructions="Check settings",objectives=rows))
        self.assertEqual(assess(t)["earned"],40)
        p.enabled=False
        self.assertEqual(assess(t)["earned"],30)
