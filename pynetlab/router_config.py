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
            for iid, (ip, mask, enabled) in self.pending.items():
                self.topology.update_interface(self.device.id, iid, ip, mask, enabled)
        except ValueError as exc:
            QMessageBox.warning(self, "Invalid interface", str(exc))
            return
        self.accept()
