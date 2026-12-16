# PyNetLab v0.9 Beta 2: interactive Dijkstra algorithm explorer

Open **Teaching → Dijkstra algorithm explorer** and select an OSPF source router. The modeless explorer records an initialization frame and a frame after each settled-router iteration, including the actual outgoing-edge relaxations (previous and candidate costs, outcome and predecessor), from the same SPF function used by the routing engine. Normal OSPF forwarding does not store the extra history.

The directed graph shows outgoing costs, current/settled/tentative/unreached routers, and final or tentative predecessor edges. Use **Start**, **Previous**, **Next**, **Finish**, the step slider, or **Play** to navigate. The final OSPF route-candidate tab includes advertised network costs; connected/static route preference remains visible in the main routing table. The graph is a global snapshot of eligible OSPF routers and links, including components outside the selected root's reachable LSDB. No simulated data is sent and no policy is changed by the explorer. Changes in the project do not silently alter an existing recording: press **Recalculate from topology** to regenerate it and compare final router distances from consecutive calculations with the same root and project. Export CSV saves all node and relaxation frames plus final route candidates for the current run.

New lab 67 demonstrates multiple tentative-distance improvements and link failure. Labs 64–66 also work with the explorer. Project format 9 and existing protocol limitations retained; no new dependencies.

# PyNetLab v0.9 Beta 1: graphical security and routing configuration

Select a router or switch, then choose **Advanced configuration** in Device Properties. Routers have tabs for ordered standard/extended ACL rules, interface ACL bindings, stateful firewall, NAT/PAT, and OSPF area 0. Switches have port-security and DHCP snooping/ARP inspection tabs. Editable row tables support adding, removing and moving rules/mappings; interface and VLAN selectors use existing topology entries. The complete configuration is staged; OK validates every tab together using the existing protocol validators before applying changes, while Cancel leaves live configuration untouched. Runtime tables remain separate and affected state is invalidated only when policy changes.

Open **Teaching → Security and routing status** for a modeless monitoring window with device selector and automatically refreshed ACL hit counts, firewall sessions/counters, NAT translations, port-security addresses/violations, DHCP snooping bindings/ARP inspection counts, OSPF neighbor/database and routing tables. The dashboard uses the same simulator state as the console and preserves packet playback. The full command console remains available, including operational clear/recover/save-sticky commands; the dashboard is read-only. Graphical configuration does not introduce new protocol semantics or dependencies. Format 9 retained. The Dijkstra interactive explorer remains planned for Beta 2.

# PyNetLab v0.9 Alpha 7: OSPF and Dijkstra SPF

Single-area (area 0), converged educational link-state routing. Explicit unique router IDs, per-interface positive costs, passive interfaces, bidirectional neighbor discovery on directly connected router links and switched VLAN segments (including tagged subinterfaces), a component-scoped link-state database and Dijkstra shortest-path calculation from each router. Enabled and numbered OSPF interfaces with an active physical link advertise their IPv4 prefixes; passive ones advertise without forming adjacencies. Equal-cost paths select one deterministic next hop. Routes are regenerated when topology, interface, VLAN or OSPF settings change, on the next routing/OSPF query or forwarding operation. Longest prefix wins first; for equal prefixes connected then static then OSPF. Prefix metric = sum of outgoing router-link costs plus the advertising interface cost. Runtime derived routes are not saved; settings persist in format 9. The routing table dialog includes a read-only OSPF snapshot. No new dependencies.

Router commands: `ospf enable 1.1.1.1`, `ospf interface eth1 cost 10`, `ospf passive eth0 on|off` (configure cost first), `ospf interface eth1 remove`, `ospf disable`, `show ip ospf`, `show ip ospf neighbor`, `show ip ospf database`, `show ip ospf route`, `show ip ospf spf`, `show ip route`. The OSPF packet playback filter shows modeled neighbor/LSA/SPF events, and route decisions marked O; SPF command playback visits settled routers in order. These are computed control-plane events, not actual protocol 89 packets. No timed Hello/dead intervals, LSA flooding/aging, authentication, DR/BDR elections, multi-area operation, redistribution, ECMP, or evaluation of ACL/ARP/port-security policies on actual OSPF messages; already error-disabled switch ports are excluded from neighbor discovery. Data-plane forwarding still uses existing security and ARP processing. Labs 64–66. Interactive tentative-distance exploration is planned for a later beta.

# PyNetLab v0.9 Alpha 6: DHCP snooping and ARP inspection

