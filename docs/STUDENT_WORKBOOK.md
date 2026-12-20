# PyNetLab Student Workbook
## Fundamentals of Computer Networks | Version 1.0 Beta 2

Thomas MacMullen · Undergraduate networking laboratory sequence

This workbook is designed for a course such as B438 Fundamentals of Computer Networks. Complete the core exercises in order or as assigned. All addresses, traffic and device operations are simulated; no external network is contacted. Times are estimates, not grading deadlines.

## Before you begin

1. Install or extract the appropriate distribution using START_HERE.txt or the packaging guide. Launch PyNetLab.
2. Open the welcome browser, search by lab number and choose **Open lab as working copy**. Save your own copy before editing. The original remains protected.
3. Select the indicated device in **Run as** on the console. Type each command separately, press Enter and record output. Angle-bracket placeholders are not literal commands.
4. Before executing a test, write down your predicted outcome and why. Do not read the instructor notes first.
5. Export the last trace or filtered timeline before running the next command; each command replaces the latest recording. Save your project separately. Runtime caches, connections and results do not survive reopening.
6. Review Help > Keyboard and accessibility for alternatives to clicking the topology. Help > Student workbook opens this guide without closing your project.

### Evidence worksheet (reuse for each exercise)

- Name / section / date:
- Lab number and project filename:
- Prediction and rationale:
- Command(s) and device(s):
- Observed result (including exact error or recorded event):
- One configuration change or comparison:
- Retest result:
- Explanation: connect the evidence to a networking concept.
- Evidence filenames or selected field values:

Estimated times include evidence collection. For an introductory course, the instructor may assign one exercise per session.

## Exercise 1: Ethernet, ARP and switching (25 min)
**Labs 01, 02, 09.** Identify the difference between a link-layer address and a network-layer address; explain learned forwarding.

1. Open Lab 02. On PC 1, run `ipconfig`, then `arp -a`. Predict how the first ping learns the destination MAC.
2. On PC 1, run `ping 192.168.1.11`. Select ARP in the playback filter. Record sender and target protocol addresses and the destination MAC of the request. Export the trace.
3. On Switch 1, run `show mac address-table`. Record the ports on which source MACs were learned.
4. Repeat the ping from PC 1. Compare the cold and warm ARP traces and explain why they differ.
5. Open Lab 09. Predict and test the ping. Select the disabled link, Toggle link, and retest. Record the failure and restored result.

**Submit:** Two trace files, a MAC table excerpt and a short explanation of broadcast versus unicast.

## Exercise 2: IPv4 addressing and subnetting (30 min)
**Labs 01, 03, 72.** Calculate subnets and explain when a default gateway is needed.

1. Without the calculator, find the network, broadcast, usable range and host count for 192.168.1.70/26. Verify under Teaching > Subnet calculator. Compare .126 and .128 using the calculator.
2. Open Lab 03. Run `ipconfig` on PC 1 and PC 2. Identify which subnets they occupy and their gateways.
3. On PC 1, run `ping 192.168.2.10`. Inspect the first ARP request and the routed IP packet. Is ARP asking for the remote PC or the local gateway? Compare Ethernet and IP destinations.
4. Try Lab 72. Use its instructions to diagnose and repair the addressing fault. Check objectives, save and export a completion report.

**Submit:** Subnet calculations, evidence of the gateway ARP and the activity report.

## Exercise 3: Routing and troubleshooting (35 min)
**Labs 04, 06, 07, 73.** Interpret routing tables and distinguish longest-prefix match from metric.

1. Open Lab 04. On each router run `show ip route`. On PC 1 run `tracert 192.168.2.10`. Record the next hops.
2. Open Lab 06. On Router 1 inspect `show ip route` and predict which matching route is chosen for 192.168.2.10. Ping from PC 1 and inspect routing events.
3. Open Lab 07. On PC 1 run `ping 192.168.2.10`. Inspect both routers' route tables and determine which direction loses connectivity.
4. Open Lab 73 and use Configure routes on the affected router, or the router's `ip route` command (see `help`). Add the missing route. Check the objectives and verify ping.

**Submit:** A routing-table comparison, one failure trace, one successful trace and the Lab 73 project/report.

## Exercise 4: VLANs and trunking (35 min)
**Labs 11, 13, 15, 16b.** Distinguish access ports, tagged trunks and routed VLAN traffic.

1. Open Lab 13. On both switches run `show vlan brief` and `show interfaces trunk`.
2. On PC 1 run `ping 192.168.1.11`. Select the 802.1Q filter and a tagged event. Record its VLAN ID and inner EtherType using the OSI / fields tab. Compare an untagged access event.
3. Open Lab 15 and repeat the ping. Inspect the trunk configuration on both sides. In Configure VLANs, repair the allowed VLAN list on Switch 2 so the intended VLANs can cross; retest.
4. Extension: Lab 16b has a router subinterface fault. Inspect its VLAN tags and try to restore the intended inter-VLAN ping to 192.168.20.10.

