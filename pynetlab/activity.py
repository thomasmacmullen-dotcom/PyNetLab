"""Declarative classroom objectives; no Qt, scripts, or real network traffic."""
from copy import deepcopy
from datetime import datetime, timezone
from hashlib import sha256
from ipaddress import IPv4Address, IPv4Interface, IPv4Network, IPv6Address, IPv6Interface
import json

# kind: (display label, whether an interface is required, value prompt)
CHECKS = {
    "ipv4_address": ("IPv4 interface address", True, "Address/prefix (e.g. 192.168.1.10/24)"),
    "ipv4_gateway": ("IPv4 default gateway", False, "Gateway IPv4 address"),
    "ipv6_address": ("IPv6 interface address", True, "Address/prefix (e.g. 2001:db8::10/64)"),
    "ipv6_gateway": ("IPv6 default gateway", False, "Gateway IPv6 address"),
    "access_vlan": ("Switch access VLAN", True, "VLAN ID (1–4094)"),
    "interface_up": ("Interface enabled", True, "true or false"),
    "static_route": ("IPv4 static route", True, "Destination/prefix next-hop"),
    "ping": ("IPv4 reachability", False, "Destination IPv4 address"),
    "ping6": ("IPv6 reachability", False, "Destination global IPv6 address"),
    "dhcp_mode": ("Client address mode", False, "dhcp or static"),
    "dhcp_lease": ("Obtain DHCP lease", False, "Expected IPv4 subnet/prefix"),
}


def _string(value, name, limit, required=True):
    if not isinstance(value, str) or len(value) > limit or (required and not value.strip()):
        raise ValueError(f"{name} must contain {'1' if required else '0'}–{limit} characters.")
    return value.strip()


def normalize_value(kind, value):
    value = _string(value, "Expected value", 200)
    if kind == "ipv4_address":
        return str(IPv4Interface(value))
    if kind == "ipv6_address":
        return str(IPv6Interface(value))
    if kind in ("ipv4_gateway", "ping"):
        return str(IPv4Address(value))
    if kind in ("ipv6_gateway", "ping6"):
        address = IPv6Address(value)
        if address.is_unspecified or address.is_multicast or address.scope_id or (kind == "ping6" and address.is_link_local):
            raise ValueError("Use an unscoped unicast address (non-link-local for ping6).")
        return str(address)
    if kind == "access_vlan":
        vid = int(value)
        if not 1 <= vid <= 4094:
            raise ValueError("VLAN ID must be 1–4094.")
        return str(vid)
    if kind == "static_route":
        parts = value.split()
        if len(parts) != 2:
            raise ValueError("Enter a destination/prefix and next-hop address separated by a space.")
        return f"{IPv4Network(parts[0], strict=False)} {IPv4Address(parts[1])}"
    if kind == "dhcp_lease":
        return str(IPv4Network(value, strict=False))
    allowed = {"interface_up": ("true", "false"), "dhcp_mode": ("dhcp", "static")}
    if value.lower() not in allowed[kind]:
        raise ValueError("Expected " + " or ".join(allowed[kind]) + ".")
    return value.lower()


def validate_activity(raw):
    """Validate schema independently of topology (students may remove devices)."""
    if raw is None:
        return None
    if not isinstance(raw, dict) or set(raw) != {"title", "instructions", "objectives"}:
        raise ValueError("Activity requires title, instructions and objectives.")
    title = _string(raw["title"], "Activity title", 150)
    instructions = _string(raw["instructions"], "Instructions", 20000)
    objectives = raw["objectives"]
    if not isinstance(objectives, list) or not 1 <= len(objectives) <= 50:
        raise ValueError("An activity requires 1–50 objectives.")
    normalized = []
    for row in objectives:
        if not isinstance(row, dict) or set(row) != {"label", "kind", "device", "interface", "value", "points"}:
            raise ValueError("Invalid objective fields.")
        kind = row["kind"]
        if not isinstance(kind, str) or kind not in CHECKS:
            raise ValueError("Unsupported objective check.")
        points = row["points"]
        if type(points) is not int or not 1 <= points <= 100:
            raise ValueError("Objective points must be an integer from 1 to 100.")
        interface = _string(row["interface"], "Interface ID", 200, CHECKS[kind][1])
        if interface and not CHECKS[kind][1]:
            raise ValueError("This check does not accept an interface.")
        normalized.append(dict(label=_string(row["label"], "Objective", 300), kind=kind,
                               device=_string(row["device"], "Device ID", 200),
                               interface=interface, value=normalize_value(kind, row["value"]), points=points))
    return dict(title=title, instructions=instructions, objectives=normalized)


