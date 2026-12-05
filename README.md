# PyNetLab 0.6 Beta 1

See the [educator guide](docs/EDUCATOR_GUIDE.md), [student guide](docs/STUDENT_GUIDE.md) and [22-lab catalog](docs/LAB_CATALOG.md).

Choose Physical, VLAN, STP or IP in the View selector. Teaching menu provides Fit topology, Network summary and Export last trace. Playback filters only change the displayed event sequence. Project format remains 6. No new protocols.

# PyNetLab 0.6 Alpha 4: Common spanning tree

STP is enabled by default. Point-to-point switch links form a converged common tree across all VLANs. Root election uses priority then bridge MAC; root path cost uses local ingress port costs (default 19); designated and alternate roles are deterministic. Blocked links are amber dashed, failed links red dashed. Configure spanning tree or use `spanning-tree priority 4096`, `spanning-tree port24 cost 19`, `spanning-tree enable|disable`, `show spanning-tree [root|detail]`. Mixed STP-enabled/disabled components are conservatively unmanaged; cyclic unmanaged components reject traffic. Topology changes invalidate MAC tables. BPDU summaries are modeled, not actual timed exchanges. No RSTP, PVST, timers, parallel links or shared LAN segments. Format 6 migrates formats 1–5 with STP enabled. Four new labs demonstrate redundancy, root election, failover and routed campus VLANs.

# PyNetLab 0.6 Alpha 3: Router-on-a-stick

Configure subinterfaces on a router using Configure subinterfaces or `subinterface eth0 10 192.168.10.1 255.255.255.0`. This unnumbers the physical parent; cables attach only to physical ports. Each logical port has its own modeled MAC and ARP table. Optional `native` uses untagged traffic; tagged frames are delivered only to matching enabled subinterfaces. The parent state controls logical interfaces. Connected and static routes use logical ports. Configure switch trunks and PC gateways to match. Console also supports `interface eth0.10`, `encapsulation dot1q 10 [native]`, `ip address <IP> <mask>`, `exit`, `no interface eth0.10`. Encapsulation is staged until the ip address command. Format 5 migrates formats 1–4. STP is deferred.

# PyNetLab 0.6 Alpha 2: 802.1Q trunks

Switch trunk ports transport multiple VLANs on one link. Non-native VLANs are tagged; native VLAN frames are untagged and classified by the receiving port. Tagged ingress on access ports and ordinary PC/router endpoints is rejected. Defined VLANs must also be allowed on trunks. Allowed lists accept comma-separated IDs, ranges and `all` (all locally defined VLANs). Native VLAN mismatches are reported and can bridge different VLAN numbers. Trunks are manually configured; no DTP, router subinterfaces or STP. Format 4 preserves trunk settings; formats 1–3 migrate. Use Configure VLANs, Apply selected port settings, then OK, or the switch console:

```
switchport port24 mode trunk
switchport port24 trunk allowed vlan 10,20
switchport port24 trunk native vlan 1
show interfaces trunk
```

# PyNetLab 0.6 Alpha 1: Access VLANs

Development build: create VLANs and assign switch ports using Configure VLANs or the switch console. Each switch learns MAC addresses per VLAN; flooding is confined to ingress VLAN. Switch-to-switch access links carry untagged frames, classified locally at both endpoints (mismatched access VLANs can bridge different VLAN numbers). No trunks, 802.1Q tags or STP yet. Physical switch cycles remain rejected. Format 3 persists VLAN configuration; v1/v2 migrate to default VLAN 1. Keep backups for v0.5. Save new projects separately.

Commands: `show vlan brief`, `show mac address-table`, `show interfaces switchport`, `show running-config`, `vlan 10 Faculty`, `no vlan 10`, `switchport port1 access vlan 10`. Reassign ports before deleting a VLAN. Configuration changes through GUI or console reset learned tables.

# PyNetLab 0.5

PyNetLab is an educational Python/PySide6 desktop application for constructing, configuring and troubleshooting virtual Ethernet and IPv4 networks. Designed for undergraduate networking courses, it provides an accessible alternative to more complex network simulators. **All traffic is simulated in memory; no real packets are transmitted.**

## Features

- Drag-and-drop PCs, switches and routers; explicit cable-to-interface connections.
- One workstation interface, 24 switch ports and four router interfaces by default.
- Configurable IPv4 addresses, masks, gateways and interface states.
- Ethernet MAC learning, flooding, filtering, ARP and ICMP echo.
- Connected, static and default routes; longest-prefix matching and static route metrics.
- Multi-router forwarding, Ethernet re-encapsulation and TTL decrement.
- PC and router ping, TTL-limited traceroute, simulated ICMP errors.
- Recorded packet playback, timeline, inspection, stepping and speed control.
- Ten example projects for demonstrations and troubleshooting.
- JSON project persistence and migration from format 1 to format 2.

