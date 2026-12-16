"""Shared staging/validation for the advanced configuration GUI.

The existing protocol validators remain authoritative. No GUI dependency.
"""
from copy import deepcopy
from .acl import configure_acls, rule, extended_rule, PORT_OPERATORS
from .firewall import configure_firewall, clear_firewall
from .nat import configure_nat, clear_nat
from .port_security import configure_port_security
from .arp_security import configure_arp_security
from .ospf import configure_ospf


def _port(device,name):
    port=next((p for p in device.interfaces if p.name==name),None)
    if port is None:
        raise ValueError(f"Unknown interface: {name}")
    return port.id


def _keep_order(existing, proposed):
    return list(existing) if set(existing)==set(proposed) and len(existing)==len(proposed) else proposed


def _split(value):
    return value.replace(","," ").split()


def _condition(value):
    tokens=value.split()
    if not tokens: return None
    if tokens[0] not in PORT_OPERATORS:
        raise ValueError("Port condition must use eq, neq, gt, lt or range.")
    return {"op":tokens[0],"ports":[int(x) for x in tokens[1:]]}


def _cond_text(value):
    return "" if value is None else value["op"]+" "+" ".join(map(str,value["ports"]))


def _bool(value):
    if value not in ("yes","no"):
        raise ValueError("Choose yes or no.")
    return value=="yes"


def _unique(mapping,key,label):
    if key in mapping: raise ValueError(f"Duplicate {label}: {key}")


def snapshot(device):
    """Return editable form values using readable interface names."""
    name=lambda iid:device.interface(iid).name
    if device.device_type=="router":
        rules=[]
        for number,rows in sorted(device.access_lists.items()):
            for row in rows:
                rules.append([str(number),row["action"],row.get("protocol","standard"),row["source"],
                              row["wildcard"],_cond_text(row.get("source_port")),row.get("destination",""),
                              row.get("destination_wildcard",""),_cond_text(row.get("destination_port"))])
        nat=device.nat
        ospf=device.ospf
        return {
            "rules":rules,
            "bindings":[[name(iid),direction,str(num)] for iid,dirs in device.acl_bindings.items() for direction,num in dirs.items()],
            "firewall_enabled":device.firewall_enabled,"firewall_inside":[name(iid) for iid in device.firewall_inside],
            "firewall_policy":str(device.firewall_policy or ""),
            "nat_mode":nat.get("mode","disabled"),"nat_inside":[name(iid) for iid in nat.get("inside",[])],
            "nat_outside":name(nat["outside"]) if nat else "",
            "nat_static":[[a,b] for a,b in nat.get("static",{}).items()],"nat_pool": [[a] for a in nat.get("pool",[])],
            "ospf_enabled":bool(ospf),"router_id":ospf.get("router_id",""),
            "ospf_interfaces":[[name(iid),str(row["cost"]),"yes" if row["passive"] else "no"]
                               for iid,row in ospf.get("interfaces",{}).items()],
        }
    if device.device_type=="switch":
        arp=device.arp_security
        return {"port_security":[[name(iid),str(row["maximum"]),row["mode"],"yes" if row["sticky"] else "no",
                                  ", ".join(row["static"])] for iid,row in device.port_security.items()],
                "snooping":[str(x) for x in arp.get("snooping",[])],
                "inspection":[str(x) for x in arp.get("inspection",[])],
                "trusted":[name(iid) for iid in arp.get("trusted",[])],
                "arp_static":[[str(row["vlan"]),row["ip"],row["mac"],name(row["port"])] for row in arp.get("static",[])]}
    raise ValueError("Select a router or switch.")


