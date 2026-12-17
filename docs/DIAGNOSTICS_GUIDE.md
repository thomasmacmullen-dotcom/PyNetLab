# Visualization and Diagnostics (1.0 Alpha 4)

PyNetLab's diagnostic tools display the actual recorded events of its in-memory model. They do not send network traffic, capture raw packets or measure real elapsed network time.

## Diagnostic timeline and playback

Run a simulated command, for example ping, ping6, nslookup, a DHCP renew, TCP connect or TCP send. The most recent command's events are available under Teaching > Diagnostic timeline / packet inspector. Visual playback controls whether the dock opens automatically; recording still works with that option unchecked.

- Select a recorded event in the list, or use the event slider to seek.
- Play and Pause animate recorded transmissions along the actual topology links. Step advances or finishes the current event, Previous moves back one event, and Restart rewinds to the beginning.
- The moving marker includes a protocol/event label. IPv6 discovery is orange, echo requests blue and replies green; drops are red.
- Combine the protocol filter with free-text search for a device, address, MAC, port, protocol or event message. Results retain their original event order numbers.
- The summary counts matching link transmissions, frame-bearing events and warning/error events. These counts are not unique packet counts or an overall success/failure verdict.
- Export filtered timeline (CSV) saves the visible subset in recorded order, including device names, protocol, VLAN metadata, addresses and messages.

Each new command replaces the previous timeline. Topology rebuilds and configuration operations that clear playback discard the old recording. Playback cannot change simulation state and has no wall-clock timing semantics.

## OSI / fields tab

Select a frame-bearing event and open the OSI / fields tab. Expand a layer/header and select an individual field to see the recorded value and, when a numeric encoding is available, its width, decimal, hexadecimal and binary representation.

The layer tree represents all seven OSI layers, with unrecorded layers clearly labeled. ARP is grouped with the data link layer, ICMP/ICMPv6 and neighbor discovery with the network layer, UDP/TCP with transport, and modeled DHCP/DNS messages with application. The physical layer identifies the simulated cable, not a physical signal. Session and presentation layers are not independently modeled.

Examples of available fields:

- Ethernet source/destination MAC and derived EtherType; 802.1Q VLAN ID where tagged. Switch-local VLAN metadata is separate from the wire tag.
- IPv4/IPv6 source/destination address, version, TTL/Hop Limit and modeled Protocol/Next Header.
- ARP operation, ICMP/ICMPv6 type and code, ICMP sequence if recorded, NDP target.
- UDP and TCP ports; TCP sequence, acknowledgment, flags, window and recorded payload bytes.
- Modeled DHCP/DNS transaction IDs and message fields.

Decimal, hex and binary views show individual field encodings, not contiguous wire bytes. Checksums, unrecorded flags, actual serialized lengths, preamble and FCS are not invented. The data model does not contain a full packet header or exact application wire encoding. TCP payload bytes are recorded and displayed in hex. Some identifiers such as UDP application transaction IDs are model metadata, not protocol wire fields.

## Subnet calculator

Choose Teaching > Subnet calculator. Enter an IPv4 address with CIDR prefix or dotted mask, or an IPv6 address with CIDR prefix. Optionally enter a second address of the same family to compare subnet membership. Select Calculate.

The output includes the network, mask, mathematical address range and count, IPv4 wildcard/broadcast/usable range where applicable, and the network/host bit boundary in color. IPv4 /31 uses point-to-point address semantics and /32 represents a single address. IPv6 has no broadcast; its range/count is mathematical, not an assignable-host count. /0 and IPv6 /128 are supported without enumerating addresses.

## Classroom exercises using existing labs

- Lab 13: inspect an 802.1Q tagged event and compare VLAN IDs with untagged events.
- Lab 36: find SYN, SYN+ACK and ACK, then inspect flags, ports and sequence numbers.
- Lab 38: send a short TCP message and compare the recorded payload hex with the text.
- Lab 69: filter Neighbor Discovery and warnings, repair the VLAN mismatch, then compare results.
- Subnet calculator: compare 192.168.1.70/26 with 192.168.1.126 and 192.168.1.128; repeat with an IPv6 /64.

Project format 11 and the existing 76 labs are unchanged.
