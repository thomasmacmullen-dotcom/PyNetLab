# Student guide

### Finding a laboratory

The startup welcome screen lists recent saved projects and lets you filter bundled labs by topic, number or keyword. Choose a lab and select Open lab as working copy. Save to your own file before submitting; the built-in examples cannot be overwritten through Save. Return to the browser using File > Welcome and lab browser.

Install dependencies from requirements.txt and launch with `python run.py`. Open an example with File > Open. Save a separate copy before editing. Select devices to edit properties; Connect devices attaches physical ports.

Select a device in the console and enter `help`. Useful commands include `ipconfig`, `arp -a`, `ping <IP>`, `tracert <IP>`, `show ip route`, `show vlan brief`, `show interfaces trunk` and `show spanning-tree`.

Use the View selector to inspect Physical, VLAN, STP and IP information. Hover over labels for details. Teaching > Fit topology fits the workspace. Playback filters, Play and Step help isolate relevant events. Filtering does not rerun the simulation.

For each exercise, predict, test, inspect, change one setting and retest. Export the last trace and configuration summary from Teaching if requested. Explain why the observed result occurred. Submit a saved topology and evidence as directed by your instructor.

## Transport experiments

Select a host and Configure transport. Set listeners, MSS, receive buffer and optional Reno before connecting. Use `tcp connect`, `tcp send`, `show tcp received`, `show tcp window`, `show tcp congestion`, `udp send`. Teaching > Transport status shows connection-direction diagrams, actual history and UDP inbox. For zero-window labs, read from the receiving endpoint (`tcp read ID [bytes]`) then resume from the sender (`tcp resume ID`). Export congestion CSV from Teaching. See [Transport guide](TRANSPORT_GUIDE.md). Diagrams show snapshots; playback is recorded, not live.


## Security and dynamic routing experiments

Select a router or switch and use Advanced configuration. Click OK to validate and apply all staged settings, or Cancel to discard. Teaching > Security and routing status displays live protocol state without modifying playback. For OSPF, open Teaching > Dijkstra algorithm explorer, select a root router and step through the algorithm. Recalculate explicitly after editing topology. Save configuration separately from exported CSV or traces; runtime state is not saved. See the [security and routing guide](SECURITY_ROUTING_GUIDE.md) and [lab catalog](LAB_CATALOG.md).

### Undo, redo and recovery

Use the Edit menu to undo or redo configuration changes. Undo and redo restore saved-project configuration rather than runtime tables; re-run your commands to regenerate protocol evidence. An asterisk means the current configuration differs from the last save. You can save, discard or cancel when opening another project or closing the editor. After unexpected termination, accept the recovery prompt to recover an unsaved copy, then save it yourself. Recovery snapshots may not include the very latest edit.

### IPv6 fundamentals

Select an IP device and use Teaching > Configure IPv6 on selected device. Select IPv6 in View, and use IPv6, Neighbor Discovery and ICMPv6 playback filters. Open labs 68–71 for exercises. Save upgraded format-11 copies separately from older projects. See the [IPv6 guide](IPV6_GUIDE.md).

## Workbook and keyboard support

Use Help > Student workbook for the guided sequence, or open [the workbook](STUDENT_WORKBOOK.md). For keyboard-based selection and textual alternatives see [Keyboard and accessibility](ACCESSIBILITY.md). The [packaging guide](PACKAGING_GUIDE.md) describes native packages; students need not install Python when using a compatible bundle.
