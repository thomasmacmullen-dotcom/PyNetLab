"""Deterministic educational TCP connection setup and teardown over modeled IPv4."""
from dataclasses import dataclass,field
from ipaddress import IPv4Address
from .services import HOST_TYPES
from .transport import port_number
from .reliable import ReliableTCP
from .congestion import new_reno

def configure_tcp(device,listeners):
    if not isinstance(listeners,list) or (listeners and device.device_type not in HOST_TYPES):
        raise ValueError("TCP listeners require a PC or server.")
    clean=[port_number(p) for p in listeners]
    if len(set(clean))!=len(clean): raise ValueError("Duplicate TCP listener.")
    device.tcp_listeners=sorted(clean)

@dataclass(frozen=True)
class TCPSegment:
    source_port:int
    destination_port:int
    flags:tuple[str,...]
    sequence:int
    acknowledgment:int=0
    window:int=65535
    payload:bytes=b""
    def __post_init__(self):
        port_number(self.source_port)
        port_number(self.destination_port)
        if not isinstance(self.flags,tuple) or not self.flags or len(set(self.flags))!=len(self.flags) or any(x not in ("SYN","ACK","FIN","RST","PSH") for x in self.flags):
            raise ValueError("Invalid TCP flags.")
        if any(type(v) is not int or not 0<=v<=0xffffffff for v in (self.sequence,self.acknowledgment)):
            raise ValueError("Invalid TCP sequence or acknowledgment.")
        if type(self.window) is not int or not 0<=self.window<=65535: raise ValueError("Invalid TCP window.")
        if not isinstance(self.payload,bytes): raise ValueError("TCP payload must be bytes.")

@dataclass
class TCPConnection:
    id:int
    client_id:str
    server_id:str
    client_ip:str
    server_ip:str
    client_port:int
    server_port:int
    client_next:int
    server_next:int
    client_state:str="CLOSED"
    server_state:str="CLOSED"
    client_received:bytearray=field(default_factory=bytearray)
    server_received:bytearray=field(default_factory=bytearray)
    client_acked:int=1001
    server_acked:int=5001
    data_attempts:int=0
    ack_attempts:int=0
    data_dropped:int=0
    ack_dropped:int=0
    retransmissions:int=0
    duplicates:int=0
    timeouts:int=0
    simulated_ms:int=0
    client_expected:int=5001
    server_expected:int=1001
    client_peer_window:int=65535
    server_peer_window:int=65535
    client_unread:int=0
    server_unread:int=0
    client_ooo:dict=field(default_factory=dict)
    server_ooo:dict=field(default_factory=dict)
    client_pending:bytearray=field(default_factory=bytearray)
    server_pending:bytearray=field(default_factory=bytearray)
    peak_flight:int=0
    client_reno:object=None
    server_reno:object=None

