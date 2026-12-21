"""Static dual-stack IPv6 configuration and educational ICMPv6 forwarding."""
from ipaddress import IPv6Address, IPv6Interface, IPv6Network
from .subinterfaces import interface_up, children

HOSTS = {"pc", "server"}


def link_local(port):
    raw = bytearray.fromhex(port.mac_address.replace(":", ""))
    raw[0] ^= 2
    iid = int.from_bytes(raw[:3] + b"\xff\xfe" + raw[3:], "big")
    return IPv6Address(int(IPv6Address("fe80::")) | iid)


def unicast(value):
    address = IPv6Address(value)
    if address.scope_id is not None or address.is_multicast or address.is_unspecified or address.is_loopback or address.ipv4_mapped:
        raise ValueError("Use an unscoped, non-loopback IPv6 unicast address.")
    return address


def addresses(device, port):
    config = device.ipv6.get("interfaces", {})
    if port.id not in config or not interface_up(device, port):
        return ()
    result = [link_local(port)]
    if config[port.id]:
        result.append(IPv6Interface(config[port.id]).ip)
    return tuple(result)


def solicited_node(address):
    return IPv6Address(int(IPv6Address("ff02::1:ff00:0")) | (int(address) & 0xffffff))


def multicast_mac(address):
    low = int(address) & 0xffffffff
    return "33:33:" + ":".join(f"{b:02x}" for b in low.to_bytes(4, "big"))


def receives_ns(device, port, frame):
    return (frame.ip_version == 6 and frame.payload == "NDP Neighbor Solicitation"
            and any(multicast_mac(solicited_node(a)) == frame.destination_mac for a in addresses(device, port)))


def configure_ipv6(device, config):
    """Validate the entire configuration before changing the device."""
    if not isinstance(config, dict) or set(config) - {"interfaces", "gateway", "routes"}:
        raise ValueError("Invalid IPv6 configuration.")
    interfaces = config.get("interfaces", {})
    routes = config.get("routes", [])
    gateway = config.get("gateway", "")
    if not isinstance(interfaces, dict) or not isinstance(routes, list) or not isinstance(gateway, str):
        raise ValueError("Invalid IPv6 interfaces, routes or gateway.")
    if device.device_type not in HOSTS | {"router"} and (interfaces or routes or gateway):
        raise ValueError("IPv6 configuration requires an IP device.")
    normalized = {}
    seen = set()
    for iid, value in interfaces.items():
        port = device.interface(iid)
        if children(device, iid):
            raise ValueError("Configure IPv6 on logical interfaces rather than their trunk parent.")
        if not isinstance(value, str):
            raise ValueError("IPv6 interface address must be text.")
        if value:
            if "/" not in value or "%" in value:
                raise ValueError("Include an IPv6 prefix length, such as /64.")
            ip = IPv6Interface(value)
            addr = unicast(str(ip.ip))
            if addr.is_link_local or addr in seen:
                raise ValueError("Use a unique non-link-local address; link-local is automatic.")
            seen.add(addr)
            value = str(ip)
        normalized[iid] = value

    def on_link(iid, hop):
        if iid not in normalized:
            raise ValueError("Enable IPv6 on the outgoing interface first.")
        port = device.interface(iid)
        own = link_local(port)
        value = normalized[iid]
        if hop == own or (value and hop == IPv6Interface(value).ip):
            raise ValueError("Next hop cannot be the outgoing interface's own address.")
        if not hop.is_link_local and (not value or hop not in IPv6Interface(value).network):
            raise ValueError("IPv6 next hop must be on-link.")

    if gateway:
        if device.device_type not in HOSTS:
            raise ValueError("Use a static default route on routers.")
        hop = unicast(gateway)
        on_link(device.interfaces[0].id, hop)
        gateway = str(hop)

    result = []
    keys = set()
    for row in routes:
        if device.device_type != "router" or not isinstance(row, dict) or set(row) != {"network", "next_hop", "interface_id", "metric"}:
            raise ValueError("Invalid IPv6 static route.")
        if not all(isinstance(row[k], str) for k in ("network", "next_hop", "interface_id")):
            raise ValueError("IPv6 route fields must be text.")
        network = IPv6Network(row["network"], strict=False)
        hop = unicast(row["next_hop"])
        iid, metric = row["interface_id"], row["metric"]
        on_link(iid, hop)
        if type(metric) is not int or not 1 <= metric <= 65535:
            raise ValueError("IPv6 metric must be an integer from 1 to 65535.")
        key = (str(network), str(hop), iid)
        if key in keys:
            raise ValueError("Duplicate IPv6 static route.")
        keys.add(key)
        result.append(dict(network=key[0], next_hop=key[1], interface_id=iid, metric=metric))
    device.ipv6 = dict(interfaces=normalized, gateway=gateway, routes=result) if normalized or gateway or result else {}


