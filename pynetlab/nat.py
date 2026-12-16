"""Deterministic educational IPv4 NAT. All addresses and traffic are simulated."""
from ipaddress import IPv4Address,IPv4Network
from dataclasses import replace

def configure_nat(device,config):
    if not isinstance(config,dict): raise ValueError("Invalid NAT configuration.")
    if not config:
        device.nat={}
        return
    if device.device_type!="router" or set(config)!={"mode","inside","outside","static","pool"}:
        raise ValueError("NAT requires router mode, inside, outside, static and pool.")
    mode=config["mode"]
    inside=config["inside"]
    outside=config["outside"]
    if mode not in ("static","dynamic","pat") or not isinstance(inside,list) or not inside or any(not isinstance(x,str) for x in inside) or len(set(inside))!=len(inside) or outside in inside:
        raise ValueError("Invalid NAT mode or interface designations.")
    for iid in inside: device.interface(iid)
    port=device.interface(outside)
    if not port.ip_address: raise ValueError("Outside interface requires IPv4 address.")
    net=IPv4Network(f"{port.ip_address}/{port.subnet_mask}",strict=False)
    def address(value):
        ip=IPv4Address(value)
        if ip.is_unspecified or ip.is_multicast or ip.is_loopback: raise ValueError("Invalid NAT address.")
        return str(ip)
    def alias(value):
        ip=IPv4Address(address(value))
        if ip not in net or ip in (net.network_address,net.broadcast_address) or str(ip)==port.ip_address:
            raise ValueError("NAT alias must be an unused host address on outside subnet.")
        return str(ip)
    static=config["static"]
    pool=config["pool"]
    if not isinstance(static,dict) or not isinstance(pool,list): raise ValueError("Invalid NAT mappings.")
    static={address(k):alias(v) for k,v in static.items()}
    pool=[alias(v) for v in pool]
    if len(set(static.values()))!=len(static) or len(set(pool))!=len(pool) or len(pool)>256:
        raise ValueError("Duplicate or excessive NAT aliases.")
    if (mode=="static" and (not static or pool)) or (mode=="dynamic" and (static or not pool)) or (mode=="pat" and (static or len(pool)!=1)):
        raise ValueError("Static needs mappings; dynamic needs a pool; PAT needs one pool address.")
    device.nat={"mode":mode,"inside":list(inside),"outside":outside,"static":static,"pool":pool}

def aliases(device):
    cfg=device.nat
    return set(cfg.get("static",{}).values())|set(cfg.get("pool",[]))

def table(sim,device):
    sig=repr(device.nat)
    if sim.nat_signatures.get(device.id)!=sig:
        sim.nat_tables[device.id]={}
        sim.nat_signatures[device.id]=sig
    return sim.nat_tables.setdefault(device.id,{})

def clear_nat(sim,device):
    sim.nat_tables.pop(device.id,None)
    sim.nat_signatures.pop(device.id,None)

def nat_lines(sim,device):
    if not device.nat: return ["NAT disabled."]
    cfg=device.nat
    lines=[f"NAT {cfg['mode']}; outside {device.interface(cfg['outside']).name}; inside "+", ".join(device.interface(i).name for i in cfg["inside"])]
    lines.extend(f"Static {a} -> {b}" for a,b in cfg["static"].items())
    if cfg["pool"]: lines.append("Pool: "+", ".join(cfg["pool"]))
    lines.extend(f"{k[0]} {k[1]}:{k[2]} -> {v[0]}:{v[1]} remote {k[3]}:{k[4]}" for k,v in table(sim,device).items())
    lines.append(f"Active mappings: {len(table(sim,device))}; translated packets: {sim.nat_counts.get(device.id,0)}")
    return lines

def rewrite(udp,tcp,side,port):
    if port is None: return udp,tcp
    field=side+"_port"
    return (replace(udp,**{field:port}) if udp is not None else None,replace(tcp,**{field:port}) if tcp is not None else None)

def emit(sim,device,trace,Event,frame,msg):
    trace.append(msg)
    sim.events.append(Event("nat_translate",msg,target_id=device.id,frame=frame))
    sim.nat_counts[device.id]=sim.nat_counts.get(device.id,0)+1

def outbound(sim,device,incoming,outgoing,src,dst,protocol,sport,dport,udp,tcp,trace,Event,frame):
    cfg=device.nat
    if not cfg or incoming.id not in cfg["inside"] or outgoing.id!=cfg["outside"]:
        return src,udp,tcp,lambda:None
    rows=table(sim,device)
    key=(protocol,str(src),sport,str(dst),dport)
    if key in rows: public,translated=rows[key]
    else:
        if len(rows)>=4096: raise ValueError("NAT translation table full.")
        if cfg["mode"]=="static":
            public=cfg["static"].get(str(src))
            if public is None: raise ValueError("No static NAT mapping for inside host.")
            translated=sport
        elif cfg["mode"]=="dynamic":
            own=next((v[0] for k,v in rows.items() if k[1]==str(src)),None)
            used={v[0] for v in rows.values()}
            public=own or next((a for a in cfg["pool"] if a not in used),None)
            if public is None: raise ValueError("NAT pool exhausted.")
            translated=sport
        else:
            if protocol not in ("tcp","udp") or sport is None: raise ValueError("PAT supports TCP and UDP only.")
            public=cfg["pool"][0]
            used={v[1] for k,v in rows.items() if k[0]==protocol}
            translated=next((port for port in range(40000,65536) if port not in used),None)
            if translated is None: raise ValueError("PAT ports exhausted.")
    udp,tcp=rewrite(udp,tcp,"source",translated)
    def commit():
        rows[key]=(public,translated)
        emit(sim,device,trace,Event,replace(frame,source_ip=public,udp=udp,tcp=tcp),f"{device.name} NAT source {src}:{sport} -> {public}:{translated}")
    return public,udp,tcp,commit

def inbound(sim,device,incoming,src,dst,protocol,sport,dport,udp,tcp,trace,Event,frame):
    cfg=device.nat
    if not cfg or incoming.id!=cfg["outside"]: return dst,udp,tcp
    rows=table(sim,device)
    if dst in aliases(device):
        match=next((k for k,v in rows.items() if k[0]==protocol and v==(dst,dport) and k[3]==str(src) and k[4]==sport),None)
        if match is None: raise ValueError("No matching NAT return translation.")
        inside,original=match[1:3]
        udp,tcp=rewrite(udp,tcp,"destination",original)
        emit(sim,device,trace,Event,replace(frame,destination_ip=inside,udp=udp,tcp=tcp),f"{device.name} NAT destination {dst}:{dport} -> {inside}:{original}")
        return inside,udp,tcp
    # The synchronous TCP, DNS and ICMP engines know original logical endpoints.
    # Model their replies as addressed to the translated tuple before inbound ACL processing.
    return dst,udp,tcp

def logical_reply(sim,source,destination,protocol,sport,dport,udp,tcp,payload):
    if protocol=="icmp" and payload!="ICMP Echo Reply": return destination,udp,tcp
    for router in sim.topology.devices:
        if not router.nat: continue
        for k,v in table(sim,router).items():
            if k==(protocol,str(destination),dport,str(source),sport):
                udp,tcp=rewrite(udp,tcp,"destination",v[1])
                return v[0],udp,tcp
    return destination,udp,tcp
