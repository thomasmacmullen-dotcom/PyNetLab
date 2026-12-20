# Curriculum map: 76 bundled laboratories

Suggested undergraduate sequence for a course such as B438 Fundamentals of Computer Networks. This is a proposed alignment, not an approved syllabus. Core assignments are in the [student workbook](STUDENT_WORKBOOK.md); use the other labs as demonstrations, extension tasks or alternatives.

| Unit | Labs (exact IDs) | Learning outcomes | Workbook exercise |
|---|---|---|---|
| 1: Ethernet and ARP | 01, 02 | Frames, broadcast, MAC learning, ARP | 1 |
| 2: IPv4 addressing and forwarding | 03, 04, 05, 06, 07, 08, 09, 10 | Subnet, gateway, routing, TTL, failures | 2–3 |
| 3: VLAN segmentation | 11, 12, 13, 14, 15, 16, 16b, 16c | Broadcast domains, 802.1Q, inter-VLAN routes | 4 |
| 4: Spanning tree | 17, 18, 19, 20 | Root election, forwarding, loop prevention | 5 |
| 5: DHCP | 21, 22, 23, 24, 25, 26, 27, 28 | DORA, pools, reservations, relay | 6 |
| 6: DNS | 29, 30, 31, 32 | Resolution, alias, caching, troubleshooting | 7 |
| 7: UDP | 33, 34, 35 | Datagrams, port demultiplexing, controlled loss | 8 |
| 8: TCP fundamentals | 36, 37, 38, 39, 40, 41, 45 | Handshake, reliability, windows, teardown | 9–10 |
| 9: Congestion and integration | 42, 43, 44, 46 | Reno, controlled loss, integrated services | 10, 14 |
| 10: ACLs and firewall | 47, 48, 49, 50, 51, 52, 53, 54, 55, 56 | Policy, rule order, state, traffic filtering | 11 |
| 11: Layer 2 security and NAT | 57, 58, 59, 60, 61, 62, 63 | Port security, NAT/PAT, ARP inspection, DHCP snooping | 11 (extensions) |
| 12: OSPF and SPF | 64, 65, 66, 67 | Adjacency, costs, shortest paths, failover | 12 |
| 13: IPv6 | 68, 69, 70, 71 | Neighbor Discovery, IPv6 addressing, static routes | 13 |
| 14: Classroom repairs | 72, 73, 74 | Configuration validation, troubleshooting, reporting | 2, 3, 13, 14 |

## Complete project index

