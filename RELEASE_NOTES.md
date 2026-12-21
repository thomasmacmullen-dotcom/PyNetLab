# PyNetLab v1.0 Stable

First major stable source release, prepared December 20, 2026, following maintainer acceptance of RC1.

## Highlights since v0.9

- Welcome screen, searchable 76-lab browser, protected working copies, undo/redo and unsaved recovery.
- Static IPv6 addressing and routing, Neighbor Discovery, ICMPv6 and dual-stack educational labs.
- Classroom activity instructions, formative objective checks and local completion reports.
- Seven-layer OSI packet-field inspector, event search and filters, timeline exports, and IPv4/IPv6 subnet calculator.
- Fourteen guided student exercises, instructor companion, curriculum map, keyboard alternatives and deployment guide.
- MIT license for original project code and documentation, citation metadata and native evaluation build automation.

## Validation and compatibility

RC1 passed 372 automated tests on all three native targets and the maintainer reported all manual acceptance tests passed. The stable promotion changes version and documentation, not simulation behavior. Current format 11 reads formats 1 through 10; save upgraded files separately. No real packets are sent. The v0.9 stable release and frozen v0.6 research baseline are preserved separately.

## Distribution and scope

The stable release is source-only. See README.md for setup and LICENSE for original code/documentation. Qt/PySide6 and other dependencies have separate licenses. Unsigned native builds remain evaluation artifacts pending redistribution review; classroom pilot testing and comprehensive accessibility validation remain outstanding.

# PyNetLab v1.0 RC1: Release Candidate

Feature-frozen evaluation build. Retains all 76 laboratories, 14 guided exercises, project format 11 and existing simulation behavior. The maintainer selected MIT for original project code and documentation. Native packages include the license, expanded build and dependency inventories, upstream source references and a packaged smoke-test report. No new networking features or project format changes. Public stable binary redistribution, actual classroom deployment and comprehensive accessibility validation remain separate review gates. See [release checklist](docs/RELEASE_CHECKLIST.md).

# PyNetLab v1.0 Beta 2: Instructional Readiness

Development build. Adds the student workbook (14 guided exercises), instructor companion, curriculum map covering all 76 bundled laboratories, classroom deployment checklist and keyboard/accessibility guide. New Edit menu actions select Ethernet links and devices, connect named devices and focus the console without canvas clicks. Help opens the workbook and keyboard guide as modeless dialogs. Named controls and textual selection status improve navigation; full assistive-technology support and real classroom readiness have not yet been validated. Format 11 and existing simulation behavior are unchanged. Native beta packages remain unsigned; source license selection deferred until RC1.

# PyNetLab v1.0 Beta 1: Distribution and Packaging

Development build. Native portable packages via PyInstaller and GitHub Actions, includes all 76 labs and documentation, branded icon, About dialog, resource lookup independent of working directory, SHA-256 checksum and packaged smoke-test report. Windows x86-64, Linux x86-64 and macOS arm64 target matrix. Test builds are unsigned for public distribution and not production installers. Source license selection deferred until RC1; dependency license review remains pending. Existing project format 11 and networking behavior unchanged. See [packaging guide](docs/PACKAGING_GUIDE.md).

# PyNetLab v1.0 Alpha 4: Visualization and Diagnostics

Development build. Adds a seven-layer OSI packet field inspector, per-field decimal/hex/binary representations, searchable diagnostic timeline, event seeking and previous navigation, labeled packet animation, event summary counters and filtered CSV export. Includes an IPv4/IPv6 subnet calculator with network/host bit visualization. Existing format 11, 76 labs and protocol behavior are unchanged. All visualizations represent modeled events rather than actual raw traffic. See [diagnostics guide](docs/DIAGNOSTICS_GUIDE.md).

# PyNetLab v1.0 Alpha 3: Classroom Activity Framework

Development build. Embeds classroom instructions and weighted objectives in project format 11 (reads formats 1–10). Includes student and instructor views, graphical objective authoring, isolated checks and text completion reports, plus three activities (72–74). Student and instructor views are not security roles; reports are formative evidence rather than authenticated grades. Existing IPv4/IPv6 protocol behavior is unchanged. See [classroom guide](docs/CLASSROOM_ACTIVITY_GUIDE.md).

# PyNetLab v1.0 Alpha 2: IPv6 Fundamentals

Development build. Adds static IPv6 configuration and automatic MAC-derived link-local addresses, simulated Neighbor Solicitation and Advertisement, separate neighbor cache, ICMPv6 echo, connected/static routing with Hop Limit and longest prefix, and dual-stack operation. Includes four labs (68–71), one IPv6 topology view, three IPv6-related playback filters, a teaching menu configuration dialog and console commands. Project format 10 reads formats 1–9; retain original copies because v0.9 cannot read format 10. IPv4 security policies and application protocols do not apply to IPv6; shared Ethernet VLAN, STP and port-security logic does. See [IPv6 guide](docs/IPV6_GUIDE.md) for model limitations.

