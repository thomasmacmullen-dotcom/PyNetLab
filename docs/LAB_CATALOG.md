# Classroom laboratory catalog

The 76 projects cover numbered labs 01 through 74, including 16b and 16c. Open a copy of each example. Predict reachability before testing. Run the indicated command as PC 1. The expected results refer to the original supplied topology. Submit configuration evidence, a trace and your explanation. See the student and educator guides.

Prerequisites: 01–02 Ethernet and ARP; 03–10 IPv4 and routing; 11–15 VLANs; 16–16c inter-VLAN routing; 17–20 STP.

## 01: Direct Ethernet

Project: [01_simple_lan.json](../examples/01_simple_lan.json)

- Objective and task: Observe ARP and ICMP on a direct cable.
- Command: `ping 192.168.1.11`.
- Expected initial result: Success.
- Evidence: explain the result using relevant console output, topology view and simulation events.

## 02: Switched LAN

Project: [02_switched_lan.json](../examples/02_switched_lan.json)

- Objective and task: Compare cold and warm MAC and ARP tables.
- Command: `ping 192.168.1.11`.
- Expected initial result: Success.
- Evidence: explain the result using relevant console output, topology view and simulation events.

## 03: Two subnets

Project: [03_two_subnets.json](../examples/03_two_subnets.json)

- Objective and task: Inspect gateway ARP and TTL decrement.
- Command: `ping 192.168.2.10`.
- Expected initial result: Success.
- Evidence: explain the result using relevant console output, topology view and simulation events.

## 04: Static routing

Project: [04_static_routing.json](../examples/04_static_routing.json)

- Objective and task: Inspect static routes on both routers and traceroute.
- Command: `ping 192.168.2.10`.
- Expected initial result: Success.
- Evidence: explain the result using relevant console output, topology view and simulation events.

## 05: Default route

Project: [05_default_route.json](../examples/05_default_route.json)

- Objective and task: Identify the selected default route.
- Command: `ping 192.168.2.10`.
- Expected initial result: Success.
- Evidence: explain the result using relevant console output, topology view and simulation events.

## 06: Longest prefix

Project: [06_longest_prefix.json](../examples/06_longest_prefix.json)

- Objective and task: Explain why the /32 wins despite its higher metric.
- Command: `ping 192.168.2.10`.
- Expected initial result: Success.
- Evidence: explain the result using relevant console output, topology view and simulation events.

## 07: Missing route

Project: [07_missing_route.json](../examples/07_missing_route.json)

- Objective and task: Find and repair the missing return route.
- Command: `ping 192.168.2.10`.
- Expected initial result: Failure (intentional fault).
- Evidence: explain the result using relevant console output, topology view and simulation events.

## 08: Routing loop

Project: [08_routing_loop.json](../examples/08_routing_loop.json)

- Objective and task: Use a low TTL to diagnose and repair the loop.
- Command: `ping 192.168.2.10 -i 4`.
- Expected initial result: Failure (intentional fault).
- Evidence: explain the result using relevant console output, topology view and simulation events.

## 09: Link failure

Project: [09_link_failure.json](../examples/09_link_failure.json)

- Objective and task: Find and restore the disabled link.
- Command: `ping 192.168.1.11`.
- Expected initial result: Failure (intentional fault).
- Evidence: explain the result using relevant console output, topology view and simulation events.

## 10: Campus network

Project: [10_campus_network.json](../examples/10_campus_network.json)

- Objective and task: Trace packets across the routed network.
- Command: `ping 192.168.2.10`.
- Expected initial result: Success.
- Evidence: explain the result using relevant console output, topology view and simulation events.

## 11: VLAN basics

Project: [11_vlan_basics.json](../examples/11_vlan_basics.json)

- Objective and task: Compare same-VLAN and cross-VLAN pings.
- Command: `ping 192.168.1.11`.
- Expected initial result: Success.
- Evidence: explain the result using relevant console output, topology view and simulation events.

## 12: VLAN broadcasts

Project: [12_vlan_broadcast.json](../examples/12_vlan_broadcast.json)

- Objective and task: Inspect broadcast recipients and explain containment.
- Command: `ping 192.168.1.11`.
- Expected initial result: Success.
- Evidence: explain the result using relevant console output, topology view and simulation events.

## 13: Trunks

Project: [13_vlan_trunk.json](../examples/13_vlan_trunk.json)

