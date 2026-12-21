"""Replay recorded simulator events; no network state is changed by playback."""
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QBrush, QPen
from PySide6.QtWidgets import (QDockWidget, QWidget, QVBoxLayout, QHBoxLayout,
                               QPushButton, QLabel, QSlider, QListWidget, QPlainTextEdit, QComboBox, QLineEdit, QTabWidget, QFileDialog, QMessageBox, QGraphicsSimpleTextItem)
from .education import FILTERS,matches
from .diagnostics import event_matches_search, timeline_summary, timeline_csv
from .diagnostic_dialog import PacketInspector
from pathlib import Path

COLORS = {"ARP request": "#D97706", "ARP reply": "#D97706",
          "ICMP Echo Request": "#2563EB", "ICMP Echo Reply": "#16A34A", "ICMP Time Exceeded": "#DC2626", "ICMP Destination Unreachable": "#DC2626"}

class PlaybackDock(QDockWidget):
    def __init__(self, window):
        super().__init__("Packet playback / diagnostics", window)
        self.window = window
        self.events = []
        self.all_events=[]
        self.indexed_events = []
        self.names = {}
        self.index = -1
        self.progress = 0.0
        self.marker = None
        self.marker_text = None
        self.timer = QTimer(self)
        self.timer.setInterval(25)
        self.timer.timeout.connect(self.tick)
        panel = QWidget(self)
        layout = QVBoxLayout(panel)
        layout.addWidget(QLabel("Recorded events (replay only)"))
        controls = QHBoxLayout()
        for label, callback in (("Play", self.play), ("Pause", self.timer.stop),
                                ("Previous", self.previous), ("Step", self.step), ("Restart", self.restart)):
            button = QPushButton(label)
            button.clicked.connect(callback)
            controls.addWidget(button)
        layout.addLayout(controls)
        layout.addWidget(QLabel("Speed: slow to fast"))
        self.speed = QSlider(Qt.Orientation.Horizontal)
        self.speed.setAccessibleName("Playback speed")
        self.speed.setRange(1, 8)
        self.speed.setValue(3)
        layout.addWidget(self.speed)
        legend=QLabel("Orange: discovery / warning | Blue: echo request / TCP | Green: echo reply / STP | Red: drop / error | Purple: routing / VLAN / DHCP | Cyan: DNS / TTL | Teal: UDP")
        legend.setWordWrap(True)
        layout.addWidget(legend)
        self.filter=QComboBox()
        self.filter.setAccessibleName("Event type filter")
        self.filter.addItems(FILTERS)
        layout.addWidget(self.filter)
        self.search = QLineEdit()
        self.search.setAccessibleName("Search events")
        self.search.setPlaceholderText("Search event, device, address or port")
        layout.addWidget(self.search)
        self.event_count=QLabel('0 events')
        layout.addWidget(self.event_count)
        self.summary = QLabel()
        self.summary.setWordWrap(True)
        layout.addWidget(self.summary)
        self.scrub = QSlider(Qt.Orientation.Horizontal)
        self.scrub.setAccessibleName("Event position")
        self.scrub.setRange(0, 0)
        self.scrub.setEnabled(False)
        self.scrub.valueChanged.connect(self.seek)
        layout.addWidget(self.scrub)
        self.position = QLabel("No event selected")
        layout.addWidget(self.position)
        self.timeline = QListWidget()
        self.timeline.setAccessibleName("Recorded event list")
        self.timeline.currentRowChanged.connect(self.select_event)
        layout.addWidget(self.timeline)
        self.details = QPlainTextEdit()
        self.details.setAccessibleName("Event details")
        self.details.setReadOnly(True)
        self.details.setMinimumHeight(130)
        self.tabs = QTabWidget()
        self.tabs.setAccessibleName("Diagnostic views")
        self.tabs.addTab(self.details, "Event details")
        self.inspector = PacketInspector()
        self.tabs.addTab(self.inspector, "OSI / fields")
        layout.addWidget(self.tabs)
        export = QPushButton("Export filtered timeline (CSV)")
        export.clicked.connect(self.export_timeline)
        layout.addWidget(export)
        self.setWidget(panel)
        self.filter.currentTextChanged.connect(self.apply_filter)
        self.search.textChanged.connect(self.apply_filter)

    def remove_marker(self):
        if self.marker is not None:
            self.window.scene.removeItem(self.marker)
            self.marker = None
            self.marker_text = None

    def clear(self):
        self.timer.stop()
        self.remove_marker()
        self.events = []
        self.all_events=[]
        self.indexed_events=[]
        self.names={}
        self.index = -1
        self.progress = 0.0
        self.timeline.clear()
        self.event_count.setText('0 events')
        self.details.clear()
        self.summary.clear()
        self.position.setText("No event selected")
        self.scrub.blockSignals(True)
        self.scrub.setRange(0,0)
        self.scrub.setEnabled(False)
        self.scrub.blockSignals(False)
        self.inspector.show_event(None)

    def load(self, events):
        self.clear()
        self.all_events=list(events)
        self.names={d.id:d.name for d in self.window.topology.devices}
        self.apply_filter()

    def apply_filter(self,*args):
        self.restart()
        self.timeline.blockSignals(True)
        self.timeline.clear()
        self.events=[]
        self.indexed_events=[]
        for i,event in enumerate(self.all_events,1):
            if matches(event,self.filter.currentText()) and event_matches_search(event,self.search.text(),self.names,i):
                self.indexed_events.append((i,event))
                self.events.append(event)
                self.timeline.addItem(f'{i:03d} [{event.kind}] {event.message}')
        self.timeline.blockSignals(False)
        self.event_count.setText(f'{len(self.events)} of {len(self.all_events)} events')
        counts = timeline_summary(self.events)
        self.summary.setText(f"{counts['transmissions']} link transmissions | {counts['frames']} frame-bearing events | {counts['warnings']} warnings/errors")
        self.scrub.blockSignals(True)
        self.scrub.setRange(0,len(self.events))
        self.scrub.setValue(0)
        self.scrub.setEnabled(bool(self.events))
        self.scrub.blockSignals(False)
        if not self.events: self.details.setPlainText('No matching recorded events.')

    def restart(self):
        self.timer.stop()
        self.remove_marker()
        self.index = -1
        self.progress = 0.0
        self.timeline.blockSignals(True)
        self.timeline.setCurrentRow(-1)
        self.timeline.blockSignals(False)
        self.details.setPlainText("Press Play or Step to replay the recorded events.")
        self.inspector.show_event(None)
        self.position.setText("No event selected")
        self.scrub.blockSignals(True)
        self.scrub.setValue(0)
        self.scrub.blockSignals(False)

    def play(self):
        if not self.events:
            return
        if self.index == len(self.events) - 1 and self.progress >= 1:
            self.restart()
        if self.index < 0:
            self.advance()
        if self.index>=0:
            self.timer.start()

    def step(self):
        self.timer.stop()
        if not self.events:
            return
        if self.index >= 0 and self.progress < 1:
            self.progress = 1
            self.draw()
        else:
            self.advance()
            self.progress = 1
            self.draw()

    def previous(self):
        self.timer.stop()
        if self.index > 0:
            self.select_event(self.index-1)
        elif self.index == 0:
            self.restart()

    def export_timeline(self):
        if not self.indexed_events:
            self.window.statusBar().showMessage("No matching events to export.", 4000)
            return
        name, _ = QFileDialog.getSaveFileName(self, "Export diagnostic timeline", "pynetlab_timeline.csv", "CSV files (*.csv)")
        if not name:
            return
        try:
            Path(name).write_text(timeline_csv(self.indexed_events,self.names),encoding="utf-8")
        except OSError as exc:
            QMessageBox.warning(self,"Export failed",str(exc))
            return
        self.window.statusBar().showMessage(f"Saved {name}",4000)

    def seek(self, position):
        if position == 0:
            self.restart()
        else:
            self.select_event(position-1)

    def select_event(self, index):
        self.timer.stop()
        if 0 <= index < len(self.events):
            self.show_event(index)
            self.progress = 1
            self.draw()

    def advance(self):
        if self.index + 1 >= len(self.events):
            self.timer.stop()
            return
        self.show_event(self.index + 1)

    def show_event(self, index):
        self.remove_marker()
        self.index = index
        self.progress = 0
        event = self.events[index]
        self.position.setText(f"Event {self.indexed_events[index][0]} of {len(self.all_events)} | filtered {index+1}/{len(self.events)}")
        self.scrub.blockSignals(True)
        self.scrub.setValue(index+1)
        self.scrub.blockSignals(False)
        self.inspector.show_event(event)
        self.timeline.blockSignals(True)
        self.timeline.setCurrentRow(index)
        self.timeline.blockSignals(False)
        self.timeline.scrollToItem(self.timeline.currentItem())
        lines = [event.kind.upper(), event.message]
        if event.vlan is not None:
            lines += [f"Switch-local VLAN: {event.vlan}"]
        frame = event.frame
        if frame:
            lines += ["", "Ethernet", f"Source MAC: {frame.source_mac}",
                      f"Destination MAC: {frame.destination_mac}"]
            if frame.vlan_tag is not None:
                lines += ["802.1Q tag (modeled)", "TPID: 0x8100", f"VID: {frame.vlan_tag}"]
            else:
                lines.append("Wire frame: untagged")
            if frame.ip_version == 6:
                kind = {"ICMPv6 Echo Request":128,"ICMPv6 Echo Reply":129,"NDP Neighbor Solicitation":135,"NDP Neighbor Advertisement":136}.get(frame.payload,"unknown")
                lines += ["EtherType: 0x86DD","IPv6 (simulated)",f"Source IP: {frame.source_ip}",f"Destination IP: {frame.destination_ip}",f"Hop Limit: {frame.ttl}","Next Header: 58 (ICMPv6)",f"Type: {kind}",f"Code: {frame.icmp_code}",frame.payload]
                if frame.ndp_target: lines.append(f"Neighbor target: {frame.ndp_target}")
            elif frame.payload.startswith("ARP"):
                lines += ["EtherType: 0x0806", "ARP",
                          f"Operation: {1 if frame.payload == 'ARP request' else 2}",
                          f"Sender IP: {frame.source_ip}", f"Target IP: {frame.destination_ip}"]
            elif frame.tcp is not None:
                seg=frame.tcp
                lines += ["EtherType: 0x0800","IPv4 (simulated)",f"Source IP: {frame.source_ip}",f"Destination IP: {frame.destination_ip}",f"TTL: {frame.ttl}","Protocol: 6 (TCP)",f"Source port: {seg.source_port}",f"Destination port: {seg.destination_port}",f"Flags: {'+'.join(seg.flags)}",f"Sequence: {seg.sequence}",f"Acknowledgment: {seg.acknowledgment}",f"Window: {seg.window}",f"Payload bytes: {len(seg.payload)}"]
                if seg.payload: lines.append(f"Payload (hex): {seg.payload.hex(' ')}")
            elif frame.udp is not None:
                udp=frame.udp
                lines += ["EtherType: 0x0800","IPv4 (simulated)",f"Source IP: {frame.source_ip}",f"Destination IP: {frame.destination_ip}",f"TTL: {frame.ttl}","Protocol: 17 (UDP)","UDP (modeled)",f"Source port: {udp.source_port}",f"Destination port: {udp.destination_port}",f"Message: {udp.message_type}",f"Transaction ID: {udp.transaction_id}"]
                lines.extend(f"{key}: {value}" for key,value in udp.data)
            else:
                lines += ["EtherType: 0x0800", "IPv4 (simulated)",
                          f"Source IP: {frame.source_ip}", f"Destination IP: {frame.destination_ip}",
                          f"TTL: {frame.ttl}", "Protocol: 1 (ICMP)", "ICMP",
                          f"Type: { {'ICMP Echo Request':8,'ICMP Echo Reply':0,'ICMP Time Exceeded':11,'ICMP Destination Unreachable':3}.get(frame.payload,'unknown') }",
                          f"Code: {frame.icmp_code}", f"Sequence: {frame.sequence}"]
                if frame.quoted_packet:
                    lines.append(f"Quoted packet (summary): {frame.quoted_packet}")
        self.details.setPlainText("\n".join(lines))
        self.draw()

    def tick(self):
        if self.index < 0:
            self.advance()
            return
        self.progress = min(1.0, self.progress + 0.025 * self.speed.value())
        self.draw()
        if self.progress >= 1:
            self.advance()

    def draw(self):
        if not 0 <= self.index < len(self.events):
            return
        event = self.events[self.index]
        cable = self.window.cable_items.get(event.cable_id)
        node = self.window.node_items.get(event.target_id)
        if event.kind == "transmit" and cable is not None:
            forward = cable.source.device.id == event.source_id
            point = cable.path().pointAtPercent(self.progress if forward else 1-self.progress)
        elif node is not None:
            point = node.mapToScene(node.boundingRect().center())
        else:
            return
        color = {"ospf_spf":"#2563EB","ospf_neighbor":"#2563EB","ospf_lsa":"#2563EB","arp_inspection_drop":"#DC2626","dhcp_snooping_drop":"#DC2626","arp_inspection":"#16803C","dhcp_snooping":"#16803C","drop": "#DC2626", "icmp_error": "#DC2626", "route": "#9333EA", "ttl": "#0891B2", "encapsulate": "#9333EA", "tag":"#7C3AED", "stp":"#16803C", "stp_block":"#D97706", "warning":"#D97706"}.get(event.kind, COLORS.get(event.frame.payload if event.frame else "", "#64748B"))
        if matches(event, "Warnings / errors"):
            color = "#D97706" if event.kind == "warning" else "#DC2626"
        elif event.frame:
            if event.frame.ip_version == 6:
                color = "#D97706" if event.frame.ndp_target else "#2563EB" if "Request" in event.frame.payload else "#16A34A"
            elif event.frame.payload.startswith("DHCP "): color="#7C3AED"
            elif event.frame.payload.startswith("DNS "): color="#0891B2"
            elif event.frame.payload=="UDP Message": color="#0D9488"
            elif event.frame.tcp: color="#DC2626" if "RST" in event.frame.tcp.flags else "#2563EB"
        if self.marker is None:
            self.marker = self.window.scene.addEllipse(-7, -7, 14, 14, QPen(QColor("white"), 2), QBrush(QColor(color)))
            self.marker.setZValue(10)
            self.marker.setAcceptedMouseButtons(Qt.MouseButton.NoButton)
            self.marker_text = QGraphicsSimpleTextItem(self.marker)
            self.marker_text.setPos(10,-23)
            self.marker_text.setBrush(QBrush(QColor("#243447")))
            self.marker_text.setAcceptedMouseButtons(Qt.MouseButton.NoButton)
        self.marker_text.setText(event.frame.payload if event.frame else event.kind.replace("_"," "))
        self.marker.setBrush(QBrush(QColor(color)))
        self.marker.setPos(point)

    def closeEvent(self, event):
        self.timer.stop()
        self.remove_marker()
        super().closeEvent(event)

