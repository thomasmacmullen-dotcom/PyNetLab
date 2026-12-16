import unittest,json
from pathlib import Path
from pynetlab.storage import load_topology
from pynetlab.models import Topology
from pynetlab.networking import NetworkSimulator
from pynetlab.commands import CommandProcessor
from pynetlab.port_security import configure_port_security,default_policy,state
from pynetlab.vlans import set_mode
from pynetlab.education import matches

class PortSecurityTests(unittest.TestCase):
    def lab(self,num=57):
        t=load_topology(next((Path(__file__).resolve().parents[1]/"examples").glob(str(num)+"_*.json")))
        return t,NetworkSimulator(t),t.get_device("d3")
    def config(self,sw,mode="restrict",static=None,sticky=False,maximum=1):
        configure_port_security(sw,{"d3-p0":{"maximum":maximum,"mode":mode,"sticky":sticky,"static":static or []}})
    def test_shutdown(self):
        t,s,sw=self.lab()
        self.assertFalse(s.ping("d1","192.168.1.11",1).success)
        row=state(s,sw,"d3-p0")
        self.assertTrue(row["shutdown"])
        self.assertEqual(row["violations"],1)
        self.assertTrue(any(matches(e,"Port security") for e in s.events))
        self.assertFalse(s.ping("d2","192.168.1.10",1).success)
        self.assertTrue(sw.interface("d3-p0").enabled)
    def test_recovery(self):
        t,s,sw=self.lab()
        self.assertFalse(s.ping("d1","192.168.1.11",1).success)
        p=CommandProcessor(s)
        p.execute("d3","port-security port1 recover")
        self.assertFalse(state(s,sw,"d3-p0")["shutdown"])
        self.assertFalse(s.ping("d1","192.168.1.11",1).success)
        self.assertEqual(state(s,sw,"d3-p0")["violations"],2)
        p.execute("d3","port-security port1 disable")
        self.assertTrue(s.ping("d1","192.168.1.11",1).success)
    def test_protect(self):
        t,s,sw=self.lab()
        self.config(sw,"protect",["02:00:00:00:02:00"])
        self.assertFalse(s.ping("d1","192.168.1.11",1).success)
        self.assertEqual(state(s,sw,"d3-p0")["violations"],0)
        self.assertFalse(any(e.kind=="port_security_violation" for e in s.events))
    def test_restrict(self):
        t,s,sw=self.lab()
        self.config(sw,"restrict",["02:00:00:00:02:00"])
        self.assertFalse(s.ping("d1","192.168.1.11",1).success)
        self.assertEqual(state(s,sw,"d3-p0")["violations"],1)
        self.assertFalse(state(s,sw,"d3-p0")["shutdown"])
    def test_static_permit(self):
        t,s,sw=self.lab()
        self.config(sw,static=["02:00:00:00:01:00"])
        self.assertTrue(s.ping("d1","192.168.1.11",1).success)
        self.assertFalse(state(s,sw,"d3-p0")["learned"])
    def test_sticky_save(self):
        t,s,sw=self.lab(58)
        self.assertTrue(s.ping("d1","192.168.1.11",1).success)
        self.assertEqual(state(s,sw,"d3-p0")["learned"],{"02:00:00:00:01:00"})
        p=CommandProcessor(s)
        p.execute("d3","port-security port1 save-sticky")
        self.assertEqual(sw.port_security["d3-p0"]["static"],["02:00:00:00:01:00"])
        copy=Topology.from_dict(json.loads(json.dumps(t.to_dict())))
        self.assertEqual(copy.get_device("d3").port_security,sw.port_security)
        self.assertTrue(NetworkSimulator(copy).ping("d1","192.168.1.11",1).success)
    def test_dynamic_limit(self):
        t,s,sw=self.lab()
        self.config(sw)
        self.assertTrue(s.ping("d1","192.168.1.11",1).success)
        t.get_device("d1").interfaces[0].mac_address="02:00:00:00:99:00"
        s.reset()
        self.assertFalse(s.ping("d1","192.168.1.11",1).success)
        self.assertEqual(state(s,sw,"d3-p0")["violations"],1)
    def test_duplicate_static(self):
        t,s,sw=self.lab()
        cfg={**default_policy(),"static":["02:00:00:00:01:00"]}
        with self.assertRaises(ValueError): configure_port_security(sw,{"d3-p0":cfg,"d3-p1":cfg})
    def test_trunk_validation(self):
        t,s,sw=self.lab()
        with self.assertRaises(ValueError): set_mode(sw,"port1","trunk")
        configure_port_security(sw,{})
        set_mode(sw,"port1","trunk")
        with self.assertRaises(ValueError): configure_port_security(sw,{"d3-p0":default_policy()})
    def test_console(self):
        t,s,sw=self.lab(58)
        p=CommandProcessor(s)
        p.execute("d3","port-security port1 maximum 2")
        p.execute("d3","port-security port1 mac 02:00:00:00:01:00")
        self.assertEqual(sw.port_security["d3-p0"]["maximum"],2)
        self.assertIn("02:00:00:00:01:00 static",str(p.execute("d3","show port-security")[0]))
        p.execute("d3","no port-security port1 mac 02:00:00:00:01:00")
        self.assertEqual(sw.port_security["d3-p0"]["static"],[])
    def test_runtime_not_saved(self):
        t,s,sw=self.lab(58)
        self.assertTrue(s.ping("d1","192.168.1.11",1).success)
        copy=Topology.from_dict(json.loads(json.dumps(t.to_dict())))
        self.assertFalse(state(NetworkSimulator(copy),copy.get_device("d3"),"d3-p0")["learned"])
    def test_secure_mac_move(self):
        t,s,sw=self.lab(58)
        cfg=default_policy()
        cfg["mode"]="restrict"
        cfg["static"]=["02:00:00:00:01:00"]
        configure_port_security(sw,{"d3-p0":cfg,"d3-p1":default_policy()})
        t.get_device("d2").interfaces[0].mac_address="02:00:00:00:01:00"
        self.assertFalse(s.ping("d2","192.168.1.10",1).success)
        self.assertTrue(state(s,sw,"d3-p1")["shutdown"])
