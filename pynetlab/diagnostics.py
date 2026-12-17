"""Read-only diagnostics for the recorded event model, not a packet capture."""
from dataclasses import dataclass
from ipaddress import ip_address, ip_interface
from collections import Counter
import csv
import io

@dataclass(frozen=True)
class Field:
    layer: str
    header: str
    name: str
    value: str
    width: int = 0
    number: int | None = None

    @property
    def hexadecimal(self):
        return f"0x{self.number:0{(self.width + 3)//4}X}" if self.number is not None else ""

    @property
    def binary(self):
        if self.number is None:
            return ""
        bits = f"{self.number:0{self.width}b}"
        # Group from the left, preserving the actual modeled field width.
        return " ".join(bits[i:i+8] for i in range(0, len(bits), 8))


ICMP4 = {"ICMP Echo Request":8, "ICMP Echo Reply":0, "ICMP Time Exceeded":11,
         "ICMP Destination Unreachable":3}
ICMP6 = {"ICMPv6 Echo Request":128, "ICMPv6 Echo Reply":129,
         "NDP Neighbor Solicitation":135, "NDP Neighbor Advertisement":136}
LAYERS = ("7 Application", "6 Presentation", "5 Session", "4 Transport",
          "3 Network", "2 Data link", "1 Physical")


def inspect_event(event):
    """Return modeled fields only. Unknown lengths/checksums/headers stay unknown."""
    fields = []
    def add(layer, header, name, value, width=0, number=None):
        if number is None and width and type(value) is int:
            number = value
        if number is not None and (number < 0 or number >= 1 << width):
            number = None
        fields.append(Field(layer, header, name, str(value), width, number))
    def addr(layer, header, name, value):
        try:
            ip = ip_address(value)
            add(layer, header, name, value, ip.max_prefixlen, int(ip))
        except ValueError:
            add(layer, header, name, value or "Not recorded")
    def mac(name, value):
        try:
            number = int(value.replace(":", ""), 16)
        except ValueError:
            number = None
        add("2 Data link", "Ethernet", name, value, 48, number)

    if event.cable_id:
        add("1 Physical", "Simulated link", "Cable ID", event.cable_id)
    if event.vlan is not None:
        add("2 Data link", "Switch metadata", "Local VLAN (not wire tag)", event.vlan, 12)
    f = event.frame
    if f is None:
        return tuple(fields)
    mac("Destination MAC", f.destination_mac)
    mac("Source MAC", f.source_mac)
    if f.vlan_tag is not None:
        add("2 Data link", "802.1Q", "TPID", 0x8100, 16)
        add("2 Data link", "802.1Q", "VLAN ID", f.vlan_tag, 12)
        # PCP and DEI are not recorded as separate fields by the simulator.
    else:
        add("2 Data link", "Ethernet", "Wire tag", "Untagged")
    arp = f.payload.startswith("ARP")
    v6 = f.ip_version == 6
    ip = "IPv6" if v6 else "IPv4"
    add("2 Data link", "Ethernet", "EtherType" if f.vlan_tag is None else "Inner EtherType",
        0x0806 if arp else 0x86DD if v6 else 0x0800, 16)
    if arp:
        if f.payload in ("ARP request", "ARP reply"):
            add("2 Data link", "ARP", "Operation", 1 if f.payload == "ARP request" else 2, 16)
        addr("2 Data link", "ARP", "Sender protocol address", f.source_ip)
        addr("2 Data link", "ARP", "Target protocol address", f.destination_ip)
        return tuple(fields)
    add("3 Network", ip, "Version", 6 if v6 else 4, 4)
    addr("3 Network", ip, "Source address", f.source_ip)
    addr("3 Network", ip, "Destination address", f.destination_ip)
    add("3 Network", ip, "Hop Limit" if v6 else "TTL", f.ttl, 8)
    proto = 58 if v6 else 6 if f.tcp else 17 if f.udp else 1 if f.payload in ICMP4 else None
    if proto is not None:
        add("3 Network", ip, "Next Header" if v6 else "Protocol", proto, 8)
    if f.tcp:
        s = f.tcp
        for name, value, width in (("Source port", s.source_port, 16), ("Destination port", s.destination_port, 16),
                                    ("Sequence number", s.sequence, 32), ("Acknowledgment number", s.acknowledgment, 32),
                                    ("Window", s.window, 16)):
            add("4 Transport", "TCP", name, value, width)
        flags = sum({"FIN":1, "SYN":2, "RST":4, "PSH":8, "ACK":16}[flag] for flag in s.flags)
        add("4 Transport", "TCP", "Flags", " + ".join(s.flags), 8, flags)
        add("4 Transport", "TCP", "Recorded payload size (bytes)", len(s.payload))
        if s.payload:
            add("4 Transport", "TCP", "Recorded payload (hex)", s.payload.hex(" "))
    elif f.udp:
        u = f.udp
        add("4 Transport", "UDP", "Source port", u.source_port, 16)
        add("4 Transport", "UDP", "Destination port", u.destination_port, 16)
        protocol = "DHCP" if f.payload.startswith("DHCP ") else "DNS" if f.payload.startswith("DNS ") else "Modeled application"
        add("7 Application", protocol, "Message", u.message_type)
        width = 16 if protocol == "DNS" and u.transaction_id <= 65535 else 32 if protocol == "DHCP" else 0
        add("7 Application", protocol, "Transaction ID (model)", u.transaction_id, width)
        for key, value in u.data:
            add("7 Application", protocol, key, value)
    else:
        kind = ICMP6.get(f.payload) if v6 else ICMP4.get(f.payload)
        if kind is not None:
            header = "ICMPv6" if v6 else "ICMP"
            add("3 Network", header, "Type", kind, 8)
            add("3 Network", header, "Code", f.icmp_code, 8)
            if f.sequence is not None:
                add("3 Network", header, "Sequence", f.sequence, 16)
            if f.ndp_target:
                addr("3 Network", "Neighbor Discovery", "Target address", f.ndp_target)
            if f.quoted_packet:
                add("3 Network", header, "Quoted packet (summary)", f.quoted_packet)
    return tuple(fields)


