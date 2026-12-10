# PyNetLab 0.8 Beta 1: Transport educational visualization

Select a PC/server and click Configure transport to edit listeners, loss, MSS, flow control and Reno settings. Teaching > Transport status displays runtime listeners, connections, UDP inbox, byte/window/buffer statistics and actual per-direction Reno history with a native Qt chart. Transport topology view shows listener counts and established connections. Lab 46 integrates DHCP relay, DNS, routed UDP and TCP Reno. No new dependencies; project format 8 retained. Dashboard is a snapshot, not live animation. Configure MSS and initial Reno/receive windows before establishing connections. Six new regression tests.

# PyNetLab 0.8 Alpha 5: TCP Reno congestion control

Optional per-direction Reno with byte cwnd/ssthresh, slow start, additive increase, three duplicate ACK fast retransmit, fast recovery and timeout reduction. Configure before connecting: tcp congestion reno|off; tcp cwnd N; tcp ssthresh N (MSS units); tcp drop-once N (one controlled data attempt, 0 disables). show tcp congestion; show tcp congestion-history; Teaching > Export TCP congestion history (CSV). Reno limits batches together with rwnd and explicit sender cap; window 0 means no extra cap in Reno, one MSS otherwise. Mode and initial windows captured on connection establishment; keep MSS constant during a Reno connection. Simplified batched single-loss Reno, not NewReno, no adaptive timers, no real-time scheduling; fixed 1000 ms timeout. Format 8 retained, Reno off by default. Labs 42–44 use MSS 5. 

# PyNetLab 0.8 Alpha 4: Sliding windows and flow control

Multiple outstanding TCP segments, cumulative ACKs, out-of-order buffering, receiver-advertised byte windows, peak bytes in flight, zero-window pause and explicit read/resume. Commands: tcp window N (0 = one MSS, backward-compatible default); tcp buffer N; tcp auto-read on|off; tcp read ID [bytes]; tcp resume ID; show tcp window. Set receiver capacity before connecting; handshake advertises it. Auto-read defaults on, preserving Alpha 3 behavior. Windowed batches deliver data before processing queued ACKs; deterministic timeout retransmits oldest unacknowledged segment. No congestion control, persist timer, asynchronous traffic or adaptive RTO yet. Window updates from tcp read use routed ACK; manual read frees receive capacity while received history remains visible. Format 8 retained. Labs 40–41.

# PyNetLab 0.8 Alpha 3: Reliable TCP data transfer

Stop-and-wait byte-stream transfer, MSS 1–1460 bytes (default 500), cumulative ACKs, deterministic data and ACK loss, duplicate suppression, fixed simulated 1000 ms retransmission timeout and five attempts per segment. Commands: tcp send ID "message"; tcp mss N; tcp loss N; tcp ack-loss N (0 disables); show tcp received; show tcp statistics. Loss settings apply to connection-wide attempt counters, including retries, and take effect on future sends; loss is applied after forwarding, before endpoint acceptance. ACK loss configured on ACK sender. Retry exhaustion enters educational ERROR state; use tcp abort ID. Data is UTF-8, maximum 16384 bytes per command, 1 MiB received per direction per connection. Runtime stream and counters not persisted. No multiple outstanding segments, real timers, congestion control, handshake retransmission or sequence wrap yet. Labs 38–39 use MSS 5; lab 39 drops every second data attempt. Format 8 retained. TCP reliability filter.

# PyNetLab 0.8 Alpha 2: TCP connection establishment

TCP listeners, routed SYN/SYN-ACK/ACK and RST/ACK, independent endpoint states, multiple connections, four-segment orderly close and modeled instantaneous TIME-WAIT completion. Console: tcp listen 8080; tcp connect 192.168.1.2 8080 [source-port]; show tcp connections; show tcp listeners; tcp close ID; tcp unlisten 8080; tcp abort ID (local cleanup, not wire RST); tcp clear (closed history). Fixed initial sequence numbers for demonstrations. No data transfer, handshake retransmission, real timers or half-close yet. Failed handshakes retain partial state until cleanup. Format 8 optional persisted TCP listeners; connections are runtime only. Labs 36, 37, 45. TCP and TCP states filters.

# PyNetLab 0.8 Alpha 1: Generalized UDP

