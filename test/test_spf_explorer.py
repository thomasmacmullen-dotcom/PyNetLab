import csv
from io import StringIO
from pathlib import Path
import unittest

from pynetlab.storage import load_topology
from pynetlab.networking import NetworkSimulator
from pynetlab.ospf import shortest_paths
from pynetlab.spf_explorer import build_run,comparison,export_csv

EXAMPLES=Path(__file__).resolve().parents[1]/"examples"

class SPFExplorerTests(unittest.TestCase):
    def lab(self,num=64):
        t=load_topology(next(EXAMPLES.glob(f"{num}_*.json")))
        return t,NetworkSimulator(t)

    def node(self,run,step,router):
        return next(n for n in run.frames[step].nodes if n.router==router)

    def test_initial_state(self):
        t,s=self.lab()
        r=build_run(s,"r1")
        self.assertIsNone(r.frames[0].current)
        self.assertEqual(self.node(r,0,"r1").distance,0)
        self.assertIsNone(self.node(r,0,"r2").distance)
        self.assertFalse(any(n.settled for n in r.frames[0].nodes))

    def test_real_relaxation_and_predecessor(self):
        t,s=self.lab()
        r=build_run(s,"r1")
        self.assertEqual(self.node(r,1,"r3").distance,30)
        self.assertEqual(self.node(r,1,"r3").predecessor,"r1")
        self.assertEqual(self.node(r,2,"r3").distance,20)
        self.assertEqual(self.node(r,2,"r3").predecessor,"r2")
        self.assertEqual(self.node(r,2,"r3").incoming.cost,10)
        change=next(rel for rel in r.frames[2].relaxations if rel.edge.peer=="r3")
        self.assertEqual((change.previous,change.candidate,change.outcome),(30,20,"updated"))
        self.assertTrue(self.node(r,3,"r3").settled)

    def test_trace_matches_operational_all_roots(self):
        for number in (64,65,66,67):
            t,s=self.lab(number)
            area=s.ospf_area()
            for root,operational in area.trees.items():
                with self.subTest(lab=number,root=root):
                    r=build_run(s,root)
                    self.assertEqual({k:v for k,v in r.distances().items() if v is not None},operational.distances)
                    self.assertEqual({n.router:n.predecessor for n in r.frames[-1].nodes if n.predecessor},operational.parents)
                    self.assertEqual([f.current for f in r.frames[1:]],[p[0] for p in operational.steps])
                    self.assertFalse(operational.frames) # normal forwarding avoids history overhead

    def test_snapshots_frozen_after_change(self):
        t,s=self.lab()
        old=build_run(s,"r1")
        t.get_device("r1").ospf["interfaces"][t.get_device("r1").interfaces[2].id]["cost"]=5
        new=build_run(s,"r1")
        self.assertEqual(old.distances()["r3"],20)
        self.assertEqual(new.distances()["r3"],5)
        self.assertIn(("Router 3 (3.3.3.3)","20","5","-15"),comparison(old,new))

    def test_link_failure_recalculation(self):
        t,s=self.lab(65)
        old=build_run(s,"r1")
        next(c for c in t.cables if c.id=="r1-r2").enabled=False
        new=build_run(s,"r1")
        self.assertEqual(old.distances()["r3"],10)
        self.assertEqual(new.distances()["r3"],30)
        self.assertIn(("Router 3 (3.3.3.3)","10","30","+20"),comparison(old,new))

    def test_unreachable_component(self):
        t,s=self.lab(65)
        old=build_run(s,"r1")
        for c in t.cables:
            if c.id in ("r1-r2","r1-r4"): c.enabled=False
        new=build_run(s,"r1")
        self.assertEqual(len(new.frames),2)
        self.assertIsNone(new.distances()["r3"])
        self.assertIn(("Router 3 (3.3.3.3)","10","∞","unreachable"),comparison(old,new))

    def test_csv_records_frames_relaxations_routes(self):
        t,s=self.lab()
        r=build_run(s,"r1")
        rows=list(csv.DictReader(StringIO(export_csv(r))))
        self.assertTrue(any(row["record"]=="node" and row["step"]=="0" and row["distance"]=="∞" for row in rows))
        self.assertTrue(any(row["record"]=="relaxation" and row["previous"]=="30" and row["candidate"]=="20" for row in rows))
        self.assertTrue(any(row["record"]=="route" and row["prefix"]=="192.168.30.0/24" and row["distance"]=="21" for row in rows))

    def test_events_and_config_unchanged(self):
        t,s=self.lab()
        result=s.ping("pc1","192.168.30.10",1)
        before=t.to_dict()
        build_run(s,"r1")
        self.assertEqual(before,t.to_dict())
        self.assertEqual(s.events,result.events)

    def test_invalid_source(self):
        t,s=self.lab()
        with self.assertRaises(ValueError): build_run(s,"pc1")
        with self.assertRaises(ValueError): build_run(s,"unknown")

    def test_tie_and_non_improving_relaxation(self):
        t,s=self.lab(65)
        # Force equal transit paths; normal tie-breaking still applies.
        t.get_device("r1").ospf["interfaces"][t.get_device("r1").interfaces[2].id]["cost"]=5
        t.get_device("r4").ospf["interfaces"][t.get_device("r4").interfaces[1].id]["cost"]=5
        r=build_run(s,"r1")
        self.assertEqual(r.distances()["r3"],10)
        self.assertEqual(self.node(r,-1,"r3").predecessor,"r2")
        self.assertTrue(any(rel.outcome=="unchanged" and rel.candidate==rel.previous
                            for f in r.frames for rel in f.relaxations))
        self.assertTrue(any(rel.outcome=="already settled" for f in r.frames for rel in f.relaxations))

    def test_explorer_lab_multiple_improvements(self):
        t,s=self.lab(67)
        r=build_run(s,"r1")
        self.assertEqual(r.distances(),{"r1":0,"r2":7,"r3":9,"r4":13,"r5":15})
        self.assertTrue(s.ping("pc1","192.168.50.10",1).success)
        self.assertEqual(s.lookup_route(t.get_device("r1"),"192.168.50.10")[3],16)
        next(c for c in t.cables if c.id=="r3-r4").enabled=False
        new=build_run(s,"r1")
        self.assertEqual(new.distances()["r5"],21)
        self.assertTrue(s.ping("pc1","192.168.50.10",1).success)
