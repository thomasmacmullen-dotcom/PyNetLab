"""Staged transport configuration and read-only educational runtime dashboard."""
from copy import deepcopy
from PySide6.QtCore import Qt,QPointF,QRectF
from PySide6.QtGui import QPainter,QPen,QColor,QPolygonF
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QFormLayout,QLabel,QLineEdit,QSpinBox,QComboBox,QCheckBox,QTabWidget,QWidget,QMessageBox,QPlainTextEdit,QHBoxLayout)
from .service_config import table,fill,button,buttons
from .transport import configure_transport
from .tcp import configure_tcp
from .reliable import configure_reliability,configure_flow
from .congestion import configure_congestion

class TransportDialog(QDialog):
    def __init__(self,device,parent=None):
        super().__init__(parent)
        self.device=device
        self.setWindowTitle("Transport configuration: "+device.name)
        self.resize(570,460)
        layout=QVBoxLayout(self)
        tabs=QTabWidget()
        layout.addWidget(tabs)
        self.fields={}
        def page(name):
            widget=QWidget()
            form=QFormLayout(widget)
            tabs.addTab(widget,name)
            return form
        def number(form,key,label,lo,hi):
            control=QSpinBox()
            control.setRange(lo,hi)
            control.setValue(getattr(device,key))
            self.fields[key]=control
            form.addRow(label,control)
        def ports(form,key,label):
            control=QLineEdit(", ".join(map(str,getattr(device,key))))
            self.fields[key]=control
            form.addRow(label,control)
        udp=page("UDP")
        ports(udp,"udp_listeners","Listening ports (comma separated)")
        number(udp,"udp_drop_every","Drop every Nth datagram (0 = off)",0,10000)
        udp.addRow(QLabel("Ports 53, 67 and 68 are reserved for DNS/DHCP."))
        tcp=page("TCP / reliability")
        ports(tcp,"tcp_listeners","Listening ports (comma separated)")
        number(tcp,"tcp_mss","MSS (bytes)",1,1460)
        number(tcp,"tcp_loss","Drop every Nth data attempt",0,10000)
        number(tcp,"tcp_ack_loss","Drop every Nth ACK attempt",0,10000)
        flow=page("Flow control")
        number(flow,"tcp_send_window","Sender cap (bytes; 0 = default)",0,65535)
        number(flow,"tcp_receive_window","Receive buffer (bytes)",1,65535)
        self.auto_read=QCheckBox("Automatically consume received bytes")
        self.auto_read.setChecked(device.tcp_auto_read)
        flow.addRow(self.auto_read)
        reno=page("Congestion control")
        self.mode=QComboBox()
        self.mode.addItems(["off","reno"])
        self.mode.setCurrentText(device.tcp_congestion)
        reno.addRow("Algorithm",self.mode)
        number(reno,"tcp_initial_cwnd","Initial cwnd (MSS)",1,128)
        number(reno,"tcp_ssthresh","Initial ssthresh (MSS)",1,128)
        number(reno,"tcp_drop_once","Drop one data attempt (0 = off)",0,16384)
        layout.addWidget(QLabel("Reno mode and initial windows apply to new connections.\nConfigure MSS and receive capacity before connecting."))
        buttons(self,layout)
    def save(self):
        staged=deepcopy(self.device)
        def n(key): return self.fields[key].value()
        def p(key):
            text=self.fields[key].text().strip()
            return [int(v.strip()) for v in text.split(",")] if text else []
        configure_transport(staged,p("udp_listeners"),n("udp_drop_every"))
        configure_tcp(staged,p("tcp_listeners"))
        configure_reliability(staged,n("tcp_mss"),n("tcp_loss"),n("tcp_ack_loss"))
        configure_flow(staged,n("tcp_send_window"),n("tcp_receive_window"),self.auto_read.isChecked())
        configure_congestion(staged,self.mode.currentText(),n("tcp_initial_cwnd"),n("tcp_ssthresh"),n("tcp_drop_once"))
        for key in (*self.fields,"tcp_auto_read","tcp_congestion"):
            setattr(self.device,key,getattr(staged,key))
    def accept(self):
        try: self.save()
        except ValueError as exc:
            QMessageBox.warning(self,"Invalid transport settings",str(exc))
            return
        super().accept()