## Installation

Python 3.10+ and PySide6 6.6 or later (below 7) are required. Windows PowerShell, from the extracted repository folder:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py
```

On Linux or macOS, use `python3 -m venv .venv` and `.venv/bin/python` in place of the Windows executable. Windows is the primary manual testing platform.

## Quick start

Open **File > Open**, then choose `examples/04_static_routing.json`. Select PC 1 in the simulation console and enter:

```text
ping 192.168.2.10
tracert 192.168.2.10
ping 192.168.2.10 -i 1
route print
```

Expected: ping succeeds with reply TTL 126, traceroute identifies both routers and the destination, the TTL 1 probe expires at Router 1, and route print lists the PC's local network and gateway.

Enable Visual playback and press Play or Step after a command. The timeline and inspector show Ethernet addresses, IPv4 endpoints, TTL, ICMP type/code and quoted error-packet summaries.

## Configuring a network

Add devices from the palette, drag them into position, and choose Connect devices. Select each endpoint, then choose an available port or automatic allocation. Select a PC to edit its IPv4 properties. Select a router and use Configure interfaces to set per-port addresses, and Configure routes to manage static routes.

For a two-router network, configure Router 1 eth0 as 192.168.1.1/24 and eth1 as 10.0.0.1/30; Router 2 eth0 as 192.168.2.1/24 and eth1 as 10.0.0.2/30. Set PC gateways to their respective local router addresses. Configure the forward route on Router 1 and the return route on Router 2:

```text
ip route 192.168.2.0/24 10.0.0.2 eth1
ip route 192.168.1.0/24 10.0.0.1 eth1
```

Use the first command on Router 1, the second on Router 2. Connected routes are generated automatically. Longer prefixes win; connected routes win equal-prefix ties, then lower static metrics and deterministic interface/next-hop ordering. A next hop must be on-link. A default route is 0.0.0.0/0.

## Command reference

| Command | Device | Purpose |
|---|---|---|
| `ping <IP> [-i TTL]` | PC/router | Four echo probes; initial TTL 1–255, default 128 |
| `tracert <IP> [-h hops]` | PC/router | One TTL-limited probe per hop, maximum 30 |
| `traceroute <IP> [-h hops]` | PC/router | Alias for tracert |
| `ipconfig` | PC | IPv4 configuration |
| `arp -a` | PC | ARP cache |
| `arp -d` | PC | Clear local ARP cache |
| `route print` | PC | Connected and default routes |
| `show ip route` | Router | Active and inactive configured routes |
| `show ip interface brief` | Router | Interface addresses and state |
| `show interfaces` | Router | Interface details |
| `show arp` | Router | Per-interface ARP entries |
| `show running-config` | Router | Interface and static route configuration |
| `ip route <CIDR> <next-hop> <interface> [metric]` | Router | Add static route |
| `no ip route <CIDR> <next-hop> <interface>` | Router | Remove static route |
| `reset` | PC/router | Clear learned simulation tables |
| `help` | PC/router | Supported commands |

Select a switch and click MAC table to inspect learned MAC addresses. Select a cable and click Toggle link to simulate failure.

## Example projects

See [examples/README.md](examples/README.md). Examples 07, 08 and 09 are intentionally broken. Use a small TTL on the routing loop to keep playback short.

## Compatibility and limitations

- Format 1 files migrate on opening; format 2 includes interface endpoints and static routes. Save under a new name to retain a copy usable in 0.4.
- Playback is recorded after a completed command; learned tables reflect the final state, not the currently replayed event.
- Packets are simplified models, not wire-format bytes; no real timings, checksums or packet captures.
- Same-subnet default-TTL PC pings retain the legacy LAN path. ICMP errors are modeled for routed diagnostic probes, with no recursive errors or full RFC behavior.
- Traceroute displays one probe per hop, no measured RTT.
- No VLANs, STP, dynamic routing, ECMP, IPv6, NAT, DHCP, DNS, TCP/UDP applications or real network access.
- Cyclic Layer 2 domains are rejected. New cables cannot connect the same pair of devices twice.

## Architecture

`models.py` holds topology data; `networking.py` handles Ethernet/ARP and LAN traffic; `routing.py` handles IPv4 forwarding and diagnostics; `commands.py` interprets console commands; `main_window.py`, `graphics.py`, `router_config.py` and `playback.py` provide the Qt interface; `storage.py` manages JSON.

## Testing

```powershell
python -m unittest discover -s test -v
```

Install requirements before running the full suite. GitHub Actions runs Python 3.11 with Qt offscreen. See the GitHub Actions workflow for automated test results.

See [CHANGELOG.md](CHANGELOG.md) and [RELEASE_NOTES.md](RELEASE_NOTES.md).