def port_named(device, name):
    port = next((p for p in device.interfaces if p.name == name), None)
    if port is None:
        raise ValueError("Unknown interface: " + name)
    return port


def ipv6_lines(device):
    lines = [f"{device.name} IPv6 interfaces"]
    for port in device.interfaces:
        if port.id in device.ipv6.get("interfaces", {}):
            value = device.ipv6["interfaces"][port.id]
            lines.append(f"{port.name}: {value or 'link-local only'}; {link_local(port)}%{port.name} ({'up' if interface_up(device,port) else 'down'})")
    if not device.ipv6:
        lines.append("IPv6 not configured.")
    if device.device_type in HOSTS:
        lines.append(f"Default gateway: {device.ipv6.get('gateway') or 'none'}")
    return lines


def route_entries(device):
    entries = []
    for port in device.interfaces:
        if not addresses(device, port):
            continue
        value = device.ipv6["interfaces"][port.id]
        entries.append((IPv6Network("fe80::/64"), port, None, 0, "C"))
        if value:
            entries.append((IPv6Interface(value).network, port, None, 0, "C"))
    for row in device.ipv6.get("routes", []):
        port = device.interface(row["interface_id"])
        if addresses(device, port):
            entries.append((IPv6Network(row["network"]), port, IPv6Address(row["next_hop"]), row["metric"], "S"))
    gateway = device.ipv6.get("gateway")
    if gateway and addresses(device, device.interfaces[0]):
        entries.append((IPv6Network("::/0"), device.interfaces[0], IPv6Address(gateway), 1, "S"))
    return entries


def choose_route(device, destination, scoped_port=None):
    choices = [r for r in route_entries(device) if destination in r[0]
               and (scoped_port is None or r[1].id == scoped_port)
               and (not destination.is_link_local or r[4] == "C")]
    if not choices:
        raise ValueError(f"{device.name}: no IPv6 route to {destination}.")
    if destination.is_link_local and scoped_port is None and len({r[1].id for r in choices}) > 1:
        raise ValueError("A router link-local destination requires an outgoing interface.")
    net, port, hop, metric, kind = min(choices, key=lambda r: (-r[0].prefixlen, r[3], r[1].name, str(r[2])))
    return port, hop or destination, net, kind


