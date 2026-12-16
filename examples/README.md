# Example networks

Open a JSON project using File > Open, then Teaching > Fit topology. See the [complete lab catalog](../docs/LAB_CATALOG.md) for each destination, learning objective and expected outcome. All 22 projects are simulated. Examples 07, 08, 09, 15 and 16b contain intentional faults.

Use a copy when editing a supplied lab. In the routing loop example use a small TTL to keep playback short. The segmented campus example (20) combines VLANs, trunks, router-on-a-stick and common spanning tree; it is a useful comprehensive release smoke test.

## DHCP labs (0.7 Alpha 2)
21–22: PC 1 `ipconfig /renew`, inspect DHCP filter. 23: renew PC 1 then PC 2 (exhaustion), release PC 1 then renew PC 2. 24: PC 1 receives reserved .105. 25: compare two offers, first server by name selected. 26: renew fails because server is in another VLAN; move its switch port to VLAN 10 to repair. Leases are runtime only. Relay is deferred.

## DHCP relay labs (0.7 Alpha 3)
27: PC 1 `ipconfig /renew` obtains 192.168.10.100 through Router 1 eth0; remove its helper to break allocation. 28: PC 1 and PC 2 obtain 192.168.10.100 and 192.168.20.100 through router subinterfaces. Inspect DHCP filter for giaddr and UDP 67→67; ping the server at 192.168.30.2. Release/renew to repeat.

## DNS labs (0.7 Alpha 4)
29: `nslookup web.campus.test`, `ping web.campus.test`. 30: `ping www.campus.test` twice, `ipconfig /displaydns`, flush and repeat; `nslookup 192.168.1.2` for PTR. 31: IP ping works but DNS initially fails; `dns-server 192.168.1.2` repairs it. 32: renew both DHCP clients, then ping `web.campus.test` through the routed campus.

## v0.8 transport labs

Projects 33–46 cover UDP, TCP handshake/refusal/termination, reliable transfer, flow control, Reno and integrated campus transport. See [Transport guide](../docs/TRANSPORT_GUIDE.md).


- **62 DHCP snooping**: Trusted server port, DHCP ACK bindings, ARP inspection on VLAN 1.
- **63 Dynamic ARP Inspection**: Static sender bindings, a simulated false ARP claim, and a protected/unprotected comparison.

- **64 OSPF shortest path**: Weighted triangle; compare Dijkstra path cost to hop count.
- **65 OSPF link failure**: Diamond topology; automatic failover, recovery and route withdrawal.
- **66 OSPF VLAN adjacency**: Switch VLAN membership and passive-interface effects on adjacency.

- **67 Dijkstra explorer**: Five-router weighted graph with multiple tentative-distance improvements, a failure experiment and exportable calculation steps.