class TCP(ReliableTCP):
    def tcp_listener_lines(self,device):
        return [f"{device.name} TCP listeners",*[f"TCP {p}: LISTEN" for p in device.tcp_listeners]] if device.tcp_listeners else [f"{device.name}: No TCP listeners."]

    def tcp_connection_lines(self,device):
        rows=[f"ID {x.id}: {x.client_ip}:{x.client_port} [{x.client_state}] <-> {x.server_ip}:{x.server_port} [{x.server_state}]" for x in self.tcp_connections.values() if device.id in (x.client_id,x.server_id)]
        return [f"{device.name} TCP connections",*rows] if rows else ["No TCP connections."]

    def _tcp_state(self,conn,side,state,trace):
        from .networking import SimulationEvent
        setattr(conn,side+"_state",state)
        did=getattr(conn,side+"_id")
        msg=f"TCP connection {conn.id}: {side} -> {state}"
        trace.append(msg)
        self.events.append(SimulationEvent("tcp_state",msg,target_id=did))

    def _tcp_wire(self,source,target,segment,trace):
        from .networking import EthernetFrame,SimulationEvent
        msg=f"TCP {'+'.join(segment.flags)} {source.name}:{segment.source_port} -> {target.name}:{segment.destination_port} SEQ={segment.sequence} ACK={segment.acknowledgment} LEN={len(segment.payload)}"
        trace.append(msg)
        _,recipient,_=self._forward_ip(source,source.ip_address,target.ip_address,"TCP "+ "+".join(segment.flags),None,128,trace,EthernetFrame,SimulationEvent,tcp=segment)
        if recipient.id!=target.id: raise ValueError("TCP segment reached an unexpected endpoint.")

    def tcp_connect(self,source_id,destination,port,source_port=None):
        from .networking import SimulationResult,SimulationEvent
        self.events=[]
        trace=[]
        conn=None
        try:
            source=self.topology.get_device(source_id)
            target,_=self.endpoint(str(IPv4Address(destination)))
            if source.device_type not in HOST_TYPES or target is None or target.device_type not in HOST_TYPES or source.id==target.id: raise ValueError("TCP requires two different configured endpoints.")
            self._interface(source)
            port_number(port)
            if len(self.tcp_connections)>=1000: raise ValueError("Connection history limit reached; use tcp clear for closed connections.")
            active=[x for x in self.tcp_connections.values() if x.client_state!="CLOSED" or x.server_state!="CLOSED"]
            used={x.client_port for x in active if x.client_id==source.id}|{x.server_port for x in active if x.server_id==source.id}|set(source.tcp_listeners)
            if source_port is None:
                sport=next((q for q in range(49152,65536) if q not in used),None)
                if sport is None: raise ValueError("No free ephemeral TCP ports.")
            else: sport=port_number(source_port)
            if sport in used: raise ValueError("Source TCP port is already in use.")
            self.tcp_next_id+=1
            conn=TCPConnection(self.tcp_next_id,source.id,target.id,source.ip_address,target.ip_address,sport,port,1000,5000,server_state="LISTEN" if port in target.tcp_listeners else "CLOSED")
            conn.client_peer_window=target.tcp_receive_window
            conn.server_peer_window=source.tcp_receive_window
            self.tcp_connections[conn.id]=conn
            self._tcp_state(conn,"client","SYN-SENT",trace)
            self._tcp_wire(source,target,TCPSegment(sport,port,("SYN",),conn.client_next,window=source.tcp_receive_window),trace)
            conn.client_next+=1
            if port not in target.tcp_listeners:
                self._tcp_wire(target,source,TCPSegment(port,sport,("RST","ACK"),0,conn.client_next,0),trace)
                self._tcp_state(conn,"client","CLOSED",trace)
                return SimulationResult(False,[f"Connection refused: TCP port {port} closed (RST received)."],trace,list(self.events))
            self._tcp_state(conn,"server","SYN-RECEIVED",trace)
            self._tcp_wire(target,source,TCPSegment(port,sport,("SYN","ACK"),conn.server_next,conn.client_next,window=target.tcp_receive_window),trace)
            conn.server_next+=1
            self._tcp_state(conn,"client","ESTABLISHED",trace)
            self._tcp_wire(source,target,TCPSegment(sport,port,("ACK",),conn.client_next,conn.server_next,window=source.tcp_receive_window),trace)
            self._tcp_state(conn,"server","ESTABLISHED",trace)
            conn.client_reno=new_reno(source)
            conn.server_reno=new_reno(target)
            for state,ack in ((conn.client_reno,conn.client_acked),(conn.server_reno,conn.server_acked)):
                if state: state.record(0,"connection established",ack,0)
            return SimulationResult(True,[f"TCP connection {conn.id} established.",*self.tcp_connection_lines(source)],trace,list(self.events))
        except (ValueError,KeyError) as exc:
            msg=f"TCP connect failed: {exc}"
            self.events.append(SimulationEvent("drop",msg,target_id=source_id))
            return SimulationResult(False,[msg],trace,list(self.events))

    def tcp_close(self,device_id,connection_id):
        from .networking import SimulationResult,SimulationEvent
        self.events=[]
        trace=[]
        try:
            conn=self.tcp_connections.get(connection_id)
            if conn is None or device_id not in (conn.client_id,conn.server_id): raise ValueError("Connection not found for this endpoint.")
            if (conn.client_state,conn.server_state)!=("ESTABLISHED","ESTABLISHED"): raise ValueError("Both endpoints must be established; use tcp abort for incomplete connections.")
            if conn.client_pending or conn.server_pending: raise ValueError("Pending data remains; resume or abort connection.")
            client=self.topology.get_device(conn.client_id)
            server=self.topology.get_device(conn.server_id)
            if (client.ip_address,server.ip_address)!=(conn.client_ip,conn.server_ip): raise ValueError("Endpoint address changed; abort connection.")
            if device_id==conn.client_id:
                a,z,first,last=client,server,"client","server"
            else: a,z,first,last=server,client,"server","client"
            ap,zp=getattr(conn,first+"_port"),getattr(conn,last+"_port")
            an,zn=getattr(conn,first+"_next"),getattr(conn,last+"_next")
            self._tcp_state(conn,first,"FIN-WAIT-1",trace)
            self._tcp_wire(a,z,TCPSegment(ap,zp,("FIN","ACK"),an,zn),trace)
            an+=1
            setattr(conn,first+"_next",an)
            self._tcp_state(conn,last,"CLOSE-WAIT",trace)
            self._tcp_wire(z,a,TCPSegment(zp,ap,("ACK",),zn,an),trace)
            self._tcp_state(conn,first,"FIN-WAIT-2",trace)
            self._tcp_state(conn,last,"LAST-ACK",trace)
            self._tcp_wire(z,a,TCPSegment(zp,ap,("FIN","ACK"),zn,an),trace)
            zn+=1
            setattr(conn,last+"_next",zn)
            self._tcp_state(conn,first,"TIME-WAIT",trace)
            self._tcp_wire(a,z,TCPSegment(ap,zp,("ACK",),an,zn),trace)
            self._tcp_state(conn,last,"CLOSED",trace)
            trace.append("Modeled TIME-WAIT interval elapsed (no real-time delay).")
            self._tcp_state(conn,first,"CLOSED",trace)
            return SimulationResult(True,[f"TCP connection {connection_id} closed."],trace,list(self.events))
        except (ValueError,KeyError) as exc:
            msg=f"TCP close failed: {exc}"
            self.events.append(SimulationEvent("drop",msg,target_id=device_id))
            return SimulationResult(False,[msg],trace,list(self.events))

    def tcp_abort(self,device_id,connection_id):
        conn=self.tcp_connections.get(connection_id)
        if conn is None or device_id not in (conn.client_id,conn.server_id): raise ValueError("Connection not found for this endpoint.")
        # Explicit instructor cleanup, not a modeled on-wire RST.
        conn.client_state=conn.server_state="CLOSED"
        return [f"Connection {connection_id} locally discarded (simulation cleanup, no wire RST)."]
