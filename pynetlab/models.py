"""Core topology data structures. This module has no Qt dependencies."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import asdict, dataclass, field
from uuid import uuid4, uuid5, NAMESPACE_URL
from hashlib import sha256
from ipaddress import IPv4Address, IPv4Network
from typing import Any


from .services import HOST_TYPES,configure_services,configure_client

SUPPORTED_DEVICE_TYPES = {"pc", "switch", "router", "server"}
FORMAT_VERSION = 11


@dataclass
class NetworkInterface:
    id: str
    device_id: str
    name: str
    mac_address: str
    ip_address: str = ""
    subnet_mask: str = "255.255.255.0"
    enabled: bool = True
    parent_id: str = ""
    vlan_id: int | None = None
    native: bool = False


def make_interface(device_id: str, name: str, ip: str = "", mask: str = "255.255.255.0") -> NetworkInterface:
    iid = str(uuid5(NAMESPACE_URL, f"pynetlab:{device_id}:{name}"))
    # Preserve the original PC MAC for its first interface.
    key = device_id if name == "eth0" else iid
    raw = bytearray(sha256(key.encode()).digest()[:6])
    raw[0] = (raw[0] | 2) & 254
    return NetworkInterface(iid, device_id, name, ':'.join(f'{b:02x}' for b in raw), ip, mask)



@dataclass(frozen=True)
class StaticRoute:
    destination: str
    next_hop: str
    interface_id: str
    metric: int = 1


def make_static_route(device, destination, next_hop, interface_id, metric=1):
    if device.device_type != "router":
        raise ValueError("Static routes require a router.")
    network = IPv4Network(destination, strict=False)
    hop = IPv4Address(next_hop)
    port = device.interface(interface_id)
    if not port.ip_address:
        raise ValueError("Configure the outgoing interface first.")
    local = IPv4Network(f"{port.ip_address}/{port.subnet_mask}", strict=False)
    if hop not in local or hop == IPv4Address(port.ip_address) or hop.is_multicast or hop.is_unspecified:
        raise ValueError("Next hop must be a different, on-link IPv4 address.")
    if local.prefixlen < 31 and hop in (local.network_address, local.broadcast_address):
        raise ValueError("Next hop cannot be the subnet network or broadcast address.")
    if isinstance(metric, bool) or not isinstance(metric, int) or not 1 <= metric <= 65535:
        raise ValueError("Metric must be an integer from 1 to 65535.")
    return StaticRoute(str(network), str(hop), interface_id, metric)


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
    interfaces: list[NetworkInterface] = field(default_factory=list)
    static_routes: list[StaticRoute] = field(default_factory=list)
    vlans: dict[int, str] = field(default_factory=lambda: {1: "Default"})
    access_vlans: dict[str, int] = field(default_factory=dict)
    trunks: dict[str, dict] = field(default_factory=dict)
    stp_enabled: bool = True
    bridge_priority: int = 32768
    stp_costs: dict[str, int] = field(default_factory=dict)
    services: dict[str,bool] = field(default_factory=dict)
    address_mode: str = 'static'
    dns_server: str = ''
    dhcp_pools: list[dict] = field(default_factory=list)
    dhcp_helpers: dict[str,str] = field(default_factory=dict)
    dns_records: list[dict] = field(default_factory=list)
    udp_listeners: list[int] = field(default_factory=list)
    udp_drop_every: int = 0
    tcp_listeners: list[int] = field(default_factory=list)
    tcp_mss: int = 500
    tcp_loss: int = 0
    tcp_ack_loss: int = 0
    tcp_send_window: int = 0
    tcp_receive_window: int = 65535
    tcp_auto_read: bool = True
    tcp_congestion: str = "off"
    tcp_initial_cwnd: int = 1
    tcp_ssthresh: int = 16
    tcp_drop_once: int = 0
    access_lists: dict[int,list[dict]] = field(default_factory=dict)
    acl_bindings: dict[str,dict[str,int]] = field(default_factory=dict)
    firewall_enabled: bool = False
    firewall_inside: list[str] = field(default_factory=list)
    firewall_policy: int | None = None
    port_security: dict[str,dict] = field(default_factory=dict)
    nat: dict = field(default_factory=dict)
    arp_security: dict = field(default_factory=dict)
    ospf: dict = field(default_factory=dict)
    ipv6: dict = field(default_factory=dict)

    def __post_init__(self):
        if self.device_type=='server' and not self.services:
            self.services={'dhcp':False,'dns':False}
        if not self.interfaces:
            names = {"pc": ["eth0"], "server": ["eth0"], "router": [f"eth{i}" for i in range(4)], "switch": [f"port{i}" for i in range(1, 25)]}[self.device_type]
            self.interfaces = [make_interface(self.id, name, self.ip_address if i == 0 and self.device_type != "switch" else "", self.subnet_mask) for i, name in enumerate(names)]

    def interface(self, interface_id: str) -> NetworkInterface:
        for interface in self.interfaces:
            if interface.id == interface_id:
                return interface
        raise ValueError(f"Interface not found on {self.name}: {interface_id}")


@dataclass
class Cable:
    id: str
    source_id: str
    target_id: str
    enabled: bool = True
    source_interface_id: str = ""
    target_interface_id: str = ""


@dataclass
class Topology:
    devices: list[Device] = field(default_factory=list)
    cables: list[Cable] = field(default_factory=list)
    activity: dict | None = None

    def add_device(self, device_type: str, x: float = 0.0, y: float = 0.0) -> Device:
        """Create and add a device, returning the new model object."""
        kind = device_type.strip().lower()
        if kind not in SUPPORTED_DEVICE_TYPES:
            raise ValueError(f"Unsupported device type: {device_type}")

        number = 1
        label_prefix = {"pc": "PC", "switch": "Switch", "router": "Router", "server":"Server"}[kind]
        while any(d.name == f"{label_prefix} {number}" or (kind == "pc" and d.ip_address == f"192.168.1.{9 + number}") for d in self.devices):
            number += 1
        label = {"pc": "PC", "switch": "Switch", "router": "Router", "server":"Server"}[kind]
        defaults = {
            "pc": ((f"192.168.1.{9 + number}" if number <= 245 else ""), "255.255.255.0", "192.168.1.1"),
            "switch": ("", "255.255.255.0", ""),
            "router": ("192.168.1.1", "255.255.255.0", ""),
            "server": ("", "255.255.255.0", "192.168.1.1"),
        }
        ip_address, subnet_mask, gateway = defaults[kind]
        if kind=="server":
            used={d.ip_address for d in self.devices}|{p.ip_address for d in self.devices for p in d.interfaces}
            ip_address=next((f"192.168.1.{v}" for v in range(2,255) if f"192.168.1.{v}" not in used),"")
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
        if device.device_type=="router" and changes.get("ip_address","").strip() and any(p.parent_id==device.interfaces[0].id for p in device.interfaces):
            raise ValueError("The physical trunk parent must remain unnumbered.")
        for key, value in changes.items():
            cleaned = str(value).strip()
            if key == "name" and not cleaned:
                raise ValueError("Device name cannot be empty")
            setattr(device, key, cleaned)
        if device.device_type != "switch":
            device.interfaces[0].ip_address = device.ip_address
            device.interfaces[0].subnet_mask = device.subnet_mask
        return device

    def update_interface(self, device_id: str, interface_id: str, ip: str, mask: str, enabled: bool) -> None:
        device = self.get_device(device_id)
        interface = device.interface(interface_id)
        if device.device_type == "switch" and ip:
            raise ValueError("Layer 2 switch ports do not have IPv4 addresses.")
        if ip:
            ip = str(IPv4Address(ip))
        IPv4Network(f"0.0.0.0/{mask}")
        if not isinstance(enabled, bool):
            raise ValueError("Interface enabled must be boolean.")
        from .subinterfaces import validate_subinterfaces
        previous = (interface.ip_address,interface.subnet_mask,interface.enabled)
        interface.ip_address, interface.subnet_mask, interface.enabled = ip, mask, enabled
        try:
            validate_subinterfaces(device)
        except ValueError:
            interface.ip_address,interface.subnet_mask,interface.enabled = previous
            raise
        if interface is device.interfaces[0] and device.device_type != "switch":
            device.ip_address, device.subnet_mask = ip, mask

    def add_static_route(self, device_id, destination, next_hop, interface_id, metric=1):
        device = self.get_device(device_id)
        route = make_static_route(device, destination, next_hop, interface_id, metric)
        if any(r.destination == route.destination and r.next_hop == route.next_hop and r.interface_id == route.interface_id for r in device.static_routes):
            raise ValueError("That static route already exists.")
        device.static_routes.append(route)
        return route

    def remove_static_route(self, device_id, destination, next_hop, interface_id):
        device = self.get_device(device_id)
        network = str(IPv4Network(destination, strict=False))
        hop = str(IPv4Address(next_hop))
        for route in device.static_routes:
            if (route.destination, route.next_hop, route.interface_id) == (network, hop, interface_id):
                device.static_routes.remove(route)
                return
        raise ValueError("Static route not found.")

    def available_interfaces(self, device_id: str) -> list[NetworkInterface]:
        used = {c.source_interface_id for c in self.cables} | {c.target_interface_id for c in self.cables}
        return [i for i in self.get_device(device_id).interfaces if not i.parent_id and i.id not in used]

    def _allocate(self, device_id: str, requested: str = "", legacy: bool = False) -> str:
        device = self.get_device(device_id)
        free = self.available_interfaces(device_id)
        if requested:
            if requested not in {i.id for i in free}:
                raise ValueError(f"Invalid or occupied interface on {device.name}.")
            return requested
        if free:
            return free[0].id
        if legacy:
            name = f"legacy{len(device.interfaces)}"
            interface = make_interface(device.id, name)
            device.interfaces.append(interface)
            return interface.id
        raise ValueError(f"No free interfaces on {device.name}.")

    def cable_active(self, cable: Cable) -> bool:
        return (cable.enabled and self.get_device(cable.source_id).interface(cable.source_interface_id).enabled
                and self.get_device(cable.target_id).interface(cable.target_interface_id).enabled)

    def connect(self, source_id: str, target_id: str, source_interface_id: str = "", target_interface_id: str = "") -> Cable:
        """Connect two existing devices; duplicate and self-connections are rejected."""
        if source_id == target_id:
            raise ValueError("A device cannot be connected to itself")
        self.get_device(source_id)
        self.get_device(target_id)
        pair = frozenset((source_id, target_id))
        if any(frozenset((c.source_id, c.target_id)) == pair for c in self.cables):
            raise ValueError("Those devices are already connected")
        source_port = self._allocate(source_id, source_interface_id)
        target_port = self._allocate(target_id, target_interface_id)
        cable = Cable(id=str(uuid4()), source_id=source_id, target_id=target_id,
                      source_interface_id=source_port, target_interface_id=target_port)
        self.cables.append(cable)
        return cable

    def remove_device(self, device_id: str) -> None:
        self.get_device(device_id)
        self.cables[:] = [c for c in self.cables if device_id not in (c.source_id, c.target_id)]
        self.devices[:] = [d for d in self.devices if d.id != device_id]

    def remove_cable(self, cable_id: str) -> None:
        self.cables[:] = [c for c in self.cables if c.id != cable_id]

    def to_dict(self) -> dict[str, Any]:
        # Legacy PC fields are still writable by existing clients during Alpha 1.
        for device in self.devices:
            if device.device_type in HOST_TYPES:
                device.interfaces[0].ip_address = device.ip_address
                device.interfaces[0].subnet_mask = device.subnet_mask
        records=[asdict(device) for device in self.devices]
        for record in records:
            if record['address_mode']=='dhcp':
                record['ip_address']=record['default_gateway']=record['dns_server']=''
                record['subnet_mask']='255.255.255.0'
                record['interfaces'][0]['ip_address']=''
                record['interfaces'][0]['subnet_mask']='255.255.255.0'
        return {
            "format_version": FORMAT_VERSION,
            "devices": records,
            "cables": [asdict(cable) for cable in self.cables],
            "activity": deepcopy(self.activity),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Topology":
        if not isinstance(data, dict):
            raise ValueError("The project file must contain a JSON object")
        version = data.get("format_version")
        if version not in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, FORMAT_VERSION):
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
                if str(raw["device_type"]).lower() not in SUPPORTED_DEVICE_TYPES:
                    raise ValueError("Unsupported device type")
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
            if version in (2, 3, 4, 5, 6, 7, 8, 9, 10, 11):
                raw_interfaces = raw.get("interfaces")
                if not isinstance(raw_interfaces, list) or not raw_interfaces:
                    raise ValueError("Device interfaces must be a nonempty list")
                try:
                    device.interfaces = [NetworkInterface(**i) for i in raw_interfaces]
                except (TypeError, ValueError) as exc:
                    raise ValueError(f"Invalid interface: {exc}") from exc
                if any(i.device_id != device.id or not isinstance(i.enabled, bool) or not i.id for i in device.interfaces):
                    raise ValueError("Invalid interface ownership or state")
                if len({i.id for i in device.interfaces}) != len(device.interfaces) or len({i.name for i in device.interfaces}) != len(device.interfaces):
                    raise ValueError("Duplicate interface ID or name")
                if device.device_type != "switch":
                    device.ip_address = device.interfaces[0].ip_address
                    device.subnet_mask = device.interfaces[0].subnet_mask
            from .subinterfaces import validate_subinterfaces
            if version not in (5, 6, 7, 8, 9, 10, 11) and any(i.parent_id or i.vlan_id is not None or i.native for i in device.interfaces):
                raise ValueError("Subinterfaces require project format 5.")
            validate_subinterfaces(device)
            raw_routes = raw.get("static_routes", [])
            if not isinstance(raw_routes, list) or (raw_routes and device.device_type != "router"):
                raise ValueError("Invalid static routes")
            for entry in raw_routes:
                try:
                    route = StaticRoute(**entry)
                    network = str(IPv4Network(route.destination, strict=False))
                    hop = str(IPv4Address(route.next_hop))
                    device.interface(route.interface_id)
                    if isinstance(route.metric, bool) or not isinstance(route.metric, int) or not 1 <= route.metric <= 65535:
                        raise ValueError("Invalid metric")
                    route = StaticRoute(network, hop, route.interface_id, route.metric)
                    if any((x.destination,x.next_hop,x.interface_id)==(route.destination,route.next_hop,route.interface_id) for x in device.static_routes):
                        raise ValueError("Duplicate static route")
                    device.static_routes.append(route)
                except (TypeError, ValueError, KeyError) as exc:
                    raise ValueError(f"Invalid static route: {exc}") from exc
            if version in (3, 4, 5, 6, 7, 8, 9, 10, 11):
                from .vlans import validate_config
                raw_vlans = raw.get("vlans", {"1": "Default"})
                raw_ports = raw.get("access_vlans", {})
                if not isinstance(raw_vlans, dict) or not isinstance(raw_ports, dict):
                    raise ValueError("Invalid VLAN configuration")
                try:
                    device.vlans = {int(k): v for k,v in raw_vlans.items()}
                    if len(device.vlans) != len(raw_vlans):
                        raise ValueError("Duplicate VLAN ID")
                    device.access_vlans = dict(raw_ports)
                    device.trunks = raw.get("trunks", {}) if version in (4, 5, 6, 7, 8, 9, 10, 11) else {}
                    validate_config(device, device.vlans, device.access_vlans, device.trunks)
                except (TypeError, ValueError) as exc:
                    raise ValueError(f"Invalid VLAN configuration: {exc}") from exc
            if version in (6,7,8,9,10,11):
                from .stp import validate_config
                device.stp_enabled=raw.get("stp_enabled",True)
                device.bridge_priority=raw.get("bridge_priority",32768)
                device.stp_costs=raw.get("stp_costs",{})
                validate_config(device,device.stp_enabled,device.bridge_priority,device.stp_costs)
            if version<7 and device.device_type=='server':
                raise ValueError('Server devices require project format 7.')
            if version>=7:
                configure_services(device,raw.get('services',{}))
                configure_client(device,raw.get('address_mode','static'),raw.get('dns_server',''))
                from .dhcp import configure_pools
                configure_pools(device,raw.get('dhcp_pools',[]))
                from .relay import configure_helpers
                configure_helpers(device,raw.get('dhcp_helpers',{}))
                from .dns import configure_records
                configure_records(device,raw.get('dns_records',[]))
                if device.address_mode=='dhcp':
                    device.ip_address=device.default_gateway=device.dns_server=''
                    device.subnet_mask='255.255.255.0'
                    device.interfaces[0].ip_address=''
                    device.interfaces[0].subnet_mask=device.subnet_mask
            if version>=8:
                from .transport import configure_transport
                configure_transport(device,raw.get('udp_listeners',[]),raw.get('udp_drop_every',0))
                from .tcp import configure_tcp
                configure_tcp(device,raw.get('tcp_listeners',[]))
                from .reliable import configure_reliability,configure_flow
                configure_reliability(device,raw.get('tcp_mss',500),raw.get('tcp_loss',0),raw.get('tcp_ack_loss',0))
                configure_flow(device,raw.get('tcp_send_window',0),raw.get('tcp_receive_window',65535),raw.get('tcp_auto_read',True))
                from .congestion import configure_congestion
                configure_congestion(device,raw.get('tcp_congestion','off'),raw.get('tcp_initial_cwnd',1),raw.get('tcp_ssthresh',16),raw.get('tcp_drop_once',0))
            if version>=9:
                from .acl import configure_acls
                configure_acls(device,raw.get('access_lists',{}),raw.get('acl_bindings',{}))
                from .firewall import configure_firewall
                configure_firewall(device,raw.get('firewall_enabled',False),raw.get('firewall_inside',[]),raw.get('firewall_policy'))
                from .port_security import configure_port_security
                configure_port_security(device,raw.get('port_security',{}))
                from .nat import configure_nat
                configure_nat(device,raw.get('nat',{}))
                from .arp_security import configure_arp_security
                configure_arp_security(device,raw.get("arp_security",{}))
                from .ospf import configure_ospf
                configure_ospf(device,raw.get("ospf",{}))
            if version >= 10:
                from .ipv6 import configure_ipv6
                configure_ipv6(device, raw.get("ipv6", {}))
            seen_ids.add(device.id)
            topology.devices.append(device)

        all_interfaces = [i for dev in topology.devices for i in dev.interfaces]
        if len({i.id for i in all_interfaces}) != len(all_interfaces) or len({i.mac_address for i in all_interfaces}) != len(all_interfaces):
            raise ValueError("Interface IDs and MAC addresses must be unique")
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
                    source_interface_id=raw.get("source_interface_id", ""),
                    target_interface_id=raw.get("target_interface_id", ""),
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
            if version in (2, 3, 4, 5, 6, 7, 8, 9, 10, 11) and (not cable.source_interface_id or not cable.target_interface_id):
                raise ValueError("Missing cable interface endpoint")
            cable.source_interface_id = topology._allocate(cable.source_id, cable.source_interface_id, legacy=version == 1)
            cable.target_interface_id = topology._allocate(cable.target_id, cable.target_interface_id, legacy=version == 1)
            topology.cables.append(cable)
        if version >= 11:
            from .activity import validate_activity
            topology.activity = validate_activity(data.get("activity"))
        return topology