def protocol_label(event):
    f = event.frame
    if f is None:
        return "No frame"
    if f.payload.startswith("ARP"):
        return "ARP"
    if f.ip_version == 6:
        return "IPv6 / NDP" if f.ndp_target else "IPv6 / ICMPv6"
    if f.tcp:
        return "IPv4 / TCP"
    if f.udp:
        return "IPv4 / UDP / " + ("DHCP" if f.payload.startswith("DHCP ") else "DNS" if f.payload.startswith("DNS ") else "Application")
    return "IPv4 / ICMP" if f.payload in ICMP4 else "IPv4"


def event_matches_search(event, query, names=None, ordinal=None):
    names = names or {}
    f = event.frame
    pieces = [event.kind, event.message, event.source_id, event.target_id, event.cable_id,
              names.get(event.source_id, ""), names.get(event.target_id, ""), protocol_label(event)]
    if ordinal is not None:
        pieces.append(str(ordinal))
    if f:
        pieces += [f.source_ip, f.destination_ip, f.source_mac, f.destination_mac, f.payload]
        if f.tcp:
            pieces += [str(f.tcp.source_port), str(f.tcp.destination_port), " ".join(f.tcp.flags)]
        if f.udp:
            pieces += [str(f.udp.source_port), str(f.udp.destination_port), f.udp.message_type]
    haystack = " ".join(pieces).casefold()
    return all(term in haystack for term in query.casefold().split())


def timeline_summary(events):
    from .education import matches
    return dict(total=len(events), frames=sum(e.frame is not None for e in events),
                transmissions=sum(e.kind == "transmit" for e in events),
                warnings=sum(matches(e, "Warnings / errors") for e in events),
                kinds=dict(Counter(e.kind for e in events)))


def timeline_csv(indexed_events, names=None):
    names = names or {}
    def safe(value):
        value = str(value)
        return "'" + value if value.lstrip().startswith(("=", "+", "-", "@")) else value
    out = io.StringIO(newline="")
    writer = csv.writer(out)
    writer.writerow(["Event order", "Kind", "Protocol", "Source device", "Target device", "Cable ID", "Local VLAN",
                     "Wire VLAN", "Source IP", "Destination IP", "Message"])
    for i, event in indexed_events:
        f = event.frame
        writer.writerow([i, *map(safe, (event.kind, protocol_label(event), names.get(event.source_id, event.source_id),
                         names.get(event.target_id, event.target_id), event.cable_id,
                         event.vlan if event.vlan is not None else "",
                         f.vlan_tag if f and f.vlan_tag is not None else "",
                         f.source_ip if f else "", f.destination_ip if f else "", event.message))])
    return out.getvalue()


def subnet_details(text, peer=""):
    """Compute IPv4 or IPv6 subnet arithmetic without enumerating hosts."""
    text = text.strip()
    if "/" not in text:
        raise ValueError("Enter an address with a prefix or IPv4 subnet mask.")
    if "%" in text or "%" in peer:
        raise ValueError("Use unscoped addresses for subnet calculations.")
    interface = ip_interface(text)
    net, address = interface.network, interface.ip
    width, prefix = net.max_prefixlen, net.prefixlen
    count = net.num_addresses
    first, last = net.network_address, net.broadcast_address
    if net.version == 4 and prefix < 31:
        usable_first, usable_last, usable_count = first + 1, last - 1, count - 2
        note = "Traditional IPv4 subnet: network and broadcast excluded."
    elif net.version == 4:
        usable_first, usable_last, usable_count = first, last, count
        note = "IPv4 /31 point-to-point endpoints" if prefix == 31 else "IPv4 /32 single address"
    else:
        usable_first, usable_last, usable_count = first, last, count
        note = "IPv6 has no broadcast. This is the mathematical address range, not a count of assignable hosts."
    comparison = None
    if peer.strip():
        other = ip_address(peer.strip())
        if other.version != net.version:
            raise ValueError("Comparison address must use the same IP version.")
        comparison = other in net
    bits = f"{int(address):0{width}b}"
    mask_bits = "1"*prefix + "0"*(width-prefix)
    return dict(version=net.version, address=str(address), network=str(net), prefix=prefix,
                mask=str(net.netmask), wildcard=str(net.hostmask) if net.version==4 else None,
                broadcast=str(last) if net.version==4 and prefix<31 else None,
                first=str(first), last=str(last), count=count, usable_first=str(usable_first),
                usable_last=str(usable_last), usable_count=usable_count, note=note,
                network_bits=bits[:prefix], host_bits=bits[prefix:], mask_bits=mask_bits,
                address_bits=bits, comparison=comparison)
