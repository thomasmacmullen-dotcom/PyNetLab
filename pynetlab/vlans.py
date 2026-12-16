"""Switch VLAN configuration and modeled IEEE 802.1Q ingress/egress rules."""

def check_vid(vid):
    if type(vid) is not int or not 1 <= vid <= 4094:
        raise ValueError("VLAN ID must be an integer from 1 to 4094.")

def validate_config(device, vlans, ports, trunks=None):
    trunks = device.trunks if trunks is None else trunks
    if not isinstance(trunks,dict):
        raise ValueError("Invalid trunk configuration.")
    if 1 not in vlans:
        raise ValueError("Default VLAN 1 must exist.")
    for vid,name in vlans.items():
        check_vid(vid)
        if not isinstance(name,str) or not name.strip() or len(name)>64:
            raise ValueError("VLAN name must contain 1 to 64 characters.")
    if device.device_type != "switch" and (vlans != {1:"Default"} or ports or trunks):
        raise ValueError("VLAN configuration requires a switch.")
    valid = {p.id for p in device.interfaces}
    for iid,vid in ports.items():
        if iid not in valid or type(vid) is not int or vid not in vlans:
            raise ValueError("Invalid switch port or undefined VLAN.")
    for iid,cfg in trunks.items():
        if iid not in valid or not isinstance(cfg,dict) or set(cfg)!={"native","allowed"}:
            raise ValueError("Invalid trunk port or settings.")
        check_vid(cfg["native"])
        allowed=cfg["allowed"]
        if allowed is not None:
            if not isinstance(allowed,list) or not allowed:
                raise ValueError("Allowed VLANs must be a nonempty list or all.")
            for vid in allowed:
                check_vid(vid)
            if len(set(allowed))!=len(allowed):
                raise ValueError("Duplicate allowed VLAN.")

def access_vlan(device, interface_id):
    return device.access_vlans.get(interface_id,1)

def apply_config(device, vlans, ports, trunks=None):
    trunks=device.trunks if trunks is None else trunks
    validate_config(device,vlans,ports,trunks)
    if set(trunks)&set(device.port_security): raise ValueError('Disable port security before configuring a trunk.')
    # Reject VLAN moves that would create duplicate static secure MACs.
    seen=set()
    for iid,cfg in device.port_security.items():
        for mac in cfg['static']:
            key=(ports.get(iid,1),mac)
            if key in seen: raise ValueError('Duplicate secure MAC in target VLAN.')
            seen.add(key)
    if device.arp_security:
        from copy import copy
        from .arp_security import configure_arp_security
        candidate = copy(device)
        candidate.vlans, candidate.access_vlans, candidate.trunks = vlans, ports, trunks
        configure_arp_security(candidate, device.arp_security)
    device.vlans=dict(vlans)
    device.access_vlans={iid:vid for iid,vid in ports.items() if vid!=1}
    device.trunks={iid:{"native":cfg["native"],"allowed":None if cfg["allowed"] is None else sorted(cfg["allowed"])}
                   for iid,cfg in trunks.items()}

def allowed_text(cfg):
    return "all" if cfg["allowed"] is None else ",".join(map(str,cfg["allowed"]))

def parse_allowed(text):
    if text.strip().lower()=="all":
        return None
    values=set()
    for part in text.split(","):
        bounds=part.strip().split("-")
        if len(bounds) not in (1,2):
            raise ValueError("Use VLAN numbers, comma-separated ranges or all.")
        lo=int(bounds[0])
        hi=int(bounds[-1])
        check_vid(lo)
        check_vid(hi)
        if lo>hi:
            raise ValueError("Invalid VLAN range.")
        values.update(range(lo,hi+1))
    return sorted(values)

def eligible(device,iid,vid):
    if vid not in device.vlans:
        return False
    cfg=device.trunks.get(iid)
    return (cfg["allowed"] is None or vid in cfg["allowed"]) if cfg is not None else access_vlan(device,iid)==vid

def ingress_vlan(device,iid,tag):
    cfg=device.trunks.get(iid)
    if cfg is None:
        if tag is not None:
            raise ValueError("Tagged frame rejected on access port.")
        vid=access_vlan(device,iid)
    else:
        vid=cfg["native"] if tag is None else tag
    if not eligible(device,iid,vid):
        raise ValueError(f"VLAN {vid} undefined or not allowed on ingress.")
    return vid

