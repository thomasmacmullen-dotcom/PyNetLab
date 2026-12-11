"""Standard IPv4 ACLs for simulated router forwarding; no real network access."""
from ipaddress import IPv4Address

def acl_number(value):
    if type(value) is not int or not 1<=value<=99: raise ValueError("Standard ACL number must be 1–99.")
    return value

def rule(action,source="any",wildcard=None):
    if action not in ("permit","deny"): raise ValueError("Use permit or deny.")
    if source=="any":
        if wildcard is not None: raise ValueError("any takes no wildcard.")
        source,wildcard="0.0.0.0","255.255.255.255"
    else:
        source=str(IPv4Address(source))
        wildcard=str(IPv4Address(wildcard if wildcard is not None else "0.0.0.0"))
    mask=(~int(IPv4Address(wildcard)))&0xffffffff
    return {"action":action,"source":str(IPv4Address(int(IPv4Address(source))&mask)),"wildcard":wildcard}

def configure_acls(device,lists,bindings):
    if not isinstance(lists,dict) or not isinstance(bindings,dict): raise ValueError("Invalid ACL configuration.")
    if device.device_type!="router" and (lists or bindings): raise ValueError("ACLs require a router.")
    clean={}
    for key,rows in lists.items():
        if type(key) is int: num=acl_number(key)
        elif isinstance(key,str) and key.isdecimal() and str(int(key))==key: num=acl_number(int(key))
        else: raise ValueError("Invalid ACL number.")
        if num in clean or not isinstance(rows,list) or not 1<=len(rows)<=256: raise ValueError("ACL requires 1–256 ordered rules.")
        clean[num]=[]
        for row in rows:
            if not isinstance(row,dict) or set(row)!={"action","source","wildcard"}: raise ValueError("Invalid standard ACL rule.")
            clean[num].append(rule(row["action"],row["source"],row["wildcard"]))
    attached={}
    for iid,directions in bindings.items():
        device.interface(iid)
        if not isinstance(directions,dict) or not directions or set(directions)-{"in","out"}: raise ValueError("Invalid ACL direction.")
        if any(acl_number(num) not in clean for num in directions.values()): raise ValueError("ACL must exist before attachment.")
        attached[iid]=dict(directions)
    device.access_lists=clean
    device.acl_bindings=attached

def evaluate(rows,source):
    ip=int(IPv4Address(source))
    for index,row in enumerate(rows,1):
        mask=(~int(IPv4Address(row["wildcard"])))&0xffffffff
        if ip&mask==int(IPv4Address(row["source"]))&mask:
            return row["action"]=="permit",index
    return False,0

def acl_lines(device,hits=None):
    hits=hits or {}
    lines=[]
    for num,rows in sorted(device.access_lists.items()):
        lines.append(f"Standard ACL {num}")
        for index,row in enumerate(rows,1):
            lines.append(f"  {index*10} {row['action']} {row['source']} {row['wildcard']} ({hits.get((device.id,num,index),0)} matches)")
        lines.append(f"  implicit deny any ({hits.get((device.id,num,0),0)} matches)")
    return lines or ["No access lists configured."]

def binding_lines(device):
    return [f"{p.name}: inbound ACL {device.acl_bindings.get(p.id,{}).get('in','none')}; outbound ACL {device.acl_bindings.get(p.id,{}).get('out','none')}" for p in device.interfaces]

def acl_check(sim,device,port,direction,source,destination,trace,Event,frame=None):
    num=device.acl_bindings.get(port.id,{}).get(direction)
    if num is None: return True
    permitted,index=evaluate(device.access_lists.get(num,[]),source)
    key=(device.id,num,index)
    sim.acl_hits[key]=sim.acl_hits.get(key,0)+1
    verdict="permit" if permitted else "deny"
    matched=f"rule {index*10}" if index else "implicit deny"
    msg=f"{device.name}:{port.name} ACL {num} {direction}: {verdict} {source} -> {destination} ({matched})."
    trace.append(msg)
    sim.events.append(Event("acl_permit" if permitted else "acl_deny",msg,target_id=device.id,frame=frame))
    return permitted
