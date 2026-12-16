"""Immutable educational snapshots derived from the real OSPF SPF calculation."""
from dataclasses import dataclass
from csv import writer
from io import StringIO
from .ospf import shortest_paths, SPFFrame, Edge


@dataclass(frozen=True)
class RouterNode:
    id: str
    name: str
    router_id: str
    x: float
    y: float


@dataclass(frozen=True)
class ExplorerRun:
    root: str
    nodes: tuple[RouterNode,...]
    edges: tuple[tuple[str,Edge],...]
    frames: tuple[SPFFrame,...]
    interfaces: tuple[tuple[str,str],...]
    # Candidates are deliberately not the forwarding table (connected/static can override).
    routes: tuple[tuple[str,str,str,int],...]

    def labels(self):
        return {n.id:f"{n.name} ({n.router_id})" for n in self.nodes}

    def port_names(self):
        return dict(self.interfaces)

    def distances(self):
        return {n.router:n.distance for n in self.frames[-1].nodes}


def build_run(sim,root):
    area=sim.ospf_area()
    if root not in area.routers:
        raise ValueError("Select an OSPF router with a unique router ID.")
    result=shortest_paths(root,area.links,area.routers,record=True)
    operational=area.trees[root]
    if (result.distances,result.parents,result.first)!=(operational.distances,operational.parents,operational.first):
        raise RuntimeError("Recorded SPF differs from the operational calculation.")
    nodes=tuple(RouterNode(d.id,d.name,d.ospf["router_id"],d.x,d.y)
                for d in sorted(area.routers.values(),key=lambda d:(d.name,d.id)))
    interfaces=tuple((p.id,p.name) for d in area.routers.values() for p in d.interfaces)
    edges=tuple((did,edge) for did in sorted(area.links) for edge in area.links[did])
    routes=tuple((str(r.network),r.next_hop,area.routers[root].interface(r.port).name,r.cost)
                 for r in area.routes[root])
    return ExplorerRun(root,nodes,edges,tuple(result.frames),interfaces,routes)


def format_distance(distance):
    return "∞" if distance is None else str(distance)


def comparison(previous,current):
    """Compare final router distances, not the partially computed frame."""
    old=previous.distances()
    new=current.distances()
    labels={**previous.labels(),**current.labels()}
    rows=[]
    for did in sorted(set(old)|set(new),key=lambda did:(labels[did],did)):
        before=old.get(did)
        after=new.get(did)
        if did not in old: change="added"
        elif did not in new: change="removed"
        elif before is None and after is not None: change="reachable"
        elif before is not None and after is None: change="unreachable"
        elif before==after: change="unchanged"
        else: change=f"{after-before:+d}"
        rows.append((labels[did],format_distance(before) if did in old else "—",
                     format_distance(after) if did in new else "—",change))
    return rows


def export_csv(run):
    """Spreadsheet-friendly full history; infinity/unreachable is explicit."""
    buffer=StringIO(newline="")
    out=writer(buffer)
    labels=run.labels()
    ports=run.port_names()
    out.writerow(["root","step","record","current","router","distance","state","predecessor",
                  "interface","edge cost","candidate","previous","outcome","next hop","prefix"])
    for i,frame in enumerate(run.frames):
        current=labels.get(frame.current,"")
        for n in frame.nodes:
            state="settled" if n.settled else "tentative" if n.distance is not None else "unreached"
            if i==len(run.frames)-1 and n.distance is None: state="unreachable"
            out.writerow([labels[run.root],i,"node",current,labels[n.router],format_distance(n.distance),
                          state,labels.get(n.predecessor,""),ports.get(n.incoming.local_port,"") if n.incoming else "",
                          n.incoming.cost if n.incoming else "","","","","",""])
        for rel in frame.relaxations:
            out.writerow([labels[run.root],i,"relaxation",current,labels[rel.edge.peer],"","",
                          labels[rel.source],ports[rel.edge.local_port],rel.edge.cost,rel.candidate,
                          format_distance(rel.previous),rel.outcome,rel.edge.next_hop,""])
    for prefix,hop,port,cost in run.routes:
        out.writerow([labels[run.root],len(run.frames)-1,"route","","",cost,"","",port,"","","","candidate",hop,prefix])
    return buffer.getvalue()
