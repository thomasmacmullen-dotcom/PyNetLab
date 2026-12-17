"""Teaching views and recorded-event export helpers."""
from .vlans import access_vlan,eligible,allowed_text
from .subinterfaces import interface_lines
from .services import service_lines,HOST_TYPES
from .stp import show as show_stp

MODES=("Physical","VLAN","STP","IP","Services","Transport","IPv6")
LEGENDS={"IPv6":"IPv6 addresses and interfaces; hover for link-local and global addresses","Transport":"Host UDP/TCP listeners and established connections; hover for port and window details","Physical":"Slate: active | Amber dashed: STP blocked | Red dashed: disabled/unsafe",
"VLAN":"Colored access links: VLAN | Purple: trunk | Amber dashed: STP blocked | Red: mismatch or disabled",
"STP":"Green: forwarding | Amber dashed: blocked | Red dashed: disabled/unsafe",
"IP":"Node addresses and cable interface names; hover for details",
"Services":"Server service flags, DHCP client address status, relay interface counts; hover for configuration"}
FILTERS=("All events","ARP","Ethernet switching","802.1Q","IPv4 routing","ICMP","STP","Warnings / errors","UDP","DHCP","DNS","UDP application","TCP","TCP states","TCP reliability","TCP flow control","TCP congestion","IPv4 ACL","ACL denials","Stateful firewall","Port security","NAT","ARP security","OSPF","IPv6","Neighbor Discovery","ICMPv6")
PALETTE=("#2563EB","#16803C","#BE185D","#B45309","#0E7490","#7C3AED","#475569")

def endpoints(t,c):
    return [(t.get_device(d),i) for d,i in ((c.source_id,c.source_interface_id),(c.target_id,c.target_interface_id))]

def cable_description(t,c,tree,mode):
    sides=endpoints(t,c)
    sw=[(d,i) for d,i in sides if d.device_type=="switch"]
    trunks=[(d,i,d.trunks[i]) for d,i in sw if i in d.trunks]
    access=[access_vlan(d,i) for d,i in sw if i not in d.trunks]
    notes=[f"{d.name}:{d.interface(i).name}" for d,i in sides]
    color,label,dash="#60758A","",False
    if mode=="VLAN":
        if trunks:
            color="#7C3AED"
            allowed=set.intersection(*[{v for v in d.vlans if eligible(d,i,v)} for d,i,cfg in trunks])
            ids=",".join(map(str,sorted(allowed)))
            label="Trunk "+(ids[:24]+("..." if len(ids)>24 else "") if ids else "(none)")
            notes.extend(f"{d.name}: native {cfg['native']}, allowed {allowed_text(cfg)}" for d,i,cfg in trunks)
            if len(sw)==2 and (len(trunks)!=2 or trunks[0][2]["native"]!=trunks[1][2]["native"]):
                color="#C0392B"
                label+=" !"
                notes.append("Trunk mode/native VLAN mismatch")
        elif access:
            color=PALETTE[(access[0]-1)%len(PALETTE)]
            label="VLAN "+"/".join(map(str,dict.fromkeys(access)))
            if len(set(access))>1:
                color="#C0392B"
                label+=" !"
                notes.append("Access VLAN mismatch")
    elif mode=="STP":
        color="#16803C"
        label=" / ".join(tree.roles.get((d.id,i),"Disabled") for d,i in sw)
    elif mode in ("IP","IPv6"):
        label=" / ".join(d.interface(i).name for d,i in sides)
    if any(d.id in tree.unsafe for d,i in sw):
        color,dash="#C0392B",True
        notes.append("Unmanaged switching loop")
    if c.id in tree.blocked:
        color,dash="#D97706",True
        notes.append("STP blocked")
        if mode!="Physical": label=(label+" | " if label else "")+"Blocked"
    if not t.cable_active(c):
        color,dash="#C0392B",True
        notes.append("Disabled link")
        if mode!="Physical": label=(label+" | " if label else "")+"Down"
    return color,dash,label,"\n".join(notes)

