"""Staged graphical service configuration and runtime status."""
from copy import deepcopy
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QFormLayout,QLabel,QCheckBox,QLineEdit,QDialogButtonBox,QMessageBox,QComboBox,QPushButton,QTabWidget,QWidget,QTableWidget,QTableWidgetItem,QHeaderView,QAbstractItemView,QSpinBox,QPlainTextEdit)
from .services import configure_services,configure_client
from .dhcp import configure_pools,normalize_pool
from .dns import configure_records
from .relay import configure_helpers

def table(headers):
    w=QTableWidget(0,len(headers))
    w.setHorizontalHeaderLabels(headers)
    w.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    w.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    w.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    w.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
    w.horizontalHeader().setStretchLastSection(True)
    return w

def fill(w,rows):
    w.setRowCount(len(rows))
    for y,row in enumerate(rows):
        for x,value in enumerate(row): w.setItem(y,x,QTableWidgetItem(str(value)))

def button(label,callback,layout):
    b=QPushButton(label)
    b.clicked.connect(callback)
    layout.addWidget(b)
    return b

def buttons(dialog,layout):
    b=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel)
    b.accepted.connect(dialog.accept)
    b.rejected.connect(dialog.reject)
    layout.addWidget(b)

class PoolEditor(QDialog):
    def __init__(self,pool,parent=None):
        super().__init__(parent)
        self.setWindowTitle("DHCP pool")
        self.resize(540,480)
        layout=QVBoxLayout(self)
        form=QFormLayout()
        self.fields={}
        for key,label in (("name","Pool name"),("network","Network (CIDR)"),("start","First address"),("end","Last address"),("gateway","Gateway"),("dns","DNS server")):
            self.fields[key]=QLineEdit(pool.get(key,""))
            form.addRow(label,self.fields[key])
        self.duration=QSpinBox()
        self.duration.setRange(1,31536000)
        self.duration.setValue(pool.get("lease_seconds",86400))
        form.addRow("Lease duration (seconds)",self.duration)
        layout.addLayout(form)
        layout.addWidget(QLabel("Excluded ranges: one address or start-end per line"))
        self.exclusions=QPlainTextEdit("\n".join("-".join(x) for x in pool.get("exclusions",[])))
        layout.addWidget(self.exclusions)
        layout.addWidget(QLabel("Reservations: MAC, IPv4 (one pair per line; e.g. 02:00:00:00:00:01, 192.168.1.105)"))
        self.reservations=QPlainTextEdit("\n".join(f"{mac}, {ip}" for mac,ip in pool.get("reservations",{}).items()))
        layout.addWidget(self.reservations)
        buttons(self,layout)
    def value(self):
        reservations={}
        for line in self.reservations.toPlainText().splitlines():
            if not line.strip(): continue
            parts=[p.strip() for p in line.split(",")]
            if len(parts)!=2 or parts[0].lower() in reservations: raise ValueError("Use unique MAC, IPv4 pairs.")
            reservations[parts[0].lower()]=parts[1]
        return normalize_pool(dict(**{k:v.text().strip() for k,v in self.fields.items()},lease_seconds=self.duration.value(),exclusions=[x.strip() for x in self.exclusions.toPlainText().splitlines() if x.strip()],reservations=reservations))
    def accept(self):
        try: self.value()
        except ValueError as exc:
            QMessageBox.warning(self,"Invalid pool",str(exc))
            return
        super().accept()

class RecordEditor(QDialog):
    def __init__(self,record,parent=None):
        super().__init__(parent)
        self.setWindowTitle("DNS record")
        layout=QVBoxLayout(self)
        form=QFormLayout()
        self.name=QLineEdit(record.get("name",""))
        self.kind=QComboBox()
        self.kind.addItems(["A","CNAME","PTR"])
        self.kind.setCurrentText(record.get("type","A"))
        self.target=QLineEdit(record.get("value",""))
        self.ttl=QSpinBox()
        self.ttl.setRange(0,86400)
        self.ttl.setValue(record.get("ttl",300))
        for label,widget in (("Name or reverse IPv4",self.name),("Type",self.kind),("Value",self.target),("TTL (seconds)",self.ttl)): form.addRow(label,widget)
        layout.addLayout(form)
        buttons(self,layout)
    def value(self):
        return dict(name=self.name.text().strip(),type=self.kind.currentText(),value=self.target.text().strip(),ttl=self.ttl.value())

