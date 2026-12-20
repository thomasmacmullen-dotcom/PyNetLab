# PyNetLab Instructor Workbook
## Teaching notes and expected observations | 1.0 Beta 2

Thomas MacMullen

This companion guide supports the Student Workbook. It is a public instructor resource, not a hidden answer key. Assign selected exercises, vary parameters, and evaluate students' reasoning and evidence. Times are suggested for undergraduate networking courses; no formal course or accreditation alignment is claimed.

## Before class

- Complete the [classroom deployment checklist](CLASSROOM_DEPLOYMENT.md) and test the exact build on a representative student machine.
- Use fresh starter labs for demonstrations; prior console state changes the observed sequence.
- Freeze the lab/version for each assignment. Require a saved project and separately exported runtime evidence, not just screenshots or a completion score.
- Accept text traces, tables and verbal/written descriptions as alternatives to image-only evidence.
- Use the model limitations in the protocol guides to frame discussions. This software is not a replacement for packet capture, hardware laboratories or production router configuration.

## Answer and facilitation notes

### 1. Ethernet, ARP and switching
- Lab 02: PC 1 sends a broadcast ARP request for 192.168.1.11 (destination MAC ff:ff:ff:ff:ff:ff); PC 2 responds with its MAC. Switch learns source MAC/port associations as frames arrive, then forwards known unicasts. Compare the second ping: a valid cache removes the need for initial ARP. MAC entries are learned independently from ARP mappings.
- Lab 09: the disabled physical cable prevents delivery. Toggle it back on and repeat. A link can be disabled while host addressing is correct.
- Look for reasoning that distinguishes ARP cache (IP to MAC) from MAC forwarding table (MAC to port).

### 2. IPv4 addressing and subnetting
- 192.168.1.70/26: mask 255.255.255.192; network .64; broadcast .127; usable .65–.126; 64 total, 62 traditional usable; .126 inside, .128 outside.
- Lab 03: PC 1 is on 192.168.1.0/24, PC 2 on 192.168.2.0/24. PC 1 resolves local gateway 192.168.1.1, not remote PC 2. The router rewrites the link-layer frame for the next segment; IP destination remains remote, TTL decreases.
- Lab 72: PC 2 must be 192.168.1.11, mask /24. Check objectives should reach 100/100. Check the actual project, not the report alone.

### 3. Routing and troubleshooting
- Lab 04: routing tables show connected and static entries; traffic traverses Router 1 and Router 2. Reverse forwarding is required for replies.
- Lab 06: /32 host route via 10.0.0.2 wins over the /24 and /16 despite metric 99, because prefix specificity is evaluated first.
- Lab 07/73: Router 2 lacks return route to 192.168.1.0/24. On Router 2: `ip route 192.168.1.0/24 10.0.0.1 eth1`. Test from PC 1. On Lab 73 the intended solution scores 100/100.

### 4. VLANs and trunking
- Lab 13: PC 1 and PC 2 can communicate; their VLAN 10 traffic traverses the switch trunk with VID 10, while access frames are untagged. Inner EtherType depends on payload (ARP 0x0806, IPv4 0x0800).
- Lab 15: Switch 2 port24 only allows 20, whereas Switch 1 allows 10,20. Restore 10,20 on Switch 2 with `switchport port24 trunk allowed vlan 10,20`, then test again.
- Lab 16b: inspect router subinterface configuration and reconcile the VLAN tag for VLAN 20 with access/trunk membership. The goal is restored routed connectivity; accept equivalent valid configurations.
- A trunk multiplexes VLANs on one physical link; inter-VLAN communication needs Layer 3 routing.

### 5. Spanning tree
- Lab 17: determine root from the smallest modeled bridge ID; alternate/blocking port prevents loops. An available redundant path becomes eligible if a forwarding inter-switch link fails. The direct PC links should stay connected.
- Lab 18: Switch 3 starts with priority 4096. Set Switch 1 priority lower (0) and confirm it becomes root. Do not require a specific blocked port after arbitrary changes; check the resulting tree and connectivity.
- PyNetLab calculates a converged common tree immediately. Do not claim it measures convergence time or exchanges real BPDUs.

### 6. DHCP and relay
- Lab 22: PC 1 gets 192.168.1.100; discover/request use client UDP 68 to server 67, offer/ACK reverse. Matching transaction IDs associate a request with responses.
- Lab 23: the only available .100 lease goes to PC 1; PC 2 fails until PC 1 releases; then PC 2 obtains .100.
- Lab 27: PC 1 receives 192.168.10.100 through relay; server 192.168.30.2 is on a different subnet. Router forwards exchanges to the server; a client broadcast alone does not cross the router.

### 7. DNS
- Lab 29: web.campus.test resolves to 192.168.1.2. Lab 30 uses a CNAME alias and then cached lookups; inspect the displayed DNS cache.
- Lab 31: PC 1's DNS server is wrong (.99). IP ping works because no name resolution is needed. Set PC 1 DNS to 192.168.1.2 and repeat nslookup. Do not require changing PC 2 unless assigned.

