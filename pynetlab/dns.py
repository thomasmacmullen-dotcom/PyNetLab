"""Local authoritative DNS simulation, UDP delivery and positive client cache."""
from dataclasses import dataclass
from ipaddress import IPv4Address
from time import monotonic
import re
from .services import HOST_TYPES,UDPDatagram

def hostname(value):
    if not isinstance(value,str): raise ValueError("Hostname must be text.")
    name=value.rstrip(".").lower()
    if len(name)>253 or not name or any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?",label) for label in name.split(".")):
        raise ValueError("Invalid DNS hostname.")
    return name

def reverse_name(value):
    try: return IPv4Address(value).reverse_pointer
    except ValueError: return hostname(value)

def configure_records(device,records):
    if not isinstance(records,list) or (records and device.device_type!="server"):
        raise ValueError("DNS records require a server and a list.")
    clean=[]
    seen=set()
    for raw in records:
        try:
            kind=raw["type"].upper()
            name=reverse_name(raw["name"]) if kind=="PTR" else hostname(raw["name"])
            if kind not in ("A","CNAME","PTR"): raise ValueError("Supported records: A, CNAME, PTR.")
            if kind=="PTR" and not name.endswith(".in-addr.arpa"): raise ValueError("PTR requires IPv4 or reverse name.")
            value=str(IPv4Address(raw["value"])) if kind=="A" else hostname(raw["value"])
            ttl=raw.get("ttl",300)
            if type(ttl) is not int or not 0<=ttl<=86400: raise ValueError("TTL must be 0–86400 seconds.")
            if (name,kind) in seen: raise ValueError("Duplicate record (one value per name/type in this model).")
            if any(r["name"]==name and (kind=="CNAME" or r["type"]=="CNAME") for r in clean): raise ValueError("CNAME cannot coexist with other records at its owner.")
            seen.add((name,kind))
            clean.append(dict(name=name,type=kind,value=value,ttl=ttl))
        except (KeyError,TypeError,AttributeError) as exc: raise ValueError(f"Invalid DNS record: {exc}") from exc
    device.dns_records=clean

def record_lines(device):
    return [f"{device.name} DNS records", *[f"{r['name']} {r['ttl']} IN {r['type']} {r['value']}" for r in device.dns_records]] if device.dns_records else [f"{device.name}: No DNS records configured."]

def answer(records,name,kind):
    table={(r["name"],r["type"]):r for r in records}
    chain=[]
    visited=set()
    current=name
    for _ in range(16):
        if current in visited: return "SERVFAIL",[],0
        visited.add(current)
        exact=table.get((current,kind))
        if exact:
            chain.append(exact)
            return "NOERROR",chain,min(r["ttl"] for r in chain)
        alias=table.get((current,"CNAME"))
        if alias and kind=="A":
            chain.append(alias)
            current=alias["value"]
            continue
        return ("NOERROR" if any(r["name"]==current for r in records) else "NXDOMAIN"),chain,0
    return "SERVFAIL",[],0

@dataclass(frozen=True)
class CachedAnswer:
    records:tuple
    expires:float

class DNS:
    def dns_cache_lines(self,client):
        now=self.dns_clock()
        cache=self.dns_cache.get(client.id,{})
        for key,entry in list(cache.items()):
            if entry.expires<=now: cache.pop(key,None)
        lines=[f"{client.name} DNS cache"]
        for (server,name,kind),entry in sorted(cache.items()):
            lines.append(f"{name} {kind}: {entry.records[-1][2]} (TTL {max(0,int(entry.expires-now))}s; server {server})")
        return lines if len(lines)>1 else lines+["No cached records."]

    def _dns_exchange(self,source,target,datagram,trace):
        from .networking import EthernetFrame,SimulationEvent
        origin=self._origin_ip(source,target.ip_address)
        _,recipient,_=self._forward_ip(source,origin,target.ip_address,datagram.message_type,None,128,trace,EthernetFrame,SimulationEvent,udp=datagram)
        if recipient.id!=target.id: raise ValueError("DNS datagram did not reach intended endpoint.")

    def dns_lookup(self,client_id,query,kind=None,server_ip=None,use_cache=True):
        from .networking import SimulationResult,SimulationEvent
        self.events=[]
        trace=[]
        try:
            client=self.topology.get_device(client_id)
            if client.device_type not in HOST_TYPES: raise ValueError("DNS requires a PC or server.")
            if kind is None:
                try: IPv4Address(query); kind="PTR"
                except ValueError: kind="A"
            kind=kind.upper()
            if kind not in ("A","PTR","CNAME"): raise ValueError("Query type must be A, PTR or CNAME.")
            name=reverse_name(query) if kind=="PTR" else hostname(query)
            server_ip=str(IPv4Address(server_ip or client.dns_server)) if server_ip or client.dns_server else ""
            if not server_ip: raise ValueError("No DNS server configured.")
            key=(server_ip,name,kind)
            cache=self.dns_cache.setdefault(client.id,{})
            entry=cache.get(key)
            now=self.dns_clock()
            if entry and entry.expires<=now: cache.pop(key,None); entry=None
            if use_cache and entry:
                msg=f"DNS cache hit: {name} {kind} -> {entry.records[-1][2]}"
                trace.append(msg)
                self.events.append(SimulationEvent("dns",msg,target_id=client.id))
                return SimulationResult(True,[msg,*[f"{a} {b} {v}" for a,b,v in entry.records]],trace,list(self.events)),entry.records[-1][2]
            server,_=self.endpoint(server_ip)
            if server is None or server.device_type!="server": raise ValueError("DNS server address does not identify a server.")
            self.dns_xid=(self.dns_xid+1)&0xffff
            xid=self.dns_xid
            sport=49152+xid%16384
            q=UDPDatagram(sport,53,"DNS Query",xid,(("Question",name),("QTYPE",kind)))
            self.events.append(SimulationEvent("dns",f"{client.name}: DNS query {name} {kind}",source_id=client.id))
            if client.id!=server.id: self._dns_exchange(client,server,q,trace)
            else: trace.append("Local DNS lookup on server; no wire transmission.")
            if not server.services.get("dns"): raise ValueError("DNS service disabled; no response.")
            status,records,ttl=answer(server.dns_records,name,kind)
            data=[("Question",name),("QTYPE",kind),("RCODE",status)]
            data.extend(("Answer",f"{r['name']} {r['ttl']} {r['type']} {r['value']}") for r in records)
            response=UDPDatagram(53,sport,"DNS Response",xid,tuple(data))
            if client.id!=server.id: self._dns_exchange(server,client,response,trace)
            self.events.append(SimulationEvent("dns",f"{server.name}: DNS response {status}",target_id=client.id))
            if status!="NOERROR" or not records or records[-1]["type"]!=kind:
                reason=status if status!="NOERROR" else "NODATA"
                return SimulationResult(False,[f"DNS lookup failed: {reason} ({name} {kind})"],trace,list(self.events)),None
            rows=tuple((r["name"],r["type"],r["value"]) for r in records)
            if use_cache and ttl>0: cache[key]=CachedAnswer(rows,self.dns_clock()+ttl)
            lines=[f"Server: {server.name} ({server_ip})",f"DNS answer: {name} {kind}",*[f"{a} {b} {v}" for a,b,v in rows]]
            return SimulationResult(True,lines,trace,list(self.events)),rows[-1][2]
        except (ValueError,KeyError) as exc:
            msg=f"DNS lookup failed: {exc}"
            self.events.append(SimulationEvent("drop",msg,target_id=client_id))
            return SimulationResult(False,[msg],trace,list(self.events)),None
