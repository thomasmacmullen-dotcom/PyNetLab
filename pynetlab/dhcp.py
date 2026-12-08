"""Educational DHCPv4: synchronous DORA over actual modeled L2 delivery.

Broadcast offers/ACKs are used throughout initial allocation. Relay supported; no timers,
retransmission, real sockets or RFC-complete renewal state machine.
"""
from dataclasses import dataclass,asdict
from ipaddress import IPv4Address,IPv4Network
import re
from .services import UDPDatagram
from .relay import Relay

@dataclass(frozen=True)
class Pool:
    name:str
    network:str
    start:str
    end:str
    gateway:str=""
    dns:str=""
    lease_seconds:int=86400
    exclusions:tuple=()
    reservations:tuple=()

def normalize_pool(raw):
    if not isinstance(raw,dict):
        raise ValueError("Pool must be an object.")
    try:
        name=raw["name"].strip()
        net=IPv4Network(raw["network"],strict=False)
        first,last=IPv4Address(raw["start"]),IPv4Address(raw["end"])
        if not name or net.prefixlen>30 or not net.network_address<first<=last<net.broadcast_address:
            raise ValueError("Pool requires a name and valid usable address range.")
        if int(last)-int(first)>65535:
            raise ValueError("Pool limited to 65536 addresses.")
        gateway=raw.get("gateway","")
        dns=raw.get("dns","")
        if gateway and not net.network_address<IPv4Address(gateway)<net.broadcast_address:
            raise ValueError("Gateway must be a usable address in the pool subnet.")
        if dns:
            addr=IPv4Address(dns)
            if addr.is_multicast or addr.is_unspecified or addr==IPv4Address("255.255.255.255"):
                raise ValueError("Invalid DNS address.")
        duration=raw.get("lease_seconds",86400)
        if type(duration) is not int or not 1<=duration<=31536000:
            raise ValueError("Lease duration must be 1–31536000 seconds.")
        exclusions=[]
        for entry in raw.get("exclusions",[]):
            if isinstance(entry,str):
                pair=entry.split("-",1)
            else:
                pair=entry
            a,b=IPv4Address(pair[0]),IPv4Address(pair[-1])
            if not first<=a<=b<=last:
                raise ValueError("Excluded range must be inside pool.")
            exclusions.append([str(a),str(b)])
        reservations={}
        entries=raw.get("reservations",{})
        if not isinstance(entries,dict):
            raise ValueError("Reservations must map MAC addresses to IPv4 addresses.")
        for mac,ip in entries.items():
            addr=IPv4Address(ip)
            mac=mac.lower()
            if not re.fullmatch(r"(?:[0-9a-f]{2}:){5}[0-9a-f]{2}",mac) or not first<=addr<=last or str(addr)==gateway:
                raise ValueError("Invalid reservation.")
            if any(IPv4Address(a)<=addr<=IPv4Address(b) for a,b in exclusions):
                raise ValueError("Reservation overlaps exclusion.")
            if mac in reservations or str(addr) in reservations.values():
                raise ValueError("Duplicate reservation.")
            reservations[mac]=str(addr)
        return dict(name=name,network=str(net),start=str(first),end=str(last),gateway=gateway,dns=dns,lease_seconds=duration,exclusions=exclusions,reservations=reservations)
    except (KeyError,TypeError,AttributeError,IndexError) as exc:
        raise ValueError(f"Invalid pool: {exc}") from exc

def configure_pools(device,pools):
    if not isinstance(pools,list) or (pools and device.device_type!="server"):
        raise ValueError("DHCP pools require a server and a list.")
    clean=[normalize_pool(p) for p in pools]
    if len({p["name"].lower() for p in clean})!=len(clean):
        raise ValueError("Duplicate pool name.")
    for i,p in enumerate(clean):
        for q in clean[:i]:
            if IPv4Network(p["network"]).overlaps(IPv4Network(q["network"])):
                raise ValueError("Overlapping pool subnets on one server.")
    device.dhcp_pools=clean

def pool_lines(device):
    lines=[f"{device.name} DHCP pools"]
    for p in device.dhcp_pools:
        lines.append(f"{p['name']}: {p['network']} {p['start']}–{p['end']}; gateway {p['gateway'] or 'none'}, DNS {p['dns'] or 'none'}, lease {p['lease_seconds']}s")
        lines.extend(f"  Excluded {a}–{b}" for a,b in p["exclusions"])
        lines.extend(f"  Reserved {mac} -> {ip}" for mac,ip in p["reservations"].items())
    return lines if len(lines)>1 else lines+["No pools configured."]

