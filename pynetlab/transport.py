"""Generic UDP application delivery over modeled IPv4; no operating-system sockets."""
from dataclasses import dataclass
from ipaddress import IPv4Address
from .services import HOST_TYPES,UDPDatagram

def port_number(value):
    if type(value) is not int or not 1<=value<=65535:
        raise ValueError("Port must be 1–65535.")
    return value

def configure_transport(device,listeners,drop_every=0):
    if not isinstance(listeners,list) or (listeners and device.device_type not in HOST_TYPES):
        raise ValueError("UDP listeners require a PC or server.")
    clean=[port_number(p) for p in listeners]
    if len(set(clean))!=len(clean): raise ValueError("Duplicate UDP listener.")
    if any(p in (53,67,68) for p in clean): raise ValueError("UDP ports 53, 67 and 68 are reserved for simulated DNS/DHCP.")
    if type(drop_every) is not int or not 0<=drop_every<=10000 or (drop_every and device.device_type not in HOST_TYPES):
        raise ValueError("Loss interval must be 0–10000 on a host; 0 disables loss.")
    device.udp_listeners=sorted(clean)
    device.udp_drop_every=drop_every

@dataclass(frozen=True)
class ReceivedDatagram:
    source_ip:str
    source_port:int
    destination_port:int
    text:str
    transaction_id:int

class Transport:
    def udp_listener_lines(self,device):
        return [f"{device.name} generic UDP listeners",*[f"UDP {p}: LISTEN" for p in device.udp_listeners]] if device.udp_listeners else [f"{device.name}: No generic UDP listeners."]

    def udp_received_lines(self,device):
        rows=self.udp_received.get(device.id,[])
        return [f"{device.name} UDP received (latest 100)",*[f"{x.source_ip}:{x.source_port} -> {x.destination_port}: {x.text}" for x in rows]] if rows else ["No received UDP messages."]

    def udp_send(self,source_id,destination,destination_port,text,source_port=None):
        from .networking import EthernetFrame,SimulationEvent,SimulationResult
        self.events=[]
        trace=[]
        try:
            source=self.topology.get_device(source_id)
            if source.device_type not in HOST_TYPES: raise ValueError("UDP send requires a PC or server.")
            port_number(destination_port)
            if not isinstance(text,str) or len(text.encode("utf-8"))>1472: raise ValueError("UDP message must be text of at most 1472 UTF-8 bytes.")
            target,_=self.endpoint(str(IPv4Address(destination)))
            if target is not None and target.id==source.id: raise ValueError("Destination must be a different configured endpoint.")
            origin=self._origin_ip(source,destination)
            self.udp_xid=(self.udp_xid+1)&0xffffffff
            sport=port_number(source_port) if source_port is not None else 49152+self.udp_xid%16384
            data=UDPDatagram(sport,destination_port,"UDP Message",self.udp_xid,(("Payload",text),("Payload bytes",str(len(text.encode("utf-8"))))))
            count=self.udp_attempts.get(source.id,0)+1
            self.udp_attempts[source.id]=count
            trace.append(f"{source.name}: send UDP {sport} -> {destination}:{destination_port}, attempt {count}.")
            ttl,recipient,incoming=self._forward_ip(source,origin,destination,data.message_type,None,128,trace,EthernetFrame,SimulationEvent,udp=data)
            if recipient.device_type not in HOST_TYPES: raise ValueError("Datagram did not reach a host.")
            target=recipient
            frame=self.last_ip_frame
            data=frame.udp
            destination_port=data.destination_port
            sport=data.source_port
            if source.udp_drop_every and count%source.udp_drop_every==0:
                message="Controlled loss: datagram discarded before application delivery; no UDP retransmission."
                trace.append(message)
                self.events.append(SimulationEvent("drop",message,target_id=target.id,frame=frame))
                return SimulationResult(False,[message],trace,list(self.events))
            if destination_port not in target.udp_listeners:
                message=f"{target.name}: UDP port {destination_port} closed."
                trace.append(message)
                self.events.append(SimulationEvent("drop",message,target_id=target.id,frame=frame))
                try:
                    self._forward_ip(target,target.ip_address,str(origin),"ICMP Destination Unreachable",None,128,trace,EthernetFrame,SimulationEvent,code=3,quoted=f"UDP {sport}->{destination_port}")
                    trace.append("ICMP Destination Unreachable (type 3, code 3) returned.")
                except ValueError as exc: trace.append(f"ICMP error could not return: {exc}")
                return SimulationResult(False,[message,"No UDP acknowledgment or retransmission."],trace,list(self.events))
            inbox=self.udp_received.setdefault(target.id,[])
            inbox.append(ReceivedDatagram(frame.source_ip,sport,destination_port,text,data.transaction_id))
            del inbox[:-100]
            message=f"UDP message delivered to {target.name}:{destination_port} ({len(text.encode('utf-8'))} bytes; TTL {ttl})."
            trace.append(message)
            self.events.append(SimulationEvent("udp_delivery",message,target_id=target.id,frame=frame))
            return SimulationResult(True,[message,"No UDP acknowledgment generated."],trace,list(self.events))
        except (ValueError,KeyError) as exc:
            message=f"UDP send failed: {exc}"
            self.events.append(SimulationEvent("drop",message,target_id=source_id))
            return SimulationResult(False,[message],trace,list(self.events))