def stage(device, values, topology=None):
    """Validate all tabs together on a copy, returning the validated device."""
    d=deepcopy(device)
    if d.device_type=="router":
        lists={}
        for num,action,protocol,src,sw,sp,dst,dw,dp in values["rules"]:
            number=int(num)
            if number<100:
                if protocol!="standard" or any((sp,dst,dw,dp)):
                    raise ValueError("Standard ACLs use only action, source and wildcard.")
                row=rule(action,src or "any",sw or None)
            else:
                row=extended_rule(action,protocol,src or "any",sw or None,dst or "any",dw or None,_condition(sp),_condition(dp))
            lists.setdefault(number,[]).append(row)
        attached={}
        for port,direction,num in values["bindings"]:
            dirs=attached.setdefault(_port(d,port),{})
            _unique(dirs,direction,"ACL direction")
            dirs[direction]=int(num)
        configure_acls(d,lists,attached)
        configure_firewall(d,values["firewall_enabled"],_keep_order(d.firewall_inside,[_port(d,x) for x in values["firewall_inside"]]),
                           int(values["firewall_policy"]) if values["firewall_policy"] else None)
        mode=values["nat_mode"]
        if mode=="disabled":
            configure_nat(d,{})
        else:
            mappings={}
            if mode=="static":
                for private,alias in values["nat_static"]:
                    _unique(mappings,private,"NAT private address")
                    mappings[private]=alias
            configure_nat(d,{"mode":mode,"inside":_keep_order(d.nat.get("inside",[]),[_port(d,x) for x in values["nat_inside"]]),
                             "outside":_port(d,values["nat_outside"]),"static":mappings,
                             "pool":[row[0] for row in values["nat_pool"]] if mode!="static" else []})
        if values["ospf_enabled"]:
            rows={}
            for port,cost,passive in values["ospf_interfaces"]:
                iid=_port(d,port)
                _unique(rows,iid,"OSPF interface")
                rows[iid]={"cost":int(cost),"passive":_bool(passive)}
            configure_ospf(d,{"router_id":values["router_id"],"interfaces":rows})
            if topology and any(other.id!=d.id and other.ospf.get("router_id")==d.ospf["router_id"] for other in topology.devices):
                raise ValueError("OSPF router ID must be unique.")
        else:
            configure_ospf(d,{})
    elif d.device_type=="switch":
        ports={}
        for port,maximum,mode,sticky,macs in values["port_security"]:
            iid=_port(d,port)
            _unique(ports,iid,"secure port")
            ports[iid]={"maximum":int(maximum),"mode":mode,"sticky":_bool(sticky),"static":_split(macs)}
        configure_port_security(d,ports)
        configure_arp_security(d,{"snooping":[int(x) for x in values["snooping"]],
                                  "inspection":[int(x) for x in values["inspection"]],
                                  "trusted":[_port(d,x) for x in values["trusted"]],
                                  "static":[dict(vlan=int(vid),ip=ip,mac=mac,port=_port(d,port))
                                            for vid,ip,mac,port in values["arp_static"]]})
    else:
        raise ValueError("Select a router or switch.")
    return d


def apply(sim, device, values):
    """Atomic apply; invalidate only runtime state whose policy changed."""
    staged=stage(device,values,sim.topology)
    fields=("access_lists","acl_bindings","firewall_enabled","firewall_inside","firewall_policy",
            "nat","ospf","port_security","arp_security")
    changed={f for f in fields if getattr(device,f)!=getattr(staged,f)}
    old_ports=device.port_security
    for f in changed:
        setattr(device,f,deepcopy(getattr(staged,f)))
    if changed & {"access_lists","acl_bindings"}:
        for key in list(sim.acl_hits):
            if key[0]==device.id: del sim.acl_hits[key]
    if changed & {"access_lists","firewall_enabled","firewall_inside","firewall_policy"}:
        clear_firewall(sim,device)
    if "nat" in changed:
        clear_nat(sim,device)
    if "port_security" in changed:
        for iid in set(old_ports)|set(device.port_security):
            if old_ports.get(iid)!=device.port_security.get(iid):
                sim.port_security_state.pop((device.id,iid),None)
    if "arp_security" in changed:
        sim.arp_security_state.pop(device.id,None)
    return changed


def status_sections(sim,device):
    """Read the same operating tables as the CLI, without replacing event playback."""
    from .acl import acl_lines,binding_lines
    from .firewall import firewall_lines,session_lines
    from .nat import nat_lines
    from .port_security import security_lines
    from .arp_security import security_lines as arp_lines,binding_lines as arp_bindings
    from .ospf import describe
    if device.device_type=="router":
        return {"ACLs":acl_lines(device,sim.acl_hits)+binding_lines(device),
                "Firewall":firewall_lines(sim,device)+session_lines(sim,device),
                "NAT/PAT":nat_lines(sim,device),
                "OSPF":describe(sim,device,"config")+(describe(sim,device,"neighbor")+describe(sim,device,"database") if device.ospf else []),
                "Routes":sim.routing_table(device)}
    if device.device_type=="switch":
        return {"Port security":security_lines(sim,device),"ARP security":arp_lines(sim,device)+arp_bindings(sim,device)}
    return {}
