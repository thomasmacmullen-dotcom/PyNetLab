# Changelog

## 1.0.0 (2026-12-20)

- Promoted accepted RC1 to the stable source release with MIT licensing, versioned citation metadata and final instructional documentation.
- Retains 76 labs, 14 workbook exercises, project format 11 and the feature-frozen simulator.
- All 372 automated tests passed on RC1 and the maintainer passed manual acceptance. Stable source and native evaluation builds rerun the full suite. Native artifacts remain for evaluation pending separate redistribution review.

## 1.0 RC1 (development)

- Feature freeze: 76 laboratories, 14 student exercises and project format 11 retained.
- MIT license for original PyNetLab code and documentation, citation metadata and release acceptance checklist.
- Native bundles include a file inventory, dependency notice inventory, source references and SHA-256 checksums. Public stable binary redistribution remains a separate review gate.

## 1.0 Beta 2 (development)

- 14 guided student exercises, instructor companion, 76-lab curriculum map and classroom deployment checklist.
- Modeless student workbook and keyboard guide, keyboard device/link selection and connection, console focus action, accessible control names and textual link status.
- Expanded distribution smoke checks; existing format 11, protocol behavior and 76 examples retained.
- Real classroom and assistive technology validation remain pending. Source license selection deferred to RC1.

## 1.0 Beta 1 (development)

Native onedir packaging for Windows, Linux and macOS, platform build matrix, per-build checksums and frozen GUI smoke tests, branded icon, Help/About and bundled guides. Source license selection deferred to RC1; no stable distribution or protocol/format changes.

## 1.0 Alpha 4 (development)

Visualization and diagnostics: seven-layer OSI field inspector, decimal/hex/binary encodings of recorded fields, combined event search and protocol filters, event seek/previous, labeled playback markers, diagnostic counters and filtered CSV export, IPv4/IPv6 subnet calculator. Records events even when automatic playback is off. No actual packet capture, new protocols, dependencies, labs or file-format changes.

## 1.0 Alpha 3 (development)

Classroom activity framework: embedded instructions, eleven declarative configuration and reachability check types, weighted feedback, staged instructor authoring, student view, local text reports, and three troubleshooting activities. Format 11 migrates 1–10. Checks isolate runtime; modes and reports are not secure assessment controls.

## 1.0 Alpha 2 (development)

IPv6 fundamentals: static interface addresses, MAC-derived link-local addresses, Neighbor Discovery, ICMPv6 echo, connected and static IPv6 routes with global or scoped link-local next hops, IPv6 view and playback filters, graphical configuration, and four labs. Format 10 migrates 1–9. IPv4 policies and services remain IPv4-only. No real network traffic or SLAAC, RA, DHCPv6, OSPFv3, IPv6 transport or timed NDP state machine.

## 1.0 Alpha 1 Update 1 (development)

Bounded whole-topology undo/redo, drag grouping, save-point tracking, Save/Discard/Cancel prompts, local recovery snapshots and distinct device symbols. History and recovery cover persisted configuration only; runtime is reset on history restoration. No protocol or project-format changes.

## 1.0 Alpha 1 (development)

Adds an optional startup welcome screen, searchable categorized browser for all 69 labs, recent project history, protected working copies of bundled examples and confirmation before replacing a populated topology. First user-experience milestone; no engine, dependencies or project format changes.

## 0.9.0 (stable, 2026-12-15)

Network Security and Dynamic Routing. Promotes accepted RC1 with stable version and release metadata only. Adds ACLs, stateful firewall, port security, NAT/PAT, DHCP snooping, Dynamic ARP Inspection, single-area OSPF and interactive Dijkstra explorer since v0.8. Includes 69 labs and 307 automated test methods.

## 0.9 RC 1 (release candidate)

Feature freeze after Beta 2. Release-focused round-trip, compatibility and cross-protocol regression coverage; consolidated documentation, lab index, release notes and citation metadata. No intentional protocol, dependency or format changes.

## 0.9 Beta 2 (development)

Interactive modeless Dijkstra explorer using recorded iterations of the real OSPF SPF function, directed graph, tentative/settled/predecessor table, relaxation details, step/play navigation, comparison and CSV export. One new lab, eleven engine and three GUI regression tests. Normal forwarding does not retain trace history; format 9 retained.

## 0.9 Beta 1 (development)

