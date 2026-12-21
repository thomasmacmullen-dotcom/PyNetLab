"""Main PyNetLab desktop window."""

from __future__ import annotations

from pathlib import Path
from functools import wraps
from datetime import datetime

from PySide6.QtCore import Qt, Signal, QSettings, QTimer, QStandardPaths, QLockFile
from PySide6.QtGui import QAction, QBrush, QColor, QKeySequence, QPainter, QPen, QTransform
from PySide6.QtWidgets import (
    QFileDialog,
    QDialog,
    QInputDialog,
    QFormLayout,
    QFrame,
    QDockWidget,
    QComboBox,
    QCheckBox,
    QTextEdit,
    QTextBrowser,
    QGraphicsScene,
    QGraphicsView,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QToolBar,
    QVBoxLayout,
    QWidget,
)

from . import display_version
from .resources import resource_path
from .graphics import CableItem, DeviceItem
from .models import Topology
from .storage import load_topology, save_topology
from .lab_catalog import is_bundled_lab, recent_paths
from .welcome import WelcomeDialog
from .ipv6_dialog import IPv6Dialog
from .activity_dialog import ActivityDock
from .edit_history import EditHistory
from .recovery import RecoveryStore
from .networking import NetworkSimulator
from .commands import CommandProcessor
from .playback import PlaybackDock
from .diagnostic_dialog import SubnetCalculator
from .router_config import InterfaceDialog, RouteDialog, SubinterfaceDialog
from .switch_config import VlanDialog
from .stp_config import StpDialog
from .stp import show as show_stp
from .service_config import ServiceDialog,HelperDialog,RuntimeDialog
from .transport_config import TransportDialog,TransportStatus
from .advanced_dialog import AdvancedDialog,AdvancedStatus
from .spf_dialog import SPFDialog
from .education import MODES,LEGENDS,cable_description,node_description,export_trace,network_summary


def track_edit(method):
    """Group one editor command or configuration dialog into one history entry."""
    @wraps(method)
    def wrapped(self, *args, **kwargs):
        # Qt button/action signals may supply a checked bool for zero-arg slots.
        if method.__code__.co_argcount == 1 and len(args) == 1 and isinstance(args[0], bool):
            args = ()
        self._record_edit()
        try:
            return method(self, *args, **kwargs)
        finally:
            self._record_edit()
    return wrapped


class NetworkScene(QGraphicsScene):
    connection_requested = Signal(str, str)
    status_message = Signal(str)
    drag_started = Signal()
    drag_finished = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.connect_mode = False
        self.pending_source: str | None = None
        self.setSceneRect(-1200, -900, 2400, 1800)
        self.setBackgroundBrush(QBrush(QColor("#F7F9FC")))

    def set_connect_mode(self, enabled: bool) -> None:
        self.connect_mode = enabled
        self.pending_source = None
        self.status_message.emit(
            "Connect mode: select the first device, then the second device."
            if enabled
            else "Select and drag devices to arrange your topology."
        )

    def mousePressEvent(self, event) -> None:  # noqa: N802 - Qt API name
        if self.connect_mode and event.button() == Qt.MouseButton.LeftButton:
            item = self.itemAt(event.scenePos(), QTransform())
            if isinstance(item, DeviceItem):
                self.clearSelection()
                item.setSelected(True)
                if self.pending_source is None:
                    self.pending_source = item.device.id
                    self.status_message.emit(f"First device: {item.device.name}. Select a second device.")
                elif self.pending_source == item.device.id:
                    self.status_message.emit("Choose a different device for the other end of the cable.")
                else:
                    self.connection_requested.emit(self.pending_source, item.device.id)
                    self.pending_source = None
            else:
                self.status_message.emit("Click directly on a device to connect it.")
            event.accept()
            return
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_started.emit()
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        super().mouseReleaseEvent(event)
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_finished.emit()


class NetworkView(QGraphicsView):
    def __init__(self, scene: QGraphicsScene, parent=None) -> None:
        super().__init__(scene, parent)
        self.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing)
        self.setDragMode(QGraphicsView.DragMode.RubberBandDrag)
        self.setViewportUpdateMode(QGraphicsView.ViewportUpdateMode.FullViewportUpdate)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.AnchorViewCenter)
        self.setBackgroundBrush(QColor("#F7F9FC"))
        self.setMinimumSize(520, 420)

    def drawBackground(self, painter: QPainter, rect) -> None:  # noqa: N802 - Qt API name
        super().drawBackground(painter, rect)
        grid = 25
        left = int(rect.left()) - (int(rect.left()) % grid)
        top = int(rect.top()) - (int(rect.top()) % grid)
        lines = []
        x = left
        while x < rect.right():
            lines.append((x, rect.top(), x, rect.bottom()))
            x += grid
        y = top
        while y < rect.bottom():
            lines.append((rect.left(), y, rect.right(), y))
            y += grid
        painter.setPen(QPen(QColor("#E8EDF3"), 1))
        for x1, y1, x2, y2 in lines:
            painter.drawLine(int(x1), int(y1), int(x2), int(y2))