@dataclass(frozen=True)
class Lease:
    server_id:str
    client_id:str
    mac:str
    address:str
    pool:str
    duration:int

class DHCP(Relay):
    def _clear_client(self,client):
        client.ip_address=client.default_gateway=client.dns_server=""
        client.subnet_mask="255.255.255.0"
        client.interfaces[0].ip_address=""
        client.interfaces[0].subnet_mask=client.subnet_mask

    def _prune_leases(self):
        devices={d.id:d for d in self.topology.devices}
        for cid,lease in list(self.dhcp_leases.items()):
            c=devices.get(cid)
            s=devices.get(lease.server_id)
            if c is None or c.address_mode!="dhcp" or c.ip_address!=lease.address or s is None:
                self.dhcp_leases.pop(cid,None)
                if c and c.address_mode=="dhcp" and c.ip_address==lease.address:
                    self._clear_client(c)

    def dhcp_lease_lines(self,server):
        self._prune_leases()
        lines=[f"{server.name} DHCP leases (runtime; no expiry clock)"]
        lines.extend(f"{x.address} {x.mac} {x.pool} {x.duration}s" for x in self.dhcp_leases.values() if x.server_id==server.id)
        return lines if len(lines)>1 else lines+["No active leases."]

    def _dhcp_data(self,client,server=None,address='',pool=None):
        data=[("Client MAC",self.mac_for(client))]
        if server: data.append(("Server identifier",server.ip_address))
        if address: data.append(("Requested/offered IPv4",address))
        if pool:
            data.extend([("Subnet mask",str(IPv4Network(pool["network"]).netmask)),("Gateway",pool["gateway"]),("DNS",pool["dns"]),("Lease seconds",str(pool["lease_seconds"]))])
        return data

    def _dhcp_frame(self,source,kind,xid,trace,server=None,address="",client=None,pool=None,release=False):
        from .networking import EthernetFrame,SimulationEvent,BROADCAST
        server_message=kind in ("Offer","ACK")
        data=self._dhcp_data(client or source,server,address,pool)
        udp=UDPDatagram(67 if server_message else 68,68 if server_message else 67,"DHCP "+kind,xid,tuple(data))
        frame=EthernetFrame(self.mac_for(source),self.mac_for(server) if release and server else BROADCAST,"DHCP "+kind,source.ip_address if server_message or release else "0.0.0.0",server.ip_address if release and server else "255.255.255.255",udp=udp)
        message=f"{source.name}: DHCP {kind} (transaction {xid})"
        trace.append(message)
        self.events.append(SimulationEvent("dhcp",message,source.id,frame=frame))
        return self._send(source,frame,trace,source.interfaces[0].id)

    def _candidate(self,server,pool,client):
        mac=self.mac_for(client).lower()
        used={d.ip_address for d in self.topology.devices if d.id!=client.id and d.ip_address}
        used.update(p.ip_address for d in self.topology.devices if d.id!=client.id for p in d.interfaces if p.ip_address)
        used.update(x.address for cid,x in self.dhcp_leases.items() if cid!=client.id)
        used.add(pool["gateway"])
        reserved=set(pool["reservations"].values())
        def free(addr):
            return str(addr) not in used and not any(IPv4Address(a)<=addr<=IPv4Address(b) for a,b in pool["exclusions"])
        if mac in pool["reservations"]:
            addr=IPv4Address(pool["reservations"][mac])
            return str(addr) if free(addr) else None
        old=self.dhcp_leases.get(client.id)
        first,last=IPv4Address(pool["start"]),IPv4Address(pool["end"])
        if old and old.server_id==server.id and old.pool==pool["name"]:
            addr=IPv4Address(old.address)
            if first<=addr<=last and str(addr) not in reserved and free(addr):
                return str(addr)
        for value in range(int(first),int(last)+1):
            addr=IPv4Address(value)
            if str(addr) not in reserved and free(addr):
                return str(addr)
        return None

    def dhcp_renew(self,client_id):
        from .networking import SimulationResult,SimulationEvent
        self.events=[]
        trace=[]
        try:
            client=self.topology.get_device(client_id)
            if client.device_type!="pc" or client.address_mode!="dhcp":
                raise ValueError("Select DHCP addressing mode on a PC first.")
            self._prune_leases()
            self.dhcp_xid=(self.dhcp_xid+1)&0xffffffff
            xid=self.dhcp_xid
            recipients=self._dhcp_frame(client,"Discover",xid,trace)
            offers=[]
            paths=[(s,None,None) for s in self.topology.devices if s.id in recipients and s.device_type=='server' and s.services.get('dhcp') and s.ip_address]
            paths.extend(self._relay_paths(recipients,trace))
            for server,router,port in sorted(paths,key=lambda x:(x[0].name,x[0].id,x[1].id if x[1] else '',x[2].id if x[2] else '')):
                try: ip=IPv4Address(port.ip_address if port else server.ip_address)
                except ValueError: continue
                if router and not self._relay_request(router,port,server,'Discover',xid,client,trace): continue
                for pool in server.dhcp_pools:
                    if ip not in IPv4Network(pool["network"]):
                        continue
                    addr=self._candidate(server,pool,client)
                    if not addr:
                        message=f"{server.name}: pool {pool['name']} exhausted or reserved address unavailable."
                        trace.append(message)
                        self.events.append(SimulationEvent("warning",message,target_id=server.id))
                        continue
                    delivered=self._relay_reply(router,port,server,"Offer",xid,client,trace,addr,pool) if router else client.id in self._dhcp_frame(server,"Offer",xid,trace,server,addr,client,pool)
                    if delivered:
                        offers.append((server,pool,addr,router,port))
                    break
            if not offers:
                raise ValueError("No DHCP offer received (no reachable server, matching pool, or available address).")
            server,pool,addr,router,port=offers[0]
            request=self._dhcp_frame(client,"Request",xid,trace,server,addr,client)
            reached=(port.id in request and self._relay_request(router,port,server,"Request",xid,client,trace,addr)) if router else server.id in request
            if not reached:
                raise ValueError("DHCP Request did not reach selected server.")
            ack=self._relay_reply(router,port,server,"ACK",xid,client,trace,addr,pool) if router else client.id in self._dhcp_frame(server,"ACK",xid,trace,server,addr,client,pool)
            if not ack:
                raise ValueError("DHCP ACK did not reach client.")
            self.dhcp_leases[client.id]=Lease(server.id,client.id,self.mac_for(client),addr,pool["name"],pool["lease_seconds"])
            client.ip_address=addr
            client.subnet_mask=str(IPv4Network(pool["network"]).netmask)
            client.default_gateway=pool["gateway"]
            client.dns_server=pool["dns"]
            client.interfaces[0].ip_address=addr
            client.interfaces[0].subnet_mask=client.subnet_mask
            self.reset()
            message=f"DHCP lease granted: {addr} from {server.name} ({pool['name']})."
            self.events.append(SimulationEvent("complete",message,target_id=client.id))
            return SimulationResult(True,[message,*self.ipconfig(client.id)],trace,list(self.events))
        except (ValueError,KeyError) as exc:
            message=f"DHCP failed: {exc}"
            self.events.append(SimulationEvent("drop",message,target_id=client_id))
            return SimulationResult(False,[message],trace,list(self.events))

    def dhcp_release(self,client_id):
        from .networking import SimulationResult,SimulationEvent
        self.events=[]
        trace=[]
        client=self.topology.get_device(client_id)
        if client.device_type!="pc" or client.address_mode!="dhcp":
            return SimulationResult(False,["DHCP release requires a DHCP PC."],trace,[])
        self._prune_leases()
        lease=self.dhcp_leases.get(client.id)
        if lease:
            server=self.topology.get_device(lease.server_id)
            self.dhcp_xid=(self.dhcp_xid+1)&0xffffffff
            try:
                from .networking import EthernetFrame,SimulationEvent
                udp=UDPDatagram(68,67,"DHCP Release",self.dhcp_xid,tuple(self._dhcp_data(client,server,lease.address)))
                _,target,_=self._forward_ip(client,client.ip_address,server.ip_address,udp.message_type,None,128,trace,EthernetFrame,SimulationEvent,udp=udp)
                reached=target.id==server.id
            except ValueError:
                reached=False
            if not reached:
                trace.append("Release did not reach server; local allocation removed in this simplified runtime model.")
        self.dhcp_leases.pop(client.id,None)
        self._clear_client(client)
        self.reset()
        message="DHCP address released."
        self.events.append(SimulationEvent("complete",message,target_id=client.id))
        return SimulationResult(True,[message],trace,list(self.events))