class ServiceDialog(QDialog):
    def __init__(self,device,parent=None):
        super().__init__(parent)
        self.device=device
        self.staged=deepcopy(device)
        self.setWindowTitle(f"{device.name} network services")
        self.resize(780,480)
        layout=QVBoxLayout(self)
        tabs=QTabWidget()
        layout.addWidget(tabs)
        general=QWidget()
        form=QFormLayout(general)
        note=QLabel("DHCP clients obtain addresses using ipconfig /renew. Apply table changes with OK.")
        note.setWordWrap(True)
        form.addRow(note)
        self.dns=QLineEdit(device.dns_server)
        self.mode=QComboBox()
        self.mode.addItems(["static","dhcp"] if device.device_type=="pc" else ["static"])
        self.mode.setCurrentText(device.address_mode)
        form.addRow("Address mode",self.mode)
        form.addRow("DNS server IPv4",self.dns)
        self.mode.currentTextChanged.connect(lambda mode:self.dns.setEnabled(mode=="static"))
        self.dns.setEnabled(device.address_mode=="static")
        self.dhcp=QCheckBox("DHCP (UDP 67)")
        self.dns_service=QCheckBox("DNS (UDP 53)")
        tabs.addTab(general,"General")
        if device.device_type=="server":
            self.dhcp.setChecked(device.services.get("dhcp",False))
            self.dns_service.setChecked(device.services.get("dns",False))
            form.addRow("Enabled services",self.dhcp)
            form.addRow("",self.dns_service)
            for is_pool,label,headers in ((True,"DHCP pools",["Pool","Network","Start","End","Gateway","DNS","Lease (s)"]),(False,"DNS records",["Name","Type","Value","TTL (s)"])):
                page=QWidget()
                box=QVBoxLayout(page)
                w=table(headers)
                if is_pool:self.pool_table=w
                else:self.record_table=w
                box.addWidget(w)
                row=QHBoxLayout()
                button("Add",lambda checked=False,p=is_pool:self.edit(p,False),row)
                button("Edit selected",lambda checked=False,p=is_pool:self.edit(p,True),row)
                button("Remove selected",lambda checked=False,p=is_pool:self.remove(p),row)
                box.addLayout(row)
                tabs.addTab(page,label)
            self.refresh()
        b=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel)
        b.accepted.connect(self.save)
        b.rejected.connect(self.reject)
        layout.addWidget(b)
    def refresh(self):
        fill(self.pool_table,[[p[k] for k in ("name","network","start","end","gateway","dns","lease_seconds")] for p in self.staged.dhcp_pools])
        fill(self.record_table,[[r[k] for k in ("name","type","value","ttl")] for r in self.staged.dns_records])
    def edit(self,is_pool,existing):
        w=self.pool_table if is_pool else self.record_table
        rows=deepcopy(self.staged.dhcp_pools if is_pool else self.staged.dns_records)
        idx=w.currentRow() if existing else -1
        if existing and idx<0:return
        default=dict(name="LAN",network="192.168.1.0/24",start="192.168.1.100",end="192.168.1.199",gateway="192.168.1.1",dns=self.device.ip_address,lease_seconds=86400) if is_pool else dict(name="server.campus.test",type="A",value=self.device.ip_address,ttl=300)
        editor=(PoolEditor if is_pool else RecordEditor)(rows[idx] if idx>=0 else default,self)
        if not editor.exec():return
        try:
            value=editor.value()
            if idx>=0:rows[idx]=value
            else:rows.append(value)
            (configure_pools if is_pool else configure_records)(self.staged,rows)
            self.refresh()
        except ValueError as exc: QMessageBox.warning(self,"Invalid configuration",str(exc))
    def remove(self,is_pool):
        w=self.pool_table if is_pool else self.record_table
        idx=w.currentRow()
        if idx<0:return
        rows=deepcopy(self.staged.dhcp_pools if is_pool else self.staged.dns_records)
        rows.pop(idx)
        (configure_pools if is_pool else configure_records)(self.staged,rows)
        self.refresh()
    def save(self):
        try:
            configure_client(self.staged,self.mode.currentText(),self.dns.text())
            if self.staged.device_type=="server":configure_services(self.staged,{"dhcp":self.dhcp.isChecked(),"dns":self.dns_service.isChecked()})
        except ValueError as exc:
            QMessageBox.warning(self,"Invalid configuration",str(exc))
            return
        for key in ("services","dhcp_pools","dns_records","address_mode","dns_server","ip_address","subnet_mask","default_gateway","interfaces"):setattr(self.device,key,getattr(self.staged,key))
        self.accept()

