"""Educational, in-memory Ethernet/IPv4/ARP/ICMP simulation engine.

This module intentionally has no Qt dependencies and never sends real packets.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field, replace
from ipaddress import IPv4Address, IPv4Network, ip_network
from .routing import ConnectedRouting
from .ipv6 import IPv6Simulation, receives_ns
from .vlans import ingress_vlan, eligible, egress_tag
from .subinterfaces import interface_up, wire_tag, router_ingress
from .stp import calculate, signature

from .models import Device, Topology
from .services import HOST_TYPES,UDPDatagram
from .tcp import TCPSegment,TCP

BROADCAST = "ff:ff:ff:ff:ff:ff"


@dataclass(frozen=True)
class EthernetFrame:
    source_mac: str
    destination_mac: str
    payload: str
    source_ip: str = ""
    destination_ip: str = ""
    sequence: int | None = None
    ttl: int = 128
    icmp_code: int = 0
    quoted_packet: str | None = None
    vlan_tag: int | None = None
    udp: UDPDatagram | None = None
    tcp: TCPSegment | None = None
    ip_version: int = 4
    ndp_target: str = ""


@dataclass(frozen=True)
class SimulationEvent:
    kind: str
    message: str
    source_id: str = ""
    target_id: str = ""
    cable_id: str = ""
    frame: EthernetFrame | None = None
    vlan: int | None = None



@dataclass
class SimulationResult:
    success: bool
    lines: list[str] = field(default_factory=list)
    trace: list[str] = field(default_factory=list)
    events: list[SimulationEvent] = field(default_factory=list)


from .dhcp import DHCP

from .dns import DNS
from time import monotonic

from .transport import Transport

class NetworkSimulator(IPv6Simulation,ConnectedRouting,DHCP,DNS,Transport,TCP):
    """Simulate a small switched IPv4 LAN for teaching purposes."""

    def __init__(self, topology: Topology) -> None:
        self.topology = topology
        self.events: list[SimulationEvent] = []
        self.ndp_cache = {}
        self._ipv6_signature = None
        self.arp_cache: dict[str, dict[str, str]] = {}
        self.mac_tables: dict[str, dict[str, str]] = {}
        self.router_arp: dict[str, dict[str, str]] = {}
        self.vlan_mac_tables: dict[str, dict[int, dict[str, str]]] = {}
        self.dhcp_leases={}
        self.dhcp_xid=0
        self.dns_cache={}
        self.dns_xid=0
        self.dns_clock=monotonic
        self.udp_received={}
        self.udp_attempts={}
        self.udp_xid=0
        self.tcp_connections={}
        self.tcp_next_id=0
        self.acl_hits={}
        self.firewall_sessions={}
        self.firewall_signatures={}
        self.firewall_stats={}
        self.firewall_tick=0
        self.port_security_state={}
        self.arp_security_state={}
        self.nat_tables={}
        self.nat_signatures={}
        self.nat_counts={}
        self.last_ip_frame=None
        self._ospf_signature = None
        self._ospf_state = None
        self._ospf_pending = False
        self._ospf_reconverged = False
        self._stp_signature = None
        self._stp_tree = None
        self._stp_pending=False
        self._stp_reconverged=False

    @staticmethod
    def mac_for(device: Device) -> str:
        return device.interfaces[0].mac_address

    @staticmethod
    def _interface(device: Device):
        if not device.ip_address:
            raise ValueError(f"{device.name} does not have an IP address configured.")
        try:
            return IPv4Address(device.ip_address), ip_network(
                f"{device.ip_address}/{device.subnet_mask}", strict=False
            )
        except ValueError as exc:
            raise ValueError(f"{device.name} has an invalid IPv4 address or subnet mask: {exc}") from exc

    def _find_host(self, ip_text: str) -> Device:
        try:
            wanted = IPv4Address(ip_text)
        except ValueError as exc:
            raise ValueError(f"'{ip_text}' is not a valid IPv4 address.") from exc
        matches = [d for d in self.topology.devices if d.device_type in HOST_TYPES and d.ip_address == str(wanted)]
        if not matches:
            raise ValueError(f"Destination host {wanted} was not found in this topology.")
        if len(matches) > 1:
            raise ValueError(f"More than one host is configured with {wanted}; resolve the duplicate IP address.")
        return matches[0]

    def reset(self) -> None:
        self.ndp_cache.clear()
        self.nat_tables.clear()
        self.nat_signatures.clear()
        self.firewall_sessions.clear()
        self.firewall_signatures.clear()
        self.dns_cache.clear()
        self.arp_cache.clear()
        self.mac_tables.clear()
        self.router_arp.clear()
        self.vlan_mac_tables.clear()

    def spanning_tree(self, trace=None):
        key=signature(self.topology)
        if key!=self._stp_signature:
            previous=self._stp_tree
            self._stp_tree=calculate(self.topology)
            self._stp_signature=key
            self.mac_tables.clear()
            self.vlan_mac_tables.clear()
            # Preserve ARP across reconvergence; Ethernet addresses have not changed.
            self._stp_pending=True
            self._stp_reconverged=previous is not None
        if trace is not None and self._stp_pending:
            self._stp_pending=False
            message="STP: common spanning tree "+("reconverged" if self._stp_reconverged else "calculated")+"; MAC tables cleared."
            trace.append(message)
            self.events.append(SimulationEvent("stp",message))
            for sid,rid in sorted(self._stp_tree.roots.items()):
                sw=self.topology.get_device(sid)
                root=self.topology.get_device(rid)
                message=f"BPDU model: {sw.name}, root {root.name}, path cost {self._stp_tree.distances[sid]}."
                trace.append(message)
                self.events.append(SimulationEvent("stp",message,target_id=sid))
            for cid in sorted(self._stp_tree.blocked):
                cable=next(c for c in self.topology.cables if c.id==cid)
                message="STP: redundant link blocked at alternate port."
                trace.append(message)
                self.events.append(SimulationEvent("stp_block",message,cable.source_id,cable.target_id,cid))
        return self._stp_tree

    def mac_table(self, device_id: str) -> list[str]:
        self.spanning_tree()
        device = self.topology.get_device(device_id)
        if device.device_type != "switch":
            raise ValueError("Select a switch.")
        tables = self.vlan_mac_tables.get(device_id, {})
        cable_ports = {}
        for cable in self.topology.cables:
            if cable.source_id == device_id:
                cable_ports[cable.id] = device.interface(cable.source_interface_id).name
            elif cable.target_id == device_id:
                cable_ports[cable.id] = device.interface(cable.target_interface_id).name
        return [f"{device.name} MAC table", "VLAN  MAC address          Port",
                *[f"{vid:<5} {mac:<21}{cable_ports.get(cid,cid)}"
                  for vid, table in sorted(tables.items())
                  for mac,cid in sorted(table.items())]]

    def _send(self, source: Device, frame: EthernetFrame, trace: list[str], outgoing_interface: str = "") -> set[str]:
        """Deliver frames on active cable endpoints; cable IDs serve as logical ports.
        Apply the converged common spanning tree before forwarding.
        """
        from .port_security import blocked,secure_check
        from .arp_security import check as arp_security_check
        tree=self.spanning_tree(trace)
        ports = {d.id: [] for d in self.topology.devices}
        endpoints = {}
        for cable in self.topology.cables:
            if self.topology.cable_active(cable) and cable.id not in tree.blocked:
                if any(blocked(self,self.topology.get_device(did),iid) for did,iid in ((cable.source_id,cable.source_interface_id),(cable.target_id,cable.target_interface_id))): continue
                ports[cable.source_id].append((cable.id, cable.target_id))
                ports[cable.target_id].append((cable.id, cable.source_id))
                endpoints[(cable.source_id, cable.id)] = cable.source_interface_id
                endpoints[(cable.target_id, cable.id)] = cable.target_interface_id
        if source.device_type=="router" and outgoing_interface:
            logical=source.interface(outgoing_interface)
            if not interface_up(source,logical):
                return set()
            if logical.parent_id:
                frame=replace(frame,vlan_tag=wire_tag(logical))
                outgoing_interface=logical.parent_id
        source_ports = [(port, neighbor) for port, neighbor in ports[source.id]
                        if not outgoing_interface or endpoints[(source.id, port)] == outgoing_interface]
        if any(neighbor in tree.unsafe for _,neighbor in source_ports):
            raise ValueError("Switch loop detected in unmanaged STP component.")
        queue = deque((source.id, neighbor, port, frame) for port, neighbor in source_ports)
        if not queue:
            self.events.append(SimulationEvent("drop", "No active outgoing link.", source.id, source.id, frame=frame))
        delivered = set()
        processed = set()
        while queue:
            sender, node, incoming, frame = queue.popleft()
            if (node, incoming) in processed:
                continue
            processed.add((node, incoming))
            device = self.topology.get_device(node)
            self.events.append(SimulationEvent("transmit", f"{self.topology.get_device(sender).name} -> {device.name}: {frame.payload}", sender, node, incoming, frame))
            if device.device_type in HOST_TYPES and frame.vlan_tag is not None:
                message = f"{device.name}: tagged frame rejected; endpoint has no 802.1Q subinterface."
                trace.append(message)
                self.events.append(SimulationEvent("drop",message,sender,node,incoming,frame))
                continue
            if device.device_type in HOST_TYPES:
                if frame.destination_mac in (BROADCAST, self.mac_for(device)) or receives_ns(device, device.interfaces[0], frame):
                    delivered.add(node)
                    trace.append(f"{device.name}: receives {frame.payload}.")
                    self.events.append(SimulationEvent("receive", trace[-1], sender, node, incoming, frame))
                else:
                    self.events.append(SimulationEvent("filter", f"{device.name}: destination MAC does not match.", sender, node, incoming, frame))
                continue
            if device.device_type != "switch":
                interface = router_ingress(device,endpoints[(node,incoming)],frame.vlan_tag)
                if interface is None:
                    message=f"{device.name}: no enabled router interface for VLAN tag {frame.vlan_tag}."
                    trace.append(message)
                    self.events.append(SimulationEvent("drop",message,sender,node,incoming,frame))
                    continue
                if frame.destination_mac in (BROADCAST, interface.mac_address) or receives_ns(device, interface, frame):
                    delivered.add(interface.id)
                    trace.append(f"{device.name}:{interface.name} receives {frame.payload}.")
                    self.events.append(SimulationEvent("receive", trace[-1], sender, node, incoming, frame))
                else:
                    self.events.append(SimulationEvent("filter", f"{device.name}:{interface.name}: destination MAC does not match.", sender, node, incoming, frame))
                continue
            iid = endpoints[(node, incoming)]
            try:
                vid = ingress_vlan(device,iid,frame.vlan_tag)
            except ValueError as exc:
                message=f"{device.name}:{device.interface(iid).name}: {exc}"
                trace.append(message)
                self.events.append(SimulationEvent("drop",message,sender,node,incoming,frame))
                continue
            if not secure_check(self,device,iid,vid,frame,trace,sender,incoming,SimulationEvent):
                continue
            if not arp_security_check(self,device,iid,vid,frame,trace,sender,incoming,SimulationEvent):
                continue
            if frame.vlan_tag is None and iid in device.trunks:
                peer=self.topology.get_device(sender)
                peer_cfg=peer.trunks.get(endpoints[(sender,incoming)])
                if peer_cfg is not None and peer_cfg["native"]!=vid:
                    message=f"{device.name}: native VLAN mismatch; untagged frame classified as VLAN {vid}, peer native {peer_cfg['native']}."
                    trace.append(message)
                    self.events.append(SimulationEvent("warning",message,sender,node,incoming,frame,vid))
            table = self.vlan_mac_tables.setdefault(node, {}).setdefault(vid, {})
            # Preserve the original public VLAN 1 view for existing clients.
            if vid == 1:
                self.mac_tables[node] = table
            table[frame.source_mac] = incoming
            trace.append(f"{device.name}: learns {frame.source_mac} on port {incoming[:8]} (VLAN {vid}).")
            active = {p:d for p,d in ports[node] if eligible(device,endpoints[(node,p)],vid) and not blocked(self,device,endpoints[(node,p)])}
            destination = table.get(frame.destination_mac)
            if frame.destination_mac == BROADCAST or (frame.ip_version == 6 and frame.destination_mac.startswith("33:33:")) or destination not in active:
                trace.append(f"{device.name}: floods {frame.payload}.")
                outgoing = [(p, d) for p, d in active.items() if p != incoming]
            elif destination == incoming:
                trace.append(f"{device.name}: filters frame on incoming port.")
                outgoing = []
            else:
                trace.append(f"{device.name}: forwards unicast frame on port {destination[:8]}.")
                outgoing = [(destination, active[destination])]
            trace[-1] += f" [VLAN {vid}]"
            self.events.append(SimulationEvent("switch", trace[-1], sender, node, incoming, frame, vid))
            for p,d in outgoing:
                tag=egress_tag(device,endpoints[(node,p)],vid)
                outgoing_frame=replace(frame,vlan_tag=tag)
                if tag!=frame.vlan_tag:
                    message=f"{device.name}: {'insert VLAN '+str(tag)+' tag' if tag is not None else 'remove VLAN tag'} on {device.interface(endpoints[(node,p)]).name}."
                    trace.append(message)
                    self.events.append(SimulationEvent("tag",message,node,node,p,outgoing_frame,vid))
                queue.append((node,d,p,outgoing_frame))
        return delivered

    def arp_demo_claim(self, source_id, claimed_ip, recipient_ip):
        """Classroom-only synthetic ARP reply within the current topology."""
        self.events = []
        trace = []
        try:
            source = self.topology.get_device(source_id)
            recipient = self._find_host(recipient_ip)
            source_ip, network = self._interface(source)
            claimed = IPv4Address(claimed_ip)
            if source.device_type not in HOST_TYPES or recipient.id == source.id or claimed not in network or IPv4Address(recipient.ip_address) not in network or claimed == IPv4Address(recipient.ip_address):
                raise ValueError("Select a different endpoint and claim on the local simulated subnet.")
            mac = self.mac_for(source)
            frame = EthernetFrame(mac, self.mac_for(recipient), "ARP reply", str(claimed), recipient.ip_address)
            trace.append(f"Classroom ARP claim: {source.name} advertises {claimed} / {mac}.")
            delivered = recipient.id in self._send(source, frame, trace)
            if delivered:
                self.arp_cache.setdefault(recipient.id, {})[str(claimed)] = mac
            message = ("Synthetic ARP claim accepted by recipient; cache updated." if delivered else
                       "Synthetic ARP claim did not reach recipient; cache unchanged.")
            self.events.append(SimulationEvent("complete" if delivered else "drop", message, source.id, recipient.id))
            return SimulationResult(delivered, [message], trace, list(self.events))
        except (ValueError, KeyError) as exc:
            return SimulationResult(False, [str(exc)], trace, list(self.events))

    def ping(self, source_id: str, destination_ip: str, count: int = 4, ttl: int = 128) -> SimulationResult:
        trace: list[str] = []
        self.events = []
        try:
            source = self.topology.get_device(source_id)
            if source.device_type not in (*HOST_TYPES, "router"):
                raise ValueError("Ping requires an endpoint or router.")
            target, _ = self.endpoint(destination_ip)
            if source.device_type == "router" or target is None or target.device_type == "router" or ttl != 128:
                return self.diagnostic_ping(source,destination_ip,count,ttl,trace,EthernetFrame,SimulationEvent,SimulationResult)
            target = self._find_host(destination_ip)
            if target.id == source.id:
                raise ValueError("Source and destination are the same host.")
            source_ip, source_net = self._interface(source)
            target_ip, target_net = self._interface(target)
            if target_ip not in source_net or source_ip not in target_net:
                return self.routed_ping(source, target, count, trace, EthernetFrame, SimulationEvent, SimulationResult)
            source_mac = self.mac_for(source)
            target_mac = self.mac_for(target)
            cache = self.arp_cache.setdefault(source.id, {})
            target_key = str(target_ip)
            trace.append(f"{source.name} checks its ARP cache for {target_ip}.")
            if target_key not in cache:
                trace.append(f"ARP: {source.name} broadcasts: Who has {target_ip}? Tell {source_ip}.")
                recipients = self._send(source, EthernetFrame(source_mac, BROADCAST, "ARP request", str(source_ip), str(target_ip)), trace)
                if target.id not in recipients:
                    raise ValueError("Destination is unreachable: ARP request did not reach the host.")
                self.arp_cache.setdefault(target.id, {})[str(source_ip)] = source_mac
                trace.append(f"ARP: {target.name} replies with {target_mac}.")
                if source.id not in self._send(target, EthernetFrame(target_mac, source_mac, "ARP reply", str(target_ip), str(source_ip)), trace):
                    raise ValueError("ARP reply did not reach the source.")
                cache[target_key] = target_mac
            else:
                trace.append(f"ARP cache hit: {target_ip} -> {cache[target_key]}.")
            sent = max(1, min(int(count), 10))
            received = 0
            lines = [f"Pinging {target_ip} from {source_ip} with 32 bytes of data:"]
            for sequence in range(1, sent + 1):
                request = self._send(source, EthernetFrame(source_mac, cache[target_key], "ICMP Echo Request", str(source_ip), str(target_ip), sequence), trace)
                if target.id in request:
                    reply = self._send(target, EthernetFrame(target_mac, source_mac, "ICMP Echo Reply", str(target_ip), str(source_ip), sequence), trace)
                    if source.id in reply:
                        received += 1
                        lines.append(f"Reply from {target_ip}: bytes=32 (simulated) TTL=128")
                        continue
                lines.append("Request timed out.")
                self.events.append(SimulationEvent("drop", f"ICMP sequence {sequence}: request timed out (end-to-end result).", source.id, source.id))
            lost = sent - received
            lines.extend(["", f"Ping statistics for {target_ip}:", f"    Packets: Sent = {sent}, Received = {received}, Lost = {lost} ({lost * 100 // sent}% loss)"])
            trace.append(f"Simulation complete: {received}/{sent} ICMP replies delivered.")
            self.events.append(SimulationEvent("complete", trace[-1], target_id=source.id))
            return SimulationResult(received == sent, lines, trace, list(self.events))
        except (KeyError, ValueError) as exc:
            self.events.append(SimulationEvent("drop", str(exc), target_id=source_id))
            return SimulationResult(False, [f"Ping failed: {exc}"], trace, list(self.events))

    def udp_probe(self,source_id,destination,datagram):
        """One-way modeled delivery, not a listening-port or application test."""
        self.events=[]
        trace=[]
        try:
            if not isinstance(datagram,UDPDatagram):
                raise ValueError("Expected UDPDatagram.")
            source=self.topology.get_device(source_id)
            if source.device_type not in (*HOST_TYPES,"router"):
                raise ValueError("UDP requires an endpoint or router.")
            target,_=self.endpoint(destination)
            if target is not None and target.id==source.id:
                raise ValueError("Source and destination are the same device.")
            origin=self._origin_ip(source,destination)
            ttl,device,port=self._forward_ip(source,origin,destination,datagram.message_type,None,128,trace,EthernetFrame,SimulationEvent,udp=datagram)
            message=f"UDP datagram delivered to {device.name}:{datagram.destination_port} (TTL {ttl}); no application response simulated."
            trace.append(message)
            self.events.append(SimulationEvent("complete",message,target_id=device.id))
            return SimulationResult(True,[message],trace,list(self.events))
        except (ValueError,KeyError) as exc:
            message=f"UDP delivery failed: {exc}"
            self.events.append(SimulationEvent("drop",message,target_id=source_id))
            return SimulationResult(False,[message],trace,list(self.events))

    def ipconfig(self, device_id: str) -> list[str]:
        device = self.topology.get_device(device_id)
        return [
            f"{device.name} network configuration",
            f"   IPv4 Address . . . . . . . . . : {device.ip_address or 'Not configured'}",
            f"   Subnet Mask . . . . . . . . . : {device.subnet_mask or 'Not configured'}",
            f"   Default Gateway . . . . . . . : {device.default_gateway or 'Not configured'}",
            f"   Address mode: {device.address_mode}",
            f"   DNS server: {device.dns_server or 'Not configured'}",
            f"   Physical Address . . . . . . : {self.mac_for(device)}",
        ]

    def arp_table(self, device_id: str) -> list[str]:
        entries = self.arp_cache.get(device_id, {})
        if not entries:
            return ["No ARP entries found."]
        return ["Internet Address      Physical Address", *[f"{ip:<21}{mac}" for ip, mac in sorted(entries.items())]]

