"""Staged service settings; protocol handlers are future work."""
from copy import deepcopy
from PySide6.QtWidgets import QDialog,QVBoxLayout,QFormLayout,QLabel,QCheckBox,QLineEdit,QDialogButtonBox,QMessageBox
from .services import configure_services,configure_client

class ServiceDialog(QDialog):
    def __init__(self,device,parent=None):
        super().__init__(parent)
        self.device=device
        self.setWindowTitle(f"{device.name} network services")
        layout=QVBoxLayout(self)
        note=QLabel("Alpha 1: static addressing and configuration only. DHCP/DNS handlers are not implemented.")
        note.setWordWrap(True)
        layout.addWidget(note)
        form=QFormLayout()
        self.dns=QLineEdit(device.dns_server)
        form.addRow("DNS server IPv4",self.dns)
        self.dhcp=QCheckBox("DHCP (UDP 67)")
        self.dns_service=QCheckBox("DNS (UDP 53)")
        if device.device_type=="server":
            self.dhcp.setChecked(device.services.get("dhcp",False))
            self.dns_service.setChecked(device.services.get("dns",False))
            form.addRow("Configured service",self.dhcp)
            form.addRow("",self.dns_service)
        layout.addLayout(form)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
    def save(self):
        staged=deepcopy(self.device)
        try:
            configure_client(staged,staged.address_mode,self.dns.text())
            if staged.device_type=="server":
                configure_services(staged,{"dhcp":self.dhcp.isChecked(),"dns":self.dns_service.isChecked()})
        except ValueError as exc:
            QMessageBox.warning(self,"Invalid configuration",str(exc))
            return
        self.device.services=staged.services
        self.device.dns_server=staged.dns_server
        self.accept()
