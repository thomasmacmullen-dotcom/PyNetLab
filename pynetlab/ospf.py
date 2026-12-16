"""Converged, single-area educational OSPF. No wire-format packets or timers."""
from collections import Counter, defaultdict, deque
from dataclasses import dataclass, field
from heapq import heappop, heappush
from ipaddress import IPv4Address, IPv4Network

from .subinterfaces import interface_up, router_ingress, wire_tag
from .vlans import ingress_vlan, eligible, egress_tag


def configure_ospf(device, config):
    if not isinstance(config, dict) or (config and device.device_type != "router"):
        raise ValueError("OSPF configuration requires a router.")
    if not config:
        device.ospf = {}
        return
    if set(config) != {"router_id", "interfaces"} or not isinstance(config["interfaces"], dict):
        raise ValueError("OSPF requires a router ID and interface settings.")
    rid = IPv4Address(config["router_id"])
    if rid.is_unspecified or rid.is_multicast or int(rid) == 0xffffffff:
        raise ValueError("Select a nonzero unicast OSPF router ID.")
    result = {}
    for iid, row in config["interfaces"].items():
        port = device.interface(iid)
        if not isinstance(row, dict) or set(row) != {"cost", "passive"}:
            raise ValueError("OSPF interface requires a cost and passive setting.")
        if type(row["cost"]) is not int or not 1 <= row["cost"] <= 65535 or type(row["passive"]) is not bool:
            raise ValueError("OSPF cost must be 1–65535 and passive must be boolean.")
        result[iid] = dict(row)
    device.ospf = {"router_id": str(rid), "interfaces": result}


@dataclass(frozen=True)
class Edge:
    peer: str
    local_port: str
    remote_port: str
    next_hop: str
    cost: int


@dataclass(frozen=True)
class Route:
    network: IPv4Network
    port: str
    next_hop: str
    cost: int
    advertiser: str


@dataclass(frozen=True)
class NodeState:
    router: str
    distance: int | None
    predecessor: str | None
    incoming: Edge | None
    settled: bool


@dataclass(frozen=True)
class Relaxation:
    source: str
    edge: Edge
    candidate: int
    previous: int | None
    outcome: str


@dataclass(frozen=True)
class SPFFrame:
    current: str | None
    nodes: tuple[NodeState, ...]
    relaxations: tuple[Relaxation, ...] = ()


@dataclass
class SPF:
    distances: dict = field(default_factory=dict)
    first: dict = field(default_factory=dict)
    parents: dict = field(default_factory=dict)
    steps: list = field(default_factory=list)
    frames: list[SPFFrame] = field(default_factory=list)


@dataclass
class Area:
    routers: dict = field(default_factory=dict)
    links: dict = field(default_factory=dict)
    prefixes: dict = field(default_factory=dict)
    trees: dict = field(default_factory=dict)
    routes: dict = field(default_factory=dict)
    duplicates: set = field(default_factory=set)


def signature(sim):
    """Only routing/control-plane settings and active L2 topology determine SPF."""
    return (
        tuple(sorted((d.id, repr(d.ospf), repr(d.vlans), repr(d.access_vlans),
                      repr(d.trunks), repr(d.port_security), d.stp_enabled, d.bridge_priority,
                      repr(d.stp_costs),
                      tuple((p.id,p.ip_address,p.subnet_mask,p.enabled,p.parent_id,p.vlan_id,p.native,p.mac_address)
                            for p in d.interfaces)) for d in sim.topology.devices)),
        tuple(sorted((c.id,c.source_id,c.target_id,c.source_interface_id,c.target_interface_id,c.enabled)
                     for c in sim.topology.cables)),
        tuple(sorted((key, row["signature"], row["shutdown"])
                     for key,row in sim.port_security_state.items() if row["shutdown"])),
    )


def _network(port):
    return IPv4Network(f"{port.ip_address}/{port.subnet_mask}", strict=False)


def _reachable(source, port, devices, physical, tree):
    """Walk the active VLAN fabric without transmitting or changing MAC tables."""
    queue = deque((did,iid,wire_tag(port)) for did,iid in physical.get((source.id,port.parent_id or port.id), []))
    seen, found = set(), set()
    while queue:
        did,iid,tag = queue.popleft()
        if (did,iid,tag) in seen:
            continue
        seen.add((did,iid,tag))
        d = devices[did]
        if d.device_type == "router":
            logical = router_ingress(d,iid,tag)
            if logical and d.id != source.id:
                found.add((d.id,logical.id))
            continue
        if d.device_type != "switch" or d.id in tree.unsafe:
            continue
        try:
            vid = ingress_vlan(d,iid,tag)
        except ValueError:
            continue
        for out in d.interfaces:
            if out.id != iid and eligible(d,out.id,vid):
                queue.extend((peer,remote,egress_tag(d,out.id,vid))
                             for peer,remote in physical.get((d.id,out.id), []))
    return found