class HelperDialog(QDialog):
    def __init__(self,router,parent=None):
        super().__init__(parent)
        self.router=router
        self.setWindowTitle(f"{router.name} DHCP relay")
        layout=QVBoxLayout(self)
        form=QFormLayout()
        form.addRow(QLabel("One helper IPv4 per interface. Leave blank to remove."))
        self.fields={}
        for p in router.interfaces:
            self.fields[p.id]=QLineEdit(router.dhcp_helpers.get(p.id,""))
            form.addRow(f"{p.name} ({p.ip_address or 'unassigned'})",self.fields[p.id])
        layout.addLayout(form)
        b=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel)
        b.accepted.connect(self.save)
        b.rejected.connect(self.reject)
        layout.addWidget(b)
    def save(self):
        try:configure_helpers(self.router,{i:f.text().strip() for i,f in self.fields.items() if f.text().strip()})
        except ValueError as exc:
            QMessageBox.warning(self,"Invalid helper",str(exc))
            return
        self.accept()

class RuntimeDialog(QDialog):
    def __init__(self,sim,parent=None):
        super().__init__(parent)
        self.sim=sim
        self.setWindowTitle("Network service status")
        self.resize(850,500)
        layout=QVBoxLayout(self)
        note=QLabel("Runtime snapshot. DHCP lease duration is metadata; DNS TTL uses the simulation clock. Refresh to update.")
        note.setWordWrap(True)
        layout.addWidget(note)
        tabs=QTabWidget()
        layout.addWidget(tabs)
        self.leases=table(["Server","Client","MAC","IPv4","Pool","Lease (s)"])
        self.cache=table(["Client","DNS server","Query","Type","Answer","Remaining TTL (s)"])
        self.helpers=table(["Router","Interface","giaddr","Helper","State"])
        tabs.addTab(self.leases,"DHCP leases")
        tabs.addTab(self.cache,"DNS cache")
        tabs.addTab(self.helpers,"Relay agents")
        row=QHBoxLayout()
        button("Refresh",self.refresh,row)
        button("Close",self.accept,row)
        layout.addLayout(row)
        self.refresh()
    def refresh(self):
        from .subinterfaces import interface_up
        self.sim._prune_leases()
        devices={d.id:d for d in self.sim.topology.devices}
        fill(self.leases,[[devices[x.server_id].name,devices[x.client_id].name,x.mac,x.address,x.pool,x.duration] for x in self.sim.dhcp_leases.values() if x.server_id in devices and x.client_id in devices])
        now=self.sim.dns_clock()
        fill(self.cache,[[devices[cid].name,server,name,kind,entry.records[-1][2],max(0,int(entry.expires-now))] for cid,cache in self.sim.dns_cache.items() if cid in devices for (server,name,kind),entry in cache.items() if entry.expires>now])
        fill(self.helpers,[[d.name,p.name,p.ip_address,d.dhcp_helpers[p.id],"Active" if p.ip_address and interface_up(d,p) else "Inactive"] for d in devices.values() if d.device_type=="router" for p in d.interfaces if p.id in d.dhcp_helpers])