Optional per-VLAN DHCP snooping and Dynamic ARP Inspection (DAI). A shared trusted-port list admits DHCP Offer/ACK and ARP on trusted ingress; untrusted DHCP server responses are discarded before MAC learning/forwarding. Observed trusted ACKs record the client MAC, offered IP, VLAN and switch port inferred from its DHCP Request; the binding is usable only with a matching active simulator lease. Static bindings cover manually addressed hosts and routers. Inspection checks both ARP requests and replies for matching IP, MAC, VLAN and ingress port. Policies persist in format 9; learned bindings and counters do not. Policy/VLAN/link changes invalidate learned bindings; renew clients afterward. Ordinary ARP cache reset preserves snooping bindings. No lease-age clock, DHCP option 82, separate DHCP/ARP trust lists, real packets, or full vendor-specific DAI. Trunks and routers carrying legitimate replies can be marked trusted deliberately; DHCP relay client-facing broadcasts are supported by the model.

Switch commands: `dhcp-snooping vlan 1 enable|disable`, `arp-inspection vlan 1 enable|disable`, `arp-trust port3 on|off`, `arp-binding 1 <IP> <MAC> <port>`, `no arp-binding 1 <IP>`, `show arp-security`, `show ip dhcp snooping binding`, `clear arp-security counters`. The ARP security playback filter exposes accepted and rejected claims. Endpoint command `arp demo-claim <claimed-IP> <recipient-IP>` injects a synthetic reply exclusively into the in-memory topology and updates the recipient cache only if delivered. Enabling inspection does not clean an already poisoned cache; use `arp -d`. Labs 62–63.

# PyNetLab v0.9 Alpha 5: NAT and PAT

Educational inside/outside translation: static outbound address mappings, dynamic pools, TCP/UDP PAT, reverse translation for tracked flows, proxy ARP for outside-subnet aliases, NAT playback and tables. Commands: `nat static eth0.10 eth1 192.168.10.10 192.168.30.100`, `nat dynamic eth0.10,eth0.20 eth1 192.168.30.100`, `nat pat eth0.10,eth0.20 eth1 192.168.30.100`, `show ip nat translations`, `clear ip nat translations`, `nat disable`. Inbound ACL sees wire headers; reverse NAT precedes firewall; outbound NAT precedes outbound ACL. Existing synchronous TCP/DNS/ICMP engines use logical endpoint identities and modeled reply rewriting; UDP inbox exposes wire headers. No unsolicited inbound static forwarding, PAT ICMP, hairpin, timeout, ICMP error translation, or real sockets. Aliases must be unused on outside subnet; avoid conflicts manually. Mapping state is runtime only, clear/reset releases pool. Labs 59–61; format 9.

# PyNetLab v0.9 Alpha 4: Switch port security

Optional access-port source MAC enforcement before switch learning and forwarding. Static secure addresses, dynamic/sticky learning up to configured maximum (1–128), same-VLAN secure MAC ownership, protect (silent drop), restrict (count/trace drop), shutdown (runtime error-disable, both directions blocked). Recover retains authorized addresses and counters; clear resets runtime state. Sticky addresses are runtime until `port-security port1 save-sticky` converts them to static configuration; save project afterward. `port-security port1 enable`, `maximum 1`, `violation restrict`, `sticky on`, `mac <MAC>`, `recover`, `clear`, `disable`, `no port-security port1 mac <MAC>`, `show port-security`. Trunks cannot use port security. No real NIC traffic, no aging or automatic recovery, no STP recalculation based on runtime security shutdown. Runtime state persists across cache reset; changing policy or VLAN resets per-port runtime state. Format 9 retained. Labs 57–58.

# PyNetLab v0.9 Alpha 3: Stateful firewall

Optional router transit firewall. Designate inside interfaces; all others are outside. Inside-to-inside passes, outside-to-outside denied, inside initiation allowed unless optional extended ACL policy denies. Outside replies require matching protocol, addresses, ports and interface pair. TCP tracks SYN/SYN-ACK/ACK, FIN exchange and RST; UDP tracks bidirectional tuples; ICMP echo tracks sequence and removes state on reply. Unsupported traffic denied across boundary. Session idle expiry uses deterministic firewall packet ticks (32 for UDP/ICMP/handshake/closing, 128 for established TCP), not wall-clock time; max 1024 sessions/router. Runtime only, clear on configuration changes/reset. Interface ACLs remain independently enforced; commit state only after successful outgoing hop. Router-local/originated traffic and same-LAN traffic outside scope. No TCP sequence-window validation beyond handshake, no generic ICMP error tracking, no NAT, no real firewall. DHCP relay originated locally bypasses firewall. Configure: firewall inside eth0.10; firewall inside eth0.20; firewall policy 100|none; firewall enable|disable; show firewall; show firewall sessions; clear firewall sessions; clear firewall counters. Format 9 retained; labs 55–56.

# PyNetLab v0.9 Alpha 2: Extended IPv4 ACLs

