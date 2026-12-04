"""Small command interpreter for the simulated workstation console."""
from __future__ import annotations

import shlex
from .networking import NetworkSimulator


class CommandProcessor:
    def __init__(self, simulator: NetworkSimulator) -> None:
        self.simulator = simulator

    def execute(self, device_id: str, command: str) -> tuple[list[str], list[str]]:
        self.simulator.events = []
        try:
            parts = shlex.split(command)
        except ValueError as exc:
            return [f"Command parse error: {exc}"], []
        if not parts:
            return [], []
        verb = parts[0].lower()
        try:
            device = self.simulator.topology.get_device(device_id)
        except KeyError as exc:
            return [str(exc)], []
        if verb in ("ping", "tracert", "traceroute"):
            try:
                if len(parts) == 2:
                    value = 128 if verb == "ping" else 30
                elif len(parts) == 4 and parts[2] == ("-i" if verb == "ping" else "-h"):
                    value = int(parts[3])
                else:
                    raise ValueError("Use ping <IP> [-i TTL] or tracert <IP> [-h max-hops].")
                result = (self.simulator.ping(device_id,parts[1],ttl=value) if verb=="ping"
                          else self.simulator.trace_route(device_id,parts[1],value))
                return result.lines,result.trace
            except ValueError as exc:
                return [str(exc)],[]
        if verb == "route" and parts[1:] == ["print"] and device.device_type == "pc":
            try:
                ip, net = self.simulator._interface(device)
                return [f"{device.name} routing table",f"{net} on-link via {ip}",
                        f"0.0.0.0/0 via {device.default_gateway}" if device.default_gateway else "No default route."],[]
            except ValueError as exc:
                return [str(exc)],[]
        if device.device_type == "router" and verb != "reset":
            return self.router_command(device, parts), []
        if verb in {"help", "?"}:
            return ["Available commands:", "  ping <IPv4 address> [-i TTL]", "  tracert <IPv4 address> [-h max-hops]", "  route print", "  ipconfig", "  arp -a", "  arp -d", "  reset", "  help"], []
        if verb == "reset" and len(parts) == 1:
            self.simulator.reset()
            return ["Simulation tables cleared."], []
        if verb == "arp" and parts[1:] == ["-d"]:
            self.simulator.arp_cache.pop(device_id, None)
            return ["ARP cache cleared."], []
        if verb == "ipconfig":
            try:
                return self.simulator.ipconfig(device_id), []
            except KeyError as exc:
                return [str(exc)], []
        if verb == "arp" and len(parts) == 2 and parts[1].lower() == "-a":
            try:
                return self.simulator.arp_table(device_id), []
            except KeyError as exc:
                return [str(exc)], []
        if verb == "ping" and len(parts) == 2:
            result = self.simulator.ping(device_id, parts[1])
            return result.lines, result.trace
        return [f"Unknown command or arguments: {command}", "Type 'help' for available commands."], []

    def router_command(self, device, parts):
        cmd = [p.lower() for p in parts]
        sim = self.simulator
        if cmd in (["help"], ["?"]):
            return ["show ip route", "show ip interface brief", "show interfaces", "show arp",
                    "show running-config", "ip route <CIDR> <next-hop> <interface> [metric]",
                    "no ip route <CIDR> <next-hop> <interface>", "ping <IPv4 address> [-i TTL]", "tracert <IPv4 address> [-h max-hops]", "reset"]
        if cmd == ["show", "ip", "route"]:
            return sim.routing_table(device)
        if cmd in (["show", "ip", "interface", "brief"], ["show", "interfaces"]):
            return [f"{p.name} {p.ip_address or 'unassigned'} / {p.subnet_mask} {'enabled' if p.enabled else 'disabled'} {p.mac_address}" for p in device.interfaces]
        if cmd == ["show", "arp"]:
            return [f"{p.name} {ip} {mac}" for p in device.interfaces for ip,mac in sim.router_arp.get(p.id,{}).items()] or ["No ARP entries found."]
        if cmd == ["show", "running-config"]:
            return [device.name, *[f"interface {p.name}: {p.ip_address or 'unassigned'} {p.subnet_mask} {'enabled' if p.enabled else 'disabled'}" for p in device.interfaces],
                    *[f"ip route {r.destination} {r.next_hop} {device.interface(r.interface_id).name} {r.metric}" for r in device.static_routes]]
        try:
            if cmd[:2] == ["ip", "route"] and len(parts) in (5,6):
                port = next((p for p in device.interfaces if p.name == parts[4]), None)
                if port is None:
                    raise ValueError("Unknown interface.")
                route = sim.topology.add_static_route(device.id, parts[2], parts[3], port.id, int(parts[5]) if len(parts)==6 else 1)
                sim.reset()
                return [f"Static route added: {route.destination} via {route.next_hop}."]
            if cmd[:3] == ["no", "ip", "route"] and len(parts)==6:
                port = next((p for p in device.interfaces if p.name == parts[5]), None)
                if port is None:
                    raise ValueError("Unknown interface.")
                sim.topology.remove_static_route(device.id, parts[3], parts[4], port.id)
                sim.reset()
                return ["Static route removed."]
        except (ValueError, KeyError) as exc:
            return [f"Route configuration error: {exc}"]
        return ["Unknown router command. Type help."]
