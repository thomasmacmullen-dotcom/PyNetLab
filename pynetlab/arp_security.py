"""VLAN-scoped DHCP snooping and Dynamic ARP Inspection (simulation only)."""
from ipaddress import IPv4Address
from .port_security import mac_address
from .vlans import eligible


def configure_arp_security(device, config):
    if not isinstance(config, dict) or (config and device.device_type != "switch"):
        raise ValueError("ARP security requires a switch.")
    if set(config) - {"snooping", "inspection", "trusted", "static"}:
        raise ValueError("Unknown ARP security configuration.")
    result = {}
    for key in ("snooping", "inspection"):
        values = config.get(key, [])
        if not isinstance(values, list) or any(type(v) is not int or v not in device.vlans for v in values):
            raise ValueError("Select existing VLANs for ARP security.")
        result[key] = sorted(set(values))
    trusted = config.get("trusted", [])
    if not isinstance(trusted, list) or any(not isinstance(p, str) for p in trusted):
        raise ValueError("Trusted ports must be interface IDs.")
    for iid in trusted:
        device.interface(iid)
    result["trusted"] = sorted(set(trusted))
    rows = config.get("static", [])
    if not isinstance(rows, list):
        raise ValueError("Static ARP bindings must be a list.")
    result["static"] = []
    seen = set()
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"vlan", "ip", "mac", "port"}:
            raise ValueError("Invalid static ARP binding.")
        vid, iid = row["vlan"], row["port"]
        if type(vid) is not int or vid not in device.vlans or not isinstance(iid, str):
            raise ValueError("Invalid binding VLAN or port.")
        device.interface(iid)
        if not eligible(device, iid, vid):
            raise ValueError("Binding port does not carry this VLAN.")
        ip = str(IPv4Address(row["ip"]))
        mac = mac_address(row["mac"])
        if (vid, ip) in seen:
            raise ValueError("Duplicate static binding IPv4 address in VLAN.")
        seen.add((vid, ip))
        result["static"].append(dict(vlan=vid, ip=ip, mac=mac, port=iid))
    device.arp_security = result if any(result.values()) else {}


def runtime(sim, device):
    signature = repr((device.arp_security, device.access_vlans, device.trunks, device.vlans,
                      [(c.id, c.source_id, c.source_interface_id, c.target_id,
                        c.target_interface_id, sim.topology.cable_active(c))
                       for c in sim.topology.cables]))
    row = sim.arp_security_state.get(device.id)
    if row is None or row["signature"] != signature:
        row = dict(signature=signature, bindings={}, dhcp_drops=0, arp_drops=0, arp_passes=0)
        sim.arp_security_state[device.id] = row
    return row


def bindings(sim, device):
    """A recorded ACK is authoritative only while its matching client lease exists."""
    sim._prune_leases()
    table = runtime(sim, device)["bindings"]
    for key, (mac, port) in list(table.items()):
        if not any(lease.mac.lower() == mac and lease.address == key[1]
                   for lease in sim.dhcp_leases.values()):
            del table[key]
    result = {key: (mac, port, "DHCP") for key, (mac, port) in table.items()}
    for row in device.arp_security.get("static", []):
        result[(row["vlan"], row["ip"])] = (row["mac"], row["port"], "static")
    return result


def check(sim, device, iid, vid, frame, trace, sender, cable, Event):
    cfg = device.arp_security
    if not cfg:
        return True
    snoop = vid in cfg.get("snooping", [])
    inspect = vid in cfg["inspection"]
    if not (snoop or inspect):
        return True
    row = runtime(sim, device)
    trusted = iid in cfg["trusted"]

    def event(kind, message):
        message = f"{device.name}:{device.interface(iid).name} VLAN {vid}: {message}"
        trace.append(message)
        sim.events.append(Event(kind, message, sender, device.id, cable, frame, vid))

    is_server = (frame.udp is not None and frame.udp.source_port == 67
                 and frame.udp.destination_port == 68
                 and frame.payload in ("DHCP Offer", "DHCP ACK"))
    if snoop and is_server:
        if not trusted:
            row["dhcp_drops"] += 1
            event("dhcp_snooping_drop", "DHCP snooping rejected server response on untrusted port.")
            return False
        if frame.payload == "DHCP ACK":
            data = dict(frame.udp.data)
            mac = data.get("Client MAC", "").lower()
            address = data.get("Requested/offered IPv4", "")
            client_cable = sim.vlan_mac_tables.get(device.id, {}).get(vid, {}).get(mac)
            for link in sim.topology.cables:
                if link.id != client_cable or not sim.topology.cable_active(link):
                    continue
                port = (link.source_interface_id if link.source_id == device.id else
                        link.target_interface_id if link.target_id == device.id else None)
                if port and port != iid and eligible(device, port, vid) and address:
                    row["bindings"][(vid, address)] = (mac, port)
                    event("dhcp_snooping", f"Observed ACK binding {address} {mac} on {device.interface(port).name}.")
                break
    if inspect and frame.payload in ("ARP request", "ARP reply"):
        claim = bindings(sim, device).get((vid, frame.source_ip))
        if trusted or (claim is not None and claim[:2] == (frame.source_mac.lower(), iid)):
            row["arp_passes"] += 1
            event("arp_inspection", "ARP inspection permitted " + ("trusted ingress." if trusted else "matching binding."))
        else:
            row["arp_drops"] += 1
            event("arp_inspection_drop", f"ARP inspection rejected sender claim {frame.source_ip} / {frame.source_mac}; no matching VLAN, MAC and port binding.")
            return False
    return True


