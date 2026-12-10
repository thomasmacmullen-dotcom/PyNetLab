# Educator guide

PyNetLab is an introductory undergraduate networking laboratory. It models Ethernet, ARP, ICMP, IPv4 routing, VLANs, trunks, router-on-a-stick a common spanning tree, DHCP, DNS, UDP and TCP transport including flow and congestion control. It sends no real packets.

## Demonstration workflow

1. Open an example and select Teaching > Fit topology.
2. Ask students to predict reachability and packet headers before testing.
3. Select Physical, VLAN, STP, IP, Services or Transport from View to emphasize the relevant layer.
4. Run a simulated command, select a playback filter and step through the recorded events.
5. Compare wire tags, switch-local VLAN, MAC addresses and TTL.
6. Change one configuration parameter and predict the new outcome.
7. Export the last trace and network summary for evidence.

## Suggested sequence

Begin with 01–02 for Ethernet, 03–06 for routing, 07–09 for troubleshooting, 11–15 for VLANs, 16–16c for inter-VLAN routing and 17–20 for spanning tree. Continue with 21–32 for DHCP/DNS and 33–46 for transport. See the lab catalog and [transport guide](TRANSPORT_GUIDE.md).

## Assessment

Ask students to submit a saved JSON topology, expected and observed reachability, a trace and a short explanation. Grade conceptual reasoning, correct configuration and diagnosis. For broken labs, ask for a repaired topology and a description of the original fault. Exports are text evidence, not automatic grades or PCAP files.

## Model limitations

STP is an instantaneous common-tree model; BPDU summaries are not wire packets. VLAN tags and IPv4/ICMP are simplified. Playback replays completed events. DHCP/DNS and transport are simplified; see the network services and transport guides. No timed STP convergence, per-VLAN STP or automated assessment. Back up older files before migrating. Follow institutional requirements when collecting student work for research.
