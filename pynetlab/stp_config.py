"""Staged bridge priority and per-port path cost editor."""
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QFormLayout,QCheckBox,QSpinBox,
                               QComboBox,QDialogButtonBox,QLabel,QMessageBox)
from .stp import apply_config

class StpDialog(QDialog):
    def __init__(self,device,parent=None):
        super().__init__(parent)
        self.device=device
        self.costs=dict(device.stp_costs)
        self.current=None
        self.setWindowTitle(f"{device.name} spanning tree")
        layout=QVBoxLayout(self)
        layout.addWidget(QLabel("Common spanning tree, instantaneous convergence."))
        form=QFormLayout()
        self.enabled=QCheckBox("Enable STP")
        self.enabled.setChecked(device.stp_enabled)
        self.priority=QSpinBox()
        self.priority.setRange(0,61440)
        self.priority.setSingleStep(4096)
        self.priority.setValue(device.bridge_priority)
        self.port=QComboBox()
        for p in device.interfaces:
            self.port.addItem(p.name,p.id)
        self.cost=QSpinBox()
        self.cost.setRange(1,200000000)
        for label,widget in (("STP",self.enabled),("Bridge priority",self.priority),("Port",self.port),("Path cost",self.cost)):
            form.addRow(label,widget)
        layout.addLayout(form)
        self.port.currentIndexChanged.connect(self.select)
        self.select()
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def select(self,*args):
        if self.current is not None:
            self.costs[self.current]=self.cost.value()
        self.current=self.port.currentData()
        self.cost.setValue(self.costs.get(self.current,19))

    def save(self):
        self.costs[self.current]=self.cost.value()
        try:
            apply_config(self.device,self.enabled.isChecked(),self.priority.value(),self.costs)
            self.accept()
        except ValueError as exc:
            QMessageBox.warning(self,"Invalid STP configuration",str(exc))