class IPv6Simulation:
    def ipv6_routes(self, device):
        return [f"{device.name} IPv6 routing table"] + [
            f"{kind} {net} via {hop or 'on-link'}, {port.name}, metric {metric}"
            for net, port, hop, metric, kind in route_entries(device)]

    def ipv6_neighbors(self, device):
        lines = [f"{device.name} IPv6 neighbor cache"]
        for port in device.interfaces:
            for addr, mac in sorted(self.ndp_cache.get(port.id, {}).items()):
                lines.append(f"{port.name} {addr} {mac}")
        return lines

    def _ipv6_event(self, kind, text, trace, device, frame=None):
        from .networking import SimulationEvent
        trace.append(text)
        self.events.append(SimulationEvent(kind, text, device.id, device.id, frame=frame))

    def _ipv6_receivers(self, delivered, address):
        return [(d, p) for d in self.topology.devices for p in d.interfaces
                if (d.id if d.device_type in HOSTS else p.id) in delivered
                and address in addresses(d, p)]

    def _resolve_neighbor(self, device, port, hop, trace):
        from .networking import EthernetFrame
        cache = self.ndp_cache.setdefault(port.id, {})
        if str(hop) in cache:
            self._ipv6_event("ndp_cache", f"{device.name}: IPv6 neighbor cache hit for {hop}.", trace, device)
            return cache[str(hop)]
        group = solicited_node(hop)
        source = link_local(port)
        ns = EthernetFrame(port.mac_address, multicast_mac(group), "NDP Neighbor Solicitation",
                           str(source), str(group), ttl=255, ip_version=6, ndp_target=str(hop))
        self._ipv6_event("ndp_ns", f"{device.name}: Neighbor Solicitation for {hop} to {group}.", trace, device, ns)
        matches = self._ipv6_receivers(self._send(device, ns, trace, port.id), hop)
        if len(matches) != 1:
            raise ValueError(f"{device.name}: {'duplicate' if matches else 'unreachable'} IPv6 neighbor {hop}.")
        neighbor, incoming = matches[0]
        na = EthernetFrame(incoming.mac_address, port.mac_address, "NDP Neighbor Advertisement",
                           str(hop), str(source), ttl=255, ip_version=6, ndp_target=str(hop))
        self._ipv6_event("ndp_na", f"{neighbor.name}: Neighbor Advertisement for {hop}.", trace, neighbor, na)
        delivered = self._send(neighbor, na, trace, incoming.id)
        if (device.id if device.device_type in HOSTS else port.id) not in delivered:
            raise ValueError("Neighbor Advertisement did not reach its requester.")
        cache[str(hop)] = incoming.mac_address
        self.ndp_cache.setdefault(incoming.id, {})[str(source)] = port.mac_address
        return incoming.mac_address

    def _ipv6_forward(self, origin, source, destination, trace, payload, limit, scoped_port=None):
        from .networking import EthernetFrame
        current = origin
        while True:
            local = next((p for p in current.interfaces if destination in addresses(current, p)
                          and (not destination.is_link_local or scoped_port is None or p.id == scoped_port)), None)
            if local:
                return current, local
            port, hop, net, kind = choose_route(current, destination, scoped_port)
            self._ipv6_event("ipv6_route", f"{current.name}: {kind} {net}, via {port.name}, next hop {hop}.", trace, current)
            mac = self._resolve_neighbor(current, port, hop, trace)
            frame = EthernetFrame(port.mac_address, mac, payload, str(source), str(destination),
                                  ttl=limit, ip_version=6)
            received = self._ipv6_receivers(self._send(current, frame, trace, port.id), hop)
            if len(received) != 1:
                raise ValueError(f"{current.name}: IPv6 packet did not reach next hop {hop}.")
            current, ingress = received[0]
            if destination in addresses(current, ingress):
                return current, ingress
            if destination.is_link_local or source.is_link_local:
                raise ValueError("Link-local IPv6 traffic cannot be forwarded by a router.")
            if current.device_type != "router":
                raise ValueError("IPv6 next hop is not a router.")
            # Routers can receive packets for another local interface.
            local = next((p for p in current.interfaces if destination in addresses(current,p)), None)
            if local:
                return current, local
            limit -= 1
            self._ipv6_event("ipv6_hop", f"{current.name}: Hop Limit decreased to {limit}.", trace, current)
            if limit <= 0:
                raise ValueError("ICMPv6 Time Exceeded: Hop Limit exhausted (modeled error).")
            scoped_port = None

    def ping6(self, source_id, destination_text, hop_limit=64, interface=None):
        from .networking import SimulationResult
        self.events = []
        trace = []
        try:
            if type(hop_limit) is not int or not 1 <= hop_limit <= 255:
                raise ValueError("IPv6 Hop Limit must be 1–255.")
            destination = unicast(destination_text)
            device = self.topology.get_device(source_id)
            scope = port_named(device, interface).id if interface else None
            # Invalidate neighbor cache after configuration or Layer 2 topology edits.
            signature = repr([(d.id, d.ipv6, [(p.id,p.enabled,p.parent_id) for p in d.interfaces],
                               d.access_vlans,d.trunks,d.stp_enabled,d.bridge_priority,d.stp_costs) for d in self.topology.devices]) + repr(self.topology.cables)
            if signature != self._ipv6_signature:
                self.ndp_cache.clear()
                self._ipv6_signature = signature
            local = next((p for p in device.interfaces if destination in addresses(device,p)
                          and (scope is None or p.id == scope)), None)
            if local:
                self._ipv6_event("ipv6_local", f"{device.name}: local IPv6 echo to {destination}.", trace, device)
                return SimulationResult(True, [f"Reply from {destination} (local)."], trace, list(self.events))
            port, _, _, _ = choose_route(device, destination, scope)
            source = link_local(port) if destination.is_link_local else next((a for a in addresses(device,port) if not a.is_link_local),None)
            if source is None:
                raise ValueError("Configure a non-link-local IPv6 source address first.")
            peer, incoming = self._ipv6_forward(device, source, destination, trace, "ICMPv6 Echo Request", hop_limit, scope)
            self._ipv6_event("icmpv6_echo", f"{peer.name}: creates ICMPv6 Echo Reply.", trace, peer)
            self._ipv6_forward(peer, destination, source, trace, "ICMPv6 Echo Reply", 64, incoming.id if source.is_link_local else None)
            return SimulationResult(True, [f"Reply from {destination}: ICMPv6 echo successful."], trace, list(self.events))
        except (ValueError, KeyError) as exc:
            from .networking import SimulationEvent
            trace.append(str(exc))
            self.events.append(SimulationEvent("ipv6_drop", str(exc), source_id, source_id))
            return SimulationResult(False, [f"IPv6 ping failed: {exc}"], trace, list(self.events))