def security_lines(sim, device):
    cfg = device.arp_security
    row = runtime(sim, device)
    return [f"{device.name} ARP security",
            f"DHCP snooping VLANs: {cfg.get('snooping', [])}",
            f"ARP inspection VLANs: {cfg.get('inspection', [])}",
            "Trusted ports: " + (", ".join(device.interface(p).name for p in cfg.get("trusted", [])) or "none"),
            f"DHCP drops: {row['dhcp_drops']}; ARP permitted: {row['arp_passes']}; ARP drops: {row['arp_drops']}"]


def binding_lines(sim, device):
    return ["VLAN IPv4 MAC Port Origin",
            *[f"{vid} {ip} {mac} {device.interface(port).name} {origin}"
              for (vid, ip), (mac, port, origin) in sorted(bindings(sim, device).items())]]


def command(sim, device, cmd):
    from copy import deepcopy
    cfg = deepcopy(device.arp_security) or dict(snooping=[], inspection=[], trusted=[], static=[])
    if cmd == ["show", "arp-security"]:
        return security_lines(sim, device)
    if cmd == ["show", "ip", "dhcp", "snooping", "binding"]:
        return binding_lines(sim, device)
    if cmd == ["clear", "arp-security", "counters"]:
        row = runtime(sim, device)
        for key in ("dhcp_drops", "arp_drops", "arp_passes"):
            row[key] = 0
        return security_lines(sim, device)
    if cmd[0] in ("dhcp-snooping", "arp-inspection") and len(cmd) == 4 and cmd[1] == "vlan" and cmd[3] in ("enable", "disable"):
        key = "snooping" if cmd[0] == "dhcp-snooping" else "inspection"
        vid = int(cmd[2])
        if vid not in device.vlans:
            raise ValueError("Unknown VLAN.")
        values = set(cfg[key])
        (values.add if cmd[3] == "enable" else values.discard)(vid)
        cfg[key] = sorted(values)
    elif cmd[0] == "arp-trust" and len(cmd) == 3 and cmd[2] in ("on", "off"):
        port = next((p for p in device.interfaces if p.name == cmd[1]), None)
        if port is None:
            raise ValueError("Unknown switch port.")
        values = set(cfg["trusted"])
        (values.add if cmd[2] == "on" else values.discard)(port.id)
        cfg["trusted"] = sorted(values)
    elif cmd[0] == "arp-binding" and len(cmd) == 5:
        vid, ip, mac = int(cmd[1]), str(IPv4Address(cmd[2])), cmd[3]
        port = next((p for p in device.interfaces if p.name == cmd[4]), None)
        if port is None:
            raise ValueError("Unknown switch port.")
        cfg["static"] = [r for r in cfg["static"] if (r["vlan"], r["ip"]) != (vid, ip)]
        cfg["static"].append(dict(vlan=vid, ip=ip, mac=mac, port=port.id))
    elif cmd[:2] == ["no", "arp-binding"] and len(cmd) == 4:
        vid, ip = int(cmd[2]), str(IPv4Address(cmd[3]))
        cfg["static"] = [r for r in cfg["static"] if (r["vlan"], r["ip"]) != (vid, ip)]
    else:
        raise ValueError("Invalid ARP security command. Type help.")
    configure_arp_security(device, cfg)
    return security_lines(sim, device)
