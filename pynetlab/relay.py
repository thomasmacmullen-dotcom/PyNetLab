"""DHCP relay configuration and routed message delivery (no real sockets)."""
from ipaddress import IPv4Address
from .subinterfaces import interface_up
from .services import UDPDatagram

def configure_helpers(device,helpers):
    if not isinstance(helpers,dict) or (helpers and device.device_type!="router"):
        raise ValueError("DHCP helpers require a router.")
    clean={}
    for iid,address in helpers.items():
        port=device.interface(iid)
        if not isinstance(address,str):
            raise ValueError("Helper address must be IPv4 text.")
        ip=IPv4Address(address)
        if ip.is_unspecified or ip.is_multicast or ip.is_loopback or ip==IPv4Address("255.255.255.255"):
            raise ValueError("Helper must be a unicast server address.")
        if any(p.ip_address==str(ip) for p in device.interfaces):
            raise ValueError("Helper cannot be a local router address.")
        clean[port.id]=str(ip)
    device.dhcp_helpers=clean

def helper_lines(device):
    lines=[f"{device.name} DHCP relay"]
    for p in device.interfaces:
        if p.id in device.dhcp_helpers:
            state="active" if p.ip_address and interface_up(device,p) else "inactive"
            lines.append(f"{p.name}: {device.dhcp_helpers[p.id]} (giaddr {p.ip_address or 'unassigned'}, {state})")
    return lines if len(lines)>1 else lines+["No helper addresses configured."]

class Relay:
    def _relay_paths(self,recipients,trace):
        from .networking import SimulationEvent
        paths=[]
        for router in sorted(self.topology.devices,key=lambda d:(d.name,d.id)):
            if router.device_type!="router": continue
            for port in router.interfaces:
                if port.id not in recipients or port.id not in router.dhcp_helpers: continue
                if not interface_up(router,port) or not port.ip_address: continue
                try:
                    server,_=self.endpoint(router.dhcp_helpers[port.id])
                    if server is None or server.device_type!="server" or not server.services.get("dhcp"):
                        raise ValueError("Helper destination is not an enabled DHCP server.")
                    paths.append((server,router,port))
                except ValueError as exc:
                    message=f"{router.name}:{port.name}: {exc}"
                    trace.append(message)
                    self.events.append(SimulationEvent("warning",message,target_id=router.id))
        return paths

    def _relay_unicast(self,source,destination,kind,xid,client,server,port,trace,address="",pool=None):
        from .networking import EthernetFrame,SimulationEvent
        data=self._dhcp_data(client,server,address,pool)+[("giaddr",port.ip_address)]
        udp=UDPDatagram(67,67,"DHCP "+kind+" relay",xid,tuple(data))
        message=f"{source.name}: relay DHCP {kind} to {destination}, giaddr {port.ip_address}, UDP 67→67."
        trace.append(message)
        self.events.append(SimulationEvent("dhcp",message,source.id))
        try:
            origin=port.ip_address if source.device_type=="router" else self._origin_ip(source,destination)
            _,target,incoming=self._forward_ip(source,origin,destination,udp.message_type,None,128,trace,EthernetFrame,SimulationEvent,udp=udp)
            return target,incoming
        except ValueError as exc:
            message=f"DHCP relay route failed: {exc}"
            trace.append(message)
            self.events.append(SimulationEvent("drop",message,target_id=source.id))
            return None,None

    def _relay_request(self,router,port,server,kind,xid,client,trace,address=""):
        target,_=self._relay_unicast(router,server.ip_address,kind,xid,client,server,port,trace,address)
        return target is not None and target.id==server.id

    def _relay_reply(self,router,port,server,kind,xid,client,trace,address,pool):
        from .networking import EthernetFrame,SimulationEvent,BROADCAST
        target,incoming=self._relay_unicast(server,port.ip_address,kind,xid,client,server,port,trace,address,pool)
        if target is None or target.id!=router.id or incoming.id!=port.id: return False
        udp=UDPDatagram(67,68,"DHCP "+kind,xid,tuple(self._dhcp_data(client,server,address,pool)+[("giaddr",port.ip_address)]))
        frame=EthernetFrame(port.mac_address,BROADCAST,"DHCP "+kind,port.ip_address,"255.255.255.255",udp=udp)
        message=f"{router.name}:{port.name}: broadcasts DHCP {kind} to client segment."
        trace.append(message)
        self.events.append(SimulationEvent("dhcp",message,router.id,frame=frame))
        return client.id in self._send(router,frame,trace,port.id)