def node_description(t,d,tree,mode,sim=None):
    from ipaddress import IPv4Network
    notes=[d.name,d.device_type.title()]
    label=d.ip_address
    if mode=="VLAN":
        if d.device_type=="switch":
            label="VLANs "+",".join(map(str,sorted(d.vlans)))
            notes.extend(f"VLAN {v}: {name}" for v,name in sorted(d.vlans.items()))
        elif d.device_type=="router":
            vids=[p.vlan_id for p in d.interfaces if p.parent_id]
            label="802.1Q: "+",".join(map(str,vids)) if vids else "IPv4 router"
        else:
            vids={access_vlan(peer,i) for c in t.cables if d.id in (c.source_id,c.target_id)
                  for peer,i in endpoints(t,c) if peer.device_type=="switch" and i not in peer.trunks}
            label="VLAN "+",".join(map(str,sorted(vids))) if vids else "No access VLAN"
    elif mode=="STP" and d.device_type=="switch":
        label=("Unsafe loop" if d.id in tree.unsafe else "STP unmanaged") if d.id in tree.unmanaged else "ROOT BRIDGE" if tree.roots.get(d.id)==d.id else f"Root cost: {tree.distances.get(d.id,0)}"
        notes.append(label)
    elif mode=="Transport":
        if d.device_type in HOST_TYPES:
            active=[c for c in sim.tcp_connections.values() if d.id in (c.client_id,c.server_id) and c.client_state==c.server_state=="ESTABLISHED"] if sim else []
            label=f"UDP {len(d.udp_listeners)} | TCP {len(d.tcp_listeners)} | Conn {len(active)}"
            notes.extend([f"UDP ports: {d.udp_listeners}",f"TCP ports: {d.tcp_listeners}",f"Reno: {d.tcp_congestion}; MSS: {d.tcp_mss}"])
            if sim: notes.extend(sim.tcp_connection_lines(d)+sim.tcp_window_lines(d))
        else: label="IPv4 forwarding" if d.device_type=="router" else "Ethernet forwarding"
    elif mode=="Services":
        if d.device_type=="server":
            enabled=[k.upper() for k,v in d.services.items() if v]
            label=" + ".join(enabled) if enabled else "Services off"
            notes.extend(service_lines(d))
            notes.append(f"DHCP pools: {len(d.dhcp_pools)}; DNS records: {len(d.dns_records)}")
        elif d.device_type=="pc":
            label=("DHCP: "+(d.ip_address or "unassigned")) if d.address_mode=="dhcp" else "Static IPv4"
            notes.extend(service_lines(d))
        elif d.device_type=="router":
            from .relay import helper_lines
            label=f"Relay interfaces: {len(d.dhcp_helpers)}"
            notes.extend(helper_lines(d))
    elif mode=="IPv6":
        from .ipv6 import ipv6_lines
        from .subinterfaces import interface_up
        configured=[d.ipv6["interfaces"][p.id] for p in d.interfaces if p.id in d.ipv6.get("interfaces",{}) and interface_up(d,p)]
        label=next((a for a in configured if a), "Link-local only" if configured else "No IPv6")
        notes.extend(ipv6_lines(d))
    elif mode=="IP":
        addresses=[]
        for p in d.interfaces:
            ip=d.ip_address if d.device_type in HOST_TYPES and p is d.interfaces[0] else p.ip_address
            mask=d.subnet_mask if d.device_type in HOST_TYPES and p is d.interfaces[0] else p.subnet_mask
            if not ip: continue
            try: address=f"{ip}/{IPv4Network(f'{ip}/{mask}',strict=False).prefixlen}"
            except ValueError: address=f"{ip} (invalid mask)"
            addresses.append(address)
            notes.append(f"{p.name}: {address}")
        label=addresses[0]+(f" +{len(addresses)-1}" if len(addresses)>1 else "") if addresses else "No IPv4"
    return label,"\n".join(notes)

def matches(event,category):
    f=event.frame
    payload=f.payload if f else ""
    return (category=="All events" or category=="ARP" and payload.startswith("ARP")
        or category=="Ethernet switching" and event.kind in ("switch","filter")
        or category=="802.1Q" and (event.kind=="tag" or f is not None and f.vlan_tag is not None)
        or category=="IPv4 routing" and event.kind in ("route","ttl","encapsulate")
        or category=="ICMP" and payload.startswith("ICMP") and (f is None or f.ip_version==4)
        or category=="IPv6" and (event.kind.startswith(("ipv6_","ndp_","icmpv6_")) or f is not None and f.ip_version==6)
        or category=="Neighbor Discovery" and (event.kind.startswith("ndp_") or payload.startswith("NDP "))
        or category=="ICMPv6" and (event.kind.startswith("icmpv6_") or payload.startswith("ICMPv6"))
        or category=="DNS" and (event.kind=="dns" or payload.startswith("DNS "))
        or category=="DHCP" and (event.kind=="dhcp" or payload.startswith("DHCP "))
        or category=="TCP" and (event.kind.startswith("tcp_") or f is not None and f.tcp is not None)
        or category=="TCP reliability" and (event.kind in ("tcp_data","tcp_ack","tcp_duplicate","tcp_retransmit","tcp_timeout") or event.kind=="drop" and "TCP" in event.message or f is not None and f.tcp is not None and (bool(f.tcp.payload) or f.tcp.flags==("ACK",)))
        or category=="TCP flow control" and event.kind in ("tcp_window","tcp_buffer","tcp_ack")
        or category=="OSPF" and (event.kind.startswith("ospf_") or event.kind=="route" and "(O)" in event.message)
        or category=="ARP security" and event.kind.startswith(("arp_inspection","dhcp_snooping"))
        or category=="NAT" and event.kind=="nat_translate"
        or category=="Port security" and event.kind.startswith("port_security_")
        or category=="Stateful firewall" and event.kind.startswith("firewall_")
        or category=="ACL denials" and event.kind=="acl_deny"
        or category=="IPv4 ACL" and event.kind in ("acl_permit","acl_deny")
        or category=="TCP congestion" and event.kind=="tcp_congestion"
        or category=="TCP states" and event.kind=="tcp_state"
        or category=="UDP application" and (event.kind=="udp_delivery" or payload=="UDP Message")
        or category=="UDP" and f is not None and f.udp is not None
        or category=="STP" and event.kind.startswith("stp")
        or category=="Warnings / errors" and (event.kind in ("warning","drop","ipv6_drop","icmp_error","acl_deny","firewall_deny","port_security_violation","arp_inspection_drop","dhcp_snooping_drop") or payload in ("ICMP Time Exceeded","ICMP Destination Unreachable")))