**Submit:** Before/after configuration evidence and an explanation of why a trunk does not itself route.

## Exercise 5: Loop prevention and spanning tree (30 min)
**Labs 17–20.** Explain root selection, forwarding roles and failover.

1. Open Lab 17. Choose STP view. On each switch run `show spanning-tree`. Record the root and blocked link/port; justify the need for a loop-free forwarding tree.
2. Ping from PC 1 to 192.168.1.11. Select a forwarding inter-switch link and toggle it off; run a new ping and inspect the recalculated tree. Restore the link.
3. Open Lab 18. Use Configure spanning tree to lower a non-root bridge priority to 0. Predict and verify the new root.
4. Explain why the simulator recalculates immediately, while real STP convergence involves protocol exchanges and timing.

**Submit:** Before/after root and forwarding-role table, evidence of connectivity and a model limitation.

## Exercise 6: DHCP and relay (30 min)
**Labs 22, 23, 27.** Explain the DORA exchange, lease exhaustion and relay operation.

1. Open Lab 22. On PC 1 run `ipconfig /renew`. Use DHCP filter to record Discover, Offer, Request, ACK; inspect the UDP ports and transaction ID. Export the trace before another command.
2. Run `ipconfig /all`; record address, mask, gateway and DNS values. On Server 1 use `show dhcp leases`.
3. Open Lab 23. Renew PC 1 then PC 2. Explain the second result. Release PC 1 with `ipconfig /release` and renew PC 2.
4. Open Lab 27. Renew PC 1. Record the assigned subnet and server location; test `ping 192.168.30.2`.

**Submit:** DORA event table, exhaustion/renew observations, and an explanation of why relay is needed.

## Exercise 7: DNS and troubleshooting (25 min)
**Labs 29–31.** Separate name resolution from IP reachability.

1. Open Lab 29. On PC 1 run `nslookup web.campus.test`. Record the resolved address. Inspect DNS filter and application data.
2. Open Lab 30. Ping `www.campus.test` twice; compare cache behavior and use `ipconfig /displaydns`.
3. Open Lab 31. Run `ping 192.168.1.2` and `nslookup web.campus.test`. Inspect PC 1 configuration with `ipconfig /all`. Correct its DNS server to the actual server's address using Configure network services or `dns-server 192.168.1.2`.
4. Repeat the name lookup and explain why the original IP test could succeed.

**Submit:** Name-resolution trace, cache evidence and repair explanation.

## Exercise 8: UDP delivery and loss (25 min)
**Labs 33–35.** Observe connectionless delivery, port demultiplexing and controlled loss.

1. In Lab 33, PC 1: `udp send 192.168.1.2 9000 "hello"`. On Server 1: `show udp received`. Record the message and source/destination ports.
2. In Lab 34, repeat the send; inspect the ICMP error compared to the first lab.
3. In Lab 35 send five distinct messages (e.g., "one", "two", etc.). Compare attempted sends with the server's recorded inbox. Explain why UDP does not retransmit automatically.

**Submit:** A send/receive table, closed-port trace and reason for missing messages.

## Exercise 9: TCP handshake and reliable data (35 min)
**Labs 36, 38, 39, 45.** Explain state, sequence numbers, acknowledgment and retransmission.

1. In Lab 36, PC 1: `tcp connect 192.168.1.2 8080`. Record the connection ID (normally 1 in a fresh lab). Filter TCP events and inspect SYN, SYN+ACK and ACK; record flags in hex and binary.
2. Open Lab 38. Establish TCP again. Send `tcp send 1 "ABCDEFGHIJKLMN"` (replace 1 if your connection ID differs). Inspect the sequence/ACK progression and the payload in hex. On Server 1 run `show tcp received`.
3. In Lab 39, repeat the same connection and transfer. Compare retransmission events and final data. On PC 1 run `show tcp statistics`.
4. In Lab 45 establish a fresh connection, then `tcp close 1`. Inspect the FIN/ACK exchange and state transitions.

**Submit:** Handshake table, sequence/ACK progression, retransmission evidence and explanation of why ACK numbers are cumulative.

## Exercise 10: Flow and congestion control (35 min)
**Labs 41–44.** Distinguish receiver flow control from sender congestion control.

