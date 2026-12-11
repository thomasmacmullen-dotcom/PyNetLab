"""Stateless standard and extended IPv4 ACLs for simulated forwarding."""
from ipaddress import IPv4Address

def acl_number(value):
    if type(value) is not int or not 1<=value<=199: raise ValueError("ACL number must be 1–199 (standard 1–99, extended 100–199).")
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

PORT_OPERATORS={"eq":1,"neq":1,"gt":1,"lt":1,"range":2}

def port_spec(value):
    if value is None: return None
    if not isinstance(value,dict) or set(value)!={"op","ports"}: raise ValueError("Invalid port condition.")
    op=value["op"]
    ports=value["ports"]
    if not isinstance(op,str) or op not in PORT_OPERATORS or not isinstance(ports,list) or len(ports)!=PORT_OPERATORS[op]:
        raise ValueError("Invalid port operator or operand count.")
    if any(type(p) is not int or not 0<=p<=65535 for p in ports): raise ValueError("Port must be 0–65535.")
    if op=="range" and ports[0]>ports[1]: raise ValueError("Port range must be ascending.")
    return {"op":op,"ports":list(ports)}

def extended_rule(action,protocol,source="any",wildcard=None,destination="any",destination_wildcard=None,source_port=None,destination_port=None):
    if protocol not in ("ip","icmp","tcp","udp"): raise ValueError("Protocol must be ip, icmp, tcp or udp.")
    if protocol not in ("tcp","udp") and (source_port is not None or destination_port is not None):
        raise ValueError("Port conditions require TCP or UDP.")
    src=rule(action,source,wildcard)
    dst=rule(action,destination,destination_wildcard)
    return {**src,"protocol":protocol,"destination":dst["source"],"destination_wildcard":dst["wildcard"],
            "source_port":port_spec(source_port),"destination_port":port_spec(destination_port)}

def parse_extended(action,tokens):
    """Parse protocol source [port-op] destination [port-op]."""
    if not tokens: raise ValueError("Missing protocol.")
    protocol=tokens[0].lower()
    pos=1
    def address():
        nonlocal pos
        if pos>=len(tokens): raise ValueError("Missing address.")
        token=tokens[pos].lower()
        pos+=1
        if token=="any": return "any",None
        if token=="host":
            if pos>=len(tokens): raise ValueError("Missing host address.")
            ip=tokens[pos]
            pos+=1
            return ip,None
        if pos>=len(tokens): raise ValueError("Missing wildcard mask.")
        wildcard=tokens[pos]
        pos+=1
        return token,wildcard
    def ports():
        nonlocal pos
        if pos>=len(tokens) or tokens[pos].lower() not in PORT_OPERATORS: return None
        op=tokens[pos].lower()
        pos+=1
        count=PORT_OPERATORS[op]
        if len(tokens)-pos<count: raise ValueError("Missing port operand.")
        values=[int(v) for v in tokens[pos:pos+count]]
        pos+=count
        return port_spec({"op":op,"ports":values})
    src,sw=address()
    sp=ports()
    dst,dw=address()
    dp=ports()
    if pos!=len(tokens): raise ValueError("Unexpected extended ACL argument.")
    return extended_rule(action,protocol,src,sw,dst,dw,sp,dp)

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
            if not isinstance(row,dict): raise ValueError("Invalid ACL rule.")
            if num<100:
                if set(row)!={"action","source","wildcard"}: raise ValueError("Invalid standard ACL rule.")
                clean[num].append(rule(row["action"],row["source"],row["wildcard"]))
            else:
                if set(row)!={"action","source","wildcard","protocol","destination","destination_wildcard","source_port","destination_port"}:
                    raise ValueError("Invalid extended ACL rule.")
                clean[num].append(extended_rule(**row))
    attached={}
    for iid,directions in bindings.items():
        device.interface(iid)
        if not isinstance(directions,dict) or not directions or set(directions)-{"in","out"}: raise ValueError("Invalid ACL direction.")
        if any(acl_number(num) not in clean for num in directions.values()): raise ValueError("ACL must exist before attachment.")
        attached[iid]=dict(directions)
    device.access_lists=clean
    device.acl_bindings=attached

