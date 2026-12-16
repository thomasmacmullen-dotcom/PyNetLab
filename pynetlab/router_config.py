"""Interface configuration dialog for Alpha 1."""
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QFormLayout, QComboBox,
                               QLineEdit, QCheckBox, QLabel, QDialogButtonBox,
                               QMessageBox)
from ipaddress import IPv4Address, IPv4Network

class InterfaceDialog(QDialog):
    def __init__(self, topology, device, parent=None):
        super().__init__(parent)
        self.topology, self.device = topology, device
        self.setWindowTitle(f"{device.name} interfaces")
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.port = QComboBox()
        self.ip, self.mask = QLineEdit(), QLineEdit()
        self.enabled = QCheckBox("Enabled")
        self.mac = QLabel()
        self.pending = {i.id: (i.ip_address, i.subnet_mask, i.enabled) for i in device.interfaces}
        if device.device_type == "pc":
            i = device.interfaces[0]
            self.pending[i.id] = (device.ip_address, device.subnet_mask, i.enabled)
        self.current = None
        for i in device.interfaces:
            self.port.addItem(i.name, i.id)
        for label, widget in (("Interface", self.port), ("MAC", self.mac), ("IPv4", self.ip), ("Mask", self.mask), ("State", self.enabled)):
            form.addRow(label, widget)
        layout.addLayout(form)
        self.ip.setEnabled(device.device_type != "switch")
        self.mask.setEnabled(device.device_type != "switch")
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.port.currentIndexChanged.connect(self.change)
        self.change()

    def store(self):
        if self.current is not None:
            self.pending[self.current] = (self.ip.text().strip(), self.mask.text().strip(), self.enabled.isChecked())

    def change(self, index=None):
        self.store()
        self.current = self.port.currentData()
        ip, mask, enabled = self.pending[self.current]
        self.ip.setText(ip)
        self.mask.setText(mask)
        self.enabled.setChecked(enabled)
        self.mac.setText(self.device.interface(self.current).mac_address)

    def save(self):
        self.store()
        try:
            for ip, mask, enabled in self.pending.values():
                if ip:
                    IPv4Address(ip)
                    if self.device.device_type == "switch":
                        raise ValueError("Switch ports cannot have IPv4 addresses.")
                IPv4Network(f"0.0.0.0/{mask}")
            from copy import deepcopy
            from .subinterfaces import validate_subinterfaces
            staged=deepcopy(self.device)
            for iid,(ip,mask,enabled) in self.pending.items():
                p=staged.interface(iid)
                p.ip_address,p.subnet_mask,p.enabled=ip,mask,enabled
            validate_subinterfaces(staged)
            for iid,(ip,mask,enabled) in self.pending.items():
                p=self.device.interface(iid)
                p.ip_address,p.subnet_mask,p.enabled=ip,mask,enabled
            if self.device.device_type!="switch":
                p=self.device.interfaces[0]
                self.device.ip_address,self.device.subnet_mask=p.ip_address,p.subnet_mask
        except ValueError as exc:
            QMessageBox.warning(self, "Invalid interface", str(exc))
            return
        self.accept()

class RouteDialog(QDialog):
    """Edit a staged route list; Cancel leaves the topology untouched."""
    def __init__(self, topology, router, simulator, parent=None):
        super().__init__(parent)
        from PySide6.QtWidgets import QListWidget, QPushButton, QHBoxLayout, QSpinBox
        from .models import make_static_route
        self.router = router
        self.pending = list(router.static_routes)
        self.setWindowTitle(f"{router.name} routing table")
        self.resize(650, 430)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Connected routes (generated automatically)"))
        connected = QListWidget()
        for net, port in simulator.connected_routes(router):
            connected.addItem(f"C {net} via {port.name}")
        layout.addWidget(connected)
        if router.ospf:
            layout.addWidget(QLabel("Active OSPF routes (read-only snapshot)"))
            dynamic = QListWidget()
            for net, port, hop, metric, kind in simulator.routing_entries(router):
                if kind=="O":
                    dynamic.addItem(f"O {net} via {hop}, {port.name}, cost {metric}")
            layout.addWidget(dynamic)
        layout.addWidget(QLabel("Configured static routes"))
        self.routes = QListWidget()
        layout.addWidget(self.routes)
        form = QFormLayout()
        self.destination, self.hop = QLineEdit(), QLineEdit()
        self.destination.setPlaceholderText("0.0.0.0/0 or 192.168.2.0/24")
        self.port = QComboBox()
        for p in router.interfaces:
            self.port.addItem(p.name, p.id)
        self.metric = QSpinBox()
        self.metric.setRange(1,65535)
        form.addRow("Destination (CIDR)", self.destination)
        form.addRow("Next-hop IPv4", self.hop)
        form.addRow("Outgoing interface", self.port)
        form.addRow("Metric", self.metric)
        layout.addLayout(form)
        def refresh():
            self.routes.clear()
            for r in self.pending:
                self.routes.addItem(f"{r.destination} via {r.next_hop}, {router.interface(r.interface_id).name}, metric {r.metric}")
        def add():
            try:
                route = make_static_route(router,self.destination.text().strip(),self.hop.text().strip(),self.port.currentData(),self.metric.value())
                if any((r.destination,r.next_hop,r.interface_id)==(route.destination,route.next_hop,route.interface_id) for r in self.pending):
                    raise ValueError("Route already exists.")
                self.pending.append(route)
                refresh()
            except ValueError as exc:
                QMessageBox.warning(self,"Invalid route",str(exc))
        def remove():
            i = self.routes.currentRow()
            if i >= 0:
                self.pending.pop(i)
                refresh()
        row = QHBoxLayout()
        for label, callback in (("Add route",add),("Remove selected",remove)):
            button = QPushButton(label)
            button.clicked.connect(callback)
            row.addWidget(button)
        layout.addLayout(row)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.save_routes)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        refresh()

    def save_routes(self):
        self.router.static_routes = list(self.pending)
        self.accept()

