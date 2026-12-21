"""Qt packet field inspector and subnet calculator."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (QDialog, QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
                               QLineEdit, QLabel, QPushButton, QTreeWidget, QTreeWidgetItem,
                               QPlainTextEdit, QTextBrowser, QHeaderView, QDialogButtonBox)
from .diagnostics import LAYERS, inspect_event, protocol_label, subnet_details


class PacketInspector(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        self.heading = QLabel("Select a recorded event.")
        self.heading.setWordWrap(True)
        layout.addWidget(self.heading)
        self.tree = QTreeWidget()
        self.tree.setAccessibleName("OSI packet fields")
        self.tree.setHeaderLabels(["OSI layer / header / field", "Recorded value"])
        self.tree.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Interactive)
        self.tree.header().resizeSection(0, 220)
        self.tree.header().setStretchLastSection(True)
        self.tree.currentItemChanged.connect(self.select_field)
        layout.addWidget(self.tree)
        self.field = QPlainTextEdit()
        self.field.setAccessibleName("Selected field value")
        self.field.setReadOnly(True)
        self.field.setMinimumHeight(90)
        self.field.setFont(QFont("monospace"))
        layout.addWidget(self.field)
        note = QLabel("Field-level encodings only. Not a raw frame or packet capture; unmodeled lengths, checksums and headers are omitted.")
        note.setWordWrap(True)
        layout.addWidget(note)
        self.show_event(None)

    def show_event(self, event):
        self.tree.clear()
        self.field.clear()
        fields = inspect_event(event) if event else ()
        self.heading.setText(f"{protocol_label(event)} | {event.kind}" if event else "Select a recorded event.")
        for layer in LAYERS:
            rows = [f for f in fields if f.layer == layer]
            root = QTreeWidgetItem([layer, "Recorded fields" if rows else "Not recorded"])
            self.tree.addTopLevelItem(root)
            if not rows:
                root.setForeground(1, QColor("#64748B"))
            headers = {}
            for f in rows:
                if f.header not in headers:
                    headers[f.header] = QTreeWidgetItem(root, [f.header, ""])
                item = QTreeWidgetItem(headers[f.header], [f.name, f.value])
                item.setData(0, Qt.ItemDataRole.UserRole, f)
            root.setExpanded(bool(rows))
            for item in headers.values():
                item.setExpanded(True)
        self.field.setPlainText("Select a field to view its decimal, hexadecimal and binary encoding."
                                if fields else "No packet fields recorded for this event.")

    def select_field(self, item, previous=None):
        if item is None:
            self.field.clear()
            return
        field = item.data(0, Qt.ItemDataRole.UserRole)
        if not field:
            self.field.setPlainText("Select an individual recorded field.")
            return
        lines = [f"{field.header}: {field.name}", f"Recorded: {field.value}"]
        if field.number is not None:
            lines += [f"Width: {field.width} bits", f"Decimal: {field.number}",
                      f"Hex: {field.hexadecimal}", f"Binary: {field.binary}"]
        else:
            lines.append("No numeric wire encoding recorded for this field.")
        self.field.setPlainText("\n".join(lines))


class SubnetCalculator(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("IPv4 / IPv6 subnet calculator")
        self.resize(710, 610)
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.address = QLineEdit("192.168.1.70/26")
        self.address.setAccessibleName("IP address and prefix")
        self.address.setPlaceholderText("192.168.1.70/26 or 2001:db8::1/64")
        self.peer = QLineEdit()
        self.peer.setAccessibleName("Comparison IP address")
        self.peer.setPlaceholderText("Optional second IP address")
        form.addRow("Address / prefix or IPv4 mask", self.address)
        form.addRow("Compare address", self.peer)
        layout.addLayout(form)
        controls = QHBoxLayout()
        for label, callback in (("Calculate", self.calculate), ("IPv4 example", self.ipv4_example),
                                ("IPv6 example", self.ipv6_example)):
            button = QPushButton(label)
            button.clicked.connect(callback)
            controls.addWidget(button)
        layout.addLayout(controls)
        self.error = QLabel()
        self.error.setWordWrap(True)
        layout.addWidget(self.error)
        self.output = QTextBrowser()
        self.output.setAccessibleName("Subnet calculation results")
        layout.addWidget(self.output)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.close)
        layout.addWidget(buttons)
        self.address.returnPressed.connect(self.calculate)
        self.peer.returnPressed.connect(self.calculate)
        self.calculate()

    def ipv4_example(self):
        self.address.setText("192.168.1.70/26")
        self.peer.setText("192.168.1.126")
        self.calculate()

    def ipv6_example(self):
        self.address.setText("2001:db8:abcd:12::10/64")
        self.peer.setText("2001:db8:abcd:12::20")
        self.calculate()

    def calculate(self):
        try:
            data = subnet_details(self.address.text(), self.peer.text())
        except ValueError as exc:
            self.error.setText(str(exc))
            self.output.clear()
            return
        self.error.clear()
        rows = [("Address", data["address"]), ("Network", data["network"]),
                ("Prefix length", data["prefix"]), ("Mask", data["mask"])]
        if data["wildcard"] is not None:
            rows += [("Wildcard mask", data["wildcard"]), ("Broadcast", data["broadcast"] or "Not applicable")]
        rows += [("First address", data["first"]), ("Last address", data["last"]),
                 ("Total addresses", f"{data['count']:,}")]
        if data["version"] == 4:
            rows += [("Usable range", f"{data['usable_first']} – {data['usable_last']}"),
                     ("Usable address count", f"{data['usable_count']:,}")]
        if data["comparison"] is not None:
            rows.append(("Comparison", "Same subnet" if data["comparison"] else "Different subnet"))
        table = "".join(f"<tr><td><b>{k}</b></td><td>{v}</td></tr>" for k,v in rows)
        # Split into 32-bit rows to fit IPv6 on small displays, preserving prefix boundary.
        bit_html = []
        for offset in range(0, len(data["address_bits"]), 32):
            part = data["address_bits"][offset:offset+32]
            cut = max(0, min(len(part), data["prefix"]-offset))
            bit_html.append(f'<span style="background:#DCEBFF;color:#154B9B">{part[:cut]}</span>'
                            f'<span style="background:#FCE7C1;color:#854D0E">{part[cut:]}</span>')
        self.output.setHtml(f"<h3>IPv{data['version']} subnet</h3><table cellspacing='5'>{table}</table>"
                            f"<p>{data['note']}</p><h3>Address bits</h3>"
                            f"<p>Blue: {data['prefix']} network bits | Amber: {len(data['host_bits'])} host bits</p>"
                            "<pre>" + "<br>".join(bit_html) + "</pre>")
