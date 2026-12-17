import unittest
from pynetlab.models import Topology
from pynetlab.networking import NetworkSimulator

class InterfaceTests(unittest.TestCase):
    def test_port_counts_and_unique_macs(self):
        t = Topology()
        a,s,r = [t.add_device(k) for k in ("pc","switch","router")]
        self.assertEqual([len(d.interfaces) for d in (a,s,r)], [1,24,4])
        self.assertEqual(len({i.mac_address for d in t.devices for i in d.interfaces}),29)

    def test_explicit_ports_and_reuse(self):
        t = Topology()
        a,b,r = [t.add_device(k) for k in ("pc","pc","router")]
        c = t.connect(a.id,r.id,target_interface_id=r.interfaces[2].id)
        self.assertEqual(c.target_interface_id,r.interfaces[2].id)
        with self.assertRaises(ValueError):
            t.connect(b.id,r.id,target_interface_id=r.interfaces[2].id)
        t.remove_cable(c.id)
        t.connect(b.id,r.id,target_interface_id=r.interfaces[2].id)

    def test_interface_state_blocks_frames(self):
        t = Topology()
        a,b = [t.add_device("pc") for _ in range(2)]
        t.connect(a.id,b.id)
        t.update_interface(a.id,a.interfaces[0].id,a.ip_address,a.subnet_mask,False)
        self.assertFalse(NetworkSimulator(t).ping(a.id,b.ip_address,1).success)

    def test_migration(self):
        data = {"format_version":1,"devices":[{"id":"a","name":"PC","device_type":"pc","ip_address":"10.0.0.1"},{"id":"r","name":"Router","device_type":"router","ip_address":"10.0.0.254"}],"cables":[{"id":"c","source_id":"a","target_id":"r","enabled":False}]}
        t = Topology.from_dict(data)
        self.assertEqual(t.get_device("r").interfaces[0].ip_address,"10.0.0.254")
        self.assertFalse(t.cable_active(t.cables[0]))
        self.assertEqual(t.to_dict()["format_version"],11)
        self.assertEqual(Topology.from_dict(t.to_dict()).to_dict(),t.to_dict())