# PyNetLab v1.0 Alpha 1 Update 1: Editor Safety and Polish

Development build. Adds up to 100 topology history snapshots, undo/redo for configuration edits, grouped device drags, unsaved-state indicators and Save/Discard/Cancel prompts on replacement or exit. Recovery snapshots are written locally after a 1.5-second delay and offered at startup or via File > Recover unsaved project. Recovered projects are unsaved copies. Runtime state is not undoable or recovered. Adds compact, type-specific equipment symbols. No protocol, dependencies or project format changes.

# PyNetLab v1.0 Alpha 1: Welcome and Laboratory Browser

Development build, not a stable release. Includes a startup welcome screen, search and topic filtering of all 69 labs, recent project history and working-copy protection for bundled examples. Use File > Welcome and lab browser to reopen it. The startup preference is stored locally with recent files; missing files are omitted. The existing simulator is unchanged. Undo/redo, recovery and further visual polish are deferred to later milestones. Project format 9 retained.

# PyNetLab v0.9: Network Security and Dynamic Routing

Stable release prepared December 15, 2026, following maintainer acceptance of RC1.

## Highlights since v0.8

- Standard and extended IPv4 ACLs, stateful firewall, switch port security, NAT/PAT, DHCP snooping and Dynamic ARP Inspection.
- Single-area OSPF and Dijkstra SPF with cost changes, failure recovery and route withdrawal.
- Graphical advanced configuration and modeless security/routing monitoring.
- Interactive Dijkstra algorithm explorer using the actual SPF implementation, including step navigation, relaxations, comparison and CSV evidence.
- 21 additional lab projects (69 total), six topology views, 24 playback filters, project format 9.

## Validation

RC1 passed all 307 automated tests in both GitHub Actions workflows and the maintainer passed all manual acceptance checks. Coverage includes all 69 project file round-trips, migration from formats 1–8, and combined security/routing behavior. The stable preparation changes version and documentation only.

## Compatibility and limits

Formats 1–8 open in format 9; retain separate copies when upgrading. Runtime state is not saved. PyNetLab sends no real traffic. See the [security and routing guide](docs/SECURITY_ROUTING_GUIDE.md) and [transport guide](docs/TRANSPORT_GUIDE.md) for model limitations. Formal software license selection remains pending. The previous v0.8 release and frozen v0.6 research baseline are unchanged.

## Prior releases

# PyNetLab v0.8: Transport Layer

Stable release prepared December 10, 2026.

## Changes since v0.7

Generalized UDP; TCP establishment/refusal/termination; byte-oriented segmentation and cumulative ACKs; deterministic data/ACK loss and retransmission; sliding windows and out-of-order buffering; receiver-advertised windows and explicit zero-window recovery; optional Reno slow start, avoidance, fast retransmit and recovery; CSV congestion history; graphical transport configuration, runtime dashboard, transport topology view, native congestion chart and proportional window/buffer diagrams.

48 labs, six views, seventeen filters, format 8, 182 automated test methods. All 48 examples are covered by a load/round-trip regression test; formats 1–8 by a migration regression test. The maintainer accepted RC1 Hotfix 1; all 182 tests passed in both candidate workflows. The stable preparation changes documentation and version labels only.

## Limitations

See README and Transport guide. Explicit read/resume rather than automatic persist probes; fixed simulated timeout; batched single-loss Reno; no real sockets. Runtime state is not persisted. Formal license pending. v0.6 research baseline remains unchanged.

## Previous release

# PyNetLab v0.7: Network Services

Stable release prepared December 8, 2026. The v0.6 tag remains the frozen CCSC Central Plains 2027 research baseline.

## Highlights
- DHCP server/client, DORA, pools, exclusions, MAC reservations, runtime leases and routed relay.
- DNS A, CNAME and PTR records, routed UDP queries/replies, positive TTL caching and hostname diagnostics.
- Graphical service editors, helper configuration, runtime lease/cache/relay tables.
- Five topology views, eleven playback filters, 34 classroom labs, project format 7.

## Validation
Both RC1 GitHub Actions workflows completed successfully; RC1 contains 126 automated test methods. The maintainer accepted the release candidate. Stable metadata changes do not introduce protocol changes.

## Known limitations
All traffic is modeled. DHCP lease duration is metadata; renew repeats DORA; one helper per interface; no relay chaining or Option 82. DNS is local authoritative simulation with positive cache; no external recursion, TCP fallback or DNSSEC. Runtime leases and cache are not saved. UDP probes do not check application listeners. Formal software license selection remains pending.