def address_matches(ip,base,wildcard):
    mask=(~int(IPv4Address(wildcard)))&0xffffffff
    return int(IPv4Address(ip))&mask==int(IPv4Address(base))&mask

def port_matches(value,condition):
    if condition is None: return True
    if value is None: return False
    op,ports=condition["op"],condition["ports"]
    n=ports[0]
    if op=="eq": return value==n
    if op=="neq": return value!=n
    if op=="gt": return value>n
    if op=="lt": return value<n
    return n<=value<=ports[1]

def evaluate(rows,source,destination=None,protocol="ip",source_port=None,destination_port=None):
    for index,row in enumerate(rows,1):
        if not address_matches(source,row["source"],row["wildcard"]): continue
        if "protocol" in row:
            if row["protocol"] not in ("ip",protocol): continue
            if destination is None or not address_matches(destination,row["destination"],row["destination_wildcard"]): continue
            if not port_matches(source_port,row["source_port"]) or not port_matches(destination_port,row["destination_port"]): continue
        return row["action"]=="permit",index
    return False,0

def format_port(condition):
    return "" if condition is None else " "+condition["op"]+" "+" ".join(map(str,condition["ports"]))

def format_rule(row):
    src=row["source"]+" "+row["wildcard"]
    if "protocol" not in row: return row["action"]+" "+src
    return (row["action"]+" "+row["protocol"]+" "+src+format_port(row["source_port"])+" "+
            row["destination"]+" "+row["destination_wildcard"]+format_port(row["destination_port"]))

def packet_fields(payload,udp=None,tcp=None):
    if tcp is not None: return "tcp",tcp.source_port,tcp.destination_port
    if udp is not None: return "udp",udp.source_port,udp.destination_port
    if payload.startswith("ICMP"): return "icmp",None,None
    # Legacy one-way UDP probe has no transport port metadata.
    if payload.startswith("UDP"): return "udp",None,None
    return "ip",None,None

def acl_lines(device,hits=None):
    hits=hits or {}
    lines=[]
    for num,rows in sorted(device.access_lists.items()):
        lines.append(f"{'Standard' if num<100 else 'Extended'} ACL {num}")
        for index,row in enumerate(rows,1):
            lines.append(f"  {index*10} {format_rule(row)} ({hits.get((device.id,num,index),0)} matches)")
        lines.append(f"  implicit deny any ({hits.get((device.id,num,0),0)} matches)")
    return lines or ["No access lists configured."]

def binding_lines(device):
    return [f"{p.name}: inbound ACL {device.acl_bindings.get(p.id,{}).get('in','none')}; outbound ACL {device.acl_bindings.get(p.id,{}).get('out','none')}" for p in device.interfaces]

def acl_check(sim,device,port,direction,source,destination,trace,Event,frame=None,protocol="ip",source_port=None,destination_port=None):
    num=device.acl_bindings.get(port.id,{}).get(direction)
    if num is None: return True
    permitted,index=evaluate(device.access_lists.get(num,[]),source,destination,protocol,source_port,destination_port)
    key=(device.id,num,index)
    sim.acl_hits[key]=sim.acl_hits.get(key,0)+1
    verdict="permit" if permitted else "deny"
    matched=f"rule {index*10}" if index else "implicit deny"
    sport=f":{source_port}" if source_port is not None else ""
    dport=f":{destination_port}" if destination_port is not None else ""
    msg=f"{device.name}:{port.name} ACL {num} {direction}: {verdict} {protocol.upper()} {source}{sport} -> {destination}{dport} ({matched})."
    trace.append(msg)
    sim.events.append(Event("acl_permit" if permitted else "acl_deny",msg,target_id=device.id,frame=frame))
    return permitted