class CongestionPlot(QWidget):
    def __init__(self,parent=None):
        super().__init__(parent)
        self.history=[]
        self.setMinimumHeight(220)
    def set_history(self,history):
        self.history=list(history)
        self.update()
    def paintEvent(self,event):
        painter=QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(),self.palette().base())
        painter.setPen(self.palette().text().color())
        if not self.history:
            painter.drawText(self.rect(),Qt.AlignmentFlag.AlignCenter,"No Reno history for selected direction.")
            return
        left,top,right,bottom=65,20,max(66,self.width()-20),max(21,self.height()-48)
        t0=self.history[0][0]
        duration=max(1,self.history[-1][0]-t0)
        ymax=max(1,max(max(row[2],row[3]) for row in self.history))
        for k in range(5):
            y=bottom-(bottom-top)*k/4
            painter.setPen(QPen(self.palette().mid().color(),1))
            painter.drawLine(QPointF(left,y),QPointF(right,y))
            painter.setPen(self.palette().text().color())
            painter.drawText(QPointF(4,y+4),f"{ymax*k/4:.0f} B")
        for index,color in ((2,"#2563EB"),(3,"#D97706")):
            points=QPolygonF([QPointF(left+(right-left)*(row[0]-t0)/duration,bottom-(bottom-top)*row[index]/ymax) for row in self.history])
            painter.setPen(QPen(QColor(color),2))
            if len(points)>1: painter.drawPolyline(points)
            else: painter.drawPoint(points[0])
        painter.setPen(self.palette().text().color())
        painter.drawText(QPointF(left,bottom+18),f"{t0} ms")
        painter.drawText(QPointF(max(left,right-100),bottom+18),f"{t0+duration} ms")
        painter.drawText(QPointF(left,bottom+36),"Simulated time | Blue: cwnd | Amber: ssthresh")

class WindowDiagram(QWidget):
    """Proportional byte counts, not a live packet animation."""
    def __init__(self,parent=None):
        super().__init__(parent)
        self.values=None
        self.setMinimumHeight(145)
    def set_values(self,values):
        self.values=values
        self.update()
    def paintEvent(self,event):
        p=QPainter(self)
        p.fillRect(self.rect(),self.palette().base())
        p.setPen(self.palette().text().color())
        if self.values is None:
            p.drawText(self.rect(),Qt.AlignmentFlag.AlignCenter,"No connection selected.")
            return
        flight,available,pending,capacity,unread,ooo=self.values
        def bar(y,parts):
            total=max(1,sum(v for v,c in parts))
            x=12.0
            width=max(1,self.width()-24)
            p.fillRect(QRectF(x,y,width,20),self.palette().alternateBase())
            for value,color in parts:
                length=width*value/total
                if length>0: p.fillRect(QRectF(x,y,length,20),QColor(color))
                x+=length
        p.drawText(QPointF(12,17),f"Sender: flight {flight} B | ready {available} B | waiting {pending-available} B")
        bar(23,[(flight,"#2563EB"),(available,"#16803C"),(pending-available,"#94A3B8")])
        p.drawText(QPointF(12,58),"Blue: unacknowledged | Green: sendable queued bytes | Gray: waiting")
        free=max(0,capacity-unread-ooo)
        p.drawText(QPointF(12,80),f"Receiver: unread {unread} B | out of order {ooo} B | free {free} B"+(" | ZERO WINDOW" if free==0 else ""))
        bar(86,[(unread,"#2563EB"),(ooo,"#D97706"),(free,"#16803C")])
        p.drawText(QPointF(12,122),"Blue: unread | Amber: out of order | Green: free capacity")

