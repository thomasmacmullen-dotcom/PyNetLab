# PyNetLab 0.5 Beta 1: Diagnostics

PC and router commands: `ping <IP> [-i TTL]`, `tracert <IP> [-h max-hops]`. PC `route print` displays on-link and default routes. Traceroute uses individual TTL-limited simulated echo probes and only identifies hops when the simulated ICMP response returns. Error frames carry simulated ICMP type/code and a quoted-packet summary, not serialized bytes. Router pings select the outgoing interface address. Ten examples are in `examples/`. Same-subnet default-TTL PC ping retains the established LAN engine. Format remains 2.

# PyNetLab 0.5 Alpha 3: Static Routing

Configure routes using the router properties dialog or router console. Syntax: `ip route <CIDR> <next-hop> <interface> [metric]`; remove with `no ip route <CIDR> <next-hop> <interface>`. Connected routes win equal-prefix ties; static ties use metric then deterministic interface/next-hop ordering. Invalid or administratively disabled static routes are inactive. Default routes use 0.0.0.0/0. Project format 2 accepts older files without static_routes. Traceroute, router-originated ping and simulated ICMP error packets remain deferred.

# PyNetLab 0.5 Alpha 2: Connected IPv4 Routing

Configure two router interfaces on different subnets and set each PC's default gateway to its local router interface. Ping between PCs, then inspect route, TTL and re-encapsulation events. Static routes, router-originated ping and actual ICMP error packets are deferred. Project format remains 2.

# PyNetLab 0.5 Alpha 1: Interface Architecture

Development milestone: explicit cable endpoints, PC/switch/router interfaces, deterministic MAC addresses, port configuration and format-1 migration. IPv4 forwarding was introduced in Alpha 2. Save migrated projects under a new filename if you need to reopen them in v0.4.

# PyNetLab 0.4 — Network Simulator

PyNetLab is a Python desktop application for visually building network topologies and exploring basic switched Ethernet/IPv4 behavior. Version 0.3 adds an in-memory educational simulation engine and a workstation command console. **It does not send real network traffic.**

## What's new in 0.4

- Visual playback of recorded Ethernet transmissions, receives, switch decisions and failures.
- Color-coded moving markers on actual cables, event timeline, click-to-inspect, play/pause/step/restart/stop and speed adjustment.
- Packet inspector shows simulated Ethernet, ARP, IPv4 and ICMP fields.
- Enable Visual playback, run a ping, then use Play or Step in the Packet playback dock.
- Playback replays completed simulations; learned tables already reflect the completed command. Broadcast branches are shown sequentially, not as a timing-accurate simultaneous transmission.
- Editing a topology or issuing another command clears playback. No real packets are sent.
- Project format remains unchanged.

## Features from 0.3

- Frame-driven switching with cable IDs as logical ports, MAC learning, filtering and flooding.
- Select cables or devices and delete them; select cables and toggle link state.
- Select a switch and click MAC table to inspect learned entries.
- `arp -d` clears the selected PC cache; `reset` clears all learned tables.
- Existing project files load with links enabled by default.
- Cyclic switch domains are rejected until STP is implemented.

## Features retained from 0.2

- Simulated `ping <IPv4 address>` between PCs on the same IPv4 subnet
- ARP request/reply and per-PC ARP cache
- Stable locally-administered MAC addresses for simulated devices
- Switch MAC learning and unicast/broadcast trace messages
- `ipconfig`, `arp -a`, and `help` commands
- Select which PC is issuing commands
- Optional packet/switching trace in the Simulation Console
- Networking engine remains separate from the PySide6 GUI

## Supported simulation scope

The first simulator milestone intentionally supports a small LAN:

- PC-to-PC ping on the same IPv4 subnet
- A direct PC-to-PC cable or a path through one or more switches
- ARP cache behavior and basic switch MAC learning
- Up to 10 echo requests per command

Not implemented yet: router forwarding, VLANs, DHCP, DNS, TCP/UDP applications, realistic timing, collision domains, or real packet capture. A router in the path or a destination on another subnet is reported as unsupported rather than silently treated as reachable.

## Requirements

- Windows 10 or Windows 11 (64-bit)
- Python 3.10 or newer
- Internet access during setup to install PySide6

## Windows setup

1. Clone the repository (`git clone https://github.com/thomasmacmullen-dotcom/PyNetLab.git`) or download the branch ZIP from GitHub.
2. Open **PowerShell** in the extracted repository folder (the folder containing `run.py`).
3. Create and activate a virtual environment:

   ```powershell
   py -3 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   If PowerShell blocks activation, use Command Prompt and run `.venv\Scripts\activate.bat`, or invoke `.venv\Scripts\python.exe` directly.

4. Install dependencies:

   ```powershell
   python -m pip install --upgrade pip
   python -m pip install -r requirements.txt
   ```

5. Launch the application:

   ```powershell
   python run.py
   ```

## First ping lab

1. Add two PCs and one switch.
2. Use **Connect devices** and connect `PC 1` to `Switch 1`, then `Switch 1` to `PC 2`.
3. Select PC 1 and set its IP address to `192.168.1.10`, subnet mask to `255.255.255.0`.
4. Select PC 2 and set its IP address to `192.168.1.20`, subnet mask to `255.255.255.0`.
5. In the bottom **Simulation Console**, choose PC 1 in **Run as**.
6. Enter `ping 192.168.1.20` and click **Run** (or press Enter).
7. Keep **Show packet trace** checked to inspect ARP, switch learning, and ICMP Echo Request/Reply events.
8. Run the ping again. The trace should report an ARP cache hit instead of repeating ARP discovery.
9. Try `ipconfig`, `arp -a`, and `help`.

The first two PCs receive example addresses automatically, but explicitly setting the values above makes the lab repeatable.

## Commands

| Command | Purpose |
|---|---|
| `ping 192.168.1.20` | Simulate four ICMP echo requests by default |
| `ipconfig` | Show the selected PC's IPv4 settings and simulated MAC address |
| `arp -a` | Display the selected PC's simulated ARP cache |
| `help` | List available commands |

## Project structure

```text
pynetlab_v0_3/
├── README.md
├── requirements.txt
├── run.py
├── pynetlab/
│   ├── __init__.py
│   ├── app.py
│   ├── commands.py       # simulated workstation command interpreter
│   ├── graphics.py       # Qt device and cable graphics
│   ├── main_window.py    # desktop GUI and Simulation Console
│   ├── models.py         # Qt-independent topology data structures
│   ├── networking.py     # Qt-independent ARP/ICMP/L2 simulation
│   └── storage.py        # JSON project persistence
└── test/
    ├── test_gui_smoke.py
    ├── test_models.py
    └── test_networking.py
```

## Tests

Run all tests (including the GUI smoke test; install dependencies first):

```powershell
python -m unittest discover -s test -p "test_*.py" -v
```

The GUI smoke test requires PySide6 and a graphical desktop session. On Windows, run it from the activated virtual environment. The networking engine tests do not require PySide6.

## Architecture notes

- `models.py` stores devices and cables and remains independent of Qt.
- `networking.py` simulates addressing, ARP, switch MAC learning, and ICMP without opening sockets or sending packets.
- `commands.py` translates console input into simulator calls.
- `main_window.py` provides the PySide6 desktop interface.
- `storage.py` retains the Version 0.1 JSON topology format, so existing `.pynetlab.json` projects remain compatible.