### 8. UDP
- Lab 33: "hello" delivered to Server 1 UDP 9000, no UDP ACK. Lab 34: same port closed, modeled ICMP unreachable. Lab 35: configured periodic loss means the inbox contains fewer messages than were transmitted. Count attempts and deliveries rather than inferring loss from event count.
- The simulator uses deterministic loss, not real congestion or random network loss.

### 9. TCP
- Lab 36: connection ID 1 on a fresh project; SYN 0x02, SYN+ACK 0x12, ACK 0x10. Modeled initial sequence numbers are deterministic; SYN consumes a sequence number.
- Lab 38: MSS 5; 14 ASCII bytes segment as 5, 5, 4; cumulative ACKs advance to next expected byte. Receiver's completed data matches text.
- Lab 39: controlled loss triggers retransmission; data should still be delivered in order. Compare statistics rather than requiring a specific count after changed loss settings.
- Lab 45: FIN/ACK and state transitions; verify the closed connection is no longer established.

### 10. Flow and congestion control
- Lab 41: first 10 bytes acknowledged, 10 pending; reading 5 bytes opens advertised window to 5, resume acknowledges 5 more; 5 pending until another read/resume. Flow control protects receiver's buffer.
- Lab 42: slow start increases cwnd in response to ACKs; Lab 44 configured first-attempt loss produces duplicate ACK/fast retransmit behavior. Compare recorded history, not elapsed physical time. Accept explanations that distinguish cwnd, receive window, flight bytes and threshold.
- Reno and timers are simplified educational models; real implementations can differ.

### 11. Security and translation
- Lab 52: TCP 8080 permitted; ICMP echo and UDP 9000 denied by ACL. A router ICMP error is not an echo reply from the destination. Explain relative rule order and implicit deny.
- Lab 55: firewall session becomes ESTABLISHED after handshake; recognizes related return packets. Do not conflate stateful filtering with a stateless ACL.
- Lab 61: PC 1 and PC 2 get the same outside address 192.168.30.100 but different translated UDP source ports (40000 and 40001 in a fresh model). The server can distinguish flows; reverse mappings restore inside endpoints.

### 12. OSPF and Dijkstra
- Lab 64: cost to 192.168.30.0/24 is 21 via Router 2; direct cost 31. Setting Router 1 eth2 cost to 5 yields 6 (5 transit + 1 LAN interface).
- Lab 67: Router 1 as root yields router distances 0, 7, 9, 13, 15. Router 4 improves 19 to 13 via Router 3; Router 5 improves 25 to 15 via Router 4. Route to PC 2 LAN costs 16. Disable R3–R4 link and recalculate: Router 5 distance 21, LAN route 22. The individual route includes the destination LAN's cost; an SPF router distance alone is not the route metric.

### 13. IPv6
- Lab 68: NS type 135, NA 136; echo request type 128, reply 129. Solicited-node multicast replaces broadcast ARP; inspect actual recorded destination. Cached neighbor data reduces subsequent discovery.
- Lab 69/74: Switch 1 port2 is assigned VLAN 20 instead of default VLAN 1. On Switch 1 `switchport port2 access vlan 1`. Lab 74 should reach 100/100.
- Lab 70: both IPv4 and IPv6 pings succeed through the dual-stack router; IPv6 /64 network 2001:db8:20::/64; 2^64 mathematical addresses, no broadcast.
- Lab 71 extension: missing return route or exhausted Hop Limit prevents success; verify both directions. IPv6 routing uses static/connected routes; IPv4-specific policies are not automatically applied.

### 14. Capstone
- Lab 46: PC 1 gets 192.168.10.100, PC 2 gets 192.168.20.100; DNS name resolves to 192.168.30.2, UDP 9000 delivers and TCP 8080 connects. A 40-byte ASCII transfer completes with modeled controlled loss/retransmission.
- A valid fault must be reproducible and reversible. For disabled link, preserve original VLAN configuration, demonstrate failed reachability, then bring the same link up and renew/reconnect as needed.
- Evaluate the causal explanation and quality of evidence, not the exact number of event rows.

## Suggested rubric (100 points)

| Criterion | Points | Full-credit evidence |
|---|---:|---|
| Predictions and planning | 15 | Correct or well-reasoned testable predictions recorded before testing. |
| Configuration and procedure | 25 | Accurate settings, appropriate commands and reproducible saved project. |
| Protocol explanation | 30 | Correct conceptual reasoning linked to observed fields and behavior. |
| Troubleshooting and retest | 20 | Isolated cause, explained change, comparison and successful retest or justified limit. |
| Evidence and reflection | 10 | Labeled traces/results, concise reflection and correct model limitations. |

Award partial credit for evidence-based diagnosis even when a repair is incomplete. For non-troubleshooting exercises, use the 20 troubleshooting points for comparison of two conditions. For 72–74, the embedded score is formative; separately assess written reasoning and verify the submitted configuration against the original instructor criteria.

## Classroom deployment and research

The adoption sequence and timing are suggestions rather than a formal B438 syllabus. Use the [curriculum map](CURRICULUM_MAP.md) for all 76 examples. Do not treat classroom use or green automated tests as evidence of learning effectiveness. The frozen PyNetLab v0.6 research baseline remains separate. For future evaluation, log the exact version, selected lab, assessment and population; obtain any required institutional/ethics approvals before collecting or analyzing student research data.