- Objective and task: Compare tagged and untagged links; test both VLANs.
- Command: `ping 192.168.1.11`.
- Expected initial result: Success.
- Evidence: explain the result using relevant console output, topology view and simulation events.

## 14: Native VLAN

Project: [14_native_vlan.json](../examples/14_native_vlan.json)

- Objective and task: Compare native VLAN 10 with tagged VLAN 20.
- Command: `ping 192.168.1.11`.
- Expected initial result: Success.
- Evidence: explain the result using relevant console output, topology view and simulation events.

## 15: Trunk mismatch

Project: [15_trunk_mismatch.json](../examples/15_trunk_mismatch.json)

- Objective and task: Repair the allowed list on Switch 2.
- Command: `ping 192.168.1.11`.
- Expected initial result: Failure (intentional fault).
- Evidence: explain the result using relevant console output, topology view and simulation events.

## 16: Router-on-a-stick

Project: [16_router_on_a_stick.json](../examples/16_router_on_a_stick.json)

- Objective and task: Inspect subinterface ARP, route, tags and TTL.
- Command: `ping 192.168.20.10`.
- Expected initial result: Success.
- Evidence: explain the result using relevant console output, topology view and simulation events.

## 16b: Inter-VLAN troubleshooting

Project: [16b_inter_vlan_troubleshooting.json](../examples/16b_inter_vlan_troubleshooting.json)

- Objective and task: Repair VLAN 20 router encapsulation.
- Command: `ping 192.168.20.10`.
- Expected initial result: Failure (intentional fault).
- Evidence: explain the result using relevant console output, topology view and simulation events.

## 16c: Routed campus

Project: [16c_routed_campus.json](../examples/16c_routed_campus.json)

- Objective and task: Trace traffic through two routers.
- Command: `ping 192.168.30.10`.
- Expected initial result: Success.
- Evidence: explain the result using relevant console output, topology view and simulation events.

## 17: STP triangle

Project: [17_stp_triangle.json](../examples/17_stp_triangle.json)

- Objective and task: Identify root and alternate ports.
- Command: `ping 192.168.1.11`.
- Expected initial result: Success.
- Evidence: explain the result using relevant console output, topology view and simulation events.

## 18: Root election

Project: [18_stp_root_election.json](../examples/18_stp_root_election.json)

- Objective and task: Change bridge priorities and predict the root.
- Command: `ping 192.168.1.11`.
- Expected initial result: Success.
- Evidence: explain the result using relevant console output, topology view and simulation events.

## 19: Link failover

Project: [19_stp_link_failure.json](../examples/19_stp_link_failure.json)

- Objective and task: Restore failed link and compare forwarding trees.
- Command: `ping 192.168.1.11`.
- Expected initial result: Success.
- Evidence: explain the result using relevant console output, topology view and simulation events.

## 20: Segmented campus

Project: [20_segmented_campus.json](../examples/20_segmented_campus.json)

- Objective and task: Disable a forwarding link and inspect routing and STP.
- Command: `ping 192.168.20.10`.
- Expected initial result: Success.
- Evidence: explain the result using relevant console output, topology view and simulation events.

# Network services laboratories (v0.7)

## 21: dhcp basics

Project: [21_dhcp_basics.json](../examples/21_dhcp_basics.json)

Task and expected outcome: Renew PC 1; inspect allocated address.

Evidence: export a trace, explain relevant protocol fields and identify any required repair.

## 22: dhcp dora

Project: [22_dhcp_dora.json](../examples/22_dhcp_dora.json)

Task and expected outcome: Renew PC 1; inspect all four DORA messages.

Evidence: export a trace, explain relevant protocol fields and identify any required repair.

## 23: dhcp pool exhaustion

Project: [23_dhcp_pool_exhaustion.json](../examples/23_dhcp_pool_exhaustion.json)

Task and expected outcome: Renew PC 1 then PC 2; second fails until first releases.

Evidence: export a trace, explain relevant protocol fields and identify any required repair.

## 24: dhcp reservations

Project: [24_dhcp_reservations.json](../examples/24_dhcp_reservations.json)

Task and expected outcome: Renew PC 1; expected 192.168.1.105.

Evidence: export a trace, explain relevant protocol fields and identify any required repair.

## 25: dhcp multiple servers

Project: [25_dhcp_multiple_servers.json](../examples/25_dhcp_multiple_servers.json)