class TransportStatus(QDialog):
    def __init__(self,sim,parent=None):
        super().__init__(parent)
        self.sim=sim
        self.setWindowTitle("Transport status")
        self.resize(1060,700)
        layout=QVBoxLayout(self)
        layout.addWidget(QLabel("Runtime snapshots from completed commands. Refresh after new experiments."))
        tabs=QTabWidget()
        layout.addWidget(tabs)
        self.listeners=table(["Device","Protocol","Port"])
        self.connections=table(["ID","Client","Client state","Server","Server state","Retransmits","Timeouts","Peak flight"])
        self.inbox=table(["Receiver","Source","Port","Message"])
        tabs.addTab(self.listeners,"Listeners")
        tabs.addTab(self.connections,"TCP connections")
        tabs.addTab(self.inbox,"UDP inbox")
        pane=QWidget()
        detail=QVBoxLayout(pane)
        self.choice=QComboBox()
        detail.addWidget(self.choice)
        self.stats=QLabel()
        self.stats.setWordWrap(True)
        detail.addWidget(self.stats)
        self.buffers=QLabel()
        self.buffers.setWordWrap(True)
        detail.addWidget(self.buffers)
        self.diagram=WindowDiagram()
        detail.addWidget(self.diagram)
        self.plot=CongestionPlot()
        detail.addWidget(self.plot)
        self.history=table(["ms","Event","cwnd B","ssthresh B","Phase","ACK","Flight B"])
        detail.addWidget(self.history)
        tabs.addTab(pane,"Connection detail / Reno")
        self.choice.currentIndexChanged.connect(self.detail)
        controls=QHBoxLayout()
        button("Refresh",self.refresh,controls)
        button("Close",self.accept,controls)
        layout.addLayout(controls)
        self.refresh()
    def refresh(self):
        sim=self.sim
        devices={d.id:d for d in sim.topology.devices}
        name=lambda did: devices[did].name if did in devices else did+" (removed)"
        fill(self.listeners,[(d.name,proto,p) for d in devices.values() for proto,ports in (("UDP",d.udp_listeners),("TCP",d.tcp_listeners)) for p in ports])
        fill(self.connections,[(c.id,f"{name(c.client_id)}:{c.client_port}",c.client_state,f"{name(c.server_id)}:{c.server_port}",c.server_state,c.retransmissions,c.timeouts,c.peak_flight) for c in sim.tcp_connections.values()])
        fill(self.inbox,[(name(did),f"{v.source_ip}:{v.source_port}",v.destination_port,v.text) for did,rows in sim.udp_received.items() for v in rows])
        old=self.choice.currentData()
        # Compare stable connection/direction keys in Python rather than relying
        # on QVariant matching of tuple-valued user data in QComboBox.findData.
        old_key=tuple(old) if old is not None else None
        previous_block=self.choice.blockSignals(True)
        try:
            self.choice.clear()
            selected_index=-1
            for c in sim.tcp_connections.values():
                for side in ("client","server"):
                    key=(c.id,side)
                    self.choice.addItem(f"Connection {c.id} | {side}: {name(getattr(c,side+'_id'))}",key)
                    if key==old_key:
                        selected_index=self.choice.count()-1
            if selected_index>=0:
                self.choice.setCurrentIndex(selected_index)
        finally:
            self.choice.blockSignals(previous_block)
        self.detail()
    def detail(self,*args):
        key=self.choice.currentData()
        if not key:
            self.stats.setText("No TCP connections.")
            self.buffers.clear()
            self.diagram.set_values(None)
            self.plot.set_history([])
            fill(self.history,[])
            return
        cid,side=key
        c=self.sim.tcp_connections.get(cid)
        if c is None:
            self.refresh()
            return
        state=getattr(c,side+"_reno")
        una=getattr(c,side+"_acked")
        nxt=getattr(c,side+"_next")
        self.stats.setText(f"{getattr(c,side+'_state')} | SND.UNA {una} | SND.NXT {nxt} | Flight {max(0,nxt-una)} bytes | Peak (connection) {c.peak_flight} | Retransmissions {c.retransmissions} | Timeouts {c.timeouts}"+(f" | cwnd {state.cwnd:.2f} B | ssthresh {state.ssthresh:.2f} B | {state.phase} | Fast retransmits {state.fast_retransmits}" if state else " | Reno off"))
        unread=getattr(c,side+"_unread")
        ooo=sum(map(len,getattr(c,side+"_ooo").values()))
        pending=len(getattr(c,side+"_pending"))
        try:
            device=self.sim.topology.get_device(getattr(c,side+"_id"))
            capacity=device.tcp_receive_window
            cap=device.tcp_send_window or (65535 if state else device.tcp_mss)
        except KeyError: capacity=cap=0
        flight=max(0,nxt-una) if getattr(c,side+"_state")=="ESTABLISHED" else 0
        if getattr(c,side+"_state")!="ESTABLISHED": cap=0
        limit=min(cap,getattr(c,side+"_peer_window"),int(state.cwnd) if state else 65535)
        # Pending contains outstanding bytes only after a failed transfer; do not double count.
        waiting=max(0,pending-flight)
        self.diagram.set_values((flight,min(waiting,max(0,limit-flight)),waiting,capacity,unread,ooo))
        self.buffers.setText(f"Receiver capacity {capacity} B | Unread {unread} B | Out of order {ooo} B | Free {max(0,capacity-unread-ooo)} B | Peer rwnd {getattr(c,side+'_peer_window')} B | Pending {pending} B")
        rows=state.history if state else []
        self.plot.set_history(rows)
        fill(self.history,rows)