Staged graphical router and switch advanced configuration (ACLs, firewall, NAT/PAT, port security, DHCP snooping/ARP inspection and OSPF); modeless auto-refreshing security and routing dashboard, atomic shared validation, targeted runtime invalidation, eleven engine and four GUI regression tests. No new dependencies or project format changes.

## 0.9 Alpha 7 (development)

Hotfix: derive window titles and application metadata from the package version at startup and on project open/save/new; add version-format and GUI title regressions.

Single-area OSPF topology-based neighbors and link-state database, Dijkstra SPF, configurable costs/passive interfaces, automatic route reconvergence, OSPF route table and playback, three labs and seventeen regression tests (sixteen engine, one GUI). Format 9 retained.

## 0.9 Alpha 6 (development)

VLAN-scoped DHCP snooping and Dynamic ARP Inspection, trusted ports, lease-backed and static bindings, simulated ARP claim comparison, counters, playback filter, two labs and twelve regression tests. Format 9 retained.

## 0.9 Alpha 5 (development)

Educational NAT/PAT, tracked reverse translation, proxy ARP, runtime table and filter, three labs and ten tests.

## 0.9 Alpha 4 (development)

Access-port MAC security, static/dynamic/sticky learning, protect/restrict/shutdown, manual recovery and sticky save, security playback, two labs and twelve regression tests.

## 0.9 Alpha 3 (development)

Stateful transit firewall, inside/outside policy, TCP handshake and close tracking, UDP tuple and ICMP echo tracking, runtime expiry/counters, playback filter, two labs and fourteen tests. Format 9 retained.

## 0.9 Alpha 2 (development)

Extended IPv4 ACLs 100–199, protocol/address/port matching, five port operators, protocol and port trace details, ACL denials filter, four labs and fourteen regression tests. Format 9 retained.

## 0.9 Alpha 1 (development)

Standard IPv4 ACLs, wildcard rules, ordered matching, implicit deny, router ingress/forwarded egress enforcement, runtime counters, console, playback filter, format 9 migration and four labs.

## 0.8.0 (2026-12-10)

Stable transport layer release prepared from accepted RC1 Hotfix 1: UDP, TCP connections, reliable delivery, sliding windows, flow control, optional simplified Reno, transport editor and dashboard, native congestion charts and buffer diagrams, 48 labs, six topology views, 17 playback filters, format 8 and 182 tests. Both accepted candidate workflows passed; v0.6 research baseline preserved.

## 0.8 RC1 Hotfix 1 (development)

Preserve selected TCP connection and endpoint direction during dashboard refresh using explicit stable keys rather than Qt tuple lookup. Retain zero-window regression and add repeated-refresh, multiple-connection and removed-selection coverage.

## 0.8 RC1 (development)

Feature freeze; proportional sender/receiver diagrams, stale selection handling, reject mid-connection Reno MSS changes, preserve read outcome on failed window update, six additional regression tests and consolidated release documentation.

## 0.8 Beta 1 (development)

Staged transport configuration, runtime dashboard, native congestion history chart, Transport view, campus lab and six regression tests.

## 0.8 Alpha 5 (development)

Optional Reno congestion control, fast retransmit/recovery, slow start and congestion avoidance, timeout response, CSV history export, three labs and eight tests.

## 0.8 Alpha 4 (development)

Sliding byte windows, receiver flow control, out-of-order buffering, zero-window pause and explicit window update/resume, two labs and six tests.

## 0.8 Alpha 3 (development)

Reliable stop-and-wait TCP transfer, byte sequence numbers, MSS, cumulative acknowledgments, deterministic data/ACK loss, simulated retransmission timeout, duplicate suppression, statistics and two labs; ten new tests.

## 0.8 Alpha 2 (development)

TCP segment metadata, routed connection establishment/refusal/termination, endpoint states, listener persistence, playback inspector, three labs and ten regression tests.

## 0.8 Alpha 1 (development)

Generic UDP application transport, listeners, inboxes, closed-port ICMP, deterministic delivery loss, format 8 migration, three labs and eight tests.

## 0.7.0 (2026-12-08)

Stable network services release. DHCP and DNS, graphical service configuration, five topology views, eleven event filters, 34 laboratory projects, and 126 regression test methods. Both RC1 workflows passed. Project format 7; formats 1–7 supported. The v0.6 research baseline is preserved.

## 0.7 RC1 (release candidate)

Consolidated documentation and citation metadata, clarified playback legend and MAC reservation entry format, expanded compatibility fixtures, and added GUI regression coverage for reservations/exclusions, Cancel and integrated DHCP/DNS playback. No new protocols.

