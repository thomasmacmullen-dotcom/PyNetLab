"""Access-port source MAC security for the simulated Ethernet fabric."""
import re

def mac_address(value):
    if not isinstance(value,str) or not re.fullmatch(r"[0-9a-fA-F]{2}(?::[0-9a-fA-F]{2}){5}",value):
        raise ValueError("Use colon-separated MAC address.")
    value=value.lower()
    if int(value[:2],16)&1 or value=="00:00:00:00:00:00":
        raise ValueError("Secure MAC must be a nonzero unicast address.")
    return value

def configure_port_security(device,settings):
    if not isinstance(settings,dict) or (settings and device.device_type!="switch"):
        raise ValueError("Port security requires a switch.")
    result={}
    for iid,cfg in settings.items():
        port=device.interface(iid)
        if port.parent_id or iid in device.trunks: raise ValueError("Port security requires an access port.")
        if not isinstance(cfg,dict) or set(cfg)!={"maximum","mode","sticky","static"}:
            raise ValueError("Invalid port security settings.")
        maximum,mode,sticky,static=cfg["maximum"],cfg["mode"],cfg["sticky"],cfg["static"]
        if type(maximum) is not int or not 1<=maximum<=128: raise ValueError("Maximum must be 1–128.")
        if mode not in ("protect","restrict","shutdown") or type(sticky) is not bool or not isinstance(static,list):
            raise ValueError("Invalid port security policy.")
        addresses=[mac_address(x) for x in static]
        if len(addresses)!=len(set(addresses)) or len(addresses)>maximum: raise ValueError("Duplicate or excessive secure addresses.")
        result[iid]={"maximum":maximum,"mode":mode,"sticky":sticky,"static":addresses}
    # Static secure addresses cannot be assigned to multiple secure ports in one VLAN.
    seen=set()
    for iid,cfg in result.items():
        for mac in cfg["static"]:
            key=(device.access_vlans.get(iid,1),mac)
            if key in seen: raise ValueError("Secure MAC already assigned in this VLAN.")
            seen.add(key)
    device.port_security=result

def default_policy():
    return {"maximum":1,"mode":"shutdown","sticky":False,"static":[]}

def state(sim,device,iid):
    key=(device.id,iid)
    cfg=device.port_security.get(iid)
    if cfg is None:
        sim.port_security_state.pop(key,None)
        return None
    signature=(repr(cfg),device.access_vlans.get(iid,1))
    row=sim.port_security_state.get(key)
    if row is None or row["signature"]!=signature:
        row={"signature":signature,"learned":set(),"violations":0,"shutdown":False}
        sim.port_security_state[key]=row
    return row

def blocked(sim,device,iid):
    row=state(sim,device,iid)
    return bool(row and row["shutdown"])

def secure_check(sim,device,iid,vid,frame,trace,sender,cable,Event):
    cfg=device.port_security.get(iid)
    row=state(sim,device,iid)
    if row is None: return True
    if row["shutdown"]: return False
    mac=frame.source_mac.lower()
    allowed=set(cfg["static"])|row["learned"]
    other_owner=False
    for other,other_cfg in device.port_security.items():
        if other==iid or device.access_vlans.get(other,1)!=vid: continue
        other_row=state(sim,device,other)
        if mac in set(other_cfg["static"])|other_row["learned"]: other_owner=True
    if mac in allowed and not other_owner: return True
    # In non-sticky mode, free slots learn dynamic secure addresses. Sticky slots
    # use the same runtime enforcement but can be explicitly saved to configuration.
    if not other_owner and len(allowed)<cfg["maximum"]:
        try: mac_address(mac)
        except ValueError: pass
        else:
            row["learned"].add(mac)
            msg=f"{device.name}:{device.interface(iid).name}: {'sticky' if cfg['sticky'] else 'dynamic'} secure MAC learned {mac}."
            trace.append(msg)
            sim.events.append(Event("port_security_learn",msg,sender,device.id,cable,frame,vid))
            return True
    mode=cfg["mode"]
    if mode=="protect": return False
    row["violations"]+=1
    if mode=="shutdown":
        row["shutdown"]=True
        # Remove stale forwarding entries for this cable without changing admin state.
        for table in sim.vlan_mac_tables.get(device.id,{}).values():
            for address,port in list(table.items()):
                if port==cable: del table[address]
    msg=f"{device.name}:{device.interface(iid).name}: port security {mode} violation from {mac}"+("; port error-disabled." if mode=="shutdown" else "; frame discarded.")
    trace.append(msg)
    sim.events.append(Event("port_security_violation",msg,sender,device.id,cable,frame,vid))
    return False

def security_lines(sim,device):
    lines=[]
    for iid,cfg in sorted(device.port_security.items()):
        row=state(sim,device,iid)
        lines.append(f"{device.interface(iid).name}: {cfg['mode']}; maximum {cfg['maximum']}; sticky {'on' if cfg['sticky'] else 'off'}; {'error-disabled' if row['shutdown'] else 'secure-up'}; violations {row['violations']}")
        lines.extend(f"  {mac} static" for mac in cfg["static"])
        lines.extend(f"  {mac} {'sticky' if cfg['sticky'] else 'dynamic'}" for mac in sorted(row["learned"]))
    return lines or ["No port security configured."]

def recover(sim,device,iid):
    row=state(sim,device,iid)
    if row is None: raise ValueError("Port security is not configured.")
    row["shutdown"]=False
    # Retain authorized MACs and violation counts for repeatable teaching.
    return security_lines(sim,device)