def shortest_paths(root, links, routers, *, record=False):
    """Dijkstra with directed outgoing costs and a deterministic single next hop."""
    result = SPF(distances={root: 0})
    # Favor lowest router ID, then local interface ID and next-hop IP for ties.
    choices = {root: ()}
    queue = [(0, (), root)]
    settled = set()
    incoming = {}
    ordered = sorted(routers,key=lambda did:(int(IPv4Address(routers[did].ospf["router_id"])),did)) if record else ()
    def capture(current, relaxations=()):
        result.frames.append(SPFFrame(current,tuple(
            NodeState(did,result.distances.get(did),result.parents.get(did),incoming.get(did),did in settled)
            for did in ordered),tuple(relaxations)))
    if record:
        capture(None)
    while queue:
        distance, choice, node = heappop(queue)
        if node in settled or (distance,choice) != (result.distances[node],choices[node]):
            continue
        settled.add(node)
        result.steps.append((node,distance))
        relaxations=[]
        for edge in links[node]:
            peer = edge.peer
            candidate = distance + edge.cost
            previous = result.distances.get(peer)
            if peer in settled:
                if record: relaxations.append(Relaxation(node,edge,candidate,previous,"already settled"))
                continue
            first = edge if node == root else result.first[node]
            tie = (int(IPv4Address(routers[first.peer].ospf["router_id"])),
                   first.local_port, int(IPv4Address(first.next_hop)),
                   int(IPv4Address(routers[node].ospf["router_id"])), node)
            if (candidate,tie) < (result.distances.get(peer,float("inf")),choices.get(peer,())):
                result.distances[peer] = candidate
                choices[peer] = tie
                result.first[peer] = first
                result.parents[peer] = node
                heappush(queue,(candidate,tie,peer))
                if record:
                    incoming[peer]=edge
                    relaxations.append(Relaxation(node,edge,candidate,previous,
                                                 "tie improved" if candidate==previous else "updated"))
            elif record:
                relaxations.append(Relaxation(node,edge,candidate,previous,"unchanged"))
        if record:
            capture(node,relaxations)
    return result


def calculate(sim):
    from .port_security import blocked
    devices = {d.id:d for d in sim.topology.devices}
    configured = {d.id:d for d in devices.values() if d.device_type=="router" and d.ospf}
    ids = Counter(d.ospf["router_id"] for d in configured.values())
    duplicates = {rid for rid,n in ids.items() if n>1}
    routers = {did:d for did,d in configured.items() if d.ospf["router_id"] not in duplicates}
    area = Area(routers=routers, duplicates=duplicates)
    if not routers:
        return area
    tree = sim.spanning_tree()
    physical = defaultdict(list)
    for c in sim.topology.cables:
        a,b,ai,bi = c.source_id,c.target_id,c.source_interface_id,c.target_interface_id
        if not sim.topology.cable_active(c) or c.id in tree.blocked:
            continue
        if blocked(sim,devices[a],ai) or blocked(sim,devices[b],bi):
            continue
        physical[a,ai].append((b,bi))
        physical[b,bi].append((a,ai))
    live, visible = {}, {}
    # Duplicate IPv4 interface addresses cannot be used as unambiguous next hops.
    addresses = Counter(p.ip_address for d in devices.values() if d.device_type=="router"
                        for p in d.interfaces if p.ip_address and interface_up(d,p))
    for did,d in routers.items():
        live[did] = {}
        for port in d.interfaces:
            cfg = d.ospf["interfaces"].get(port.id)
            if not cfg or not port.ip_address or not interface_up(d,port) or addresses[port.ip_address]>1:
                continue
            if not physical.get((did,port.parent_id or port.id)):
                continue
            live[did][port.id] = (port,cfg)
            if not cfg["passive"]:
                visible[did,port.id] = _reachable(d,port,devices,physical,tree)
        area.links[did] = []
        area.prefixes[did] = [(_network(p),cfg["cost"],p.id) for p,cfg in live[did].values()]
    for did,ports in live.items():
        for iid,(port,cfg) in ports.items():
            for peer,pid in sorted(visible.get((did,iid),set())):
                if peer not in live or pid not in live[peer] or (did,iid) not in visible.get((peer,pid),set()):
                    continue
                remote,_ = live[peer][pid]
                if _network(remote) != _network(port):
                    continue
                area.links[did].append(Edge(peer,iid,pid,remote.ip_address,cfg["cost"]))
    for did,d in routers.items():
        spf = shortest_paths(did,area.links,routers)
        area.trees[did] = spf
        best = {}
        for peer,distance in spf.distances.items():
            if peer == did:
                continue
            first = spf.first[peer]
            for network,cost,_ in area.prefixes[peer]:
                route = Route(network,first.local_port,first.next_hop,distance+cost,peer)
                rank = (route.cost,int(IPv4Address(routers[peer].ospf["router_id"])),route.port,route.next_hop)
                if network not in best or rank < best[network][0]:
                    best[network] = (rank,route)
        area.routes[did] = [v[1] for _,v in sorted(best.items(),key=lambda x:(int(x[0].network_address),x[0].prefixlen))]
    return area


