"""Educational, in-memory Ethernet/IPv4/ARP/ICMP simulation engine.

This module intentionally has no Qt dependencies and never sends real packets.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from ipaddress import IPv4Address, IPv4Network, ip_network
from hashlib import sha256

from .models import Device, Topology


@dataclass
class SimulationResult:
    success: bool
    lines: list[str] = field(default_factory=list)
    trace: list[str] = field(default_factory=list)


class NetworkSimulator:
    """Simulate a small switched IPv4 LAN for teaching purposes."""

    def __init__(self, topology: Topology) -> None:
        self.topology = topology
        self.arp_cache: dict[str, dict[str, str]] = {}
        self.mac_tables: dict[str, dict[str, str]] = {}

    @staticmethod
    def mac_for(device: Device) -> str:
        # Stable locally-administered MAC derived from the saved device UUID.
        raw = bytearray(sha256(device.id.encode("utf-8")).digest()[:6])
        raw[0] = (raw[0] | 0x02) & 0xFE
        return ":".join(f"{part:02x}" for part in raw)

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
        matches = [d for d in self.topology.devices if d.device_type == "pc" and d.ip_address == str(wanted)]
        if not matches:
            raise ValueError(f"Destination host {wanted} was not found in this topology.")
        if len(matches) > 1:
            raise ValueError(f"More than one PC is configured with {wanted}; resolve the duplicate IP address.")
        return matches[0]

    def _path(self, source_id: str, target_id: str) -> list[Device]:
        adjacency: dict[str, list[str]] = {d.id: [] for d in self.topology.devices}
        for cable in self.topology.cables:
            adjacency.setdefault(cable.source_id, []).append(cable.target_id)
            adjacency.setdefault(cable.target_id, []).append(cable.source_id)
        queue = deque([source_id])
        previous: dict[str, str | None] = {source_id: None}
        while queue:
            current = queue.popleft()
            if current == target_id:
                break
            for neighbor in adjacency.get(current, []):
                if neighbor not in previous:
                    previous[neighbor] = current
                    queue.append(neighbor)
        if target_id not in previous:
            raise ValueError("Destination is unreachable: no cable path connects the two PCs.")
        ids: list[str] = []
        current: str | None = target_id
        while current is not None:
            ids.append(current)
            current = previous[current]
        ids.reverse()
        return [self.topology.get_device(device_id) for device_id in ids]

    def ping(self, source_id: str, destination_ip: str, count: int = 4) -> SimulationResult:
        trace: list[str] = []
        try:
            source = self.topology.get_device(source_id)
            if source.device_type != "pc":
                raise ValueError("Ping must originate from a PC in this version.")
            target = self._find_host(destination_ip)
            if target.id == source.id:
                raise ValueError("Source and destination are the same PC.")
            source_ip, source_net = self._interface(source)
            target_ip, target_net = self._interface(target)
            if source_net != target_net:
                raise ValueError(
                    f"{target.name} is outside {source.name}'s local subnet. Router forwarding is planned for a later version."
                )
            path = self._path(source.id, target.id)
            if any(device.device_type == "router" for device in path):
                raise ValueError("This path crosses a router. Inter-network routing is not implemented in 0.2.")
            switches = [d for d in path if d.device_type == "switch"]
            if any(d.device_type not in {"pc", "switch"} for d in path):
                raise ValueError("This topology contains an unsupported device in the packet path.")

            source_mac = self.mac_for(source)
            target_mac = self.mac_for(target)
            trace.append(f"Topology path: {' -> '.join(d.name for d in path)}")
            trace.append(f"{source.name} checks its ARP cache for {target_ip}.")
            cache = self.arp_cache.setdefault(source.id, {})
            if target_ip not in cache:
                trace.append(f"ARP: {source.name} broadcasts: Who has {target_ip}? Tell {source_ip}.")
                for switch in switches:
                    table = self.mac_tables.setdefault(switch.id, {})
                    table[source_mac] = "port toward " + source.name
                    trace.append(f"{switch.name}: learns {source_mac} on the port toward {source.name}; floods ARP broadcast.")
                trace.append(f"ARP: {target.name} recognizes {target_ip} and replies with {target_mac}.")
                for switch in reversed(switches):
                    self.mac_tables.setdefault(switch.id, {})[target_mac] = "port toward " + target.name
                    trace.append(f"{switch.name}: learns {target_mac} on the port toward {target.name}; forwards ARP reply.")
                cache[target_ip] = target_mac
                trace.append(f"{source.name}: caches {target_ip} -> {target_mac}.")
            else:
                trace.append(f"ARP cache hit: {target_ip} -> {cache[target_ip]}.")

            sent = max(1, min(int(count), 10))
            lines = [f"Pinging {target_ip} from {source_ip} with 32 bytes of data:"]
            for sequence in range(1, sent + 1):
                trace.append(f"ICMP: {source.name} sends Echo Request (type 8, code 0) to {target.name}.")
                for switch in switches:
                    table = self.mac_tables.setdefault(switch.id, {})
                    table[source_mac] = "port toward " + source.name
                    trace.append(f"{switch.name}: forwards unicast frame toward {target.name} using its MAC table.")
                trace.append(f"ICMP: {target.name} sends Echo Reply (type 0, code 0) to {source.name}.")
                lines.append(f"Reply from {target_ip}: bytes=32 time<1ms TTL=128")
            lines.extend(["", f"Ping statistics for {target_ip}:", f"    Packets: Sent = {sent}, Received = {sent}, Lost = 0 (0% loss)"])
            trace.append(f"Simulation complete: {sent}/{sent} ICMP replies delivered.")
            return SimulationResult(True, lines, trace)
        except (KeyError, ValueError) as exc:
            return SimulationResult(False, [f"Ping failed: {exc}"], trace)

    def ipconfig(self, device_id: str) -> list[str]:
        device = self.topology.get_device(device_id)
        return [
            f"{device.name} network configuration",
            f"   IPv4 Address . . . . . . . . . : {device.ip_address or 'Not configured'}",
            f"   Subnet Mask . . . . . . . . . : {device.subnet_mask or 'Not configured'}",
            f"   Default Gateway . . . . . . . : {device.default_gateway or 'Not configured'}",
            f"   Physical Address . . . . . . : {self.mac_for(device)}",
        ]

    def arp_table(self, device_id: str) -> list[str]:
        entries = self.arp_cache.get(device_id, {})
        if not entries:
            return ["No ARP entries found."]
        return ["Internet Address      Physical Address", *[f"{ip:<21}{mac}" for ip, mac in sorted(entries.items())]]
