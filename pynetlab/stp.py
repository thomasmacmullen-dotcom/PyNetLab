"""Deterministic common spanning tree for point-to-point switch links.

Models the converged result of bridge information exchange, not actual
BPDU timers or IEEE wire-format packets. Mixed enabled/disabled switches
are conservatively treated as an unmanaged component.
"""
from dataclasses import dataclass,field
from heapq import heappop,heappush

def validate_config(device,enabled,priority,costs):
    if type(enabled) is not bool:
        raise ValueError("STP enabled must be boolean.")
    if type(priority) is not int or not 0<=priority<=61440 or priority%4096:
        raise ValueError("Bridge priority must be 0–61440 in increments of 4096.")
    if not isinstance(costs,dict):
        raise ValueError("Invalid port costs.")
    valid={p.id for p in device.interfaces}
    for iid,cost in costs.items():
        if iid not in valid or type(cost) is not int or not 1<=cost<=200000000:
            raise ValueError("Port cost must be 1–200000000 on a valid switch port.")
    if device.device_type!="switch" and (not enabled or priority!=32768 or costs):
        raise ValueError("STP configuration requires a switch.")

def apply_config(device,enabled,priority,costs):
    validate_config(device,enabled,priority,costs)
    device.stp_enabled,device.bridge_priority,device.stp_costs=enabled,priority,dict(costs)

def bridge_id(d):
    return (d.bridge_priority,min(p.mac_address.lower() for p in d.interfaces),d.id)

def port_id(d,iid):
    return next(i for i,p in enumerate(d.interfaces,1) if p.id==iid)

def cost(d,iid):
    return d.stp_costs.get(iid,19)

@dataclass
class Tree:
    roots: dict=field(default_factory=dict)
    distances: dict=field(default_factory=dict)
    roles: dict=field(default_factory=dict)
    blocked: set=field(default_factory=set)
    unsafe: set=field(default_factory=set)
    unmanaged: set=field(default_factory=set)

def calculate(topology):
    switches={d.id:d for d in topology.devices if d.device_type=="switch"}
    adj={sid:[] for sid in switches}
    result=Tree()
    links=[]
    for cable in topology.cables:
        a,b=cable.source_id,cable.target_id
        ai,bi=cable.source_interface_id,cable.target_interface_id
        active=topology.cable_active(cable)
        for sid,iid in ((a,ai),(b,bi)):
            if sid in switches:
                result.roles[(sid,iid)]="Designated" if active else "Disabled"
        if active and a in switches and b in switches:
            adj[a].append((b,ai,bi,cable.id))
            adj[b].append((a,bi,ai,cable.id))
            links.append((a,b,ai,bi,cable.id))
    remaining=set(switches)
    while remaining:
        start=min(remaining)
        component={start}
        pending=[start]
        while pending:
            u=pending.pop()
            for v,*_ in adj[u]:
                if v not in component:
                    component.add(v)
                    pending.append(v)
        remaining-=component
        edges=[edge for edge in links if edge[0] in component]
        if not all(switches[u].stp_enabled for u in component):
            result.unmanaged.update(component)
            if len(edges)>=len(component):
                result.unsafe.update(component)
            continue
        root=min(component,key=lambda u:bridge_id(switches[u]))
        dist={root:0}
        parent={}
        choices={}
        queue=[(0,root)]
        while queue:
            distance,u=heappop(queue)
            if distance!=dist[u]:
                continue
            for v,ui,vi,cid in adj[u]:
                candidate=distance+cost(switches[v],vi)
                tie=(bridge_id(switches[u]),port_id(switches[u],ui),port_id(switches[v],vi),cid)
                if candidate<dist.get(v,float("inf")) or (candidate==dist.get(v) and tie<choices[v]):
                    dist[v]=candidate
                    choices[v]=tie
                    parent[v]=(cid,vi)
                    heappush(queue,(candidate,v))
        for u in component:
            result.roots[u]=root
            result.distances[u]=dist[u]
        for a,b,ai,bi,cid in edges:
            left=(dist[a],bridge_id(switches[a]),port_id(switches[a],ai))
            right=(dist[b],bridge_id(switches[b]),port_id(switches[b],bi))
            designated=(a,ai) if left<right else (b,bi)
            other=(b,bi) if left<right else (a,ai)
            result.roles[designated]="Designated"
            if parent.get(other[0])==(cid,other[1]):
                result.roles[other]="Root"
            else:
                result.roles[other]="Alternate"
                result.blocked.add(cid)
    return result

def signature(topology):
    return (tuple(sorted((d.id,d.stp_enabled,d.bridge_priority,tuple(sorted(d.stp_costs.items())),
                          tuple((p.id,p.enabled,p.mac_address) for p in d.interfaces))
                         for d in topology.devices)),
            tuple(sorted((c.id,c.source_id,c.target_id,c.source_interface_id,c.target_interface_id,c.enabled)
                         for c in topology.cables)))

def show(topology,device,tree,detail=False,root_only=False):
    lines=["Common Spanning Tree (converged model)"]
    if device.id in tree.unmanaged:
        lines.append("STP disabled or mixed component; "+("unsafe switching loop" if device.id in tree.unsafe else "unmanaged acyclic topology"))
    else:
        root=topology.get_device(tree.roots[device.id])
        lines.extend([f"Root Bridge: {root.name}",f"Root Priority: {root.bridge_priority}",
                      f"Local Priority: {device.bridge_priority}",f"Root Path Cost: {tree.distances[device.id]}",
                      f"Bridge ID: {bridge_id(device)[:2]}"])
    if root_only:
        return lines
    lines.append("Port       Cost       Role         State")
    for p in device.interfaces:
        role=tree.roles.get((device.id,p.id),"Disabled")
        state="Blocking" if role=="Alternate" else "Disabled" if role=="Disabled" else "Forwarding"
        lines.append(f"{p.name:<10} {cost(device,p.id):<10} {role:<12} {state}")
    if detail:
        lines.append("BPDU model: root ID, root path cost, sender bridge ID and sender port ID; no timed exchange.")
        for v in topology.devices:
            if v.device_type=="switch" and tree.roots.get(v.id)==tree.roots.get(device.id) and v.id in tree.roots:
                lines.append(f"Bridge {v.name}: root {topology.get_device(tree.roots[v.id]).name}, cost {tree.distances[v.id]}, ID {bridge_id(v)[:2]}")
    return lines