def config_lines(device):
    if not device.ospf:
        return ["OSPF disabled."]
    return [f"OSPF area 0; router ID {device.ospf['router_id']}",
            *[f"{device.interface(iid).name}: cost {row['cost']}; {'passive' if row['passive'] else 'active'}"
              for iid,row in sorted(device.ospf["interfaces"].items())]]


def describe(sim, device, operation):
    area = sim.ospf_area()
    if not device.ospf:
        return ["OSPF disabled."]
    if device.ospf["router_id"] in area.duplicates:
        return ["OSPF duplicate router ID; adjacency suppressed."]
    if operation == "neighbor":
        return ["OSPF area 0 neighbors (converged)", *[
            f"{area.routers[e.peer].name} {area.routers[e.peer].ospf['router_id']} FULL via {device.interface(e.local_port).name} {e.next_hop}, cost {e.cost}"
            for e in area.links.get(device.id,[])]] if area.links.get(device.id) else ["No OSPF neighbors."]
    if operation == "database":
        lines = ["Area 0 link-state database (reachable routers only)"]
        for peer in area.trees[device.id].distances:
            d = area.routers[peer]
            lines.append(f"Router LSA: {d.name} {d.ospf['router_id']}")
            lines.extend(f"  link to {area.routers[e.peer].name} cost {e.cost}" for e in area.links[peer])
            lines.extend(f"  network {net} cost {cost}" for net,cost,_ in area.prefixes[peer])
        return lines
    if operation == "route":
        return ["OSPF calculated candidates (before connected/static preference)", *[
            f"O {r.network} via {r.next_hop}, {device.interface(r.port).name}, metric {r.cost}"
            for r in area.routes[device.id]]]
    if operation == "spf":
        from .networking import SimulationEvent
        lines = ["Dijkstra SPF settled order",f"Root: {device.name}"]
        spf = area.trees[device.id]
        for i,(peer,distance) in enumerate(spf.steps):
            parent=area.routers[spf.parents[peer]].name if peer in spf.parents else "root"
            msg=f"Step {i+1}: settle {area.routers[peer].name}, distance {distance}, predecessor {parent}."
            lines.append(msg)
            sim.events.append(SimulationEvent("ospf_spf",msg,target_id=peer))
        return lines
    return config_lines(device)


def command(sim,device,cmd):
    from copy import deepcopy
    if cmd[:3] == ["show","ip","ospf"]:
        if len(cmd)==3: return config_lines(device)
        if len(cmd)==4 and cmd[3] in ("neighbor","database","route","spf"):
            return describe(sim,device,cmd[3])
        raise ValueError("Use show ip ospf [neighbor|database|route|spf].")
    cfg = deepcopy(device.ospf)
    if cmd == ["ospf","disable"]:
        cfg = {}
    elif cmd[:2]==["ospf","enable"] and len(cmd)==3:
        rid=str(IPv4Address(cmd[2]))
        if any(d.id!=device.id and d.ospf.get("router_id")==rid for d in sim.topology.devices):
            raise ValueError("OSPF router ID must be unique.")
        cfg={"router_id":rid,"interfaces":cfg.get("interfaces",{})}
    else:
        if not cfg:
            raise ValueError("Enable OSPF with a router ID first.")
        if len(cmd) < 3:
            raise ValueError("Select an OSPF interface.")
        port=next((p for p in device.interfaces if p.name==cmd[2]),None)
        if port is None:
            raise ValueError("Unknown interface.")
        rows=cfg["interfaces"]
        if len(cmd)==5 and cmd[1]=="interface" and cmd[3]=="cost":
            rows[port.id]=dict(cost=int(cmd[4]),passive=rows.get(port.id,{}).get("passive",False))
        elif len(cmd)==4 and cmd[1]=="interface" and cmd[3]=="remove":
            rows.pop(port.id,None)
        elif len(cmd)==4 and cmd[1]=="passive" and cmd[3] in ("on","off") and port.id in rows:
            rows[port.id]["passive"]=cmd[3]=="on"
        else:
            raise ValueError("Invalid OSPF command. Type help.")
    configure_ospf(device,cfg)
    return config_lines(device)
