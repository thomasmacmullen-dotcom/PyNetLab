# PyNetLab v1.0: An Interactive Network Laboratory

PyNetLab is a lightweight Python/PySide6 educational network simulator for undergraduate networking courses. Build topologies, configure devices, run simulated console commands and inspect recorded protocol events. No real packets are sent.

Version 1.0 is the first major stable source release. It includes a 14-exercise workbook, 76 labs, IPv6 fundamentals, classroom activities, interactive diagnostics, keyboard navigation and MIT-licensed original code and documentation. The v0.9 stable release and frozen v0.6 research baseline remain available.

## Distribution

Version 1.0 is a source-only stable release. Install the dependencies and run the application using the instructions below. GitHub Actions builds Windows x86-64, Linux x86-64 and macOS arm64 evaluation packages for technical validation; those binaries are not approved public release assets. See the [packaging guide](docs/PACKAGING_GUIDE.md).

## Quick start

Install Python 3.11 (the tested version), then run the following commands from the extracted source directory:

```sh
python -m pip install -r requirements.txt
python run.py
```

On startup, use the welcome screen to start a blank topology, open a project, reopen recent projects, or search and filter the 76 bundled labs. Opening a bundled lab starts an unsaved working copy; Save asks for a new file outside the examples folder. Reopen the welcome screen from File > Welcome and lab browser. You can turn off the startup screen there. Select a device and use the console `help` command. Use Teaching > Fit topology to fit the workspace and playback filters to isolate events.

## Editor safety

Use Edit > Undo topology edit (Ctrl+Z) or Redo topology edit (Ctrl+Y or Ctrl+Shift+Z). Configuration changes and a complete drag are grouped into individual history entries; read-only commands do not create entries. Up to 100 configuration snapshots are retained in memory. Undo/redo resets simulator runtime (including packet playback and derived protocol state), but does not alter saved files. An asterisk indicates unsaved configuration; opening, creating or closing a project prompts to Save, Discard or Cancel. Native text fields retain their normal editing shortcuts.

Dirty projects are written to a local recovery snapshot about 1.5 seconds after an edit. The next launch checks for available snapshots; File > Recover unsaved project can also reopen them as unsaved copies. Successful saves, explicit discards and returning to the saved state clear the current snapshot. Snapshots do not contain live protocol state and may lag the most recent edit if the application terminates abruptly.

## Features

- Ethernet switching, MAC learning, ARP, ICMP ping and traceroute.
- Connected/static IPv4 routing, longest prefix matching, VLANs, 802.1Q trunks, router-on-a-stick and common-tree STP.
- DHCP client/server, relay, pools, reservations and exclusions; DNS A, CNAME and PTR with positive TTL cache.
- UDP listeners and deterministic loss; TCP handshake, termination, reliable transfer, flow control and simplified Reno congestion control.
- Standard and extended ACLs, stateful firewall, switch port security, static/dynamic NAT and TCP/UDP PAT, DHCP snooping and Dynamic ARP Inspection.
- Single-area OSPF with weighted, deterministic Dijkstra shortest-path routing, link failure and reconvergence.
- Graphical advanced configuration, live read-only security/routing and transport dashboards, and interactive Dijkstra explorer with step playback and CSV export.
- Seven topology views, 27 event filters and 76 example projects (numbered 01 through 74, including 16b and 16c). Project format 11 can open formats 1 through 10; save upgraded copies separately.

- Static IPv6 interfaces, automatic link-local addresses, Neighbor Discovery, ICMPv6 echo, connected/static IPv6 routing and dual-stack labs. See the [IPv6 guide](docs/IPV6_GUIDE.md).

## Visualization and diagnostics

Use Teaching > Diagnostic timeline / packet inspector after running a command; filter/search events, seek, inspect individual modeled fields in hex and binary and export CSV. Teaching > Subnet calculator provides IPv4 and IPv6 subnet arithmetic with colored network/host bits. See the [diagnostics guide](docs/DIAGNOSTICS_GUIDE.md).

## Classroom activities

Open labs 72–74 from the Classroom activities category, or create your own activity via Teaching > Classroom activity and Instructor view. Checks run on isolated configuration copies; results are formative, not secured grades. See the [classroom guide](docs/CLASSROOM_ACTIVITY_GUIDE.md).

## Try the Dijkstra explorer

Open [lab 67](examples/67_dijkstra_explorer.json). Choose Teaching > Dijkstra algorithm explorer and select Router 1. Step through the relaxation table to watch tentative distances improve. The final router distances are 0, 7, 9, 13 and 15. The destination LAN route costs 16 including the advertising interface cost. Disable the Router 3 to Router 4 link and explicitly recalculate to compare the new results. Export CSV for a worksheet or assessment.

For a transport experiment, open [lab 38](examples/38_tcp_data_transfer.json), select PC 1 and execute:

```text
tcp connect 192.168.1.2 8080
tcp send 1 "Hello, Server!"
show tcp window
```

Select Server 1 and run `show tcp received`. Teaching > Transport status shows recorded state.

## Documentation

- [Student workbook](docs/STUDENT_WORKBOOK.md)
- [Instructor workbook](docs/INSTRUCTOR_WORKBOOK.md)
- [Curriculum map](docs/CURRICULUM_MAP.md)
- [Classroom deployment checklist](docs/CLASSROOM_DEPLOYMENT.md)
- [Keyboard and accessibility guide](docs/ACCESSIBILITY.md)

- [Student guide](docs/STUDENT_GUIDE.md)
- [Educator guide](docs/EDUCATOR_GUIDE.md)
- [Laboratory catalog](docs/LAB_CATALOG.md)
- [Network services guide](docs/NETWORK_SERVICES_GUIDE.md)
- [Transport guide](docs/TRANSPORT_GUIDE.md)
- [Security and dynamic routing guide](docs/SECURITY_ROUTING_GUIDE.md)
- [Release notes](RELEASE_NOTES.md)
- [Changelog](CHANGELOG.md)
- [Citation](CITATION.cff)

## License and release status

Original PyNetLab code and documentation are available under the [MIT License](LICENSE). Qt for Python, Python and other bundled components have separate licenses; see [third-party notices](packaging/THIRD_PARTY_NOTICES.md). The stable source release is separate from native-binary redistribution, which remains a review gate. See the [release checklist](docs/RELEASE_CHECKLIST.md).

## Tests

```sh
python -m unittest discover -s test -v
```

Set `QT_QPA_PLATFORM=offscreen` for headless GUI testing. GitHub Actions runs the full suite on pushes and pull requests.

## Model scope

Deterministic in-memory simulation with completed-command playback and snapshots. No real sockets, physical congestion queues, timed STP or OSPF convergence, adaptive RTO, SACK, ECN or live TCP scheduling. Reno uses a simplified single-loss teaching model; zero-window recovery requires explicit read/resume. Security mechanisms are educational models rather than vendor implementations. OSPF control-plane events are computed, not actual protocol packets. Runtime connections, learned state, counters and derived routes are not persisted. Consult the guides for protocol-specific limitations. PyNetLab original code and documentation are MIT-licensed; separate third-party dependency licenses apply.

The v0.6 tag remains the frozen CCSC Central Plains 2027 research baseline. Cite that version for research conducted with that baseline; do not substitute results from later versions.