## 0.7 Beta 1 (development)

Graphical DHCP pool and DNS record management, helper editor, runtime status tables, Services view, playback color improvements, classroom guide and GUI regression tests.

## 0.7 Alpha 4 (development)

DNS A/CNAME/PTR records, modeled UDP queries and responses, positive TTL cache, hostname diagnostics, DNS filter, record editor, four labs, regression tests. No external DNS access.

## 0.7 Alpha 3 (development)

DHCP relay per router interface, giaddr scope selection, routed requests/replies, routed release, helper commands and persistence, trace metadata, two new labs and tests. DNS deferred.

## 0.7 Alpha 2 (development)

DHCP server/client, validated pools, exclusions, MAC reservations, synchronous DORA via existing L2 forwarding, deterministic offer selection, runtime leases, release/renew, DHCP filter, six labs and regression coverage. No relay or lease clock yet.

## 0.7 Alpha 1 (development)

Server endpoint, persisted service flags and client settings, minimal UDP model, routed one-way probe, inspector/filter/export support and format 7. DHCP/DNS protocol handlers deferred.

## 0.6.0 (December 5, 2026)

Stable release: VLAN isolation, 802.1Q trunks, router-on-a-stick, common spanning tree, four teaching views, eight playback filters, text exports, 22 classroom labs, educator and student guides, citation metadata, and 85 regression test methods. Project format 6; no additional runtime dependencies. RC1 automated validation passed.

## 0.6 RC1 (release candidate)

Consolidated current documentation and release notes; updated version and citation metadata; added contributor conduct and issue templates; polished playback legend and empty-filter handling; extended offscreen GUI and project migration regression coverage. No new networking protocols or project format changes.

## 0.6 Beta 1 (development)

Educational topology views, labels, legend, teaching menu, text exports, playback filters, persistent router console context and preserved convergence summaries.


## 0.6 Alpha 4 (development)

Common spanning tree, bridge priorities and port costs, deterministic root/designated/alternate roles, instantaneous reconvergence, MAC invalidation, blocked-link styling, BPDU summaries, GUI and console, format 6, four examples and nine tests.


## 0.6 Alpha 3 (development)

Router-on-a-stick, logical VLAN interfaces, parent state propagation, per-subinterface ARP and routes, tagged/native ingress and egress, staged GUI and console, format 5 migration, ten tests and three labs.


## 0.6 Alpha 2 (development)

Modeled 802.1Q tags, access/trunk ingress and egress, native VLANs, allowed lists, mismatch warnings, staged trunk editor and commands, format 4 migration, inspector fields and three labs. Fix boolean VLAN ID validation before dictionary insertion.


## 0.6 Alpha 1 (development)

Access VLANs, per-VLAN MAC tables and flooding, switch configuration editor and console, switch-local VLAN playback inspection, format 3 migration and classroom examples.


## 0.5.0 (2026-12-04)

Stable IPv4 routing and internetworking milestone. Explicit interfaces, static/default routes, longest-prefix matching, multi-router forwarding, router console, TTL-aware diagnostics, ICMP error inspection and ten example projects. RC1 passed both automated workflows.


## 0.5 RC1 (release candidate)

Feature freeze; consolidated documentation and command reference, draft release notes, updated obsolete negative-connectivity assertions, removed unreachable duplicate console handler, and updated version labels. Stable publication pending validation.


## 0.5 Beta 1 (development)

TTL-limited probes, router-originated pings, router interface destinations, ICMP error forwarding, traceroute, workstation route print, inspector error fields and ten example projects.


## 0.5 Alpha 3 (development)

Static and default routes, persistent routing tables, longest prefix matching, metric tie-breaking, route editor, router console and multi-router regression tests.


## 0.5 Alpha 2 (development)

Connected IPv4 routes, gateway ARP, per-interface router ARP caches, TTL decrement, routed ping and playback events. Static routes and ICMP error packets are deferred.


## 0.5 Alpha 1 (development)

Interface models, explicit cable endpoints, port selection, interface editor, project format 2 and migration. Routing deferred to Alpha 2.


## 0.4 (development)

Structured frame events, visual playback, protocol colors, timeline, packet inspection and event regression tests. Playback is a replay of a completed simulation, not a real-time protocol engine.


## 0.3

Frame-driven Ethernet forwarding, logical cable ports, link state, topology deletion, MAC-table inspection, cache reset, regression tests and CI. Router forwarding and STP remain out of scope.

