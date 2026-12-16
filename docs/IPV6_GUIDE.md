# IPv6 teaching guide

Alpha 2 models static IPv6 alongside existing IPv4. Enable IPv6 explicitly per host or router interface. Each enabled interface receives a deterministic modified EUI-64 link-local address; optionally configure one non-link-local unicast address with a prefix length. IPv6 is disabled by default for older projects.

## Configuration

Select a PC, server or router and choose Teaching > Configure IPv6 on selected device. Enable the appropriate interfaces, supply an address/prefix or leave it blank for link-local only. Hosts can have a default gateway; routers use static routes. The dialog validates the entire configuration before accepting it.

Console equivalents:

- `ipv6 enable eth0` enables link-local-only IPv6.
- `ipv6 address eth0 2001:db8:1::10/64` enables an address and prefix.
- `ipv6 address eth0 none` removes the global address but retains link-local.
- `ipv6 gateway 2001:db8:1::1` configures a host's on-link default gateway; a router's link-local gateway is also accepted.
- `ipv6 route 2001:db8:20::/64 2001:db8:12::2 eth1` configures a router static route (optional metric, default 1).
- `no ipv6 route 2001:db8:20::/64 2001:db8:12::2 eth1` removes a route.
- `ipv6 gateway none` clears a host gateway. Remove dependent routes or gateways before disabling an interface with `ipv6 disable eth0`.
- `show ipv6 interface`, `show ipv6 route`, `show ipv6 neighbors`, `clear ipv6 neighbors`.
- `ping6 2001:db8:1::11` or `ping -6 2001:db8:1::11`.
- Specify an interface for a router's link-local destination: `ping6 fe80::1234 eth0` (substitute an actual link-local address).
- `ping6 2001:db8:20::10 -i 1` demonstrates exhausted Hop Limit.

## Classroom experiments

Lab 68: compare cold and warm cache using Neighbor Discovery playback. Inspect the solicited-node multicast address and 33:33 Ethernet multicast destination. Lab 69: fix VLAN isolation. Lab 70: compare IPv4 ARP with IPv6 Neighbor Discovery and a link-local gateway. Lab 71: compare connected versus static routing, return path failure and Hop Limit.

## Model scope

IPv6 data and neighbor resolution traverse the actual simulated Ethernet switching paths, with VLAN, STP and port security. Neighbor Solicitation is sent with Hop Limit 255, sourced from the modeled link-local address; only interfaces in the solicited-node group receive it, and the target responds with a unicast Neighbor Advertisement. Cache entries are simplified and invalidated on configuration/link changes; no timers, NUD state machine, DAD probing, MLD, Router Advertisements, SLAAC or DHCPv6. Duplicate responders on a local segment are reported during resolution. ICMPv6 echo requests and replies are modeled; Hop Limit exhaustion produces a diagnostic, not a separate routed error packet. Link-local traffic cannot cross routers. One configured non-link-local address per interface. No IPv6 extension headers, fragmentation, TCP/UDP/DNS over IPv6, IPv6 ACL/firewall/NAT or OSPFv3. IPv4 security policies remain IPv4-only; do not interpret them as dual-stack protection.

Project format 10 persists IPv6 interface, gateway and static-route configuration. Neighbor caches, derived routes and playback are runtime-only. Formats 1–9 migrate without automatically enabling IPv6.
