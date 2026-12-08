# PyNetLab 0.7 Beta 1: Network service teaching tools

Feature consolidation: graphical DHCP pool and DNS record editors, exclusion/reservation fields, router helper dialog, Teaching > Network service status (lease, cache and relay tables), Services topology view, DHCP/DNS playback colors. Console commands remain supported. Staged configuration commits only on OK. Status tables are snapshots refreshed on demand. No new protocols or dependencies; format 7 unchanged. See docs/NETWORK_SERVICES_GUIDE.md.

# PyNetLab 0.7 Alpha 4: DNS services

Enable DNS on a server, configure A/CNAME/PTR records in Configure network services or `dns-record web.campus.test A 192.168.30.2 300`. Set endpoint DNS server with `dns-server 192.168.30.2` or obtain via DHCP. `nslookup <name|IP> [server-IP]` queries the server directly (bypasses cache); `ping <hostname>` and `tracert <hostname>` resolve with a positive TTL cache; `ipconfig /displaydns`, `ipconfig /flushdns`, `show dns records`, `no dns-record <name> <type>`. Queries and responses use routed UDP port 53 and ephemeral ports; DNS filter and trace inspector show question, answers, status and transaction. Local server lookup is in-process. No recursive resolution, external DNS, TCP fallback, negative caching or multiple values per record type. Runtime cache expires via monotonic clock and is not saved; simulation reset clears cache. Format 7 unchanged. Labs 29–32.

# PyNetLab 0.7 Alpha 3: DHCP relay

Router console: `ip helper-address eth0 192.168.30.2` or `ip helper-address eth0.10 192.168.30.2`; `no ip helper-address eth0.10`; `show dhcp relay`. One helper per interface; format 7 persists settings. Relay accepts local broadcasts on actual ingress interfaces and routes UDP 67→67 messages to a server, selects a pool using giaddr, routes replies back to giaddr and broadcasts on the originating segment. Both routes and VLAN forwarding must work. DHCP release uses routed unicast. No multi-relay chaining, timers or Option 82. Examples 27–28 demonstrate physical and logical relay interfaces.

# PyNetLab 0.7 Alpha 2: DHCP server and client

Set PC address mode to DHCP in Configure network services or `address-mode dhcp`, then `ipconfig /renew`. Configure server pools using the JSON editor (Insert example pool) or `dhcp-pool LAN 192.168.1.0/24 192.168.1.100 192.168.1.199 192.168.1.1 192.168.1.2 86400`, then `service dhcp enable`. `dhcp-reserve LAN <MAC> <IP>`, `dhcp-exclude LAN <start> <end>`, `show dhcp pools`, `show dhcp leases`, `show dhcp reservations`, `ipconfig /release`, `ipconfig /all`. DORA uses modeled Ethernet broadcasts and UDP 67/68. Offers selected by server name then ID. Lease duration is metadata; no wall-clock expiry, unicast renewal, relay, or DNS resolution. Leases and assigned addresses are not saved. Format 7 remains compatible. Six new labs 21–26.

# PyNetLab 0.7 Alpha 1: Server architecture

Development build. Add a Server from the palette, configure static IPv4, and select Configure network services to persist DHCP/DNS enable flags and DNS server address. Flags are configuration only; no DHCP or DNS handlers yet. `udp-probe <IP> <source-port> <destination-port>` delivers a one-way modeled datagram across the existing network; it does not check listening services or produce a response. UDP playback filter and inspector show ports. Format 7 migrates formats 1–6. Stable v0.6 remains tagged for research reproducibility.

# PyNetLab 0.6

**An interactive network laboratory for computer science education.**

PyNetLab is a Python/PySide6 desktop simulator designed for undergraduate computer networking courses. Build, configure, inspect and troubleshoot Ethernet and IPv4 networks without virtual machines, proprietary router images or real network traffic. All packets are simulated in memory.

Version 0.6 is the stable release for network segmentation and spanning tree.

## Features

- Drag-and-drop PCs, switches and routers; explicit physical cable endpoints.
- IPv4 addresses, subnet masks, default gateways and interface states.
- Ethernet learning, flooding, filtering, ARP and ICMP echo.
- Connected, static and default routes, longest-prefix matching, TTL and traceroute.
- VLAN databases, access ports, per-VLAN MAC tables and broadcast isolation.
- Modeled IEEE 802.1Q trunking, allowed lists, native VLANs and mismatch warnings.
- Router-on-a-stick with logical interfaces, independent ARP tables and static route integration.
- Common spanning tree, root elections, path costs, port roles and instantaneous reconvergence.
- Four topology views (Physical, VLAN, STP, IP), labels and tooltips.
- Recorded packet playback, eight event filters, detailed inspector and trace export.
- Network configuration summaries and 22 example labs, including deliberate troubleshooting faults.

## Installation

