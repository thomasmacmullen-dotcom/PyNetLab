"""Educational stateful transit firewall. No real traffic or operating system changes."""
from dataclasses import dataclass,field
from .acl import evaluate,format_rule

def configure_firewall(device,enabled=False,inside=None,policy=None):
    if type(enabled) is not bool or not isinstance(inside,list) or any(not isinstance(v,str) for v in inside):
        raise ValueError("Invalid firewall settings.")
    if len(set(inside))!=len(inside): raise ValueError("Duplicate inside interface.")
    if device.device_type!="router" and (enabled or inside or policy is not None): raise ValueError("Firewall requires a router.")
    for iid in inside: device.interface(iid)
    if policy is not None and (type(policy) is not int or not 100<=policy<=199 or policy not in device.access_lists):
        raise ValueError("Firewall policy must reference an existing extended ACL.")
    if enabled and not inside: raise ValueError("Configure at least one inside interface.")
    device.firewall_enabled=enabled
    device.firewall_inside=list(inside)
    device.firewall_policy=policy

@dataclass
class Session:
    phase:str
    last:int
    fin:set=field(default_factory=set)
    fin_acked:set=field(default_factory=set)
    sequence:object=None
    reply_sequence:object=None

def signature(device):
    return (device.firewall_enabled,tuple(sorted(device.firewall_inside)),device.firewall_policy,
            repr(device.access_lists.get(device.firewall_policy,[])))

def clear_firewall(sim,device,statistics=False):
    sim.firewall_sessions.pop(device.id,None)
    sim.firewall_signatures.pop(device.id,None)
    if statistics: sim.firewall_stats.pop(device.id,None)

def state_table(sim,device):
    sig=signature(device)
    if sim.firewall_signatures.get(device.id)!=sig:
        clear_firewall(sim,device)
        sim.firewall_signatures[device.id]=sig
    return sim.firewall_sessions.setdefault(device.id,{})

def firewall_lines(sim,device):
    ports=[p.name for p in device.interfaces if p.id in device.firewall_inside]
    counts=sim.firewall_stats.get(device.id,{})
    return [f"Firewall {'enabled' if device.firewall_enabled else 'disabled'}; inside: {', '.join(ports) or 'none'}; policy: {device.firewall_policy or 'allow inside initiation'}",
            f"New {counts.get('new',0)}; tracked {counts.get('tracked',0)}; denied {counts.get('deny',0)}; expired {counts.get('expired',0)}; closed {counts.get('closed',0)}"]

def session_lines(sim,device):
    table=state_table(sim,device)
    return [f"{key[0].upper()} {key[1]}:{key[2]} -> {key[3]}:{key[4]} | {row.phase} | last packet {row.last}"
            for key,row in table.items()] or ["No firewall sessions."]

