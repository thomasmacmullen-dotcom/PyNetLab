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
        if verb in {"help", "?"}:
            return ["Available commands:", "  ping <IPv4 address>", "  ipconfig", "  arp -a", "  arp -d", "  reset", "  help"], []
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