Task and expected outcome: Renew PC 1; inspect competing offers and selection of Server 1.

Evidence: export a trace, explain relevant protocol fields and identify any required repair.

## 26: dhcp vlan isolation

Project: [26_dhcp_vlan_isolation.json](../examples/26_dhcp_vlan_isolation.json)

Task and expected outcome: Renew PC 1; intentional failure until server access port is in VLAN 10.

Evidence: export a trace, explain relevant protocol fields and identify any required repair.

## 27: dhcp relay

Project: [27_dhcp_relay.json](../examples/27_dhcp_relay.json)

Task and expected outcome: Renew PC 1; expected 192.168.10.100; ping 192.168.30.2.

Evidence: export a trace, explain relevant protocol fields and identify any required repair.

## 28: dhcp campus

Project: [28_dhcp_campus.json](../examples/28_dhcp_campus.json)

Task and expected outcome: Renew both PCs; expected .10.100 and .20.100 in their respective subnets.

Evidence: export a trace, explain relevant protocol fields and identify any required repair.

## 29: dns basics

Project: [29_dns_basics.json](../examples/29_dns_basics.json)

Task and expected outcome: Run nslookup web.campus.test; expected 192.168.1.2.

Evidence: export a trace, explain relevant protocol fields and identify any required repair.

## 30: dns aliases

Project: [30_dns_aliases.json](../examples/30_dns_aliases.json)

Task and expected outcome: Ping www.campus.test twice; inspect cache; nslookup 192.168.1.2.

Evidence: export a trace, explain relevant protocol fields and identify any required repair.

## 31: dns troubleshooting

Project: [31_dns_troubleshooting.json](../examples/31_dns_troubleshooting.json)

Task and expected outcome: IP ping succeeds; name lookup fails until DNS server corrected to 192.168.1.2.

Evidence: export a trace, explain relevant protocol fields and identify any required repair.

## 32: campus network services

Project: [32_campus_network_services.json](../examples/32_campus_network_services.json)

Task and expected outcome: Renew both clients, then ping web.campus.test; expected success through router.

Evidence: export a trace, explain relevant protocol fields and identify any required repair.


## Transport laboratories (v0.8)

| Lab | Objective and task |
|---|---|
| [33: udp basics](../examples/33_udp_basics.json) | Send UDP to port 9000 and inspect inbox. |
| [34: udp closed port](../examples/34_udp_closed_port.json) | Send to closed port 9000; inspect ICMP unreachable. |
| [35: udp packet loss](../examples/35_udp_packet_loss.json) | Send multiple datagrams; compare controlled loss. |
| [36: tcp handshake](../examples/36_tcp_handshake.json) | Connect to TCP 8080; inspect three-way handshake. |
| [37: tcp connection refused](../examples/37_tcp_connection_refused.json) | Connect to closed TCP port; inspect RST. |
| [38: tcp data transfer](../examples/38_tcp_data_transfer.json) | Send 14-byte ASCII message with MSS 5; inspect SEQ/ACK. |
| [39: tcp retransmission](../examples/39_tcp_retransmission.json) | Repeat with every second data attempt lost; inspect retransmissions. |
| [40: tcp sliding window](../examples/40_tcp_sliding_window.json) | Inspect peak flight and gap buffering with 15-byte sender window. |
| [41: tcp flow control](../examples/41_tcp_flow_control.json) | Fill 10-byte receiver buffer; read 5 bytes and resume. |
| [42: tcp slow start](../examples/42_tcp_slow_start.json) | Send 35 bytes; inspect exponential cwnd growth. |
| [43: tcp congestion avoidance](../examples/43_tcp_congestion_avoidance.json) | Send 40 bytes; compare additive increase. |
| [44: tcp fast retransmit](../examples/44_tcp_fast_retransmit.json) | Send 40 bytes with first attempt lost; inspect fast retransmit. |
| [45: tcp connection termination](../examples/45_tcp_connection_termination.json) | Establish then close TCP; inspect FIN/ACK states. |
| [46: campus transport services](../examples/46_campus_transport_services.json) | Renew DHCP, resolve DNS, send UDP and TCP through router; export Reno history. |

Submit trace, prediction, observed result and explanation. See [Transport guide](TRANSPORT_GUIDE.md).

## Standard ACLs (v0.9)