def firewall_decide(sim,device,incoming,outgoing,source,destination,protocol,sport,dport,payload,sequence,tcp,trace,Event,frame):
    """Return (allowed, commit callback). Commit only after outgoing hop delivery."""
    if not device.firewall_enabled: return True,lambda:None
    table=state_table(sim,device)
    counts=sim.firewall_stats.setdefault(device.id,{})
    sim.firewall_tick+=1
    tick=sim.firewall_tick
    def count(name): counts[name]=counts.get(name,0)+1
    for key,row in list(table.items()):
        timeout=128 if key[0]=="tcp" and row.phase=="ESTABLISHED" else 32
        if tick-row.last>timeout:
            del table[key]
            count("expired")
    inside_in=incoming.id in device.firewall_inside
    inside_out=outgoing.id in device.firewall_inside
    def event(kind,reason):
        msg=f"{device.name} firewall {incoming.name}->{outgoing.name}: {reason}; {protocol.upper()} {source}:{sport if sport is not None else '-'} -> {destination}:{dport if dport is not None else '-'}"
        trace.append(msg)
        sim.events.append(Event("firewall_"+kind,msg,target_id=device.id,frame=frame))
    def deny(reason):
        count("deny")
        event("deny",reason)
        return False,lambda:None
    if inside_in==inside_out:
        # Inside-to-inside routing is not filtered; outside-to-outside is denied.
        if inside_in: return True,lambda:None
        return deny("outside-to-outside transit denied")
    if protocol=="icmp":
        if payload not in ("ICMP Echo Request","ICMP Echo Reply") or sequence is None:
            return deny("only tracked ICMP echo is supported")
        sport=dport=sequence
    elif protocol not in ("tcp","udp") or sport is None or dport is None:
        return deny("unsupported or missing transport metadata")
    forward=(protocol,str(source),sport,str(destination),dport,incoming.id,outgoing.id)
    reverse=(protocol,str(destination),dport,str(source),sport,outgoing.id,incoming.id)
    key=forward if inside_in else reverse
    row=table.get(key)
    flags=set(tcp.flags) if tcp is not None else set()
    if row is None:
        if not inside_in: return deny("unsolicited outside traffic")
        if protocol=="tcp" and flags!={"SYN"}: return deny("new TCP session requires SYN")
        if protocol=="icmp" and payload!="ICMP Echo Request": return deny("new ICMP session requires echo request")
        if device.firewall_policy is not None:
            allowed,_=evaluate(device.access_lists.get(device.firewall_policy,[]),source,destination,protocol,
                               sport if protocol!="icmp" else None,dport if protocol!="icmp" else None)
            if not allowed: return deny("inside initiation policy denied")
        if len(table)>=1024: return deny("session table full")
        def commit_new():
            table[key]=Session("SYN_SENT" if protocol=="tcp" else "ACTIVE",tick,sequence=tcp.sequence if tcp else None)
            count("new")
        event("permit","new inside session")
        return True,commit_new
    phase=row.phase
    fin=set(row.fin)
    fin_acked=set(row.fin_acked)
    reply_sequence=row.reply_sequence
    close=False
    if protocol=="tcp":
        if "RST" in flags:
            if phase=="SYN_SENT" and (inside_in or "ACK" not in flags or tcp.acknowledgment!=row.sequence+1):
                return deny("unexpected reset during handshake")
            close=True
        elif phase=="SYN_SENT":
            if inside_in and flags=={"SYN"} and tcp.sequence==row.sequence: pass
            elif not inside_in and flags=={"SYN","ACK"} and tcp.acknowledgment==row.sequence+1:
                phase="SYN_ACK"
                reply_sequence=tcp.sequence
            else: return deny("TCP handshake state mismatch")
        elif phase=="SYN_ACK":
            if not inside_in and flags=={"SYN","ACK"} and tcp.sequence==reply_sequence and tcp.acknowledgment==row.sequence+1: pass
            elif inside_in and flags=={"ACK"} and tcp.acknowledgment==reply_sequence+1 and tcp.sequence==row.sequence+1:
                phase="ESTABLISHED"
            else: return deny("TCP handshake state mismatch")
        else:
            if "SYN" in flags: return deny("unexpected SYN in established session")
            side="inside" if inside_in else "outside"
            peer="outside" if inside_in else "inside"
            if "ACK" in flags and peer in fin: fin_acked.add(peer)
            if "FIN" in flags: fin.add(side)
            if fin=={"inside","outside"} and fin_acked==fin: close=True
            elif fin: phase="CLOSING"
    elif protocol=="icmp":
        if not inside_in and payload=="ICMP Echo Reply": close=True
        elif not inside_in or payload!="ICMP Echo Request": return deny("ICMP direction mismatch")
    def commit_existing():
        count("tracked")
        if close:
            table.pop(key,None)
            count("closed")
        else:
            row.phase,row.last,row.fin,row.fin_acked,row.reply_sequence=phase,tick,fin,fin_acked,reply_sequence
    event("permit","tracked "+("return" if not inside_in else "forward")+" traffic ("+phase+")")
    return True,commit_existing
