import unittest
from pathlib import Path
from pynetlab.storage import load_topology
from pynetlab.models import Topology
from pynetlab.networking import NetworkSimulator
from pynetlab.commands import CommandProcessor
from pynetlab.vlans import set_trunk,set_mode,parse_allowed

EXAMPLES=Path(__file__).resolve().parents[1]/"examples"

class TrunkTests(unittest.TestCase):
    def setUp(self):
        self.t=load_topology(EXAMPLES/"13_vlan_trunk.json")
        self.sim=NetworkSimulator(self.t)
        self.a,self.b,self.c,self.d=[next(d for d in self.t.devices if d.name==f"PC {i}") for i in range(1,5)]
        self.s,self.u=[next(d for d in self.t.devices if d.name==f"Switch {i}") for i in (1,2)]
        self.link=next(c for c in self.t.cables if {c.source_id,c.target_id}=={self.s.id,self.u.id})

    def test_tags_and_isolation(self):
        for a,b,vid in ((self.a,self.b,10),(self.c,self.d,20)):
            result=self.sim.ping(a.id,b.ip_address,1)
            self.assertTrue(result.success,result.lines)
            tx=[e for e in result.events if e.kind=="transmit"]
            self.assertTrue(any(e.cable_id==self.link.id for e in tx))
            self.assertTrue(all(e.frame.vlan_tag==(vid if e.cable_id==self.link.id else None) for e in tx))
        self.assertFalse(self.sim.ping(self.a.id,self.d.ip_address,1).success)

    def test_native(self):
        for sw in (self.s,self.u):
            set_trunk(sw,"port24",native=10)
        result=self.sim.ping(self.a.id,self.b.ip_address,1)
        self.assertTrue(result.success,result.lines)
        self.assertTrue(all(e.frame.vlan_tag is None for e in result.events if e.kind=="transmit"))
        result=self.sim.ping(self.c.id,self.d.ip_address,1)
        self.assertTrue(result.success,result.lines)
        self.assertTrue(any(e.kind=="transmit" and e.cable_id==self.link.id and e.frame.vlan_tag==20 for e in result.events))

    def test_allowed(self):
        set_trunk(self.u,"port24",allowed=[20])
        self.assertFalse(self.sim.ping(self.a.id,self.b.ip_address,1).success)
        self.assertTrue(self.sim.ping(self.c.id,self.d.ip_address,1).success)

    def test_access_rejects_tag(self):
        set_mode(self.u,"port24","access")
        result=self.sim.ping(self.a.id,self.b.ip_address,1)
        self.assertFalse(result.success)
        self.assertTrue(any("Tagged frame rejected" in e.message for e in result.events))

    def test_native_mismatch(self):
        set_trunk(self.s,"port24",native=10)
        set_trunk(self.u,"port24",native=20)
        result=self.sim.ping(self.a.id,self.d.ip_address,1)
        self.assertTrue(result.success,result.lines)
        self.assertTrue(any(e.kind=="warning" and "native VLAN mismatch" in e.message for e in result.events))

    def test_persistence(self):
        t=Topology.from_dict(self.t.to_dict())
        self.assertEqual(t.to_dict(),self.t.to_dict())
        self.assertTrue(NetworkSimulator(t).ping(self.a.id,self.b.ip_address,1).success)

    def test_console_and_validation(self):
        proc=CommandProcessor(self.sim)
        self.assertEqual(parse_allowed("10,20-22"),[10,20,21,22])
        self.assertIsNone(parse_allowed("all"))
        self.assertIn("updated",proc.execute(self.u.id,"switchport port24 trunk allowed vlan 20")[0][0])
        self.assertFalse(self.sim.ping(self.a.id,self.b.ip_address,1).success)
        self.assertTrue(any("20" in x for x in proc.execute(self.u.id,"show interfaces trunk")[0]))
        self.assertIn("error",proc.execute(self.u.id,"switchport port24 trunk native vlan 4095")[0][0])

    def test_v3_migration(self):
        data=self.t.to_dict()
        data["format_version"]=3
        for dev in data["devices"]:
            dev.pop("trunks")
        t=Topology.from_dict(data)
        self.assertFalse(t.get_device(self.s.id).trunks)
        self.assertEqual(t.to_dict()["format_version"],10)