[47](../examples/47_standard_acl_basics.json), [48](../examples/48_acl_wildcard_masks.json), [49](../examples/49_acl_implicit_deny.json) and [50](../examples/50_acl_direction.json) demonstrate host denial, wildcard masks, implicit deny and outbound filtering. Predict PC 1 ping to 192.168.20.10, inspect IPv4 ACL events and router show access-lists, detach the ACL and retest. Compare rule ordering and reply-path effects.

## Extended ACLs (v0.9)

| Lab | Experiment |
|---|---|
| [51](../examples/51_extended_acl_basics.json) | Compare ping to server and VLAN 20 from PC 1. |
| [52](../examples/52_acl_tcp_port_filtering.json) | TCP connect to 192.168.30.2 port 8080; compare blocked UDP and ping. |
| [53](../examples/53_acl_udp_dns_filtering.json) | nslookup web.campus.test; compare blocked UDP 9000. |
| [54](../examples/54_acl_icmp_filtering.json) | Compare blocked ping with permitted TCP connection. |

All four use static client IPs. Observe ACL hit counts and packet decisions. Policies are stateless and return paths must be allowed independently.

## Stateful firewall

- [55](../examples/55_stateful_firewall.json): PC 1 can connect to server TCP 8080, send data, and close. Server cannot initiate a new connection to an inside listener. Inspect `show firewall sessions` and `show firewall` on router.
- [56](../examples/56_firewall_connection_tracking.json): same topology with extended ACL 100 limiting inside initiation to TCP 8080. Compare successful TCP with denied UDP and ping. Inspect Stateful firewall playback and clear sessions to observe state-dependent return policy.

## Switch port security

- [57](../examples/57_switch_port_security.json): PC 1 ping PC 2 fails due to wrong static MAC on port1. Inspect `show port-security`, recover, then disable or correct policy and retest.
- [58](../examples/58_sticky_mac_learning.json): ping learns PC 1 MAC; inspect sticky state, save-sticky, save project and reload. Compare static and runtime learning.

## NAT and PAT

[59 static NAT](../examples/59_static_nat.json): ping server from PC 1. [60 dynamic NAT](../examples/60_dynamic_nat.json): ping from PC 1 then PC 2, clear translations and retry. [61 PAT](../examples/61_pat_shared_address.json): send UDP from both PCs to server port 9000, inspect received messages and router translation table; TCP connect to 8080. PAT supports TCP/UDP only.


## DHCP snooping and Dynamic ARP Inspection

- [62 DHCP snooping](../examples/62_dhcp_snooping.json): On PC 1 and PC 2, run `ipconfig /renew`, then ping between their assigned addresses. On Switch 1 run `show ip dhcp snooping binding` and `show arp-security`. Turn off trust on the server's port with `arp-trust port3 off`, renew a client and observe the dropped DHCP Offer. Restore trust and renew both clients to rebuild bindings.
- [63 Dynamic ARP Inspection](../examples/63_dynamic_arp_inspection.json): PC 1 pings 192.168.1.2. PC 2 runs `arp demo-claim 192.168.1.2 192.168.1.10` to submit a synthetic ARP claim inside the simulator. Inspect Switch 1's ARP security filter/counters and PC 1's `arp -a`. Compare with `arp-inspection vlan 1 disable`, repeat the claim, and observe the failed ping. Restore inspection and clear PC 1's cache with `arp -d` before retesting.

## OSPF and Dijkstra shortest-path routing

- [64 OSPF shortest path](../examples/64_ospf_shortest_path.json): From PC 1, ping and traceroute to 192.168.30.10. Router 1 chooses Router 2 then Router 3 (20 transit cost + 1 LAN cost = 21), rather than the direct link (30 + 1). On Router 1 run `show ip route`, `show ip ospf neighbor`, `show ip ospf database` and `show ip ospf spf`. Use the OSPF playback filter. Change Router 1's direct interface using `ospf interface eth2 cost 5`; route cost becomes 6 and traceroute takes the direct path.
- [65 OSPF link failure](../examples/65_ospf_link_failure.json): Start with the path via Router 2 (cost 11). Select the Router 1–Router 2 cable and use **Toggle link**. The next routing query/ping recalculates the path via Router 4 (cost 31). Restore the link and verify cost 11; disable both of Router 1's transit links to see route withdrawal.
- [66 OSPF VLAN adjacency](../examples/66_ospf_vlan_adjacency.json): Router 1 and Router 3 are neighbors through Switch 1 on VLAN 10. From Switch 1 issue `switchport port2 access vlan 20`, observe the Router 1 neighbor and route disappear, then restore `switchport port2 access vlan 10`. Toggle Router 1's transit interface passive setting to compare adjacency formation with passive prefix advertising.