class MainWindow(QMainWindow):
    def __init__(self, settings=None, recovery_dir=None) -> None:
        super().__init__()
        self.settings = settings if settings is not None else QSettings("PyNetLab", "PyNetLab")
        self.current_lab = None
        self.learning_dialogs = {}
        self.resize(1280, 800)
        self.topology = Topology()
        self.history = EditHistory(self.topology.to_dict())
        self._dragging = False
        self._restoring_history = False
        if recovery_dir is None:
            recovery_dir = Path(QStandardPaths.writableLocation(
                QStandardPaths.StandardLocation.AppLocalDataLocation)) / "recovery"
        self.recovery = RecoveryStore(recovery_dir)
        self.recovery_lock = None
        self.recovery_timer = QTimer(self)
        self.recovery_timer.setSingleShot(True)
        self.recovery_timer.setInterval(1500)
        self.recovery_timer.timeout.connect(self._write_recovery)
        self.simulator = NetworkSimulator(self.topology)
        self.command_processor=CommandProcessor(self.simulator)
        self.last_trace=None
        self.advanced_status=None
        self.spf_explorer=None
        self.current_file: Path | None = None
        self._update_window_title()
        self.node_items: dict[str, DeviceItem] = {}
        self.cable_items: dict[str, CableItem] = {}
        self._placement_offset = 0

        self.scene = NetworkScene(self)
        self.view = NetworkView(self.scene, self)
        self.view.setAccessibleName("Network topology canvas")
        self.scene.selectionChanged.connect(self._selection_changed)
        self.scene.drag_started.connect(self._begin_drag)
        self.scene.drag_finished.connect(self._end_drag)
        self.scene.connection_requested.connect(lambda a, b: self._create_connection(a, b, True))
        self.scene.status_message.connect(self.statusBar().showMessage)

        self._build_toolbar()
        self._build_central_widget()
        self._build_console_dock()
        self.playback = PlaybackDock(self)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.playback)
        self.playback.hide()
        self.activity_dock = ActivityDock(self)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.activity_dock)
        self.activity_dock.hide()
        self.statusBar().showMessage("Ready. Add devices from the left palette.")

    def _build_toolbar(self) -> None:
        toolbar = QToolBar("Main toolbar", self)
        toolbar.setMovable(False)
        self.addToolBar(toolbar)

        file_menu = self.menuBar().addMenu("&File")
        welcome_action = QAction("Welcome and lab browser", self)
        welcome_action.triggered.connect(self._show_welcome)
        file_menu.addAction(welcome_action)
        file_menu.addSeparator()

        new_action = QAction("New", self)
        new_action.setShortcut(QKeySequence.StandardKey.New)
        new_action.triggered.connect(self._new_project)
        toolbar.addAction(new_action)
        file_menu.addAction(new_action)

        open_action = QAction("Open", self)
        open_action.setShortcut(QKeySequence.StandardKey.Open)
        open_action.triggered.connect(self._open_project)
        toolbar.addAction(open_action)
        file_menu.addAction(open_action)

        save_action = QAction("Save", self)
        save_action.setShortcut(QKeySequence.StandardKey.Save)
        save_action.triggered.connect(self._save_project)
        toolbar.addAction(save_action)
        file_menu.addAction(save_action)

        edit_menu = self.menuBar().addMenu("&Edit")
        self.undo_action = QAction("Undo topology edit", self)
        self.undo_action.setShortcut(QKeySequence.StandardKey.Undo)
        self.undo_action.triggered.connect(self._undo)
        self.redo_action = QAction("Redo topology edit", self)
        self.redo_action.setShortcuts([QKeySequence("Ctrl+Y"), QKeySequence("Ctrl+Shift+Z")])
        self.redo_action.triggered.connect(self._redo)
        for action in (self.undo_action, self.redo_action):
            edit_menu.addAction(action)
            toolbar.addAction(action)
            action.setEnabled(False)

        recover_action = QAction("Recover unsaved project", self)
        recover_action.triggered.connect(lambda: self._offer_recovery())
        file_menu.addAction(recover_action)

        delete_action = QAction("Delete selected", self)
        delete_action.setShortcut(QKeySequence("Delete"))
        delete_action.triggered.connect(self._delete_selected)
        toolbar.addAction(delete_action)
        link_action = QAction("Toggle link", self)
        link_action.triggered.connect(self._toggle_link)
        toolbar.addAction(link_action)
        edit_menu.addSeparator()
        for label, callback in (
            ("Select topology device", self._select_device_by_name),
            ("Select topology link", self._select_link_by_name),
            ("Connect devices by name", self._connect_by_name),
            ("Focus console command", self._focus_console),
        ):
            action = QAction(label, self)
            action.triggered.connect(callback)
            edit_menu.addAction(action)
        edit_menu.addAction(link_action)
        edit_menu.addAction(delete_action)
        table_action = QAction("MAC table", self)
        table_action.triggered.connect(self._show_mac_table)
        toolbar.addAction(table_action)
        toolbar.addSeparator()
        self.connect_button = QPushButton("Connect devices")
        self.connect_button.setCheckable(True)
        self.connect_button.toggled.connect(self.scene.set_connect_mode)
        toolbar.addWidget(self.connect_button)
        toolbar.addSeparator()
        toolbar.addWidget(QLabel('View:'))
        self.view_mode=QComboBox()
        self.view_mode.setAccessibleName("Topology view mode")
        self.view_mode.addItems(MODES)
        self.view_mode.currentTextChanged.connect(self._refresh_stp_styles)
        toolbar.addWidget(self.view_mode)
        menu=self.menuBar().addMenu('&Teaching')
        for label,callback in [('Classroom activity',self._show_activity),('Diagnostic timeline / packet inspector',self._show_diagnostics),('Subnet calculator',self._show_subnet_calculator),('Configure IPv6 on selected device',self._configure_ipv6),('Network service status',self._show_service_status),('Transport status',self._show_transport_status),('Security and routing status',self._show_advanced_status),('Dijkstra algorithm explorer',self._show_spf_explorer),('Network summary',self._show_summary),('Export last trace',self._export_trace),('Export TCP congestion history',self._export_congestion),('Fit topology',self._fit_topology)]:
            action=QAction(label,self)
            action.triggered.connect(callback)
            menu.addAction(action)

        help_menu = self.menuBar().addMenu("&Help")
        for title, filename in (("Student workbook", "STUDENT_WORKBOOK.md"),
                                ("Keyboard and accessibility", "ACCESSIBILITY.md")):
            action = QAction(title, self)
            action.triggered.connect(lambda checked=False, t=title, f=filename: self._show_learning_guide(t, f))
            help_menu.addAction(action)
        guide = QAction("Open documentation folder", self)
        guide.triggered.connect(self._open_documentation)
        help_menu.addAction(guide)
        about = QAction("About PyNetLab", self)
        about.triggered.connect(self._show_about)
        help_menu.addAction(about)

    def _show_learning_guide(self, title, filename):
        dialog = self.learning_dialogs.get(filename)
        if dialog is None:
            try:
                content = resource_path("docs", filename).read_text(encoding="utf-8")
            except OSError as exc:
                QMessageBox.warning(self, title, f"Could not read the guide: {exc}")
                return
            dialog = QDialog(self)
            dialog.setWindowTitle(title)
            dialog.resize(800, 650)
            layout = QVBoxLayout(dialog)
            browser = QTextBrowser()
            browser.setAccessibleName(title)
            browser.setOpenLinks(False)
            browser.setMarkdown(content)
            layout.addWidget(browser)
            close = QPushButton("Close")
            close.clicked.connect(dialog.close)
            layout.addWidget(close)
            self.learning_dialogs[filename] = dialog
        dialog.show()
        dialog.raise_()
        dialog.activateWindow()
        return dialog

    def _pick_device(self, title, excluded=None):
        devices = [d for d in self.topology.devices if d.id != excluded]
        if not devices:
            self.statusBar().showMessage("No eligible devices available.", 4000)
            return None
        labels = [f"{i+1}. {d.name} ({d.device_type}, {d.id})" for i, d in enumerate(devices)]
        choice, ok = QInputDialog.getItem(self, title, "Device:", labels, 0, False)
        return devices[labels.index(choice)].id if ok else None

    def _select_device_by_name(self):
        device_id = self._pick_device("Select topology device")
        if device_id is not None:
            item = self.node_items[device_id]
            self.scene.clearSelection()
            item.setSelected(True)
            self.view.centerOn(item)
            index = self.console_device.findData(device_id)
            if index >= 0:
                self.console_device.setCurrentIndex(index)
            self.statusBar().showMessage(f"Selected {item.device.name}.", 4000)

    def _link_label(self, cable):
        a = self.topology.get_device(cable.source_id)
        b = self.topology.get_device(cable.target_id)
        state = ("disabled" if not cable.enabled else
                 "enabled, interface down" if not self.topology.cable_active(cable) else
                 "enabled, interfaces up")
        return (f"{a.name} / {a.interface(cable.source_interface_id).name} to "
                f"{b.name} / {b.interface(cable.target_interface_id).name} ({state})")

    def _select_link_by_name(self):
        cables = self.topology.cables
        if not cables:
            self.statusBar().showMessage("No topology links available.", 4000)
            return
        labels = [f"{i+1}. {self._link_label(c)}" for i, c in enumerate(cables)]
        choice, ok = QInputDialog.getItem(self, "Select topology link", "Link:", labels, 0, False)
        if ok:
            cable = cables[labels.index(choice)]
            item = self.cable_items[cable.id]
            self.scene.clearSelection()
            item.setSelected(True)
            self.view.centerOn(item)
            self.statusBar().showMessage(self._link_label(cable), 4000)

    def _connect_by_name(self):
        source = self._pick_device("Select first device")
        if source is None:
            return
        target = self._pick_device("Select second device", excluded=source)
        if target is not None:
            self._create_connection(source, target, choose_ports=True)

    def _focus_console(self):
        self.console_dock.show()
        self.console_dock.raise_()
        self.command_edit.setFocus()

    def _open_documentation(self):
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        path = resource_path("docs")
        if not path.is_dir() or not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))):
            QMessageBox.warning(self, "Documentation", "Could not open the documentation folder.")

    def _show_about(self):
        from . import __version__
        from .lab_catalog import discover_labs
        import sys
        QMessageBox.about(self, "About PyNetLab",
            f"<h2>PyNetLab {display_version()}</h2>"
            "<p>Interactive network laboratory for computer science education.</p>"
            "<p>Created by Thomas MacMullen. Original project: MIT License.</p>"
            f"<p>Version: {__version__}<br>Bundled labs: {len(discover_labs())}<br>"
            f"Distribution: {'Packaged application' if getattr(sys, 'frozen', False) else 'Source checkout'}</p>"
            "<p>All network activity is simulated. No real packets are sent.</p>"
            '<p><a href="https://github.com/thomasmacmullen-dotcom/PyNetLab">Project repository</a></p>')

    def _build_central_widget(self) -> None:
        central = QWidget(self)
        layout = QHBoxLayout(central)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)

        palette = self._build_palette()
        palette.setFixedWidth(180)
        layout.addWidget(palette)
        workspace=QWidget()
        work_layout=QVBoxLayout(workspace)
        work_layout.setContentsMargins(0,0,0,0)
        work_layout.addWidget(self.view,1)
        self.legend=QLabel(LEGENDS['Physical'])
        self.legend.setWordWrap(True)
        work_layout.addWidget(self.legend)
        layout.addWidget(workspace,1)
        inspector = self._build_inspector()
        inspector.setFixedWidth(255)
        layout.addWidget(inspector)
        self.setCentralWidget(central)

    def _build_console_dock(self) -> None:
        dock = QDockWidget("Simulation Console", self)
        dock.setObjectName("SimulationConsoleDock")
        self.console_dock = dock
        dock.setAllowedAreas(Qt.DockWidgetArea.BottomDockWidgetArea)
        panel = QWidget(dock)
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(8, 6, 8, 8)
        controls = QHBoxLayout()
        controls.addWidget(QLabel("Run as:"))
        self.console_device = QComboBox()
        self.console_device.setAccessibleName("Console run as device")
        self.console_device.setMinimumWidth(150)
        controls.addWidget(self.console_device)
        self.command_edit = QLineEdit()
        self.command_edit.setAccessibleName("Simulated command")
        self.command_edit.setPlaceholderText("Enter a simulated command, e.g. ping 192.168.1.11")
        self.command_edit.returnPressed.connect(self._run_command)
        controls.addWidget(self.command_edit, 1)
        run_button = QPushButton("Run")
        run_button.clicked.connect(self._run_command)
        controls.addWidget(run_button)
        self.trace_checkbox = QCheckBox("Show packet trace")
        self.trace_checkbox.setChecked(True)
        controls.addWidget(self.trace_checkbox)
        self.visual_checkbox = QCheckBox("Visual playback")
        self.visual_checkbox.setChecked(True)
        controls.addWidget(self.visual_checkbox)
        layout.addLayout(controls)
        self.console_output = QTextEdit()
        self.console_output.setAccessibleName("Simulation console output")
        self.console_output.setReadOnly(True)
        self.console_output.setMinimumHeight(125)
        self.console_output.setMaximumHeight(210)
        self.console_output.setStyleSheet("QTextEdit { background: #101923; color: #D7E5F2; font-family: Consolas, monospace; font-size: 10pt; }")
        self.console_output.setPlainText("PyNetLab simulated PC, switch and router console\nType 'help' for available commands.\n")
        layout.addWidget(self.console_output)
        dock.setWidget(panel)
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, dock)
        self._refresh_console_devices()

    def _refresh_console_devices(self) -> None:
        if not hasattr(self, "console_device"):
            return
        previous = self.console_device.currentData()
        self.console_device.clear()
        for device in self.topology.devices:
            if device.device_type in ("pc", "router", "switch","server"):
                self.console_device.addItem(device.name, device.id)
        index = self.console_device.findData(previous)
        if index >= 0:
            self.console_device.setCurrentIndex(index)
        if self.console_device.count() == 0:
            self.console_device.addItem("No devices available", "")

    @track_edit
    def _run_command(self) -> None:
        device_id = self.console_device.currentData()
        command = self.command_edit.text().strip()
        if not command:
            return
        self.console_output.append(f"\n{self.console_device.currentText()}> {command}")
        if not device_id:
            self.console_output.append("Add a device before running commands.")
            self.command_edit.clear()
            return
        self.playback.clear()
        output, trace = self.command_processor.execute(device_id, command)
        self.last_trace=export_trace(f'{self.console_device.currentText()}> {command}',output,trace,self.simulator.events)
        self._refresh_stp_styles()
        self._selection_changed()
        if self.simulator.events:
            self.playback.load(self.simulator.events)
            if self.visual_checkbox.isChecked():
                self.playback.show()
        if output:
            self.console_output.append("\n".join(output))
        if trace and self.trace_checkbox.isChecked():
            self.console_output.append("\n--- Packet / switching trace ---")
            self.console_output.append("\n".join(trace))
        self.command_edit.clear()
        self.console_output.ensureCursorVisible()
        if self.advanced_status is not None and self.advanced_status.isVisible():
            self.advanced_status.refresh()

    def _build_palette(self) -> QWidget:
        panel = QFrame(self)
        panel.setFrameShape(QFrame.Shape.StyledPanel)
        panel.setStyleSheet("QFrame { background: #FFFFFF; border: 1px solid #D8E0E8; border-radius: 7px; }")
        layout = QVBoxLayout(panel)
        title = QLabel("DEVICE PALETTE")
        title.setStyleSheet("font-weight: 700; color: #33485D; padding: 5px;")
        layout.addWidget(title)
        description = QLabel("Add a device, then drag it into position on the workspace.")
        description.setWordWrap(True)
        description.setStyleSheet("color: #647487; font-size: 11px; padding: 3px 5px 8px 5px;")
        layout.addWidget(description)

        for kind, label in (("pc", "＋  Add PC"), ("switch", "＋  Add Switch"), ("router", "＋  Add Router"), ("server","＋  Add Server")):
            button = QPushButton(label)
            button.setMinimumHeight(38)
            button.clicked.connect(lambda checked=False, device_kind=kind: self._add_device(device_kind))
            layout.addWidget(button)

        note = QLabel("Tip: Select a device to edit its properties. Use Connect devices to draw cables.")
        note.setWordWrap(True)
        note.setStyleSheet("color: #647487; font-size: 11px; padding: 12px 5px;")
        layout.addWidget(note)
        layout.addStretch(1)
        return panel

    def _build_inspector(self) -> QWidget:
        panel = QFrame(self)
        panel.setFrameShape(QFrame.Shape.StyledPanel)
        panel.setStyleSheet("QFrame { background: #FFFFFF; border: 1px solid #D8E0E8; border-radius: 7px; }")
        layout = QVBoxLayout(panel)
        title = QLabel("DEVICE PROPERTIES")
        title.setStyleSheet("font-weight: 700; color: #33485D; padding: 5px;")
        layout.addWidget(title)
        self.selected_label = QLabel("No device selected")
        self.selected_label.setAccessibleName("Topology selection summary")
        self.selected_label.setStyleSheet("color: #647487; padding: 3px 5px 10px 5px;")
        self.selected_label.setWordWrap(True)
        layout.addWidget(self.selected_label)

        form = QFormLayout()
        self.name_edit = QLineEdit()
        self.name_edit.setAccessibleName("Device name")
        self.ip_edit = QLineEdit()
        self.ip_edit.setAccessibleName("IPv4 address")
        self.mask_edit = QLineEdit()
        self.mask_edit.setAccessibleName("Subnet mask")
        self.gateway_edit = QLineEdit()
        self.gateway_edit.setAccessibleName("Default gateway")
        for field in (self.name_edit, self.ip_edit, self.mask_edit, self.gateway_edit):
            field.setClearButtonEnabled(True)
        form.addRow("Name", self.name_edit)
        form.addRow("IP address", self.ip_edit)
        form.addRow("Subnet mask", self.mask_edit)
        form.addRow("Gateway", self.gateway_edit)
        layout.addLayout(form)

        self.apply_button = QPushButton("Apply changes")
        self.apply_button.clicked.connect(self._apply_properties)
        layout.addWidget(self.apply_button)
        self.interface_button = QPushButton("Configure interfaces")
        self.interface_button.clicked.connect(self._configure_interfaces)
        self.interface_button.setEnabled(False)
        layout.addWidget(self.interface_button)
        self.route_button = QPushButton("Configure routes")
        self.route_button.clicked.connect(self._configure_routes)
        self.route_button.setEnabled(False)
        layout.addWidget(self.route_button)
        self.subinterface_button=QPushButton("Configure subinterfaces")
        self.subinterface_button.clicked.connect(self._configure_subinterfaces)
        self.subinterface_button.setEnabled(False)
        layout.addWidget(self.subinterface_button)
        self.vlan_button = QPushButton("Configure VLANs")
        self.vlan_button.clicked.connect(self._configure_vlans)
        self.vlan_button.setEnabled(False)
        layout.addWidget(self.vlan_button)
        self.stp_button=QPushButton("Configure spanning tree")
        self.stp_button.clicked.connect(self._configure_stp)
        self.stp_button.setEnabled(False)
        layout.addWidget(self.stp_button)
        self.stp_status_button=QPushButton("Show spanning tree")
        self.stp_status_button.clicked.connect(self._show_stp)
        self.stp_status_button.setEnabled(False)
        layout.addWidget(self.stp_status_button)
        self.service_button=QPushButton('Configure network services')
        self.service_button.clicked.connect(self._configure_services)
        self.service_button.setEnabled(False)
        layout.addWidget(self.service_button)
        self.transport_button=QPushButton('Configure transport')
        self.transport_button.clicked.connect(self._configure_transport)
        self.transport_button.setEnabled(False)
        layout.addWidget(self.transport_button)
        self.helper_button=QPushButton("Configure DHCP relay")
        self.helper_button.clicked.connect(self._configure_helpers)
        self.helper_button.setEnabled(False)
        layout.addWidget(self.helper_button)
        self.advanced_button=QPushButton("Advanced configuration")
        self.advanced_button.clicked.connect(self._configure_advanced)
        self.advanced_button.setEnabled(False)
        layout.addWidget(self.advanced_button)
        layout.addStretch(1)
        self._set_property_fields_enabled(False)
        return panel

    def _set_property_fields_enabled(self, enabled: bool) -> None:
        self.interface_button.setEnabled(enabled)
        self.route_button.setEnabled(False)
        self.subinterface_button.setEnabled(False)
        self.vlan_button.setEnabled(False)
        self.stp_button.setEnabled(False)
        self.stp_status_button.setEnabled(False)
        self.service_button.setEnabled(False)
        self.transport_button.setEnabled(False)
        self.helper_button.setEnabled(False)
        self.advanced_button.setEnabled(False)
        for field in (self.name_edit, self.ip_edit, self.mask_edit, self.gateway_edit, self.apply_button):
            field.setEnabled(enabled)

    @track_edit
    def _add_device(self, device_type: str) -> None:
        if hasattr(self, "playback"):
            self.playback.clear()
        center = self.view.mapToScene(self.view.viewport().rect().center())
        offset = self._placement_offset
        self._placement_offset = (self._placement_offset + 28) % 224
        device = self.topology.add_device(device_type, center.x() - 71 + offset, center.y() - 38 + offset)
        self._add_device_item(device)
        self._refresh_console_devices()
        self._refresh_stp_styles()
        self.scene.clearSelection()
        self.node_items[device.id].setSelected(True)
        self.statusBar().showMessage(f"Added {device.name}. Drag it to position it on the workspace.", 4000)

    def _add_device_item(self, device) -> DeviceItem:
        item = DeviceItem(device)
        self.scene.addItem(item)
        item.moved.connect(self._device_moved)
        self.node_items[device.id] = item
        return item

    def _device_moved(self, device_id: str, x: float, y: float) -> None:
        self.topology.move_device(device_id, x, y)
        if not self._dragging:
            self._record_edit()

    def _choose_port(self, device_id: str) -> str | None:
        device = self.topology.get_device(device_id)
        free = self.topology.available_interfaces(device_id)
        if not free:
            raise ValueError(f"No free interfaces on {device.name}.")
        if len(free) == 1:
            return free[0].id
        labels = ["Auto (first available)"] + [i.name for i in free]
        choice, ok = QInputDialog.getItem(self, "Select port", device.name, labels, 0, False)
        if not ok:
            return None
        return free[0].id if choice == labels[0] else next(i.id for i in free if i.name == choice)

    def _show_spf_explorer(self):
        if self.spf_explorer is None:
            self.spf_explorer=SPFDialog(lambda:self.simulator,self)
        elif self.spf_explorer.simulator is not self.simulator:
            self.spf_explorer.recalculate()
        selected=[i for i in self.scene.selectedItems() if isinstance(i,DeviceItem)]
        if len(selected)==1:
            index=self.spf_explorer.source.findData(selected[0].device.id)
            if index>=0: self.spf_explorer.source.setCurrentIndex(index)
        self.spf_explorer.show()
        self.spf_explorer.graph.fit_graph()
        self.spf_explorer.raise_()
        self.spf_explorer.activateWindow()

    def _show_advanced_status(self):
        if self.advanced_status is None:
            self.advanced_status=AdvancedStatus(lambda:self.simulator,self)
        self.advanced_status.refresh()
        self.advanced_status.show()
        self.advanced_status.raise_()
        self.advanced_status.activateWindow()

    @track_edit
    def _configure_advanced(self):
        selected=[i for i in self.scene.selectedItems() if isinstance(i,DeviceItem)]
        if len(selected)!=1 or selected[0].device.device_type not in ("router","switch"):
            return
        dialog=AdvancedDialog(self.simulator,selected[0].device,self)
        if dialog.exec() and dialog.changed:
            self.playback.clear()
            self._refresh_stp_styles()
            self._selection_changed()
            self.statusBar().showMessage("Advanced configuration updated.",4000)
            if self.advanced_status is not None:
                self.advanced_status.refresh()

    def _show_transport_status(self):
        TransportStatus(self.simulator,self).exec()

    @track_edit
    def _configure_transport(self):
        selected=[item for item in self.scene.selectedItems() if isinstance(item,DeviceItem)]
        if len(selected)==1 and selected[0].device.device_type in ('pc','server'):
            if TransportDialog(selected[0].device,self).exec():
                self.playback.clear()
                self._refresh_stp_styles()
                self._selection_changed()

    def _show_service_status(self):
        RuntimeDialog(self.simulator,self).exec()

    @track_edit
    def _configure_helpers(self):
        selected=[item for item in self.scene.selectedItems() if isinstance(item,DeviceItem)]
        if len(selected)==1 and selected[0].device.device_type=='router':
            if HelperDialog(selected[0].device,self).exec():
                self.playback.clear()
                self._refresh_stp_styles()

    @track_edit
    def _configure_services(self):
        selected=[item for item in self.scene.selectedItems() if isinstance(item,DeviceItem)]
        if len(selected)==1 and selected[0].device.device_type in ("pc","server"):
            if ServiceDialog(selected[0].device,self).exec():
                self.playback.clear()
                self.simulator.reset()
                self._refresh_stp_styles()
                self._selection_changed()

    @track_edit
    def _configure_subinterfaces(self) -> None:
        selected=[i for i in self.scene.selectedItems() if isinstance(i,DeviceItem)]
        if len(selected)!=1 or selected[0].device.device_type!="router":
            return
        if SubinterfaceDialog(selected[0].device,self).exec():
            self.playback.clear()
            self.simulator.reset()
            selected[0].refresh()
            self._refresh_stp_styles()
            self._selection_changed()

    @track_edit
    def _configure_stp(self):
        selected=[i for i in self.scene.selectedItems() if isinstance(i,DeviceItem)]
        if len(selected)!=1 or selected[0].device.device_type!="switch":
            return
        if StpDialog(selected[0].device,self).exec():
            self.playback.clear()
            self.simulator.reset()
            self._refresh_stp_styles()
            self._show_stp()

    def _show_stp(self):
        selected=[i for i in self.scene.selectedItems() if isinstance(i,DeviceItem)]
        if len(selected)==1 and selected[0].device.device_type=="switch":
            self.console_output.append("\n".join(show_stp(self.topology,selected[0].device,self.simulator.spanning_tree(),detail=True)))

    def _refresh_stp_styles(self,*args):
        if not hasattr(self,'legend'): return
        mode=self.view_mode.currentText()
        self.legend.setText(LEGENDS[mode])
        tree=self.simulator.spanning_tree()
        for device in self.topology.devices:
            item=self.node_items.get(device.id)
            if item is not None:
                item.overlay_label,tip=node_description(self.topology,device,tree,mode,self.simulator)
                item.setToolTip(tip)
                item.update()
        for cable in self.topology.cables:
            if cable.id in self.cable_items:
                self._style_cable(cable)

    @track_edit
    def _configure_vlans(self) -> None:
        selected = [i for i in self.scene.selectedItems() if isinstance(i, DeviceItem)]
        if len(selected) != 1 or selected[0].device.device_type != "switch":
            return
        if VlanDialog(selected[0].device,self).exec():
            self.playback.clear()
            self.simulator.reset()
            self._refresh_stp_styles()

    @track_edit
    def _configure_routes(self) -> None:
        selected = [i for i in self.scene.selectedItems() if isinstance(i, DeviceItem)]
        if len(selected) != 1 or selected[0].device.device_type != "router":
            return
        if RouteDialog(self.topology, selected[0].device, self.simulator, self).exec():
            self.playback.clear()
            self.simulator.reset()

    def _show_diagnostics(self):
        self.playback.show()
        self.playback.raise_()

    def _show_subnet_calculator(self):
        SubnetCalculator(self).exec()

    def _show_activity(self):
        self.activity_dock.refresh()
        self.activity_dock.show()
        self.activity_dock.raise_()

    @track_edit
    def _configure_ipv6(self):
        selected = [i for i in self.scene.selectedItems() if isinstance(i, DeviceItem)]
        if len(selected) != 1 or selected[0].device.device_type == "switch":
            self.statusBar().showMessage("Select a PC, server or router for IPv6 configuration.", 4000)
            return
        if IPv6Dialog(selected[0].device,self).exec():
            self.simulator.ndp_cache.clear()
            self.playback.clear()
            self._refresh_stp_styles()

    @track_edit
    def _configure_interfaces(self) -> None:
        selected = [i for i in self.scene.selectedItems() if isinstance(i, DeviceItem)]
        if len(selected) != 1:
            return
        device = selected[0].device
        dialog = InterfaceDialog(self.topology, device, self)
        if dialog.exec():
            self.playback.clear()
            self.simulator.reset()
            selected[0].refresh()
            self._refresh_stp_styles()
            self._selection_changed()

    @track_edit
    def _create_connection(self, source_id: str, target_id: str, choose_ports: bool = False) -> None:
        if hasattr(self, "playback"):
            self.playback.clear()
        try:
            a = self._choose_port(source_id) if choose_ports else ""
            b = self._choose_port(target_id) if choose_ports and a is not None else ""
            if a is None or b is None:
                return
            cable = self.topology.connect(source_id, target_id, a, b)
            item = CableItem(self.node_items[source_id], self.node_items[target_id])
            self.scene.addItem(item)
            self.cable_items[cable.id] = item
            self.simulator.reset()
            self._refresh_stp_styles()
            source = self.topology.get_device(source_id)
            target = self.topology.get_device(target_id)
            self.statusBar().showMessage(f"Connected {source.name} to {target.name}.", 4000)
        except (KeyError, ValueError) as exc:
            self.statusBar().showMessage(str(exc), 5000)

    @track_edit
    def _delete_selected(self) -> None:
        if hasattr(self, "playback"):
            self.playback.clear()
        selected = self.scene.selectedItems()
        device_ids = [i.device.id for i in selected if isinstance(i, DeviceItem)]
        cable_ids = [cid for cid, item in self.cable_items.items() if item in selected]
        for cid in cable_ids:
            self.topology.remove_cable(cid)
        for did in device_ids:
            self.topology.remove_device(did)
        if device_ids or cable_ids:
            self.simulator.reset()
            self._rebuild_scene()
            self._refresh_console_devices()

    @track_edit
    def _toggle_link(self) -> None:
        if hasattr(self, "playback"):
            self.playback.clear()
        selected = self.scene.selectedItems()
        for cable in self.topology.cables:
            if self.cable_items.get(cable.id) in selected:
                cable.enabled = not cable.enabled
        self.simulator.reset()
        self._refresh_stp_styles()
        self._selection_changed()

    def _style_cable(self, cable) -> None:
        item = self.cable_items[cable.id]
        color,dash,label,tip=cable_description(self.topology,cable,self.simulator.spanning_tree(),self.view_mode.currentText())
        item.setPen(QPen(QColor(color),3.0,Qt.PenStyle.DashLine if dash else Qt.PenStyle.SolidLine))
        item.setToolTip(tip)
        item.set_overlay(label)

    def _fit_topology(self):
        if self.node_items:
            self.view.fitInView(self.scene.itemsBoundingRect().adjusted(-35,-35,35,35),Qt.AspectRatioMode.KeepAspectRatio)

    def _write_text(self,title,filename,content):
        selected,_=QFileDialog.getSaveFileName(self,title,filename,"Text files (*.txt)")
        if selected:
            try:
                Path(selected).write_text(content,encoding="utf-8")
                self.statusBar().showMessage(f"Saved {selected}",4000)
            except OSError as exc:
                QMessageBox.warning(self,"Export failed",str(exc))

    def _export_congestion(self):
        from PySide6.QtWidgets import QFileDialog,QMessageBox
        from pathlib import Path
        path,_=QFileDialog.getSaveFileName(self,"Export TCP congestion history","tcp-congestion.csv","CSV files (*.csv)")
        if not path: return
        try:
            Path(path).write_text(self.simulator.tcp_congestion_csv(),encoding="utf-8")
        except OSError as exc:
            QMessageBox.warning(self,"Export failed",str(exc))

    def _export_trace(self):
        if self.last_trace is None:
            self.statusBar().showMessage("Run a simulated command before exporting.",4000)
            return
        self._write_text("Export last simulation trace","pynetlab_trace.txt",self.last_trace)

    def _show_summary(self):
        from PySide6.QtWidgets import QDialog,QPlainTextEdit
        content=network_summary(self.topology,self.simulator)
        dialog=QDialog(self)
        dialog.setWindowTitle("Network configuration summary")
        dialog.resize(760,580)
        layout=QVBoxLayout(dialog)
        preview=QPlainTextEdit()
        preview.setReadOnly(True)
        preview.setPlainText(content)
        layout.addWidget(preview)
        button=QPushButton("Export summary")
        button.clicked.connect(lambda:self._write_text("Export network summary","pynetlab_network.txt",content))
        layout.addWidget(button)
        dialog.exec()

    def _show_mac_table(self) -> None:
        selected = [i for i in self.scene.selectedItems() if isinstance(i, DeviceItem)]
        if len(selected) != 1 or selected[0].device.device_type != "switch":
            self.statusBar().showMessage("Select one switch to inspect its MAC table.", 4000)
            return
        self.console_output.append("\n".join(self.simulator.mac_table(selected[0].device.id)))

    def _selection_changed(self) -> None:
        selected = [item for item in self.scene.selectedItems() if isinstance(item, DeviceItem)]
        if len(selected) != 1:
            links = [c for c in self.topology.cables if self.cable_items.get(c.id) in self.scene.selectedItems()]
            if not selected and len(links) == 1:
                self.selected_label.setText(self._link_label(links[0]))
            elif not selected and links:
                self.selected_label.setText(f"{len(links)} links selected")
            else:
                self.selected_label.setText("No device selected" if not selected else "Multiple devices selected")
            self._set_property_fields_enabled(False)
            return
        device = selected[0].device
        self.selected_label.setText(f"{device.name} ({device.device_type.title()}, {device.id[:8]})")
        self.name_edit.setText(device.name)
        self.ip_edit.setText(device.ip_address)
        self.mask_edit.setText(device.subnet_mask)
        self.gateway_edit.setText(device.default_gateway)
        self._set_property_fields_enabled(True)
        self.route_button.setEnabled(device.device_type == "router")
        self.subinterface_button.setEnabled(device.device_type == "router")
        self.vlan_button.setEnabled(device.device_type == "switch")
        self.stp_button.setEnabled(device.device_type=="switch")
        self.stp_status_button.setEnabled(device.device_type=="switch")
        self.service_button.setEnabled(device.device_type in ("pc","server"))
        self.transport_button.setEnabled(device.device_type in ("pc","server"))
        self.helper_button.setEnabled(device.device_type=="router")
        self.advanced_button.setEnabled(device.device_type in ("router","switch"))

    @track_edit
    def _apply_properties(self) -> None:
        if hasattr(self, "playback"):
            self.playback.clear()
        selected = [item for item in self.scene.selectedItems() if isinstance(item, DeviceItem)]
        if len(selected) != 1:
            return
        item = selected[0]
        try:
            previous = (item.device.ip_address, item.device.subnet_mask, item.device.default_gateway)
            self.topology.update_device(
                item.device.id,
                name=self.name_edit.text(),
                ip_address=self.ip_edit.text(),
                subnet_mask=self.mask_edit.text(),
                default_gateway=self.gateway_edit.text(),
            )
            item.refresh()
            if previous != (item.device.ip_address, item.device.subnet_mask, item.device.default_gateway):
                self.simulator.reset()
            self._refresh_console_devices()
            self._refresh_stp_styles()
            self.selected_label.setText(f"{item.device.name} ({item.device.device_type.title()}, {item.device.id[:8]})")
            self.statusBar().showMessage(f"Updated {item.device.name}.", 3000)
        except ValueError as exc:
            QMessageBox.warning(self, "Invalid device properties", str(exc))

    def _rebuild_scene(self) -> None:
        if hasattr(self, "playback"):
            self.playback.clear()
        self.scene.clear()
        self.node_items.clear()
        self.cable_items.clear()
        for device in self.topology.devices:
            self._add_device_item(device)
        for cable in self.topology.cables:
            source = self.node_items[cable.source_id]
            target = self.node_items[cable.target_id]
            item = CableItem(source, target)
            self.scene.addItem(item)
            self.cable_items[cable.id] = item
            self._style_cable(cable)
        self._refresh_stp_styles()
        self._selection_changed()

    def _update_window_title(self) -> None:
        label = f"PyNetLab {display_version()}"
        mark = " *" if self.history.dirty else ""
        if self.current_file is None:
            if self.current_lab is not None:
                self.setWindowTitle(f"{self.current_lab} (working copy){mark} — {label}")
            else:
                self.setWindowTitle(f"{label} — Network Simulator{mark}")
        else:
            self.setWindowTitle(f"{self.current_file.name}{mark} — {label}")

    def _new_project(self) -> None:
        if not self._confirm_replace():
            return
        self._clear_recovery()
        self.topology = Topology()
        self.simulator = NetworkSimulator(self.topology)
        self.command_processor=CommandProcessor(self.simulator)
        self.last_trace=None
        self.current_file = None
        self.current_lab = None
        self.history.reset(self.topology.to_dict())
        self._placement_offset = 0
        self._rebuild_scene()
        self._refresh_console_devices()
        self._update_window_title()
        self._refresh_history_ui()
        self.activity_dock.reset_project()
        self.activity_dock.hide()
        self.statusBar().showMessage("New topology created.")

    def _save_project(self) -> bool:
        file_path = self.current_file
        if file_path is None:
            selected_path, _ = QFileDialog.getSaveFileName(
                self,
                "Save PyNetLab Project",
                f"{self.current_lab}_working.pynetlab.json" if self.current_lab else "network_topology.pynetlab.json",
                "PyNetLab Projects (*.pynetlab.json *.json)",
            )
            if not selected_path:
                return False
            file_path = Path(selected_path)
        try:
            if is_bundled_lab(file_path):
                QMessageBox.warning(self, "Protected laboratory", "Choose a project file outside the bundled examples folder.")
                return False
            save_topology(self.topology, file_path)
            self.current_file = file_path
            self.current_lab = None
            self._remember_project(file_path)
            self.history.mark_saved(self.topology.to_dict())
            self._clear_recovery()
            self._refresh_history_ui()
            self.statusBar().showMessage(f"Saved {file_path}.", 5000)
            return True
        except (OSError, ValueError) as exc:
            QMessageBox.critical(self, "Could not save project", str(exc))
            return False

    def _open_project(self) -> None:
        selected_path, _ = QFileDialog.getOpenFileName(
            self,
            "Open PyNetLab Project",
            "",
            "PyNetLab Projects (*.pynetlab.json *.json)",
        )
        if not selected_path:
            return
        self._load_project(selected_path)

    def _remember_project(self, path):
        values = self.settings.value("recentProjects", [])
        paths = recent_paths([str(path), *([values] if isinstance(values, str) else values or [])])
        self.settings.setValue("recentProjects", [str(p) for p in paths])

    def show_welcome_at_startup(self):
        return self.settings.value("showWelcome", True, type=bool)

    def _show_welcome(self):
        dialog = WelcomeDialog(self.settings, self)
        if dialog.exec() != QDialog.DialogCode.Accepted or not dialog.choice:
            return
        action, path = dialog.choice
        if action == "new":
            self._new_project()
        elif action == "open":
            self._open_project()
        else:
            self._load_project(path, working_copy=(action == "lab"))

    def _load_project(self, selected_path, working_copy=False):
        """Load safely: bundled labs are detached from their source file."""
        try:
            path = Path(selected_path).resolve()
            loaded = load_topology(path)
            working_copy = working_copy or is_bundled_lab(path)
        except (OSError, ValueError) as exc:
            QMessageBox.critical(self, "Could not open project", str(exc))
            return False
        if not self._confirm_replace():
            return False
        # Saving during the prompt may have changed the selected file.
        if self.current_file is not None and self.current_file.resolve() == path:
            try:
                loaded = load_topology(path)
            except (OSError, ValueError) as exc:
                QMessageBox.critical(self, "Could not open project", str(exc))
                return False
        self._clear_recovery()
        self.topology = loaded
        self.simulator = NetworkSimulator(self.topology)
        self.command_processor = CommandProcessor(self.simulator)
        self.last_trace = None
        self.current_file = None if working_copy else path
        self.current_lab = path.stem if working_copy else None
        self.history.reset(self.topology.to_dict())
        self._placement_offset = 0
        self._rebuild_scene()
        self._refresh_console_devices()
        self._update_window_title()
        self._fit_topology()
        self._refresh_history_ui()
        self.activity_dock.reset_project()
        self.activity_dock.setVisible(bool(self.topology.activity))
        if working_copy:
            self.statusBar().showMessage(f"Opened working copy of {path.name}. Save to a new file.", 5000)
        else:
            self._remember_project(path)
            self.statusBar().showMessage(f"Opened {path}.", 5000)
        return True


    def _record_edit(self):
        if self._restoring_history:
            return
        if self.history.record(self.topology.to_dict()):
            self._refresh_history_ui()
            if self.history.dirty:
                self.recovery_timer.start()
            else:
                self._clear_recovery()

    def _begin_drag(self):
        self._record_edit()
        self._dragging = True

    def _end_drag(self):
        self._dragging = False
        self._record_edit()

    def _refresh_history_ui(self):
        self._update_window_title()
        self.undo_action.setEnabled(self.history.can_undo)
        self.redo_action.setEnabled(self.history.can_redo)
        if hasattr(self, "activity_dock"):
            self.activity_dock.refresh()

    def _restore_history(self, state):
        if state is None:
            return
        self._restoring_history = True
        try:
            self.topology = Topology.from_dict(state)
            self.simulator = NetworkSimulator(self.topology)
            self.command_processor = CommandProcessor(self.simulator)
            self.last_trace = None
            self._dragging = False
            self.connect_button.setChecked(False)
            self.scene.set_connect_mode(False)
            self._rebuild_scene()
            self._refresh_console_devices()
            if self.advanced_status is not None:
                self.advanced_status.refresh()
            if self.spf_explorer is not None:
                self.spf_explorer.recalculate()
            self.console_output.append("\nTopology history restored; simulation runtime cleared.")
        finally:
            self._restoring_history = False
        self._refresh_history_ui()
        if self.history.dirty:
            self.recovery_timer.start()
        else:
            self._clear_recovery()

    def _undo(self):
        self._record_edit()
        self._restore_history(self.history.undo())

    def _redo(self):
        self._record_edit()
        self._restore_history(self.history.redo())

    def _confirm_replace(self):
        self._record_edit()
        if not self.history.dirty:
            return True
        answer = QMessageBox.question(
            self, "Unsaved topology", "Save changes to the current topology?",
            QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard |
            QMessageBox.StandardButton.Cancel, QMessageBox.StandardButton.Cancel,
        )
        if answer == QMessageBox.StandardButton.Save:
            return self._save_project()
        return answer == QMessageBox.StandardButton.Discard

    def _write_recovery(self):
        if not self.history.dirty:
            return True
        try:
            self.recovery.directory.mkdir(parents=True, exist_ok=True)
            if self.recovery_lock is None:
                lock = QLockFile(str(self.recovery.path) + ".lock")
                lock.setStaleLockTime(0)
                if not lock.tryLock(0):
                    raise OSError("Recovery file is in use")
                self.recovery_lock = lock
            self.recovery.write(self.topology)
            return True
        except (OSError, ValueError) as exc:
            self.statusBar().showMessage(f"Recovery snapshot could not be written: {exc}", 5000)
            return False

    def _clear_recovery(self):
        self.recovery_timer.stop()
        try:
            self.recovery.clear()
        except OSError as exc:
            self.statusBar().showMessage(f"Could not remove old recovery snapshot: {exc}", 5000)
        if self.recovery_lock is not None:
            self.recovery_lock.unlock()
            self.recovery_lock = None

    def _offer_recovery(self, startup=False):
        for path in self.recovery.candidates():
            lock = QLockFile(str(path) + ".lock")
            lock.setStaleLockTime(0)
            if not lock.tryLock(0):
                continue
            try:
                loaded = load_topology(path)
                modified = datetime.fromtimestamp(path.stat().st_mtime).strftime("%Y-%m-%d %H:%M")
                answer = QMessageBox.question(
                    self, "Recover unsaved topology",
                    f"A recovery snapshot from {modified} was found. Recover it as an unsaved copy? "
                    "Choose No to discard this snapshot, or Cancel to keep it for later.",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No |
                    QMessageBox.StandardButton.Cancel, QMessageBox.StandardButton.Cancel)
                if answer == QMessageBox.StandardButton.No:
                    path.unlink(missing_ok=True)
                    continue
                if answer != QMessageBox.StandardButton.Yes or not self._confirm_replace():
                    return False
                self._clear_recovery()
                self.current_file = None
                self.current_lab = "Recovered topology"
                self.history.reset(loaded.to_dict(), clean=False)
                self._restore_history(loaded.to_dict())
                self.activity_dock.reset_project()
                self.activity_dock.setVisible(bool(self.topology.activity))
                # Remove the old snapshot only when the replacement is safely on disk.
                if self._write_recovery():
                    path.unlink(missing_ok=True)
                return True
            except (OSError, ValueError) as exc:
                QMessageBox.warning(self, "Recovery unavailable", str(exc))
                return False
            finally:
                lock.unlock()
        if not startup:
            self.statusBar().showMessage("No available recovery snapshots.", 4000)
        return False

    def start_session(self):
        if not self._offer_recovery(startup=True) and self.show_welcome_at_startup():
            self._show_welcome()

    def closeEvent(self, event):
        if not self._confirm_replace():
            event.ignore()
            return
        self._clear_recovery()
        super().closeEvent(event)
