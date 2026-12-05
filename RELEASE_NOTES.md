# PyNetLab v0.6: Network Segmentation and Spanning Tree

Stable version, December 5, 2026.

## Changes since v0.5

- Named VLANs, configurable access ports, isolated broadcast domains and VLAN-specific MAC tables.
- Modeled 802.1Q trunks, tag insertion/removal, allowed VLAN lists and native VLAN mismatch diagnostics.
- Router-on-a-stick, logical IPv4 interfaces, per-subinterface ARP, connected/static route integration.
- Common spanning tree with root election, port costs, designated/root/alternate roles, loop prevention and instantaneous reconvergence.
- Four teaching views, dynamic topology labels, legend, eight playback filters, network summaries, full trace export and fit-to-topology.
- 22 classroom example projects and educator/student guides; academic citation metadata and community documentation.
- Format 6 with backward migration of formats 1–5; no additional runtime dependencies.

## Validation

RC1: 85 automated tests passed in GitHub Actions, including connectivity checks across all 22 examples, GUI teaching views, persistent router console context and migration of formats 1–6. Stable metadata changes do not add protocol features.

## Known limitations

The simulator models educational protocol behavior rather than actual wire packets. STP is a converged common tree, not timed BPDU exchange. There is no PVST/RSTP, link aggregation, dynamic routing, IPv6 or transport/application service simulation. Exports are text, not PCAP or automatic grades. A formal license is pending.

## Upgrade

Extract to a new folder, install requirements if necessary and run `python run.py`. Save migrated projects separately from older-version originals. Start with `examples/20_segmented_campus.json` to exercise the new features.