| Lab ID | Bundled project | Unit |
|---|---|---|
| 01 | [Simple LAN](../examples/01_simple_lan.json) | 1: Ethernet and ARP |
| 02 | [Switched LAN](../examples/02_switched_lan.json) | 1: Ethernet and ARP |
| 03 | [Two Subnets](../examples/03_two_subnets.json) | 2: IPv4 addressing and forwarding |
| 04 | [Static Routing](../examples/04_static_routing.json) | 2: IPv4 addressing and forwarding |
| 05 | [Default Route](../examples/05_default_route.json) | 2: IPv4 addressing and forwarding |
| 06 | [Longest Prefix](../examples/06_longest_prefix.json) | 2: IPv4 addressing and forwarding |
| 07 | [Missing Route](../examples/07_missing_route.json) | 2: IPv4 addressing and forwarding |
| 08 | [Routing Loop](../examples/08_routing_loop.json) | 2: IPv4 addressing and forwarding |
| 09 | [Link Failure](../examples/09_link_failure.json) | 2: IPv4 addressing and forwarding |
| 10 | [Campus Network](../examples/10_campus_network.json) | 2: IPv4 addressing and forwarding |
| 11 | [VLAN Basics](../examples/11_vlan_basics.json) | 3: VLAN segmentation |
| 12 | [VLAN Broadcast](../examples/12_vlan_broadcast.json) | 3: VLAN segmentation |
| 13 | [VLAN Trunk](../examples/13_vlan_trunk.json) | 3: VLAN segmentation |
| 14 | [Native VLAN](../examples/14_native_vlan.json) | 3: VLAN segmentation |
| 15 | [Trunk Mismatch](../examples/15_trunk_mismatch.json) | 3: VLAN segmentation |
| 16 | [Router On A Stick](../examples/16_router_on_a_stick.json) | 3: VLAN segmentation |
| 16b | [Inter VLAN Troubleshooting](../examples/16b_inter_vlan_troubleshooting.json) | 3: VLAN segmentation |
| 16c | [Routed Campus](../examples/16c_routed_campus.json) | 3: VLAN segmentation |
| 17 | [STP Triangle](../examples/17_stp_triangle.json) | 4: Spanning tree |
| 18 | [STP Root Election](../examples/18_stp_root_election.json) | 4: Spanning tree |
| 19 | [STP Link Failure](../examples/19_stp_link_failure.json) | 4: Spanning tree |
| 20 | [Segmented Campus](../examples/20_segmented_campus.json) | 4: Spanning tree |
| 21 | [DHCP Basics](../examples/21_dhcp_basics.json) | 5: DHCP |
| 22 | [DHCP DORA](../examples/22_dhcp_dora.json) | 5: DHCP |
| 23 | [DHCP Pool Exhaustion](../examples/23_dhcp_pool_exhaustion.json) | 5: DHCP |
| 24 | [DHCP Reservations](../examples/24_dhcp_reservations.json) | 5: DHCP |
| 25 | [DHCP Multiple Servers](../examples/25_dhcp_multiple_servers.json) | 5: DHCP |
| 26 | [DHCP VLAN Isolation](../examples/26_dhcp_vlan_isolation.json) | 5: DHCP |
| 27 | [DHCP Relay](../examples/27_dhcp_relay.json) | 5: DHCP |
| 28 | [DHCP Campus](../examples/28_dhcp_campus.json) | 5: DHCP |
| 29 | [DNS Basics](../examples/29_dns_basics.json) | 6: DNS |
| 30 | [DNS Aliases](../examples/30_dns_aliases.json) | 6: DNS |
| 31 | [DNS Troubleshooting](../examples/31_dns_troubleshooting.json) | 6: DNS |
| 32 | [Campus Network Services](../examples/32_campus_network_services.json) | 6: DNS |
| 33 | [UDP Basics](../examples/33_udp_basics.json) | 7: UDP |
| 34 | [UDP Closed Port](../examples/34_udp_closed_port.json) | 7: UDP |
| 35 | [UDP Packet Loss](../examples/35_udp_packet_loss.json) | 7: UDP |
| 36 | [TCP Handshake](../examples/36_tcp_handshake.json) | 8: TCP fundamentals |
| 37 | [TCP Connection Refused](../examples/37_tcp_connection_refused.json) | 8: TCP fundamentals |
| 38 | [TCP Data Transfer](../examples/38_tcp_data_transfer.json) | 8: TCP fundamentals |
| 39 | [TCP Retransmission](../examples/39_tcp_retransmission.json) | 8: TCP fundamentals |
| 40 | [TCP Sliding Window](../examples/40_tcp_sliding_window.json) | 8: TCP fundamentals |
| 41 | [TCP Flow Control](../examples/41_tcp_flow_control.json) | 8: TCP fundamentals |
| 45 | [TCP Connection Termination](../examples/45_tcp_connection_termination.json) | 8: TCP fundamentals |
| 42 | [TCP Slow Start](../examples/42_tcp_slow_start.json) | 9: Congestion and integration |
| 43 | [TCP Congestion Avoidance](../examples/43_tcp_congestion_avoidance.json) | 9: Congestion and integration |
| 44 | [TCP Fast Retransmit](../examples/44_tcp_fast_retransmit.json) | 9: Congestion and integration |
| 46 | [Campus Transport Services](../examples/46_campus_transport_services.json) | 9: Congestion and integration |
| 47 | [Standard ACL Basics](../examples/47_standard_acl_basics.json) | 10: ACLs and firewall |
| 48 | [ACL Wildcard Masks](../examples/48_acl_wildcard_masks.json) | 10: ACLs and firewall |
| 49 | [ACL Implicit Deny](../examples/49_acl_implicit_deny.json) | 10: ACLs and firewall |
| 50 | [ACL Direction](../examples/50_acl_direction.json) | 10: ACLs and firewall |
| 51 | [Extended ACL Basics](../examples/51_extended_acl_basics.json) | 10: ACLs and firewall |
| 52 | [ACL TCP Port Filtering](../examples/52_acl_tcp_port_filtering.json) | 10: ACLs and firewall |
| 53 | [ACL UDP DNS Filtering](../examples/53_acl_udp_dns_filtering.json) | 10: ACLs and firewall |
| 54 | [ACL ICMP Filtering](../examples/54_acl_icmp_filtering.json) | 10: ACLs and firewall |
| 55 | [Stateful Firewall](../examples/55_stateful_firewall.json) | 10: ACLs and firewall |
| 56 | [Firewall Connection Tracking](../examples/56_firewall_connection_tracking.json) | 10: ACLs and firewall |
| 57 | [Switch Port Security](../examples/57_switch_port_security.json) | 11: Layer 2 security and NAT |
| 58 | [Sticky MAC Learning](../examples/58_sticky_mac_learning.json) | 11: Layer 2 security and NAT |
| 59 | [Static NAT](../examples/59_static_nat.json) | 11: Layer 2 security and NAT |
| 60 | [Dynamic NAT](../examples/60_dynamic_nat.json) | 11: Layer 2 security and NAT |
| 61 | [PAT Shared Address](../examples/61_pat_shared_address.json) | 11: Layer 2 security and NAT |
| 62 | [DHCP Snooping](../examples/62_dhcp_snooping.json) | 11: Layer 2 security and NAT |
| 63 | [Dynamic ARP Inspection](../examples/63_dynamic_arp_inspection.json) | 11: Layer 2 security and NAT |
| 64 | [OSPF Shortest Path](../examples/64_ospf_shortest_path.json) | 12: OSPF and SPF |
| 65 | [OSPF Link Failure](../examples/65_ospf_link_failure.json) | 12: OSPF and SPF |
| 66 | [OSPF VLAN Adjacency](../examples/66_ospf_vlan_adjacency.json) | 12: OSPF and SPF |
| 67 | [Dijkstra Explorer](../examples/67_dijkstra_explorer.json) | 12: OSPF and SPF |
| 68 | [Ipv6 Neighbor Discovery](../examples/68_ipv6_neighbor_discovery.json) | 13: IPv6 |
| 69 | [Ipv6 VLAN Isolation](../examples/69_ipv6_vlan_isolation.json) | 13: IPv6 |
| 70 | [Ipv6 Dual Stack Routing](../examples/70_ipv6_dual_stack_routing.json) | 13: IPv6 |
| 71 | [Ipv6 Static Routing](../examples/71_ipv6_static_routing.json) | 13: IPv6 |
| 72 | [Activity LAN Repair](../examples/72_activity_lan_repair.json) | 14: Classroom repairs |
| 73 | [Activity Static Route Repair](../examples/73_activity_static_route_repair.json) | 14: Classroom repairs |
| 74 | [Activity Dual Stack VLAN Repair](../examples/74_activity_dual_stack_vlan_repair.json) | 14: Classroom repairs |

## Suggested sequencing

Start with addressing and link-layer fundamentals (units 1–4), then network services (5–6), transport (7–9), security/dynamic routing (10–12), and IPv6 (13). Use unit 14 as formative checkpoints along the way. Capstone Lab 46 integrates application services and transport. The OSI inspector, subnet calculator, trace export and Dijkstra explorer are cross-cutting evidence tools.
