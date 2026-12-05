"""Staged access VLAN editor. Changes apply only when accepted."""
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QFormLayout,QListWidget,
                               QComboBox,QLineEdit,QSpinBox,QPushButton,QLabel,QDialogButtonBox,QMessageBox)
from .vlans import apply_config, validate_config

class VlanDialog(QDialog):
    def __init__(self,device,parent=None):
        super().__init__(parent)
        self.device=device
        self.vlans=dict(device.vlans)
        self.ports=dict(device.access_vlans)
        self.setWindowTitle(f"{device.name} VLAN configuration")
        self.resize(620,540)
        layout=QVBoxLayout(self)
        layout.addWidget(QLabel("VLAN database (access ports only)"))
        self.list=QListWidget()
        layout.addWidget(self.list)
        form=QFormLayout()
        self.vid=QSpinBox()
        self.vid.setRange(1,4094)
        self.vid.setValue(10)
        self.name=QLineEdit()
        form.addRow("VLAN ID",self.vid)
        form.addRow("Name",self.name)
        layout.addLayout(form)
        row=QHBoxLayout()
        for label,callback in (("Add / rename VLAN",self.add_vlan),("Remove selected VLAN",self.remove_vlan)):
            button=QPushButton(label)
            button.clicked.connect(callback)
            row.addWidget(button)
        layout.addLayout(row)
        layout.addWidget(QLabel("Access port assignments"))
        self.port=QComboBox()
        for p in device.interfaces:
            self.port.addItem(p.name,p.id)
        self.choice=QComboBox()
        form=QFormLayout()
        form.addRow("Port",self.port)
        form.addRow("VLAN",self.choice)
        layout.addLayout(form)
        self.port.currentIndexChanged.connect(self.select_port)
        self.choice.currentIndexChanged.connect(self.assign)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.refresh()

    def refresh(self):
        self.list.clear()
        self.choice.blockSignals(True)
        self.choice.clear()
        for vid,name in sorted(self.vlans.items()):
            ports=", ".join(p.name for p in self.device.interfaces if self.ports.get(p.id,1)==vid)
            self.list.addItem(f"{vid}  {name}: {ports}")
            self.choice.addItem(f"{vid} - {name}",vid)
        self.choice.blockSignals(False)
        self.select_port()

    def select_port(self,*args):
        self.choice.blockSignals(True)
        self.choice.setCurrentIndex(self.choice.findData(self.ports.get(self.port.currentData(),1)))
        self.choice.blockSignals(False)

    def assign(self,*args):
        if self.choice.currentData() is not None:
            self.ports[self.port.currentData()]=self.choice.currentData()
            self.refresh()

    def add_vlan(self):
        try:
            new=dict(self.vlans)
            new[self.vid.value()]=self.name.text().strip()
            validate_config(self.device,new,self.ports)
            self.vlans=new
            self.refresh()
        except ValueError as exc:
            QMessageBox.warning(self,"Invalid VLAN",str(exc))

    def remove_vlan(self):
        row=self.list.currentRow()
        if row<0:
            return
        vid=sorted(self.vlans)[row]
        try:
            if vid==1 or vid in self.ports.values():
                raise ValueError("Default VLAN cannot be deleted; reassign other VLAN ports first.")
            del self.vlans[vid]
            self.refresh()
        except ValueError as exc:
            QMessageBox.warning(self,"Cannot remove VLAN",str(exc))

    def save(self):
        try:
            apply_config(self.device,self.vlans,self.ports)
            self.accept()
        except ValueError as exc:
            QMessageBox.warning(self,"Invalid configuration",str(exc))
