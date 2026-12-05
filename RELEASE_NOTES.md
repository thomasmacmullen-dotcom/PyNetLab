# PyNetLab v0.6 RC1: Network Segmentation and Spanning Tree

Release candidate, December 5, 2026.

## Changes since v0.5

- Named VLANs, configurable access ports, isolated broadcast domains and VLAN-specific MAC tables.
- Modeled 802.1Q trunks, tag insertion/removal, allowed VLAN lists and native VLAN mismatch diagnostics.
- Router-on-a-stick, logical IPv4 interfaces, per-subinterface ARP, connected/static route integration.
- Common spanning tree with root election, port costs, designated/root/alternate roles, loop prevention and instantaneous reconvergence.
- Four teaching views, dynamic topology labels, legend, eight playback filters, network summaries, full trace export and fit-to-topology.
- 22 classroom example projects and educator/student guides; academic citation metadata and community documentation.
- Format 6 with backward migration of formats 1–5; no additional runtime dependencies.

## Validation

Beta 1 baseline: 82 tests passed, including all 22 examples, in GitHub Actions. RC1 adds three regression methods for GUI teaching views, router console context and formats 1–6. RC1 validation must be checked against its own commit before stable publication.

## Known limitations

The simulator models educational protocol behavior rather than actual wire packets. STP is a converged common tree, not timed BPDU exchange. There is no PVST/RSTP, link aggregation, dynamic routing, IPv6 or transport/application service simulation. Exports are text, not PCAP or automatic grades. A formal license is pending.

## Upgrade

Extract to a new folder, install requirements if necessary and run `python run.py`. Save migrated projects separately from older-version originals. Start with `examples/20_segmented_campus.json` to exercise the new features.