def egress_tag(device,iid,vid):
    if not eligible(device,iid,vid):
        raise ValueError("VLAN not eligible on egress.")
    cfg=device.trunks.get(iid)
    return vid if cfg is not None and cfg["native"]!=vid else None

def vlan_lines(device):
    return ["VLAN  Name                Access ports", *[
        f"{vid:<5} {name:<19} "+", ".join(p.name for p in device.interfaces if p.id not in device.trunks and access_vlan(device,p.id)==vid)
        for vid,name in sorted(device.vlans.items())]]

def port_lines(device):
    lines=["Port       Mode      VLAN/native    State"]
    for p in device.interfaces:
        cfg=device.trunks.get(p.id)
        mode="trunk" if cfg is not None else "access"
        vid=cfg["native"] if cfg is not None else access_vlan(device,p.id)
        lines.append(f"{p.name:<10} {mode:<9} {vid:<14} {'enabled' if p.enabled else 'disabled'}")
    return lines

def trunk_lines(device,topology=None):
    lines=["Port       Native VLAN   Allowed VLANs"]
    for p in device.interfaces:
        cfg=device.trunks.get(p.id)
        if cfg is None:
            continue
        lines.append(f"{p.name:<10} {cfg['native']:<13} {allowed_text(cfg)}")
        if topology is not None:
            for cable in topology.cables:
                if cable.source_id==device.id and cable.source_interface_id==p.id:
                    other,oid=cable.target_id,cable.target_interface_id
                elif cable.target_id==device.id and cable.target_interface_id==p.id:
                    other,oid=cable.source_id,cable.source_interface_id
                else:
                    continue
                peer=topology.get_device(other)
                peer_cfg=peer.trunks.get(oid)
                if peer_cfg is None:
                    lines.append(f"  Warning: {peer.name}:{peer.interface(oid).name} is not a trunk.")
                elif peer_cfg["native"]!=cfg["native"]:
                    lines.append(f"  Warning: native VLAN mismatch with {peer.name} ({peer_cfg['native']}).")
    return lines

def change_vlan(device,vid,name):
    check_vid(vid)
    new=dict(device.vlans)
    new[vid]=name.strip()
    apply_config(device,new,device.access_vlans)

def delete_vlan(device,vid):
    check_vid(vid)
    if vid==1:
        raise ValueError("Cannot remove default VLAN 1.")
    if vid not in device.vlans:
        raise ValueError("VLAN not found.")
    if vid in device.access_vlans.values() or any(cfg["native"]==vid for cfg in device.trunks.values()):
        raise ValueError("Reassign access/native VLANs before removing this VLAN.")
    new=dict(device.vlans)
    del new[vid]
    apply_config(device,new,device.access_vlans)

def port_id(device,name):
    port=next((p for p in device.interfaces if p.name==name),None)
    if port is None:
        raise ValueError("Unknown switch port.")
    return port.id

def assign_port(device,name,vid):
    check_vid(vid)
    iid=port_id(device,name)
    new=dict(device.access_vlans)
    new[iid]=vid
    apply_config(device,device.vlans,new)

def set_mode(device,name,mode):
    iid=port_id(device,name)
    trunks=dict(device.trunks)
    if mode=="trunk":
        trunks.setdefault(iid,{"native":1,"allowed":None})
    elif mode=="access":
        trunks.pop(iid,None)
    else:
        raise ValueError("Mode must be access or trunk.")
    apply_config(device,device.vlans,device.access_vlans,trunks)

def set_trunk(device,name,*,native=None,allowed="unchanged"):
    iid=port_id(device,name)
    if iid not in device.trunks:
        raise ValueError("Set port mode to trunk first.")
    trunks=dict(device.trunks)
    cfg=dict(trunks[iid])
    if native is not None:
        check_vid(native)
        cfg["native"]=native
    if allowed!="unchanged":
        cfg["allowed"]=allowed
    trunks[iid]=cfg
    apply_config(device,device.vlans,device.access_vlans,trunks)