Numbered ACLs 100–199 match source and destination IPv4 wildcard addresses, IP/ICMP/TCP/UDP and optional TCP/UDP source/destination ports (eq, neq, gt, lt, range). Example: `access-list 100 permit tcp any host 192.168.30.2 eq 8080`; `ip access-group 100 in eth0.10`. Explicit rule ordering and implicit deny remain unchanged. IP matches all modeled IPv4 protocols. Return traffic is evaluated independently; no connection tracking yet. Legacy UDP probes without port metadata cannot match port-specific conditions. ACL denials playback filter added. Format 9 retained. Labs 51–54 use static client addresses to isolate policy from DHCP. All prior Alpha 1 scope limitations remain.

# PyNetLab v0.9 Alpha 1: Standard IPv4 ACLs

Development branch. Router source-address ACLs 1–99, ordered permit/deny, wildcard masks (including noncontiguous), implicit deny, ingress and forwarded egress checks, hit counters, IPv4 ACL playback filter and format 9 migration. No ACL by default. Use access-list 10 deny host 192.168.10.10; access-list 10 permit any; ip access-group 10 in eth0.10; show access-lists; show ip interface; no ip access-group 10 in eth0.10; no access-list 10; clear access-list counters. Physical/logical interface bindings are independent. Router-originated traffic bypasses outbound ACLs; router-local destination traffic is checked on ingress. Same-LAN switching, ARP and direct DHCP broadcast delivery bypass routed ACL checks. Routed DHCP relay/DNS/UDP/TCP use shared IPv4 path. ICMP administrative denial is modeled for ping; other commands may report forwarding failure. Counters are runtime only. Four labs 47–50. Stable v0.8 remains unchanged.

# PyNetLab v0.8

PyNetLab is a lightweight Python/PySide6 educational network simulator for undergraduate networking courses. Build topologies, configure devices, run simulated console commands and inspect recorded protocol events. No real packets are sent.

## Quick start

Install Python 3.11 or newer, then:

```sh
python -m pip install -r requirements.txt
python run.py
```

Open a project from examples/ and save a separate copy before editing. Select a device and use the console help command. Use the Teaching menu to fit the topology, inspect runtime status and export evidence.

## Features

- Ethernet switching, MAC learning, ARP, ICMP ping and traceroute.
- Connected/static IPv4 routing, longest prefix matching, VLAN access ports, 802.1Q trunks, router-on-a-stick and common-tree STP.
- DHCP client/server, relay, pools, reservations and exclusions; DNS A, CNAME and PTR with positive TTL cache.
- UDP listeners, received datagrams, closed-port ICMP and deterministic loss.
- TCP listeners, three-way handshake, refusal, graceful termination, byte-oriented reliable data, cumulative ACKs, retransmission, out-of-order buffering and flow control.
- Optional simplified TCP Reno slow start, congestion avoidance, fast retransmit/recovery and fixed-timeout recovery.
- Six topology views and seventeen packet/event filters; packet inspector, trace export, transport status, native congestion chart, window and buffer diagrams, CSV export.
- 48 example projects; project format 8 supports migration from versions 1–7.

## Transport quick start

Open examples/38_tcp_data_transfer.json. Select PC 1:

```text
tcp connect 192.168.1.2 8080
tcp send 1 "Hello, Server!"
show tcp window
```

Select Server 1: show tcp received. Configure transport from a selected host's property panel. Use Teaching > Transport status to inspect actual recorded data. Configure MSS, Reno and receive capacity before connecting. See the transport guide for experiments.

## Documentation

- [Student guide](docs/STUDENT_GUIDE.md)
- [Educator guide](docs/EDUCATOR_GUIDE.md)
- [Laboratory catalog](docs/LAB_CATALOG.md)
- [Network services guide](docs/NETWORK_SERVICES_GUIDE.md)
- [Transport guide](docs/TRANSPORT_GUIDE.md)
- [Release notes](RELEASE_NOTES.md)
- [Changelog](CHANGELOG.md)
- [Citation](CITATION.cff)

## Tests

```sh
python -m unittest discover -s test -v
```

Set QT_QPA_PLATFORM=offscreen for headless GUI tests. The accepted RC1 Hotfix 1 passed all 182 automated tests in both GitHub Actions workflows. This stable version contains the same protocol implementation.

## Model scope

Deterministic in-memory simulation with completed-command playback and snapshots. No real sockets, physical congestion queues, timed STP convergence, adaptive RTO, SACK, ECN or live TCP scheduling. Reno is a simplified single-loss teaching model. Controlled loss occurs before endpoint acceptance after modeled forwarding. Zero-window recovery requires explicit read/resume. Runtime connection/lease/cache state is not saved. Software license selection remains pending.

The v0.6 tag remains the frozen CCSC Central Plains 2027 research baseline; do not substitute v0.8 results for the baseline.

