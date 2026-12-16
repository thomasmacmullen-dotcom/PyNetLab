"""Staged router/switch policy editor and modeless operational dashboard."""
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QDialog,QVBoxLayout,QHBoxLayout,QFormLayout,QLabel,QTabWidget,QWidget,
    QTableWidget,QTableWidgetItem,QHeaderView,QPushButton,QDialogButtonBox,
    QComboBox,QLineEdit,QCheckBox,QListWidget,QListWidgetItem,QPlainTextEdit,
    QMessageBox,QAbstractItemView,
)
from .advanced_config import snapshot,apply,status_sections


class RowEditor(QWidget):
    """Ordered editable table with bounded-choice dropdowns and row operations."""
    def __init__(self, headers, rows, defaults, choices=None, parent=None):
        super().__init__(parent)
        self.defaults=list(defaults)
        self.choices=choices or {}
        self.table=QTableWidget(0,len(headers))
        self.table.setHorizontalHeaderLabels(headers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setAlternatingRowColors(True)
        self.table.setMinimumHeight(115)
        layout=QVBoxLayout(self)
        layout.setContentsMargins(0,0,0,0)
        layout.addWidget(self.table)
        buttons=QHBoxLayout()
        for label,callback in [("Add",self.add),("Remove",self.remove),("Move up",lambda:self.move(-1)),("Move down",lambda:self.move(1))]:
            button=QPushButton(label)
            button.clicked.connect(callback)
            buttons.addWidget(button)
        buttons.addStretch()
        layout.addLayout(buttons)
        for row in rows:
            self.append(row)

    def append(self,values):
        row=self.table.rowCount()
        self.table.insertRow(row)
        for col,value in enumerate(values):
            if col in self.choices:
                combo=QComboBox()
                combo.addItems(self.choices[col])
                # Display previously saved values even if an interface was edited.
                if combo.findText(value)<0:
                    combo.addItem(value)
                combo.setCurrentText(value)
                self.table.setCellWidget(row,col,combo)
            else:
                self.table.setItem(row,col,QTableWidgetItem(value))
        return row

    def values(self):
        rows=[]
        for row in range(self.table.rowCount()):
            values=[]
            for col in range(self.table.columnCount()):
                combo=self.table.cellWidget(row,col)
                values.append(combo.currentText() if combo is not None else self.table.item(row,col).text().strip())
            rows.append(values)
        return rows

    def add(self):
        row=self.append(self.defaults)
        self.table.setCurrentCell(row,0)
        self.table.selectRow(row)

    def remove(self):
        row=self.table.currentRow()
        if row>=0: self.table.removeRow(row)

    def move(self,offset):
        row=self.table.currentRow()
        other=row+offset
        if row<0 or not 0<=other<self.table.rowCount(): return
        rows=self.values()
        rows[row],rows[other]=rows[other],rows[row]
        self.table.setRowCount(0)
        for values in rows: self.append(values)
        self.table.setCurrentCell(other,0)
        self.table.selectRow(other)


class ChoiceList(QListWidget):
    def __init__(self,options,selected):
        super().__init__()
        self.setMaximumHeight(115)
        for text in options:
            item=QListWidgetItem(text)
            item.setFlags(item.flags()|Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked if text in selected else Qt.CheckState.Unchecked)
            self.addItem(item)

    def values(self):
        return [self.item(i).text() for i in range(self.count())
                if self.item(i).checkState()==Qt.CheckState.Checked]


class AdvancedDialog(QDialog):
    """Only OK mutates the live topology; Cancel discards all tabs."""
    def __init__(self,sim,device,parent=None):
        super().__init__(parent)
        self.sim,self.device=sim,device
        self.changed=set()
        self.fields={}
        self.data=snapshot(device)
        self.ports=[p.name for p in device.interfaces]
        self.setWindowTitle(f"{device.name}: advanced configuration")
        self.resize(1040,650)
        layout=QVBoxLayout(self)
        self.tabs=QTabWidget()
        layout.addWidget(self.tabs,1)
        if device.device_type=="router":
            self._router()
        else:
            self._switch()
        note=QLabel("Changes are validated together. Cancel leaves the topology and runtime state unchanged.")
        note.setWordWrap(True)
        layout.addWidget(note)
        self.buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel)
        self.buttons.accepted.connect(self.save)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)

    def page(self,title,description):
        page=QWidget()
        layout=QVBoxLayout(page)
        note=QLabel(description)
        note.setWordWrap(True)
        layout.addWidget(note)
        self.tabs.addTab(page,title)
        return layout

    def form(self,layout):
        form=QFormLayout()
        layout.addLayout(form)
        return form

    def text(self,form,label,key,placeholder=""):
        field=QLineEdit(str(self.data[key]))
        field.setPlaceholderText(placeholder)
        form.addRow(label,field)
        self.fields[key]=field
        return field

    def check(self,form,label,key):
        field=QCheckBox()
        field.setChecked(self.data[key])
        form.addRow(label,field)
        self.fields[key]=field

    def combo(self,form,label,key,options):
        field=QComboBox()
        field.addItems(options)
        field.setCurrentText(self.data[key])
        form.addRow(label,field)
        self.fields[key]=field
        return field

    def choices(self,form,label,key,options):
        field=ChoiceList(options,self.data[key])
        form.addRow(label,field)
        self.fields[key]=field

    def rows(self,layout,key,headers,defaults,choices=None):
        field=RowEditor(headers,self.data[key],defaults,choices)
        layout.addWidget(field,1)
        self.fields[key]=field
        return field

    def _router(self):
        ports=self.ports
        page=self.page("ACL rules","ACLs 1–99 are standard; 100–199 are extended. Leave an address blank for any, leave wildcard blank for a host. Port conditions: eq 80 or range 1000 2000. Rule order matters.")
        self.rows(page,"rules",["ACL","Action","Protocol","Source","Src wildcard","Src ports","Destination","Dst wildcard","Dst ports"],
                  ["10","permit","standard","any","","","","",""],{1:["permit","deny"],2:["standard","ip","icmp","tcp","udp"]})
        page=self.page("ACL bindings","Attach an existing ACL to a router interface in an inbound or outbound direction.")
        self.rows(page,"bindings",["Interface","Direction","ACL"],[ports[0],"in","10"],{0:ports,1:["in","out"]})
        page=self.page("Firewall","Select the inside interfaces. Optionally reference an existing extended ACL for inside initiation.")
        form=self.form(page)
        self.check(form,"Enable firewall","firewall_enabled")
        self.choices(form,"Inside interfaces","firewall_inside",ports)
        self.text(form,"Extended ACL (optional)","firewall_policy","100–199, or blank")
        page.addStretch()
        page=self.page("NAT / PAT","Select translation mode and interfaces. Static uses private-to-alias mappings; dynamic/PAT use the alias pool. Disabled mode removes NAT configuration. Inactive mapping fields are ignored.")
        form=self.form(page)
        mode=self.combo(form,"Mode","nat_mode",["disabled","static","dynamic","pat"])
        self.choices(form,"Inside interfaces","nat_inside",ports)
        self.combo(form,"Outside interface","nat_outside",[""]+ports)
        page.addWidget(QLabel("Static address mappings"))
        static=self.rows(page,"nat_static",["Private IPv4","Outside alias IPv4"],["",""])
        page.addWidget(QLabel("Dynamic or PAT alias pool (PAT requires one address)"))
        pool=self.rows(page,"nat_pool",["Alias IPv4"],[""])
        def toggle(value):
            static.setEnabled(value=="static")
            pool.setEnabled(value in ("dynamic","pat"))
        mode.currentTextChanged.connect(toggle)
        toggle(mode.currentText())
        page=self.page("OSPF","Area 0. Enter a unique router ID, then add interfaces with outgoing costs. Passive interfaces advertise prefixes without forming neighbors.")
        form=self.form(page)
        self.check(form,"Enable OSPF","ospf_enabled")
        self.text(form,"Router ID","router_id","1.1.1.1")
        self.rows(page,"ospf_interfaces",["Interface","Cost (1–65535)","Passive"],[ports[0],"10","no"],{0:ports,2:["yes","no"]})

    def _switch(self):
        ports=self.ports
        access=[p.id for p in self.device.interfaces if p.id not in self.device.trunks]
        access_names=[self.device.interface(iid).name for iid in access]
        page=self.page("Port security","Add secure access ports, set the maximum learned addresses, violation behavior, sticky learning and optional comma-separated static MAC addresses.")
        self.rows(page,"port_security",["Access port","Maximum","Violation","Sticky","Static MAC addresses"],
                  [access_names[0] if access_names else "","1","shutdown","no",""],
                  {0:access_names,2:["protect","restrict","shutdown"],3:["yes","no"]})
        page=self.page("DHCP snooping / ARP inspection","Select existing VLANs and trusted interfaces. Static bindings can be configured for manually addressed hosts and routers.")
        form=self.form(page)
        vlans=[str(v) for v in sorted(self.device.vlans)]
        self.choices(form,"DHCP snooping VLANs","snooping",vlans)
        self.choices(form,"ARP inspection VLANs","inspection",vlans)
        self.choices(form,"Trusted ports","trusted",ports)
        page.addWidget(QLabel("Static bindings"))
        self.rows(page,"arp_static",["VLAN","IPv4","MAC","Port"],["1","","",ports[0]],{0:vlans,3:ports})

    def values(self):
        values={}
        for key,field in self.fields.items():
            if isinstance(field,(RowEditor,ChoiceList)): values[key]=field.values()
            elif isinstance(field,QCheckBox): values[key]=field.isChecked()
            elif isinstance(field,QComboBox): values[key]=field.currentText()
            else: values[key]=field.text().strip()
        return values

    def save(self):
        try:
            self.changed=apply(self.sim,self.device,self.values())
        except (ValueError,KeyError) as exc:
            QMessageBox.warning(self,"Invalid configuration",str(exc))
            return
        self.accept()