1. In Lab 41 connect to TCP 8080 on Server 1. Send `tcp send 1 "ABCDEFGHIJKLMNOPQRST"`. Inspect `show tcp window` on PC 1. On Server 1 run `tcp read 1 5`; on PC 1 run `tcp resume 1`. Compare advertised capacity and sender progress.
2. In Lab 42 establish a fresh connection. Send `tcp send 1 "ABCDEFGHIJKLMNOPQRSTUVWXYZ123456789"` (35 bytes). Open Teaching > Transport status and inspect the recorded congestion window.
3. In Lab 44 connect and send `tcp send 1 "ABCDEFGHIJKLMNOPQRSTUVWXYZ12345678901234"` (40 bytes). Compare with Lab 42, especially the response to the configured loss. Export TCP congestion history.
4. Explain why a zero advertised window differs from a congestion window reduction.

**Submit:** Window snapshots and congestion history CSV, with a short comparison of the mechanisms.

## Exercise 11: Network security and translation (35 min)
**Labs 52, 55, 61.** Interpret packet policy, connection tracking and PAT.

1. Open Lab 52. On PC 1 test `tcp connect 192.168.30.2 8080`, `ping 192.168.30.2`, and `udp send 192.168.30.2 9000 "test"`. Save the TCP and blocked traffic traces before the next command. On Router 1 use `show access-lists`. Compare permitted and denied traffic.
2. In Lab 55 establish a TCP connection from PC 1 to 192.168.30.2 port 8080. On Router 1 use `show firewall sessions`. Explain why return traffic can be recognized as part of a session.
3. In Lab 61, from PC 1 and PC 2 send UDP to 192.168.30.2 port 9000. On Router 1 run `show ip nat translations`. Compare the original and translated endpoints. Explain why PAT uses ports.

**Submit:** Policy matrix, a tracked session and translation table excerpt.

## Exercise 12: Dynamic routing and Dijkstra (40 min)
**Labs 64, 67.** Calculate shortest paths and explain reconvergence.

1. Open Lab 64. On Router 1 run `show ip ospf neighbor` and `show ip route`. On PC 1 run `tracert 192.168.30.10` and record the selected path.
2. Change Router 1's direct interface cost using `ospf interface eth2 cost 5`. Predict and verify the new route and traceroute.
3. Open Lab 67. Choose Teaching > Dijkstra algorithm explorer, select Router 1 and step through the shortest-path calculation. Before each Next, predict the next settled router and any tentative-distance update.
4. Disable the Router 3 to Router 4 link. Recalculate from topology. Compare the original and new route costs. Export CSV.
5. Explain why the algorithm selects the sum of costs rather than simply the number of hops.

**Submit:** Initial and revised path/cost tables, SPF export, and a written explanation of one relaxation.

## Exercise 13: IPv6 and dual stack (35 min)
**Labs 68–71, 74.** Compare IPv6 Neighbor Discovery with ARP, and observe dual stack.

1. In Lab 68, PC 1: `ping6 2001:db8:1::11`. Filter Neighbor Discovery, record multicast destination, ICMPv6 type and target address. Repeat the ping and compare.
2. Open Lab 69: `ping6 2001:db8:2::11` on PC 1. Inspect switch VLAN assignments and repair the offending access port. Retest.
3. In Lab 70 run `ping6 2001:db8:20::10` and `ping 192.168.2.10` from PC 1. Compare the two protocol traces. In Subnet calculator calculate 2001:db8:20::10/64.
4. Open Lab 74. Repair dual-stack VLAN connectivity, check objectives and export the report.

**Submit:** Neighbor Discovery field table, IPv4/IPv6 comparison and Lab 74 report.

## Exercise 14: Integrated campus capstone (50–60 min)
**Lab 46, with Labs 72–74 as optional troubleshooting practice.**

A campus client needs to get an address, resolve a hostname and communicate with a server using both application transports. Demonstrate these functions and diagnose a fault.

1. Open Lab 46. Draw or describe the topology and identify the VLANs and gateway paths. Predict which services should be provided by Server 1.
2. Renew both PCs using `ipconfig /renew`. Record addresses and DNS configurations. From PC 1 resolve `web.campus.test`.
3. From PC 1 send UDP to 192.168.30.2 port 9000, establish TCP to 192.168.30.2 port 8080 and send a 40-byte message. On the server inspect both received-data views.
4. Make one reversible configuration fault (for example disable a link on the client path); test and identify the failure using trace and configuration. Restore it and retest.
5. Save the repaired topology. Explain a difference between the simulator and a physical laboratory, and suggest one real-world verification step.

**Submit:** Saved project, four evidence files (DHCP, DNS, UDP, TCP), fault/repair evidence, and 1–2 paragraphs of reflection.

## Completion checklist

- Predictions made before testing.
- All evidence labeled by lab, device and command.
- Configuration changes saved to a separate project.
- Explanations connect observations to protocol behavior.
- Any completion report has the corresponding saved topology.
- No personal credentials, real network information or screenshots of unrelated systems are included.
