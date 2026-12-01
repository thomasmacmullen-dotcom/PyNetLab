"""Core topology data structures. This module has no Qt dependencies."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from uuid import uuid4
from typing import Any


SUPPORTED_DEVICE_TYPES = {"pc", "switch", "router"}
FORMAT_VERSION = 1


@dataclass
class Device:
    id: str
    device_type: str
    name: str
    x: float = 0.0
    y: float = 0.0
    ip_address: str = ""
    subnet_mask: str = "255.255.255.0"
    default_gateway: str = ""


@dataclass
class Cable:
    id: str
    source_id: str
    target_id: str
    enabled: bool = True


@dataclass
class Topology:
    devices: list[Device] = field(default_factory=list)
    cables: list[Cable] = field(default_factory=list)

    def add_device(self, device_type: str, x: float = 0.0, y: float = 0.0) -> Device:
        """Create and add a device, returning the new model object."""
        kind = device_type.strip().lower()
        if kind not in SUPPORTED_DEVICE_TYPES:
            raise ValueError(f"Unsupported device type: {device_type}")

        number = 1
        label_prefix = {"pc": "PC", "switch": "Switch", "router": "Router"}[kind]
        while any(d.name == f"{label_prefix} {number}" or (kind == "pc" and d.ip_address == f"192.168.1.{9 + number}") for d in self.devices):
            number += 1
        label = {"pc": "PC", "switch": "Switch", "router": "Router"}[kind]
        defaults = {
            "pc": ((f"192.168.1.{9 + number}" if number <= 245 else ""), "255.255.255.0", "192.168.1.1"),
            "switch": ("", "255.255.255.0", ""),
            "router": ("192.168.1.1", "255.255.255.0", ""),
        }
        ip_address, subnet_mask, gateway = defaults[kind]
        device = Device(
            id=str(uuid4()),
            device_type=kind,
            name=f"{label} {number}",
            x=float(x),
            y=float(y),
            ip_address=ip_address,
            subnet_mask=subnet_mask,
            default_gateway=gateway,
        )
        self.devices.append(device)
        return device

    def get_device(self, device_id: str) -> Device:
        for device in self.devices:
            if device.id == device_id:
                return device
        raise KeyError(f"Device not found: {device_id}")

    def move_device(self, device_id: str, x: float, y: float) -> None:
        device = self.get_device(device_id)
        device.x = float(x)
        device.y = float(y)

    def update_device(self, device_id: str, **changes: str) -> Device:
        allowed = {"name", "ip_address", "subnet_mask", "default_gateway"}
        unknown = set(changes) - allowed
        if unknown:
            raise ValueError(f"Unsupported device properties: {', '.join(sorted(unknown))}")
        device = self.get_device(device_id)
        for key, value in changes.items():
            cleaned = str(value).strip()
            if key == "name" and not cleaned:
                raise ValueError("Device name cannot be empty")
            setattr(device, key, cleaned)
        return device

    def connect(self, source_id: str, target_id: str) -> Cable:
        """Connect two existing devices; duplicate and self-connections are rejected."""
        if source_id == target_id:
            raise ValueError("A device cannot be connected to itself")
        self.get_device(source_id)
        self.get_device(target_id)
        pair = frozenset((source_id, target_id))
        if any(frozenset((c.source_id, c.target_id)) == pair for c in self.cables):
            raise ValueError("Those devices are already connected")
        cable = Cable(id=str(uuid4()), source_id=source_id, target_id=target_id)
        self.cables.append(cable)
        return cable

    def remove_device(self, device_id: str) -> None:
        self.get_device(device_id)
        self.cables[:] = [c for c in self.cables if device_id not in (c.source_id, c.target_id)]
        self.devices[:] = [d for d in self.devices if d.id != device_id]

    def remove_cable(self, cable_id: str) -> None:
        self.cables[:] = [c for c in self.cables if c.id != cable_id]

    def to_dict(self) -> dict[str, Any]:
        return {
            "format_version": FORMAT_VERSION,
            "devices": [asdict(device) for device in self.devices],
            "cables": [asdict(cable) for cable in self.cables],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Topology":
        if not isinstance(data, dict):
            raise ValueError("The project file must contain a JSON object")
        version = data.get("format_version")
        if version != FORMAT_VERSION:
            raise ValueError(f"Unsupported project format version: {version!r}")
        raw_devices = data.get("devices", [])
        raw_cables = data.get("cables", [])
        if not isinstance(raw_devices, list) or not isinstance(raw_cables, list):
            raise ValueError("Project devices and cables must be lists")

        topology = cls()
        seen_ids: set[str] = set()
        for raw in raw_devices:
            if not isinstance(raw, dict):
                raise ValueError("Each device entry must be an object")
            try:
                device = Device(
                    id=str(raw["id"]),
                    device_type=str(raw["device_type"]).lower(),
                    name=str(raw["name"]),
                    x=float(raw.get("x", 0.0)),
                    y=float(raw.get("y", 0.0)),
                    ip_address=str(raw.get("ip_address", "")),
                    subnet_mask=str(raw.get("subnet_mask", "255.255.255.0")),
                    default_gateway=str(raw.get("default_gateway", "")),
                )
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError(f"Invalid device entry: {exc}") from exc
            if device.device_type not in SUPPORTED_DEVICE_TYPES:
                raise ValueError(f"Unsupported device type in project: {device.device_type}")
            if not device.id or device.id in seen_ids:
                raise ValueError("Device IDs must be non-empty and unique")
            seen_ids.add(device.id)
            topology.devices.append(device)

        seen_cable_ids: set[str] = set()
        seen_pairs: set[frozenset[str]] = set()
        for raw in raw_cables:
            if not isinstance(raw, dict):
                raise ValueError("Each cable entry must be an object")
            try:
                cable = Cable(
                    id=str(raw["id"]),
                    source_id=str(raw["source_id"]),
                    target_id=str(raw["target_id"]),
                    enabled=raw.get("enabled", True),
                )
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError(f"Invalid cable entry: {exc}") from exc
            if not isinstance(cable.enabled, bool):
                raise ValueError("Cable enabled must be a boolean")
            pair = frozenset((cable.source_id, cable.target_id))
            if not cable.id or cable.id in seen_cable_ids:
                raise ValueError("Cable IDs must be non-empty and unique")
            if cable.source_id == cable.target_id:
                raise ValueError("A cable cannot connect a device to itself")
            if cable.source_id not in seen_ids or cable.target_id not in seen_ids:
                raise ValueError("A cable references a device that does not exist")
            if pair in seen_pairs:
                raise ValueError("Duplicate cable connection in project")
            seen_cable_ids.add(cable.id)
            seen_pairs.add(pair)
            topology.cables.append(cable)
        return topology