def export_trace(command,output,trace,events):
    lines=["PyNetLab simulation trace","Simulated events; not a packet capture.",command,"","COMMAND OUTPUT",*output,"","TRACE",*trace,"","EVENTS"]
    for index,event in enumerate(events,1):
        lines.append(f"{index:03d} [{event.kind}] {event.message}")
        if event.vlan is not None: lines.append(f"    local VLAN: {event.vlan}")
        if event.frame:
            f=event.frame
            lines.append(f"    {f.payload}: {f.source_mac} -> {f.destination_mac}, VID {f.vlan_tag if f.vlan_tag is not None else 'untagged'}")
            lines.append(f"    IPv6: {f.source_ip} -> {f.destination_ip}, Hop Limit {f.ttl}" if f.ip_version==6 else f"    IP: {f.source_ip} -> {f.destination_ip}, TTL {f.ttl}")
            if f.ndp_target: lines.append(f"    Neighbor target: {f.ndp_target}")
            if f.tcp:
                seg=f.tcp
                lines.append(f"    TCP: {seg.source_port} -> {seg.destination_port}; flags {'+'.join(seg.flags)}; SEQ {seg.sequence}; ACK {seg.acknowledgment}; window {seg.window}; payload {len(seg.payload)} bytes")
            elif f.udp:
                lines.append(f"    UDP: {f.udp.source_port} -> {f.udp.destination_port}; transaction {f.udp.transaction_id}; {f.udp.message_type}")
                lines.extend(f"    {key}: {value}" for key,value in f.udp.data)
            elif f.payload.startswith("ICMP"):
                lines.append(f"    ICMP code {f.icmp_code}")
    return "\n".join(lines)+"\n"

def network_summary(t,sim):
    from .vlans import vlan_lines,trunk_lines
    tree=sim.spanning_tree()
    lines=["PyNetLab network configuration summary",f"Devices: {len(t.devices)} | Cables: {len(t.cables)}",f"STP blocked links: {len(tree.blocked)}",""]
    for d in t.devices:
        lines.extend([f"=== {d.name} ({d.device_type}) ===",*interface_lines(d)])
        if d.ipv6:
            from .ipv6 import ipv6_lines
            lines.extend(ipv6_lines(d)+sim.ipv6_routes(d)+sim.ipv6_neighbors(d))
        if d.device_type in HOST_TYPES: lines.append(f"PC IP: {d.ip_address}/{d.subnet_mask}; Gateway: {d.default_gateway or 'none'}")
        if d.device_type in HOST_TYPES:
            lines.extend(service_lines(d)+sim.udp_listener_lines(d)+sim.tcp_listener_lines(d)+sim.tcp_connection_lines(d))
            lines.append(f"Controlled UDP loss interval: {d.udp_drop_every}")
            lines.append(f"TCP MSS: {d.tcp_mss}; data loss: {d.tcp_loss}; ACK loss: {d.tcp_ack_loss}")
            lines.extend(sim.tcp_statistics_lines(d)+sim.tcp_window_lines(d)+sim.tcp_congestion_lines(d))
        if d.device_type=="server":
            from .dns import record_lines
            from .dhcp import pool_lines
            lines.extend(record_lines(d)+pool_lines(d)+sim.dhcp_lease_lines(d))
        if d.device_type=="switch": lines.extend(vlan_lines(d)+trunk_lines(d,t)+show_stp(t,d,tree,root_only=True))
        if d.device_type=="router":
            from .relay import helper_lines
            lines.extend(sim.routing_table(d)+helper_lines(d))
        lines.append("")
    lines.append("LINKS")
    for c in t.cables: lines.append(cable_description(t,c,tree,"VLAN")[3].replace("\n"," | "))
    return "\n".join(lines)+"\n"

