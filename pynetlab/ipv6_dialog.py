"""Staged IPv6 editor using the same validator as the console and files."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QLabel, QTableWidget,
    QTableWidgetItem, QHeaderView, QLineEdit, QPlainTextEdit, QDialogButtonBox, QMessageBox)
from .ipv6 import configure_ipv6, link_local, port_named, HOSTS


class IPv6Dialog(QDialog):
    def __init__(self, device, parent=None):
        super().__init__(parent)
        self.device = device
        self.setWindowTitle(f"{device.name} IPv6 configuration")
        self.resize(720, 440)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Enable IPv6 per interface. Leave address blank for link-local only."))
        self.table = QTableWidget(len(device.interfaces),4)
        self.table.setHorizontalHeaderLabels(["Interface","IPv6 enabled","Address/prefix","Automatic link-local"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        config = device.ipv6.get("interfaces",{})
        for row,p in enumerate(device.interfaces):
            for column,value in ((0,p.name),(3,str(link_local(p)))):
                item = QTableWidgetItem(value)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.table.setItem(row,column,item)
            checkbox=QTableWidgetItem()
            checkbox.setFlags(checkbox.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            checkbox.setFlags(checkbox.flags() & ~Qt.ItemFlag.ItemIsEditable)
            checkbox.setCheckState(Qt.CheckState.Checked if p.id in config else Qt.CheckState.Unchecked)
            self.table.setItem(row,1,checkbox)
            self.table.setItem(row,2,QTableWidgetItem(config.get(p.id,"")))
        layout.addWidget(self.table)
        self.gateway=QLineEdit(device.ipv6.get("gateway",""))
        self.routes=QPlainTextEdit()
        if device.device_type in HOSTS:
            layout.addWidget(QLabel("IPv6 default gateway (on-link global or link-local)"))
            layout.addWidget(self.gateway)
        else:
            layout.addWidget(QLabel("Static routes: prefix next-hop interface metric (one per line)"))
            self.routes.setPlainText("\n".join(f"{r['network']} {r['next_hop']} {device.interface(r['interface_id']).name} {r['metric']}" for r in device.ipv6.get("routes",[])))
            layout.addWidget(self.routes)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def save(self):
        try:
            interfaces={p.id:self.table.item(row,2).text().strip() for row,p in enumerate(self.device.interfaces)
                        if self.table.item(row,1).checkState()==Qt.CheckState.Checked}
            routes=[]
            for line in self.routes.toPlainText().splitlines():
                if not line.strip(): continue
                parts=line.split()
                if len(parts)!=4: raise ValueError("Each route needs prefix, next hop, interface and metric.")
                net,hop,iface,metric=parts
                routes.append(dict(network=net,next_hop=hop,interface_id=port_named(self.device,iface).id,metric=int(metric)))
            configure_ipv6(self.device,dict(interfaces=interfaces,gateway=self.gateway.text().strip(),routes=routes))
        except (ValueError,TypeError) as exc:
            QMessageBox.warning(self,"Invalid IPv6 configuration",str(exc))
            return
        self.accept()