Python 3.10+ and PySide6 6.6 or later (below 7) are required. In Windows PowerShell, from the extracted project folder:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py
```

On Linux/macOS use `python3 -m venv .venv` and `.venv/bin/python` instead. Windows is the primary manual testing platform.

## Quick start

Open File > Open and choose `examples/20_segmented_campus.json`. Choose Teaching > Fit topology, select VLAN or STP view, and select PC 1 in the console.

```text
ping 192.168.20.10
tracert 192.168.20.10
```

Expected: successful ping with reply TTL 127 and a trace through Router 1. Inspect the recorded events using Step or Play and choose the 802.1Q or IPv4 routing filter. Select a forwarding switch link and use Toggle link to observe reconvergence. Export evidence using Teaching > Export last trace.

## Configure a topology

Use the device palette, drag devices into position, and select Connect devices to attach available physical ports. Select a PC to set its address and gateway; select a router to configure interfaces, routes and subinterfaces; select a switch to configure VLANs and spanning tree. Apply staged port settings in the VLAN dialog before selecting another port, then choose OK.

For router-on-a-stick, configure VLANs and a trunk on the switch, then configure router logical interfaces. Adding a subinterface clears its parent's IPv4 address; physical cables cannot attach to logical interfaces. Remove static routes referencing a parent or subinterface before converting or deleting it.

## Console reference

| Device | Commands |
|---|---|
| PC | `ipconfig`, `arp -a`, `arp -d`, `route print` |
| PC/router | `ping <IP> [-i TTL]`, `tracert <IP> [-h hops]`, `traceroute <IP> [-h hops]` |
| Router | `show ip route`, `show ip interface brief`, `show interfaces`, `show arp`, `show running-config` |
| Router | `ip route <CIDR> <next-hop> <interface> [metric]`, `no ip route <CIDR> <next-hop> <interface>` |
| Router | `subinterface <parent> <VLAN> <IP> <mask> [native]`, `no interface <parent.VLAN>` |
| Router | `interface eth0.10`, `encapsulation dot1q 10 [native]`, `ip address <IP> <mask>`, `exit` |
| Switch | `show vlan brief`, `show mac address-table`, `show interfaces switchport`, `show interfaces trunk`, `show running-config` |
| Switch | `vlan <id> <name>`, `no vlan <id>`, `switchport <port> access vlan <id>` |
| Switch | `switchport <port> mode access\|trunk`, `switchport <port> trunk allowed vlan <list\|all>`, `switchport <port> trunk native vlan <id>` |
| Switch | `show spanning-tree [root\|detail]`, `spanning-tree priority <priority>`, `spanning-tree <port> cost <cost>`, `spanning-tree enable\|disable` |
| All | `help`, `reset` (clear learned tables) |

The command syntax is educational and Cisco-inspired, not a complete IOS implementation. Traceroute uses one probe per hop; ping TTL defaults to 128. Static next hops must be on-link.

## Classroom resources

- [Educator guide](docs/EDUCATOR_GUIDE.md)
- [Student guide](docs/STUDENT_GUIDE.md)
- [Complete lab catalog](docs/LAB_CATALOG.md)
- [Example projects](examples/README.md)

All 22 examples can be opened directly. Examples 07, 08, 09, 15 and 16b intentionally contain faults. Use the lab catalog for actual destinations, tasks and expected results. The Teaching menu exports the full last command trace regardless of the current playback filter.

## Compatibility and modeling limitations

Project format 6 migrates formats 1–5. Older files default to VLAN 1 and enabled STP where applicable. Back up files before saving in the new format; older versions cannot reliably read new configurations.

- VLAN tags are modeled, with PCP/DEI fixed at zero. Trunks are configured manually; no DTP.
- Logical router interfaces have independent simulated MAC addresses.
- Common STP applies to all VLANs; convergence is immediate, not timer-driven. BPDU summaries are not wire packets. Mixed STP-disabled components are conservatively unmanaged and unsafe cycles reject traffic.
- One physical cable per device pair. No RSTP, PVST, link aggregation or shared LAN segments.
- Packets are simplified; no real timings, wire checksums or PCAP. Replay does not rewind learned tables.
- No dynamic routing, ECMP, IPv6, NAT, DHCP, DNS, TCP/UDP applications or real network access.
- No automatic assessment or LMS integration yet.

## Architecture

`models.py` defines topology and persistence; `networking.py` implements Ethernet/ARP; `routing.py` implements IPv4 and diagnostics; `vlans.py`, `subinterfaces.py` and `stp.py` handle logical connectivity; `education.py` describes teaching views and reports; `commands.py` interprets simulated commands. Qt GUI code lives in `main_window.py`, `graphics.py`, configuration dialogs and `playback.py`.

## Testing

```powershell
python -m unittest discover -s test -v
```

GitHub Actions runs the suite with Python 3.11 and Qt offscreen. Install dependencies before testing. See the Actions tab for actual results by commit.

## Citation and contributions

See [CITATION.cff](CITATION.cff), [CONTRIBUTING.md](CONTRIBUTING.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md), [CHANGELOG.md](CHANGELOG.md) and [RELEASE_NOTES.md](RELEASE_NOTES.md).

A formal software license remains pending maintainer approval. Public repository visibility does not itself grant a general license for reuse or redistribution.
