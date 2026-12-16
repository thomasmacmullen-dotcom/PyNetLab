"""Interactive graphical Dijkstra explorer for the actual OSPF graph."""
from collections import defaultdict
from math import cos,sin,pi,hypot
from pathlib import Path
from PySide6.QtCore import Qt,QPointF,QRectF,QTimer
from PySide6.QtGui import QBrush,QColor,QFont,QPainter,QPen,QPolygonF
from PySide6.QtWidgets import (
    QDialog,QVBoxLayout,QHBoxLayout,QLabel,QComboBox,QPushButton,QSlider,
    QGraphicsScene,QGraphicsView,QTableWidget,QTableWidgetItem,QHeaderView,
    QAbstractItemView,QTabWidget,QSplitter,QFileDialog,QMessageBox,
)
from .spf_explorer import build_run,comparison,export_csv,format_distance


def _table(headers):
    table=QTableWidget(0,len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.setAlternatingRowColors(True)
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    return table


def _fill(table,rows):
    table.setRowCount(len(rows))
    for i,row in enumerate(rows):
        for j,value in enumerate(row):
            table.setItem(i,j,QTableWidgetItem(str(value)))


def positions(nodes):
    """Use the project layout unless routers overlap; then use a circular layout."""
    if not nodes: return {}
    if len(nodes)==1: return {nodes[0].id:(400.,250.)}
    xmin,xmax=min(n.x for n in nodes),max(n.x for n in nodes)
    ymin,ymax=min(n.y for n in nodes),max(n.y for n in nodes)
    scale=min(620/max(xmax-xmin,1),340/max(ymax-ymin,1))
    pts={n.id:(400+(n.x-(xmin+xmax)/2)*scale,250+(n.y-(ymin+ymax)/2)*scale) for n in nodes}
    vals=list(pts.values())
    if any(hypot(x1-x2,y1-y2)<125 for i,(x1,y1) in enumerate(vals) for x2,y2 in vals[i+1:]):
        radius=max(155,len(nodes)*24)
        pts={n.id:(400+radius*cos(2*pi*i/len(nodes)-pi/2),250+radius*sin(2*pi*i/len(nodes)-pi/2))
             for i,n in enumerate(nodes)}
    return pts


class GraphView(QGraphicsView):
    def __init__(self):
        super().__init__()
        self.canvas=QGraphicsScene(self)
        self.setScene(self.canvas)
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setBackgroundBrush(QBrush(QColor("#F8FAFC")))
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setMinimumSize(300,220)

    def fit_graph(self):
        if not self.canvas.items(): return
        self.fitInView(self.canvas.sceneRect(),Qt.AspectRatioMode.KeepAspectRatio)

    def resizeEvent(self,event):
        super().resizeEvent(event)
        self.fit_graph()

    def _label(self,text,x,y,color="#334155",size=10,bold=False,background=False,max_width=None):
        item=self.canvas.addSimpleText(text,QFont("Segoe UI",size,QFont.Weight.Bold if bold else QFont.Weight.Normal))
        item.setBrush(QBrush(QColor(color)))
        item.setToolTip(text)
        rect=item.boundingRect()
        if max_width and rect.width()>max_width:
            # Keep node labels compact; the full name remains in tooltip/table.
            from PySide6.QtGui import QFontMetrics
            item.setText(QFontMetrics(item.font()).elidedText(text,Qt.TextElideMode.ElideRight,int(max_width)))
            rect=item.boundingRect()
        item.setPos(x-rect.width()/2,y-rect.height()/2)
        if background:
            bg=self.canvas.addRect(item.sceneBoundingRect().adjusted(-2,-1,2,1),QPen(Qt.PenStyle.NoPen),QBrush(QColor("#F8FAFC")))
            bg.setZValue(2)
        item.setZValue(3)
        return item

    def render_frame(self,run,frame,fit=False):
        self.canvas.clear()
        if run is None or frame is None:
            return
        pts=positions(run.nodes)
        state={n.router:n for n in frame.nodes}
        grouped=defaultdict(list)
        for source,edge in run.edges:
            grouped[source,edge.peer].append(edge)
        # Each direction gets its own offset and cost label. Parallel links are grouped.
        for (a,b),edges in grouped.items():
            ax,ay=pts[a];bx,by=pts[b]
            dx,dy=bx-ax,by-ay
            length=hypot(dx,dy)
            if not length: continue
            ux,uy=dx/length,dy/length
            nx,ny=-uy,ux
            offset=12
            x1,y1=ax+ux*31+nx*offset,ay+uy*31+ny*offset
            x2,y2=bx-ux*31+nx*offset,by-uy*31+ny*offset
            chosen=state[b].predecessor==a and state[b].incoming in edges
            color="#15803D" if chosen and state[b].settled else "#D97706" if chosen else "#94A3B8"
            pen=QPen(QColor(color),3 if chosen else 1.5)
            if chosen and not state[b].settled: pen.setStyle(Qt.PenStyle.DashLine)
            line=self.canvas.addLine(x1,y1,x2,y2,pen)
            tooltip="; ".join(f"{run.port_names().get(e.local_port,e.local_port)} cost {e.cost}" for e in edges)
            line.setToolTip(tooltip)
            triangle=QPolygonF([QPointF(x2,y2),QPointF(x2-ux*10+nx*5,y2-uy*10+ny*5),QPointF(x2-ux*10-nx*5,y2-uy*10-ny*5)])
            self.canvas.addPolygon(triangle,QPen(Qt.PenStyle.NoPen),QBrush(QColor(color)))
            costs="/".join(str(e.cost) for e in edges)
            label=self._label(costs,(ax+bx)/2+nx*24,(ay+by)/2+ny*24,color,9,chosen,True,100)
            label.setToolTip(tooltip)
        for node in run.nodes:
            x,y=pts[node.id];n=state[node.id]
            if n.settled: fill,border="#DCFCE7","#15803D"
            elif n.distance is not None: fill,border="#FEF3C7","#D97706"
            else: fill,border="#E2E8F0","#64748B"
            if frame.current==node.id: fill,border="#DBEAFE","#2563EB"
            circle=self.canvas.addEllipse(x-29,y-29,58,58,QPen(QColor(border),3),QBrush(QColor(fill)))
            circle.setZValue(2)
            circle.setToolTip(f"{node.name} ({node.router_id})")
            self._label(format_distance(n.distance),x,y,"#0F172A",14,True)
            self._label(node.name,x,y+44,"#0F172A",10,True,False,130)
            self._label(node.router_id,x,y+61,"#475569",9)
        bounds=self.canvas.itemsBoundingRect().adjusted(-28,-25,28,24)
        self.canvas.setSceneRect(bounds)
        if fit: self.fit_graph()


class SPFDialog(QDialog):
    """Modeless snapshot explorer; explicit recalculation compares consecutive runs."""
    def __init__(self,provider,parent=None):
        super().__init__(parent)
        self.provider=provider
        self.run=None
        self.previous=None
        self.simulator=None
        self.setWindowTitle("Dijkstra algorithm explorer")
        self.resize(1180,760)
        layout=QVBoxLayout(self)
        controls=QHBoxLayout()
        controls.addWidget(QLabel("Source router:"))
        self.source=QComboBox()
        controls.addWidget(self.source,1)
        recalc=QPushButton("Recalculate from topology")
        recalc.clicked.connect(self.recalculate)
        controls.addWidget(recalc)
        self.export_button=QPushButton("Export CSV")
        self.export_button.clicked.connect(self.export)
        controls.addWidget(self.export_button)
        layout.addLayout(controls)
        self.summary=QLabel()
        self.summary.setWordWrap(True)
        layout.addWidget(self.summary)
        split=QSplitter(Qt.Orientation.Horizontal)
        self.graph=GraphView()
        split.addWidget(self.graph)
        self.nodes=_table(["Router","Distance","State","Predecessor","Link cost"])
        split.addWidget(self.nodes)
        split.setSizes([640,500])
        layout.addWidget(split,3)
        legend=QLabel("Blue: current router   •   Green: settled / final tree   •   Amber: tentative / candidate tree   •   Gray: unreached   •   Arrows: outgoing costs")
        legend.setWordWrap(True)
        layout.addWidget(legend)
        navigation=QHBoxLayout()
        self.first=QPushButton("Start")
        self.back=QPushButton("Previous")
        self.next=QPushButton("Next")
        self.last=QPushButton("Finish")
        self.play=QPushButton("Play")
        for button,callback in [(self.first,lambda:self.go(0)),(self.back,lambda:self.go(self.slider.value()-1)),
                                (self.next,lambda:self.go(self.slider.value()+1)),(self.last,lambda:self.go(self.slider.maximum())),
                                (self.play,self.toggle_play)]:
            button.clicked.connect(callback)
            navigation.addWidget(button)
        self.slider=QSlider(Qt.Orientation.Horizontal)
        self.slider.valueChanged.connect(self.update_step)
        navigation.addWidget(self.slider,1)
        self.position=QLabel()
        navigation.addWidget(self.position)
        layout.addLayout(navigation)
        self.details=QTabWidget()
        self.relax=_table(["From","To","Edge cost","Candidate","Previous","Outcome"])
        self.routes=_table(["Prefix","Next hop","Interface","Metric"])
        self.compare=_table(["Router","Previous final","Current final","Change"])
        self.details.addTab(self.relax,"Edge relaxation")
        self.details.addTab(self.routes,"Final OSPF route candidates")
        self.details.addTab(self.compare,"Compare runs")
        layout.addWidget(self.details,2)
        self.note=QLabel("Graph shows all eligible OSPF routers, including disconnected components; the selected root can settle only reachable routers. Route candidates include advertised network cost.")
        self.note.setWordWrap(True)
        layout.addWidget(self.note)
        self.timer=QTimer(self)
        self.timer.setInterval(850)
        self.timer.timeout.connect(self.advance)
        self.source.currentIndexChanged.connect(self.select_source)
        self.recalculate()

    def recalculate(self,*args):
        sim=self.provider()
        area=sim.ospf_area()
        old_id=self.source.currentData()
        choices=sorted(area.routers.values(),key=lambda d:(d.name,d.id))
        self.source.blockSignals(True)
        self.source.clear()
        for d in choices: self.source.addItem(f"{d.name} ({d.ospf['router_id']})",d.id)
        index=self.source.findData(old_id)
        if index>=0: self.source.setCurrentIndex(index)
        self.source.blockSignals(False)
        self.start_run(sim,self.source.currentData())

    def select_source(self,*args):
        self.start_run(self.provider(),self.source.currentData())

    def start_run(self,sim,root):
        self.stop()
        old=self.run
        self.previous=old if old is not None and self.simulator is sim and old.root==root else None
        self.simulator=sim
        try:
            self.run=build_run(sim,root) if root else None
        except ValueError:
            self.run=None
        self.slider.blockSignals(True)
        self.slider.setRange(0,len(self.run.frames)-1 if self.run else 0)
        self.slider.setValue(0)
        self.slider.blockSignals(False)
        _fill(self.routes,self.run.routes if self.run else [])
        _fill(self.compare,comparison(self.previous,self.run) if self.previous and self.run else [])
        self.update_step(0,fit=True)

    def go(self,index):
        self.stop()
        self.slider.setValue(max(0,min(index,self.slider.maximum())))

    def toggle_play(self):
        if self.timer.isActive():
            self.stop()
        elif self.run:
            if self.slider.value()==self.slider.maximum(): self.slider.setValue(0)
            self.play.setText("Pause")
            self.timer.start()

    def advance(self):
        if self.slider.value()>=self.slider.maximum():
            self.stop()
            return
        self.slider.setValue(self.slider.value()+1)

    def stop(self):
        if hasattr(self,"timer"): self.timer.stop()
        if hasattr(self,"play"): self.play.setText("Play")

    def update_step(self,index,fit=False):
        active=self.run is not None
        self.export_button.setEnabled(active)
        self.slider.setEnabled(active)
        self.first.setEnabled(active and index>0)
        self.back.setEnabled(active and index>0)
        self.next.setEnabled(active and index<self.slider.maximum())
        self.last.setEnabled(active and index<self.slider.maximum())
        self.play.setEnabled(active and self.slider.maximum()>0)
        if not active:
            self.summary.setText("No eligible OSPF router. Configure OSPF with a unique router ID, then recalculate.")
            self.position.setText("0 / 0")
            _fill(self.nodes,[]);_fill(self.relax,[])
            self.graph.render_frame(None,None)
            return
        frame=self.run.frames[index]
        labels=self.run.labels()
        final=index==len(self.run.frames)-1
        self.position.setText(f"{index} / {len(self.run.frames)-1}")
        if frame.current is None:
            self.summary.setText(f"Initialization: {labels[self.run.root]} has distance 0; every other router starts at infinity.")
        else:
            node=next(n for n in frame.nodes if n.router==frame.current)
            settled=sum(n.settled for n in frame.nodes)
            self.summary.setText(f"Iteration {index}: settle {labels[frame.current]} at cost {node.distance}. "
                                 f"{settled} of {len(frame.nodes)} routers settled."
                                 + (" Complete; remaining routers are unreachable." if final and settled<len(frame.nodes) else " Complete." if final else ""))
        _fill(self.nodes,[(labels[n.router],format_distance(n.distance),
                           "Current" if n.router==frame.current else "Settled" if n.settled else
                           "Tentative" if n.distance is not None else "Unreachable" if final else "Unreached",
                           labels.get(n.predecessor,"—"),n.incoming.cost if n.incoming else "—")
                          for n in frame.nodes])
        _fill(self.relax,[(labels[r.source],labels[r.edge.peer],r.edge.cost,r.candidate,
                           format_distance(r.previous),r.outcome) for r in frame.relaxations])
        self.graph.render_frame(self.run,frame,fit)
        if final: self.stop()

    def export(self):
        if not self.run: return
        selected,_=QFileDialog.getSaveFileName(self,"Export Dijkstra calculation","dijkstra-spf.csv","CSV files (*.csv)")
        if not selected: return
        try:
            Path(selected).write_text(export_csv(self.run),encoding="utf-8")
        except OSError as exc:
            QMessageBox.warning(self,"Could not export",str(exc))

    def closeEvent(self,event):
        self.stop()
        super().closeEvent(event)