class AdvancedStatus(QDialog):
    """Modeless read-only monitoring; reads simulator state as traffic is run."""
    def __init__(self,simulator_provider,parent=None):
        super().__init__(parent)
        self.provider=simulator_provider
        self.setWindowTitle("Network security and routing status")
        self.resize(850,560)
        layout=QVBoxLayout(self)
        controls=QHBoxLayout()
        controls.addWidget(QLabel("Device:"))
        self.device=QComboBox()
        controls.addWidget(self.device,1)
        refresh=QPushButton("Refresh")
        refresh.clicked.connect(self.refresh)
        controls.addWidget(refresh)
        layout.addLayout(controls)
        self.tabs=QTabWidget()
        layout.addWidget(self.tabs,1)
        self.views={}
        self.device.currentIndexChanged.connect(self.refresh)
        self.timer=QTimer(self)
        self.timer.setInterval(1200)
        self.timer.timeout.connect(self.refresh_visible)
        self.timer.start()
        self.refresh()

    def refresh_visible(self):
        if self.isVisible(): self.refresh()

    def refresh(self,*args):
        sim=self.provider()
        choices=[(d.name,d.id) for d in sim.topology.devices if d.device_type in ("router","switch")]
        current=self.device.currentData()
        present=[(self.device.itemText(i),self.device.itemData(i)) for i in range(self.device.count())]
        if choices!=present:
            self.device.blockSignals(True)
            self.device.clear()
            for label,did in choices: self.device.addItem(label,did)
            index=self.device.findData(current)
            if index>=0: self.device.setCurrentIndex(index)
            self.device.blockSignals(False)
        did=self.device.currentData()
        sections=status_sections(sim,sim.topology.get_device(did)) if did else {"Status":["Add a router or switch to monitor."]}
        selected=self.tabs.tabText(self.tabs.currentIndex()) if self.tabs.currentIndex()>=0 else ""
        if list(sections)!=list(self.views):
            self.tabs.clear()
            for view in self.views.values(): view.deleteLater()
            self.views={}
            for title in sections:
                view=QPlainTextEdit()
                view.setReadOnly(True)
                self.views[title]=view
                self.tabs.addTab(view,title)
            if selected in self.views: self.tabs.setCurrentWidget(self.views[selected])
        for title,lines in sections.items():
            text="\n".join(lines)
            view=self.views[title]
            if view.toPlainText()!=text:
                position=view.verticalScrollBar().value()
                view.setPlainText(text)
                view.verticalScrollBar().setValue(position)