The SPF command lists settled routers with distances and predecessors. Convergence is computed immediately, without simulated Hello timers or actual OSPF control packets. Router LAN interfaces are passive and still advertise the attached subnets.

## Graphical configuration exercises

Reuse the existing labs without issuing configuration commands:

1. **52**: Select Router 1 and open **Advanced configuration → ACL rules**. Inspect extended ACL 100 and the **ACL bindings** tab. Add a rule, move it before the relevant existing rule, then click Cancel and verify that traffic behavior is unchanged. Repeat and click OK; inspect hit counts via **Teaching → Security and routing status → ACLs**.
2. **55**: Inspect the inside interfaces and policy on the Firewall tab. Open the dashboard, start a TCP connection from PC 1, and observe the firewall session while the console remains accessible.
3. **61**: Inspect the PAT mode, inside/outside interfaces and pool. Open the dashboard's NAT/PAT tab and send UDP messages from both PCs; watch the mappings update.
4. **63**: Inspect switch DHCP snooping/ARP inspection, trusted ports and static bindings. Compare the drop counter before and after a synthetic false claim. Toggle inspection in the dialog and compare outcomes. Console `arp -d` clears previously poisoned endpoint caches.
5. **64**: On Router 1 change the OSPF eth2 cost from 30 to 5 via the OSPF tab. Confirm OSPF route cost 6 and a changed traceroute. The dashboard's OSPF and Routes tabs show the recalculated network state.

## Interactive Dijkstra explorer

- [67 Dijkstra explorer](../examples/67_dijkstra_explorer.json): Open **Teaching → Dijkstra algorithm explorer** and choose Router 1. Step through initialization and each iteration. Predict each next settled router before advancing. Router 4 improves from 19 to 13 via Router 3; Router 5 improves from 25 to 15 via Router 4. The final router distances are 0, 7, 9, 13, 15. The route to 192.168.50.0/24 costs 16 (including the passive LAN interface cost). Disable the Router 3–Router 4 link with **Toggle link**, then press **Recalculate from topology** in the explorer. Router 5 now costs 21; compare the two runs and export the CSV. The final route to 192.168.50.0/24 costs 22.
- Reopen labs 64–66 and use **Previous**/**Next** to examine weighted paths, reconvergence and disconnected VLAN components. The current frame is immutable until recalculation; **Compare runs** compares final distances from consecutive calculations for the same source in the same open project.

## IPv6 fundamentals

- [68 IPv6 Neighbor Discovery](../examples/68_ipv6_neighbor_discovery.json): PC 1: `ping6 2001:db8:1::11`. Inspect Neighbor Discovery filter, multicast destination, then `show ipv6 neighbors`. Repeat and compare a warm cache.
- [69 IPv6 VLAN isolation](../examples/69_ipv6_vlan_isolation.json): PC 1: `ping6 2001:db8:2::11` initially fails. Switch 1: `switchport port2 access vlan 1`. Repeat ping and inspect the successful NS/NA.
- [70 Dual-stack routing](../examples/70_ipv6_dual_stack_routing.json): PC 1: `ping6 2001:db8:20::10` and `ping 192.168.2.10`. Both succeed. Inspect the link-local IPv6 default gateway with `show ipv6 interface`.
- [71 IPv6 static routing](../examples/71_ipv6_static_routing.json): PC 1: `ping6 2001:db8:20::10` succeeds. Use `ping6 2001:db8:20::10 -i 1` for Hop Limit exhaustion. On Router 2 remove the return route with `no ipv6 route 2001:db8:10::/64 2001:db8:12::1 eth0`; repeat, then restore it using `ipv6 route 2001:db8:10::/64 2001:db8:12::1 eth0`.

See the [IPv6 teaching guide](IPV6_GUIDE.md).

## Classroom activities

- 72: LAN repair (configure PC 2 as 192.168.1.11/24).
- 73: Static route repair (Router 2 return route to 192.168.1.0/24 via 10.0.0.1).
- 74: Dual-stack VLAN repair (Switch 1 port2 in VLAN 1).

Open the activity dock to check weighted objectives and export evidence. See the classroom activity guide.