IPV6_HELP = [
    "ipv6 address <interface> <address/prefix|none>",
    "ipv6 enable|disable <interface>",
    "ipv6 gateway <address|none> (hosts)",
    "ipv6 route <prefix> <next-hop> <interface> [metric] (routers)",
    "no ipv6 route <prefix> <next-hop> <interface> (routers)",
    "show ipv6 interface|route|neighbors",
    "clear ipv6 neighbors",
    "ping6 <address> [interface] [-i hop-limit]",
]


def execute_ipv6(sim, device, parts):
    """Return console result or None for commands belonging to IPv4."""
    from copy import deepcopy
    verb = parts[0].lower()
    if parts[:2] == ["ping","-6"]:
        parts = ["ping6", *parts[2:]]
        verb = "ping6"
    if not (verb in ("ipv6", "ping6") or parts[:2] in (["show","ipv6"],["clear","ipv6"],["no","ipv6"])):
        return None
    try:
        if device.device_type not in HOSTS | {"router"}:
            raise ValueError("IPv6 commands require a host or router.")
        if verb == "ping6":
            if len(parts) < 2:
                raise ValueError(IPV6_HELP[-1])
            args = parts[2:]
            ttl = 64
            if "-i" in args:
                i = args.index("-i")
                if i + 1 >= len(args):
                    raise ValueError("Specify a Hop Limit after -i.")
                ttl = int(args[i+1])
                del args[i:i+2]
            if len(args) > 1:
                raise ValueError(IPV6_HELP[-1])
            result = sim.ping6(device.id, parts[1], ttl, args[0] if args else None)
            return result.lines,result.trace
        if parts == ["show","ipv6","interface"]:
            return ipv6_lines(device), []
        if parts == ["show","ipv6","route"]:
            return sim.ipv6_routes(device), []
        if parts == ["show","ipv6","neighbors"]:
            return sim.ipv6_neighbors(device), []
        if parts == ["clear","ipv6","neighbors"]:
            for p in device.interfaces:
                sim.ndp_cache.pop(p.id, None)
            return ["IPv6 neighbor cache cleared."], []
        config = deepcopy(device.ipv6)
        interfaces = config.setdefault("interfaces", {})
        routes = config.setdefault("routes", [])
        if len(parts) == 4 and parts[:2] == ["ipv6","address"]:
            p = port_named(device,parts[2])
            interfaces[p.id] = "" if parts[3]=="none" else parts[3]
        elif len(parts) == 3 and parts[:2] in (["ipv6","enable"],["ipv6","disable"]):
            p = port_named(device,parts[2])
            if parts[1]=="enable":
                interfaces.setdefault(p.id,"")
            else:
                interfaces.pop(p.id,None)
        elif len(parts) == 3 and parts[:2] == ["ipv6","gateway"]:
            config["gateway"] = "" if parts[2]=="none" else parts[2]
        elif len(parts) in (5,6) and parts[:2] == ["ipv6","route"]:
            routes.append(dict(network=parts[2],next_hop=parts[3],interface_id=port_named(device,parts[4]).id,metric=int(parts[5]) if len(parts)==6 else 1))
        elif len(parts)==6 and parts[:3]==["no","ipv6","route"]:
            key=(str(IPv6Network(parts[3],strict=False)),str(unicast(parts[4])),port_named(device,parts[5]).id)
            config["routes"]=[r for r in routes if (r["network"],r["next_hop"],r["interface_id"]) != key]
            if len(config["routes"])==len(routes):
                raise ValueError("IPv6 route not found.")
        else:
            return IPV6_HELP, []
        configure_ipv6(device,config)
        sim.ndp_cache.clear()
        return ipv6_lines(device)+sim.ipv6_routes(device), []
    except (ValueError,TypeError,KeyError) as exc:
        return [f"IPv6: {exc}"], []
