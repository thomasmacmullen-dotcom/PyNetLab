"""Staged DHCP configuration dialog; Cancel leaves settings unchanged."""
import json
from copy import deepcopy
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QFormLayout,QLabel,QCheckBox,QLineEdit,QDialogButtonBox,QMessageBox,QComboBox,QPlainTextEdit,QPushButton)
from .services import configure_services,configure_client
from .dhcp import configure_pools
from .dns import configure_records

class ServiceDialog(QDialog):
    def __init__(self,device,parent=None):
        super().__init__(parent)
        self.device=device
        self.setWindowTitle(f"{device.name} network services")
        self.resize(650,680)
        layout=QVBoxLayout(self)
        note=QLabel("DHCP uses explicit ipconfig /renew and /release. DNS supports A, CNAME and PTR records.")
        note.setWordWrap(True)
        layout.addWidget(note)
        form=QFormLayout()
        self.dns=QLineEdit(device.dns_server)
        form.addRow("DNS server IPv4",self.dns)
        self.mode=QComboBox()
        self.mode.addItems(["static","dhcp"] if device.device_type=="pc" else ["static"])
        self.mode.setCurrentText(device.address_mode)
        form.addRow("Address mode",self.mode)
        self.mode.currentTextChanged.connect(lambda mode:self.dns.setEnabled(mode=="static"))
        self.dns.setEnabled(device.address_mode=="static")
        self.dhcp=QCheckBox("DHCP (UDP 67)")
        self.dns_service=QCheckBox("DNS (UDP 53)")
        self.pools=QPlainTextEdit()
        self.records=QPlainTextEdit()
        if device.device_type=="server":
            self.dhcp.setChecked(device.services.get("dhcp",False))
            self.dns_service.setChecked(device.services.get("dns",False))
            form.addRow("Service",self.dhcp)
            form.addRow("",self.dns_service)
        layout.addLayout(form)
        if device.device_type=="server":
            layout.addWidget(QLabel("DHCP pools (JSON list; console commands also available)"))
            self.pools.setPlainText(json.dumps(device.dhcp_pools,indent=2))
            layout.addWidget(self.pools)
            template=QPushButton("Insert example pool")
            template.clicked.connect(self.example)
            layout.addWidget(template)
            layout.addWidget(QLabel("DNS records (JSON list: name, type, value, ttl)"))
            self.records.setPlainText(json.dumps(device.dns_records,indent=2))
            layout.addWidget(self.records)
            example_dns=QPushButton("Insert example DNS record")
            example_dns.clicked.connect(self.example_dns)
            layout.addWidget(example_dns)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
    def example(self):
        try:
            pools=json.loads(self.pools.toPlainText())
            pools.append(dict(name="LAN",network="192.168.1.0/24",start="192.168.1.100",end="192.168.1.199",gateway="192.168.1.1",dns=self.device.ip_address,lease_seconds=86400,exclusions=[],reservations={}))
            self.pools.setPlainText(json.dumps(pools,indent=2))
        except (ValueError,AttributeError):
            QMessageBox.warning(self,"Invalid JSON","Correct the pool list first.")
    def example_dns(self):
        try:
            records=json.loads(self.records.toPlainText())
            records.append(dict(name="server.campus.test",type="A",value=self.device.ip_address,ttl=300))
            self.records.setPlainText(json.dumps(records,indent=2))
        except (ValueError,AttributeError):
            QMessageBox.warning(self,"Invalid JSON","Correct the DNS list first.")
    def save(self):
        staged=deepcopy(self.device)
        try:
            configure_client(staged,self.mode.currentText(),self.dns.text())
            if staged.device_type=="server":
                configure_services(staged,{"dhcp":self.dhcp.isChecked(),"dns":self.dns_service.isChecked()})
                configure_pools(staged,json.loads(self.pools.toPlainText()))
                configure_records(staged,json.loads(self.records.toPlainText()))
        except ValueError as exc:
            QMessageBox.warning(self,"Invalid configuration",str(exc))
            return
        for key in ("services","dhcp_pools","dns_records","address_mode","dns_server","ip_address","subnet_mask","default_gateway","interfaces"):
            setattr(self.device,key,getattr(staged,key))
        self.accept()
