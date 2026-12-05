"""Staged access VLAN editor. Changes apply only when accepted."""
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QFormLayout,QListWidget,
                               QComboBox,QLineEdit,QSpinBox,QPushButton,QLabel,QDialogButtonBox,QMessageBox)
from .vlans import apply_config, validate_config, parse_allowed, allowed_text

class VlanDialog(QDialog):
    def __init__(self,device,parent=None):
        super().__init__(parent)
        self.device=device
        self.vlans=dict(device.vlans)
        self.ports=dict(device.access_vlans)
        self.trunks={iid:dict(cfg) for iid,cfg in device.trunks.items()}
        self.setWindowTitle(f"{device.name} VLAN configuration")
        self.resize(650,650)
        layout=QVBoxLayout(self)
        layout.addWidget(QLabel("VLAN database"))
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
        layout.addWidget(QLabel("Access and trunk port configuration"))
        self.port=QComboBox()
        for p in device.interfaces:
            self.port.addItem(p.name,p.id)
        self.choice=QComboBox()
        form=QFormLayout()
        form.addRow("Port",self.port)
        form.addRow("Access VLAN",self.choice)
        self.mode=QComboBox()
        self.mode.addItems(["access","trunk"])
        self.native=QSpinBox()
        self.native.setRange(1,4094)
        self.allowed=QLineEdit("all")
        form.addRow("Mode",self.mode)
        form.addRow("Native VLAN",self.native)
        form.addRow("Allowed VLANs",self.allowed)
        layout.addLayout(form)
        apply_port=QPushButton("Apply selected port settings")
        apply_port.clicked.connect(self.apply_port)
        layout.addWidget(apply_port)
        self.mode.currentTextChanged.connect(self.update_mode)
        layout.addWidget(QLabel("Apply selected port settings before switching ports; OK commits staged settings."))
        self.port.currentIndexChanged.connect(self.select_port)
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
            ports=", ".join(p.name for p in self.device.interfaces if p.id not in self.trunks and self.ports.get(p.id,1)==vid)
            self.list.addItem(f"{vid}  {name}: {ports}")
            self.choice.addItem(f"{vid} - {name}",vid)
        self.choice.blockSignals(False)
        self.select_port()

    def select_port(self,*args):
        self.choice.blockSignals(True)
        self.choice.setCurrentIndex(self.choice.findData(self.ports.get(self.port.currentData(),1)))
        self.choice.blockSignals(False)
        cfg=self.trunks.get(self.port.currentData())
        self.mode.setCurrentText("trunk" if cfg else "access")
        self.native.setValue(cfg["native"] if cfg else 1)
        self.allowed.setText(allowed_text(cfg) if cfg else "all")
        self.update_mode()

    def update_mode(self,*args):
        trunk=self.mode.currentText()=="trunk"
        self.choice.setEnabled(not trunk)
        self.native.setEnabled(trunk)
        self.allowed.setEnabled(trunk)

    def apply_port(self):
        try:
            iid=self.port.currentData()
            ports=dict(self.ports)
            trunks=dict(self.trunks)
            if self.mode.currentText()=="trunk":
                trunks[iid]={"native":self.native.value(),"allowed":parse_allowed(self.allowed.text())}
            else:
                trunks.pop(iid,None)
                ports[iid]=self.choice.currentData()
            validate_config(self.device,self.vlans,ports,trunks)
            self.ports,self.trunks=ports,trunks
            self.refresh()
            return True
        except ValueError as exc:
            QMessageBox.warning(self,"Invalid port settings",str(exc))
            return False

    def add_vlan(self):
        try:
            new=dict(self.vlans)
            new[self.vid.value()]=self.name.text().strip()
            validate_config(self.device,new,self.ports,self.trunks)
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
            if vid==1 or vid in self.ports.values() or any(cfg['native']==vid for cfg in self.trunks.values()):
                raise ValueError("Default VLAN cannot be deleted; reassign other VLAN ports first.")
            del self.vlans[vid]
            self.refresh()
        except ValueError as exc:
            QMessageBox.warning(self,"Cannot remove VLAN",str(exc))

    def save(self):
        try:
            if not self.apply_port():
                return
            apply_config(self.device,self.vlans,self.ports,self.trunks)
            self.accept()
        except ValueError as exc:
            QMessageBox.warning(self,"Invalid configuration",str(exc))
