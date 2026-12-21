"""Discover bundled labs without importing Qt or loading simulator state."""
from dataclasses import dataclass
from pathlib import Path
import re
from .resources import resource_path

EXAMPLES = resource_path("examples")
GROUPS = (
    (2, "Ethernet and ARP", "LAN switching MAC ICMP"),
    (10, "IPv4 routing", "IP static routes subnet gateway traceroute"),
    (16, "VLANs and trunks", "802.1Q inter-VLAN router-on-a-stick"),
    (20, "Spanning tree and campus", "STP switching VLAN topology"),
    (28, "DHCP", "DORA relay leases addressing"),
    (32, "DNS", "names resolution services DHCP"),
    (35, "UDP", "transport datagram application"),
    (46, "TCP and transport", "transport reliability congestion Reno flow control"),
    (54, "Access control lists", "ACL security firewall filtering"),
    (56, "Stateful firewall", "security connection tracking ACL"),
    (58, "Port security", "switch sticky MAC security"),
    (61, "NAT and PAT", "translation security address port"),
    (63, "DHCP snooping and ARP inspection", "DAI security spoofing binding DHCP ARP"),
    (67, "OSPF and Dijkstra", "dynamic routing SPF shortest path link state"),
    (71, "IPv6 fundamentals", "IPv6 ICMPv6 NDP neighbor discovery dual stack link-local static routing"),
    (74, "Classroom activities", "activity assessment objectives classroom troubleshooting practice"),
)

@dataclass(frozen=True)
class Lab:
    number: str
    title: str
    category: str
    keywords: str
    path: Path

    @property
    def label(self):
        return f"{self.number}: {self.title}"


def discover_labs(directory=EXAMPLES):
    labs = []
    acronyms = {"lan", "vlan", "stp", "dhcp", "dns", "udp", "tcp", "acl",
                "icmp", "nat", "pat", "arp", "ospf", "mac", "dora"}
    for path in sorted(Path(directory).glob("*.json")):
        match = re.fullmatch(r"(\d+)([a-z]?)_(.+)", path.stem)
        if not match or not path.is_file():
            continue
        number, suffix, name = match.groups()
        group = next(((label, words) for limit, label, words in GROUPS
                      if int(number) <= limit), ("Other labs", ""))
        title = " ".join(word.upper() if word in acronyms else word.capitalize()
                         for word in name.split("_"))
        labs.append(Lab(number + suffix, title, group[0], group[1], path))
    return tuple(sorted(labs, key=lambda lab: (int(re.match(r"\d+",lab.number)[0]), lab.number)))


def filter_labs(labs, query="", category=None):
    terms = re.findall(r"[\w.]+", query.casefold())
    result = []
    for lab in labs:
        if category and lab.category != category:
            continue
        numeric = int(re.match(r"\d+", lab.number)[0])
        search = f"{lab.number} {numeric} {lab.title} {lab.category} {lab.keywords}".casefold()
        if all((int(term) == numeric if term.isdecimal() else term in search) for term in terms):
            result.append(lab)
    return tuple(result)


def is_bundled_lab(path):
    path = Path(path).resolve()
    return path.parent == EXAMPLES.resolve() and path.suffix.lower() == ".json"


def recent_paths(values, limit=8):
    """Normalize, deduplicate and ignore missing project files."""
    if isinstance(values, str):
        values = [values]
    result = []
    for value in values or []:
        if not value:
            continue
        path = Path(value).expanduser().resolve()
        if path.is_file() and not is_bundled_lab(path) and path not in result:
            result.append(path)
        if len(result) >= limit:
            break
    return result
