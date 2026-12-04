# PyNetLab v0.5: IPv4 Routing and Internetworking

Draft for stable publication after RC1 validation.

Version 0.5 adds explicit network interfaces and cable endpoints, connected/static/default routing, longest-prefix matching, multi-router IPv4 forwarding, router configuration and console commands, TTL-aware ping and traceroute, modeled ICMP errors, packet inspection and ten classroom example networks.

Existing format 1 projects migrate to format 2. Preserve a backup for use with 0.4. No additional runtime dependencies beyond PySide6.

Known limitations: simplified in-memory IPv4/ICMP model, recorded playback rather than real-time packet capture, one probe per traceroute hop, deterministic route ties rather than ECMP, no VLANs or STP.

Next planned milestone: VLANs and Spanning Tree.