class SubinterfaceDialog(QDialog):
    """Staged logical interface configuration; physical parents are unnumbered on commit."""
    def __init__(self,router,parent=None):
        super().__init__(parent)
        from copy import deepcopy
        from PySide6.QtWidgets import QListWidget,QPushButton,QHBoxLayout,QSpinBox
        self.router=router
        self.staged=deepcopy(router)
        self.setWindowTitle(f"{router.name} VLAN subinterfaces")
        self.resize(650,440)
        layout=QVBoxLayout(self)
        layout.addWidget(QLabel("Adding a subinterface clears the IPv4 address on its physical parent."))
        self.list=QListWidget()
        layout.addWidget(self.list)
        self.port=QComboBox()
        for p in router.interfaces:
            if not p.parent_id:
                self.port.addItem(p.name)
        self.vid=QSpinBox()
        self.vid.setRange(1,4094)
        self.vid.setValue(10)
        self.ip=QLineEdit()
        self.mask=QLineEdit("255.255.255.0")
        self.native=QCheckBox("Native (untagged)")
        self.enabled=QCheckBox("Enabled")
        self.enabled.setChecked(True)
        form=QFormLayout()
        for label,widget in (("Parent",self.port),("VLAN ID",self.vid),("IPv4",self.ip),("Mask",self.mask),("Encapsulation",self.native),("State",self.enabled)):
            form.addRow(label,widget)
        layout.addLayout(form)
        row=QHBoxLayout()
        for label,callback in (("Add / update",self.add),("Remove selected",self.remove)):
            button=QPushButton(label)
            button.clicked.connect(callback)
            row.addWidget(button)
        layout.addLayout(row)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.list.currentRowChanged.connect(self.select)
        self.refresh()

    def refresh(self):
        self.rows=[p for p in self.staged.interfaces if p.parent_id]
        self.list.blockSignals(True)
        self.list.clear()
        for p in self.rows:
            self.list.addItem(f"{p.name}  {p.ip_address}/{p.subnet_mask}  VLAN {p.vlan_id} {'native' if p.native else 'tagged'}")
        self.list.blockSignals(False)

    def select(self,index):
        if 0<=index<len(self.rows):
            p=self.rows[index]
            self.port.setCurrentText(self.staged.interface(p.parent_id).name)
            self.vid.setValue(p.vlan_id)
            self.ip.setText(p.ip_address)
            self.mask.setText(p.subnet_mask)
            self.native.setChecked(p.native)
            self.enabled.setChecked(p.enabled)

    def add(self):
        from .subinterfaces import configure_subinterface
        try:
            configure_subinterface(self.staged,self.port.currentText(),self.vid.value(),self.ip.text().strip(),self.mask.text().strip(),self.native.isChecked(),self.enabled.isChecked())
            self.refresh()
        except ValueError as exc:
            QMessageBox.warning(self,"Invalid subinterface",str(exc))

    def remove(self):
        from .subinterfaces import remove_subinterface
        index=self.list.currentRow()
        if index>=0:
            try:
                remove_subinterface(self.staged,self.rows[index].name)
                self.refresh()
            except ValueError as exc:
                QMessageBox.warning(self,"Cannot remove",str(exc))

    def save(self):
        self.router.interfaces=self.staged.interfaces
        self.router.ip_address=self.staged.ip_address
        self.router.subnet_mask=self.staged.subnet_mask
        self.accept()

