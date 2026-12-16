import json
import unittest
from pathlib import Path

from pynetlab.commands import CommandProcessor
from pynetlab.education import matches
from pynetlab.models import Topology
from pynetlab.networking import NetworkSimulator
from pynetlab.ospf import configure_ospf
from pynetlab.storage import load_topology
from pynetlab.vlans import assign_port

DEST="192.168.30.10"

class OSPFTests(unittest.TestCase):
    def lab(self,number=64):
        t=load_topology(next((Path(__file__).resolve().parents[1]/"examples").glob(f"{number}_*.json")))
        s=NetworkSimulator(t)
        return t,s,CommandProcessor(s)

    def route(self,t,s,router="r1",dest=DEST):
        return s.lookup_route(t.get_device(router),dest)

    def cable(self,t,id,enabled):
        next(c for c in t.cables if c.id==id).enabled=enabled

    def test_weighted_path_not_fewest_hops(self):
        t,s,c=self.lab()
        net,port,hop,cost,kind=self.route(t,s)
        self.assertEqual((str(net),port.name,hop,cost,kind),("192.168.30.0/24","eth1","10.0.12.2",21,"O"))
        self.assertTrue(s.ping("pc1",DEST,1).success)
        self.assertIn("Router 2"," ".join(s.trace_route("pc1",DEST).lines))

    def test_cost_command_changes_path(self):
        t,s,c=self.lab()
        c.execute("r1","ospf interface eth2 cost 5")
        self.assertEqual(self.route(t,s)[2:],("10.0.13.2",6,"O"))
        self.assertTrue(s.ping("pc1",DEST,1).success)

    def test_spf_order_and_trace(self):
        t,s,c=self.lab()
        lines,_=c.execute("r1","show ip ospf spf")
        self.assertIn("distance 20",lines[-1])
        self.assertEqual([e.target_id for e in s.events],["r1","r2","r3"])
        self.assertTrue(all(matches(e,"OSPF") for e in s.events))
        res=s.ping("pc1",DEST,1)
        self.assertTrue(any(e.kind=="ospf_neighbor" for e in res.events))
        self.assertTrue(any(e.kind=="ospf_lsa" for e in res.events))
        self.assertTrue(any(e.kind=="route" and matches(e,"OSPF") for e in res.events))

    def test_link_failure_and_recovery(self):
        t,s,c=self.lab(65)
        self.assertEqual(self.route(t,s)[2:],("10.0.12.2",11,"O"))
        self.assertTrue(s.ping("pc1",DEST,1).success)
        self.cable(t,"r1-r2",False)
        self.assertEqual(self.route(t,s)[2:],("10.0.14.2",31,"O"))
        res=s.ping("pc1",DEST,1)
        self.assertTrue(res.success)
        self.assertTrue(any("reconverged" in msg for msg in res.trace))
        self.cable(t,"r1-r2",True)
        self.assertEqual(self.route(t,s)[2:],("10.0.12.2",11,"O"))
        self.assertTrue(s.ping("pc1",DEST,1).success)

    def test_partition_withdraws_routes_and_lsas(self):
        t,s,c=self.lab(65)
        self.cable(t,"r1-r2",False)
        self.cable(t,"r1-r4",False)
        self.assertIsNone(self.route(t,s))
        self.assertFalse(s.ping("pc1",DEST,1).success)
        self.assertNotIn("Router 3"," ".join(c.execute("r1","show ip ospf database")[0]))

    def test_stub_failure_withdraws_advertisement(self):
        t,s,c=self.lab()
        self.cable(t,"pc2-r3",False)
        self.assertIsNone(self.route(t,s))

    def test_passive_suppresses_adjacency(self):
        t,s,c=self.lab(66)
        self.assertTrue(s.ping("pc1",DEST,1).success)
        c.execute("r1","ospf passive eth1 on")
        self.assertIsNone(self.route(t,s))
        self.assertIn("No OSPF neighbors",c.execute("r1","show ip ospf neighbor")[0][0])
        c.execute("r1","ospf passive eth1 off")
        self.assertTrue(s.ping("pc1",DEST,1).success)

    def test_switch_vlan_isolation_and_restore(self):
        t,s,c=self.lab(66)
        self.assertTrue(s.ping("pc1",DEST,1).success)
        assign_port(t.get_device("sw"),"port2",20)
        self.assertIsNone(self.route(t,s))
        self.assertFalse(s.ping("pc1",DEST,1).success)
        assign_port(t.get_device("sw"),"port2",10)
        self.assertTrue(s.ping("pc1",DEST,1).success)

    def test_interface_shutdown_and_enable(self):
        t,s,c=self.lab(66)
        p=t.get_device("r1").interfaces[1]
        p.enabled=False
        self.assertIsNone(self.route(t,s))
        p.enabled=True
        self.assertTrue(s.ping("pc1",DEST,1).success)

    def test_mask_mismatch(self):
        t,s,c=self.lab(66)
        p=t.get_device("r3").interfaces[1]
        p.subnet_mask="255.255.255.0"
        self.assertIsNone(self.route(t,s))

    def test_equal_cost_deterministic_choice(self):
        t,s,c=self.lab(65)
        for router,port in [("r1","eth2"),("r4","eth1")]:
            c.execute(router,f"ospf interface {port} cost 5")
        self.assertEqual(self.route(t,s)[2:],("10.0.12.2",11,"O"))
        t.devices.reverse()
        t.cables.reverse()
        self.assertEqual(self.route(t,s)[2:],("10.0.12.2",11,"O"))

    def test_connected_static_and_longest_prefix_preference(self):
        t,s,c=self.lab()
        self.assertEqual(self.route(t,s,dest="10.0.13.2")[4],"C")
        r=t.get_device("r1")
        t.add_static_route("r1","192.168.30.0/24","10.0.13.2",r.interfaces[2].id,65535)
        self.assertEqual(self.route(t,s)[2:],("10.0.13.2",65535,"S"))
        t.remove_static_route("r1","192.168.30.0/24","10.0.13.2",r.interfaces[2].id)
        t.add_static_route("r1","0.0.0.0/0","10.0.13.2",r.interfaces[2].id)
        self.assertEqual(self.route(t,s)[4],"O")

    def test_duplicate_router_id(self):
        t,s,c=self.lab(66)
        self.assertIn("unique",c.execute("r3","ospf enable 1.1.1.1")[0][0])
        r=t.get_device("r3")
        configure_ospf(r,{**r.ospf,"router_id":"1.1.1.1"})
        self.assertIsNone(self.route(t,s))
        self.assertIn("duplicate",c.execute("r1","show ip ospf neighbor")[0][0])

    def test_persistence_and_disable(self):
        t,s,c=self.lab()
        data=json.loads(json.dumps(t.to_dict()))
        self.assertEqual(data["format_version"],10)
        new=Topology.from_dict(data)
        self.assertEqual(new.get_device("r1").ospf,t.get_device("r1").ospf)
        self.assertTrue(NetworkSimulator(new).ping("pc1",DEST,1).success)
        c.execute("r3","ospf disable")
        self.assertIsNone(self.route(t,s))

    def test_invalid_config_is_atomic(self):
        t,s,c=self.lab()
        r=t.get_device("r1")
        old=r.ospf
        for cost in (0,65536,-1):
            self.assertIn("error",c.execute("r1",f"ospf interface eth1 cost {cost}")[0][0])
            self.assertEqual(r.ospf,old)
        with self.assertRaises(ValueError):
            configure_ospf(t.get_device("pc1"),old)
        self.assertEqual(self.route(t,s)[4],"O")

    def test_ospf_subinterfaces_and_tags(self):
        from pynetlab.subinterfaces import configure_subinterface,remove_subinterface
        from pynetlab.vlans import set_mode,set_trunk
        t,s,c=self.lab(66)
        sw=t.get_device("sw")
        for did,port,ip in [("r1","port1","10.0.13.1"),("r3","port2","10.0.13.2")]:
            router=t.get_device(did)
            c.execute(did,"ospf interface eth1 remove")
            configure_subinterface(router,"eth1",10,ip,"255.255.255.252")
            c.execute(did,"ospf interface eth1.10 cost 10")
            set_mode(sw,port,"trunk")
            set_trunk(sw,port,allowed=[10])
        self.assertEqual(self.route(t,s)[1].name,"eth1.10")
        self.assertTrue(s.ping("pc1",DEST,1).success)
        with self.assertRaises(ValueError):
            remove_subinterface(t.get_device("r1"),"eth1.10")
        set_trunk(sw,"port2",allowed=[20])
        self.assertIsNone(self.route(t,s))
