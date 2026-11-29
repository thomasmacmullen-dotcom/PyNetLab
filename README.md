# PyNetLab 0.1 — Network Topology Designer

PyNetLab is a small Python desktop application for visually building and saving network topologies. Version 0.1 is the visual foundation: it includes PCs, switches, routers, movable device nodes, cable connections, editable device properties, and JSON project files.

**This version does not simulate packets or implement real networking.** IP addresses and gateways are currently editable labels/properties only. Packet behavior, switching, routing, ARP, and command-line tools are planned for later versions.

## Features

- PySide6 desktop interface with a device palette, topology workspace, and properties inspector
- Add PC, Switch, and Router nodes
- Drag nodes around the grid-based workspace
- Connect two devices using the **Connect devices** tool
- Edit device name, IP address, subnet mask, and default gateway
- Save and reopen `.pynetlab.json` project files
- Separate topology model and JSON storage modules from the Qt user interface

## Requirements

- Windows 10 or Windows 11 (64-bit)
- Python 3.10 or newer
- Internet access during setup to install PySide6

## Windows setup

1. Download and extract the `pynetlab_v0_1.zip` archive.
2. Open **PowerShell** in the extracted `pynetlab_v0_1` folder (the folder containing `run.py`).
3. Create a virtual environment:

   ```powershell
   py -3 -m venv .venv
   ```

4. Activate it:

   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

   If PowerShell blocks activation, you can instead invoke the environment's Python directly in the following steps, or use Command Prompt and run `.venv\Scripts\activate.bat`.

5. Install the dependency:

   ```powershell
   python -m pip install --upgrade pip
   python -m pip install -r requirements.txt
   ```

6. Launch PyNetLab:

   ```powershell
   python run.py
   ```

## Quick start

1. Click **Add PC**, **Add Switch**, or **Add Router** in the left-hand palette.
2. Drag the new device nodes to arrange your topology.
3. Click **Connect devices** in the toolbar.
4. Click the first device, then click the second device. A cable appears between them. Repeat to make additional connections.
5. Click **Connect devices** again to leave connection mode.
6. Select one device. Edit its name or network properties in the right-hand inspector, then click **Apply changes**.
7. Use **Save** or **File → Save** (or `Ctrl+S`) to save the topology. Use **Open** (or `Ctrl+O`) to reopen it later.

New devices receive simple example values where useful. These are placeholders, not validated or functioning network configurations.

## Project structure

```text
pynetlab_v0_1/
├── README.md
├── requirements.txt
├── run.py
├── pynetlab/
│   ├── __init__.py
│   ├── app.py
│   ├── graphics.py
│   ├── main_window.py
│   ├── models.py
│   └── storage.py
└── tests/
    ├── test_models.py
    └── test_gui_smoke.py
```

- `models.py`: Qt-independent device, cable, and topology data model
- `storage.py`: JSON save/load and basic project validation
- `graphics.py`: movable device nodes and cable graphics
- `main_window.py`: palette, workspace, connection workflow, and properties inspector
- `app.py` / `run.py`: application startup

## Tests

Run the model and persistence tests (no GUI dependency needed):

```powershell
python -m unittest discover -s tests -p "test_models.py" -v
```

After installing PySide6, run the optional offscreen GUI smoke test too:

```powershell
$env:QT_QPA_PLATFORM = "offscreen"
python -m unittest discover -s tests -p "test_gui_smoke.py" -v
```

## Current limitations

- No packet simulation, protocol implementation, or real network access
- No cable deletion or device deletion UI yet
- No interface/port-level modeling, VLANs, or routing tables yet
- IP fields are not validated as IPv4 addresses in this first release
- Project files use format version 1; keep a backup before manually editing JSON

## Suggested next milestone: 0.2

Implement a small, deterministic simulation engine independent of the GUI: IPv4 address/subnet utilities, virtual interfaces, ARP cache behavior, ICMP echo requests/replies, and a step-by-step packet event log. Keep packet animation as a view of engine events rather than embedding networking rules in graphics code.