def configuration_snapshot(topology):
    # to_dict synchronizes legacy host fields; never call it on the live object here.
    return deepcopy(topology).to_dict()


def fingerprint(snapshot):
    return sha256(json.dumps(snapshot, sort_keys=True, separators=(",", ":"),
                             ensure_ascii=False).encode("utf-8")).hexdigest()


def _check(topology, row):
    from .networking import NetworkSimulator
    from .subinterfaces import interface_up
    from .vlans import access_vlan
    device = topology.get_device(row["device"])
    kind, value = row["kind"], row["value"]
    port = device.interface(row["interface"]) if row["interface"] else None
    host = device.device_type in ("pc", "server")
    if kind == "ipv4_address":
        return device.device_type != "switch" and bool(port.ip_address) and str(IPv4Interface(f"{port.ip_address}/{port.subnet_mask}")) == value
    if kind == "ipv4_gateway":
        return host and device.default_gateway == value
    if kind == "ipv6_address":
        return device.ipv6.get("interfaces", {}).get(port.id) == value
    if kind == "ipv6_gateway":
        return host and device.ipv6.get("gateway") == value
    if kind == "access_vlan":
        return device.device_type == "switch" and port.id not in device.trunks and access_vlan(device, port.id) == int(value)
    if kind == "interface_up":
        return interface_up(device, port) == (value == "true")
    if kind == "static_route":
        network, hop = value.split()
        return any(r.destination == network and r.next_hop == hop and r.interface_id == port.id for r in device.static_routes)
    if kind == "dhcp_mode":
        return host and device.address_mode == value
    sim = NetworkSimulator(topology)
    if kind == "dhcp_lease":
        return host and device.address_mode == "dhcp" and sim.dhcp_renew(device.id).success and IPv4Address(device.ip_address) in IPv4Network(value)
    # Renew configured DHCP hosts on this disposable simulator so tests do not
    # depend on the live console's transient lease state.
    if kind == "ping":
        for endpoint in topology.devices:
            if endpoint.device_type in ("pc", "server") and endpoint.address_mode == "dhcp":
                sim.dhcp_renew(endpoint.id)
        if any(p.ip_address == value for p in device.interfaces):
            return False
        return sim.ping(device.id, value, count=1).success
    if kind == "ping6":
        # A local address is not an end-to-end reachability objective.
        from .ipv6 import addresses
        if any(IPv6Address(value) in addresses(device, p) for p in device.interfaces):
            return False
        return sim.ping6(device.id, value).success
    raise ValueError("Unsupported objective.")


def assess(topology):
    """Re-run each criterion in a fresh configuration-only simulation."""
    from .models import Topology
    snapshot = configuration_snapshot(topology)
    activity = validate_activity(snapshot.get("activity"))
    if not activity:
        raise ValueError("No classroom activity is attached.")
    rows = []
    for row in activity["objectives"]:
        try:
            passed = bool(_check(Topology.from_dict(deepcopy(snapshot)), row))
        except (ValueError, KeyError, TypeError):
            passed = False
        rows.append(dict(label=row["label"], passed=passed, points=row["points"],
                         earned=row["points"] if passed else 0))
    return dict(title=activity["title"], objectives=rows, earned=sum(r["earned"] for r in rows),
                possible=sum(r["points"] for r in rows), fingerprint=fingerprint(snapshot))


def completion_report(result, student=""):
    """Human-readable local evidence, not an authenticated grade."""
    from . import display_version
    lines = [f"PyNetLab {display_version()} classroom activity report",
             f"Activity: {result['title']}", f"Student: {student.strip() or '(not supplied)'}",
             f"Generated (UTC): {datetime.now(timezone.utc).isoformat(timespec='seconds')}",
             f"Score: {result['earned']}/{result['possible']}",
             f"Configuration SHA-256: {result['fingerprint']}", ""]
    for i, row in enumerate(result["objectives"], 1):
        lines.append(f"{i}. {'PASS' if row['passed'] else 'NOT YET'} | {row['earned']}/{row['points']} | {row['label']}")
    lines.extend(["", "Local formative feedback only; results and project files are editable.",
                  "Submit the saved project alongside this report for instructor verification."])
    return "\n".join(lines) + "\n"