Generic UDP listeners on PCs/servers, payload delivery, inbox, closed-port ICMP type 3/code 3, deterministic application-delivery loss every Nth send, persisted listener/loss configuration (format 8). Commands: udp listen 9000; udp send 192.168.1.2 9000 "Hello" [source-port]; show udp received; show udp listeners; udp close 9000; udp loss 2 (0 disables); udp clear. Generic ports 53/67/68 reserved for existing DHCP/DNS. Payload maximum 1472 UTF-8 bytes, inbox latest 100. Loss is applied after routed delivery before application receipt, not a physical link fault. No real sockets, automatic retransmission or TCP yet. Labs 33–35. Formats 1–8 supported.

# PyNetLab 0.7

**An interactive network laboratory for computer science education.**

PyNetLab is a Python/PySide6 desktop simulator for building, configuring, inspecting and troubleshooting Ethernet and IPv4 networks. All traffic is modeled in memory; no real packets, virtual machines or proprietary router images are required.

This stable release adds DHCP and DNS network services to stable v0.6. The v0.6 tag remains the frozen CCSC Central Plains 2027 research baseline.

## Features

- PCs, switches, routers and servers; explicit physical interfaces.
- Ethernet switching, ARP, ICMP, static/default routes, TTL, traceroute.
- VLANs, 802.1Q trunks, router-on-a-stick, simplified common spanning tree.
- DHCP pools, exclusions, reservations, runtime leases, DORA, release/renew and per-interface relay.
- DNS A, CNAME and PTR records, routed UDP queries/replies, positive TTL cache, hostname diagnostics.
- Graphical pool, record and relay editors; runtime lease/cache/relay tables.
- Five topology views, eleven playback filters, packet inspection, trace and network summary export.
- 34 classroom examples, including deliberate faults. Project formats 1–7 can be opened; saves use format 7.

## Installation

Python 3.10+ and PySide6 6.6 or later (below 7). From the extracted project directory:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py
```

## Quick start

Open examples/32_campus_network_services.json. Choose Services view, select PC 1 in the console and run:

```text
ipconfig /renew
ipconfig /all
nslookup web.campus.test
ping web.campus.test
tracert web.campus.test
```

Repeat on PC 2. Expected addresses: 192.168.10.100 and 192.168.20.100; DNS server 192.168.30.2. Open Teaching > Network service status. Use DHCP and DNS playback filters; export a trace before running another command.

## Console reference

| Device | Commands |
|---|---|
| PC/server | help, ping IP/hostname, tracert IP/hostname, ipconfig, ipconfig /all, arp -a, arp -d, route print |
| PC | address-mode dhcp, ipconfig /renew, ipconfig /release, address-mode static |
| PC/server | dns-server IP, nslookup name/IP [server-IP], ipconfig /displaydns, ipconfig /flushdns, udp-probe IP source-port destination-port |
| Server | service dhcp enable, service dns enable, show dhcp pools, show dhcp leases, show dhcp reservations, show dns records |
| Server | dhcp-pool NAME CIDR START END GATEWAY DNS SECONDS; dhcp-reserve NAME MAC IP; dhcp-exclude NAME START END |
| Server | dns-record NAME A/CNAME/PTR VALUE [TTL]; no dns-record NAME TYPE |
| Router | show ip route, show interfaces, ip route CIDR NEXT-HOP INTERFACE [METRIC], show dhcp relay, ip helper-address INTERFACE IP, no ip helper-address INTERFACE |
| Switch | show vlan brief, show interfaces trunk, show mac address-table, show spanning-tree |

Use help on the selected device for command details. The graphical editors support the same service configuration.

## Classroom resources

- [Network services teaching guide](docs/NETWORK_SERVICES_GUIDE.md)
- [Laboratory catalog](docs/LAB_CATALOG.md)
- [Student guide](docs/STUDENT_GUIDE.md) and [educator guide](docs/EDUCATOR_GUIDE.md) (core networking foundations)
- [Release notes](RELEASE_NOTES.md), [changelog](CHANGELOG.md), [citation](CITATION.cff)

## Testing

```powershell
$env:QT_QPA_PLATFORM = "offscreen"
python -m unittest discover -s test -v
```

## Limitations

Educational simulation, not a full protocol implementation or packet capture. Playback replays completed commands. STP convergence is instantaneous. DHCP renew repeats broadcast DORA, lease duration is metadata, one helper per interface, no relay chaining or Option 82. DNS supports one value per name/type, local authoritative records, positive cache and no external recursion, TCP fallback or DNSSEC. Leases and dynamically assigned addresses and DNS caches are not persisted. Runtime tables are refreshable snapshots. UDP probes do not validate an application listener. No new dependencies in v0.7.

A formal open-source license has not yet been selected.
