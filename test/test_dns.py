import unittest
from pathlib import Path
from pynetlab.storage import load_topology
from pynetlab.models import Topology
from pynetlab.networking import NetworkSimulator
from pynetlab.commands import CommandProcessor
from pynetlab.dns import configure_records,answer

class DNSTests(unittest.TestCase):
    def load(self,num=29):
        path=next((Path(__file__).resolve().parents[1]/"examples").glob(str(num)+"_*.json"))
        t=load_topology(path)
        return t,NetworkSimulator(t)
    def test_a_query_response(self):
        t,sim=self.load()
        result,ip=sim.dns_lookup("a","WEB.CAMPUS.TEST.")
        self.assertTrue(result.success,result.lines)
        self.assertEqual(ip,"192.168.1.2")
        frames=[e.frame for e in result.events if e.kind=="transmit" and e.frame and e.frame.udp]
        self.assertTrue(any(f.udp.destination_port==53 for f in frames))
        self.assertTrue(any(f.udp.source_port==53 for f in frames))
        self.assertEqual(len({f.udp.transaction_id for f in frames}),1)
    def test_alias_ptr(self):
        t,sim=self.load(30)
        self.assertEqual(sim.dns_lookup("a","www.campus.test")[1],"192.168.1.2")
        self.assertEqual(sim.dns_lookup("a","192.168.1.2")[1],"web.campus.test")
    def test_nxdomain(self):
        t,sim=self.load()
        result,ip=sim.dns_lookup("a","absent.campus.test")
        self.assertFalse(result.success)
        self.assertIsNone(ip)
        self.assertTrue(any("NXDOMAIN" in x for x in result.lines))
        self.assertTrue(any(e.frame and e.frame.udp and ("RCODE","NXDOMAIN") in e.frame.udp.data for e in result.events))
    def test_cache_expiry_and_flush(self):
        t,sim=self.load(30)
        clock=[1000]
        sim.dns_clock=lambda:clock[0]
        self.assertTrue(sim.dns_lookup("a","www.campus.test")[0].success)
        hit=sim.dns_lookup("a","www.campus.test")[0]
        self.assertTrue(any("cache hit" in x for x in hit.lines))
        self.assertFalse(any(e.kind=="transmit" for e in hit.events))
        clock[0]+=121
        self.assertTrue(any(e.kind=="transmit" for e in sim.dns_lookup("a","www.campus.test")[0].events))
        CommandProcessor(sim).execute("a","ipconfig /flushdns")
        self.assertNotIn("a",sim.dns_cache)
    def test_hostname_diagnostics(self):
        t,sim=self.load()
        c=CommandProcessor(sim)
        lines,_=c.execute("a","ping web.campus.test")
        self.assertTrue(any("0% loss" in x for x in lines))
        self.assertTrue(any(e.frame and e.frame.payload=="DNS Query" for e in sim.events))
        self.assertTrue(any(e.frame and e.frame.payload=="ICMP Echo Request" for e in sim.events))
        self.assertIn("Trace complete.",c.execute("a","tracert web.campus.test")[0])
    def test_wrong_dns_and_repair(self):
        t,sim=self.load(31)
        self.assertTrue(sim.ping("a","192.168.1.2",1).success)
        self.assertFalse(sim.dns_lookup("a","web.campus.test")[0].success)
        c=CommandProcessor(sim)
        c.execute("a","dns-server 192.168.1.2")
        self.assertTrue(sim.dns_lookup("a","web.campus.test")[0].success)
    def test_service_disabled(self):
        t,sim=self.load()
        t.get_device("s").services["dns"]=False
        self.assertFalse(sim.dns_lookup("a","web.campus.test")[0].success)
    def test_return_path(self):
        t,sim=self.load(32)
        self.assertTrue(sim.dhcp_renew("a").success)
        t.get_device("s").default_gateway=""
        self.assertFalse(sim.dns_lookup("a","web.campus.test")[0].success)
    def test_campus(self):
        t,sim=self.load(32)
        for cid in ("a","b"):
            self.assertTrue(sim.dhcp_renew(cid).success)
            result,ip=sim.dns_lookup(cid,"web.campus.test")
            self.assertTrue(result.success,result.lines)
            self.assertEqual(ip,"192.168.30.2")
            self.assertTrue(any(e.frame and e.frame.udp and e.frame.ttl==127 for e in result.events))
    def test_persistence_and_validation(self):
        t,sim=self.load()
        server=t.get_device("s")
        self.assertEqual(Topology.from_dict(t.to_dict()).get_device("s").dns_records,server.dns_records)
        with self.assertRaises(ValueError): configure_records(server,[dict(name="bad name",type="A",value="1.2.3.4")])
        with self.assertRaises(ValueError): configure_records(server,[dict(name="a.test",type="A",value="1.2.3.4"),dict(name="a.test",type="CNAME",value="b.test")])
    def test_alias_cycle_and_nodata(self):
        records=[dict(name="a.test",type="CNAME",value="b.test",ttl=60),dict(name="b.test",type="CNAME",value="a.test",ttl=60)]
        self.assertEqual(answer(records,"a.test","A")[0],"SERVFAIL")
        self.assertEqual(answer(records,"a.test","PTR")[0],"NOERROR")
    def test_record_console(self):
        t,sim=self.load()
        c=CommandProcessor(sim)
        c.execute("s","dns-record files.campus.test A 192.168.1.2 60")
        self.assertEqual(sim.dns_lookup("a","files.campus.test")[1],"192.168.1.2")
        c.execute("s","no dns-record files.campus.test A")
        self.assertFalse(sim.dns_lookup("a","files.campus.test",use_cache=False)[0].success)
