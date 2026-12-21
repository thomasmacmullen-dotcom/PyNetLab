"""Qt graphics items for network devices and cables."""

from __future__ import annotations

from PySide6.QtCore import QRectF, Qt, Signal, QPointF
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen, QFontMetrics
from PySide6.QtWidgets import QGraphicsItem, QGraphicsObject, QGraphicsPathItem, QGraphicsSimpleTextItem

from .models import Device


DEVICE_COLORS = {
    "pc": QColor("#DCEEFF"),
    "switch": QColor("#DDF4E5"),
    "router": QColor("#FCE8D5"),
    "server": QColor("#EDE9FE"),
}
DEVICE_ACCENTS = {
    "pc": QColor("#286090"),
    "switch": QColor("#247A4B"),
    "router": QColor("#A65B19"),
    "server": QColor("#6D28D9"),
}


class DeviceItem(QGraphicsObject):
    moved = Signal(str, float, float)
    WIDTH = 142.0
    HEIGHT = 76.0

    def __init__(self, device: Device) -> None:
        super().__init__()
        self.device = device
        self.overlay_label=None
        self._cables: list[CableItem] = []
        self.setFlags(
            QGraphicsItem.GraphicsItemFlag.ItemIsMovable
            | QGraphicsItem.GraphicsItemFlag.ItemIsSelectable
            | QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges
        )
        self.setZValue(1)
        self.setPos(device.x, device.y)
        self.setToolTip(f"{device.name}\n{device.device_type.title()}")

    def boundingRect(self) -> QRectF:  # noqa: N802 - Qt API name
        return QRectF(0.0, 0.0, self.WIDTH, self.HEIGHT)

    def paint(self, painter: QPainter, option, widget=None) -> None:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        accent = DEVICE_ACCENTS[self.device.device_type]
        fill = DEVICE_COLORS[self.device.device_type]
        outline = QColor("#1769AA") if self.isSelected() else accent
        outline_width = 3.0 if self.isSelected() else 1.6
        painter.setPen(QPen(outline, outline_width))
        painter.setBrush(fill)
        painter.drawRoundedRect(self.boundingRect(), 10.0, 10.0)

        title_font = QFont("Segoe UI", 10)
        title_font.setBold(True)
        painter.setFont(title_font)
        painter.setPen(QColor("#182635"))
        self.paint_icon(painter, accent)
        painter.setFont(title_font)
        painter.setPen(QColor("#182635"))
        title_rect = QRectF(39, 8, self.WIDTH - 47, 24)
        painter.drawText(title_rect, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                         QFontMetrics(title_font).elidedText(self.device.name, Qt.TextElideMode.ElideRight, int(title_rect.width())))

        kind_font = QFont("Segoe UI", 8)
        painter.setFont(kind_font)
        painter.setPen(QColor("#4D5B68"))
        kind_label = {"pc": "WORKSTATION", "switch": "SWITCH", "router": "ROUTER", "server":"SERVER"}[self.device.device_type]
        painter.drawText(QRectF(39, 32, self.WIDTH - 47, 15), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, kind_label)
        label=self.device.ip_address if self.overlay_label is None else self.overlay_label
        if label:
            painter.drawText(
                QRectF(8, 51, self.WIDTH - 16, 16),
                Qt.AlignmentFlag.AlignCenter,
                QFontMetrics(kind_font).elidedText(label,Qt.TextElideMode.ElideRight,int(self.WIDTH-16)),
            )

    def paint_icon(self, painter, accent):
        """Small type-specific equipment symbols with native Qt drawing."""
        painter.save()
        painter.setPen(QPen(accent, 1.7, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        kind = self.device.device_type
        if kind == "pc":
            painter.drawRoundedRect(QRectF(10, 13, 22, 16), 2, 2)
            painter.drawLine(QPointF(21, 29), QPointF(21, 34))
            painter.drawLine(QPointF(15, 34), QPointF(27, 34))
        elif kind == "server":
            for y in (12, 24):
                painter.drawRoundedRect(QRectF(10, y, 22, 10), 2, 2)
                painter.drawEllipse(QPointF(15, y + 5), 1, 1)
                painter.drawLine(QPointF(21, y + 5), QPointF(28, y + 5))
        elif kind == "switch":
            painter.drawRoundedRect(QRectF(9, 16, 24, 16), 3, 3)
            for x in (13, 19, 25):
                painter.drawRect(QRectF(x, 21, 4, 5))
        else:
            painter.drawEllipse(QRectF(10, 12, 23, 23))
            for x, y, dx, dy in ((15, 18, 13, 0), (28, 28, -13, 0)):
                painter.drawLine(QPointF(x, y), QPointF(x + dx, y))
                end = x + dx
                sign = 1 if dx > 0 else -1
                painter.drawLine(QPointF(end, y), QPointF(end - 4 * sign, y - 3))
                painter.drawLine(QPointF(end, y), QPointF(end - 4 * sign, y + 3))
        painter.restore()

    def refresh(self) -> None:
        self.setToolTip(f"{self.device.name}\n{self.device.device_type.title()}")
        self.update()

    def add_cable(self, cable: "CableItem") -> None:
        self._cables.append(cable)

    def itemChange(self, change, value):  # noqa: N802 - Qt API name
        result = super().itemChange(change, value)
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionHasChanged:
            position = self.pos()
            self.moved.emit(self.device.id, position.x(), position.y())
            for cable in self._cables:
                cable.update_path()
        return result


class CableItem(QGraphicsPathItem):
    def __init__(self, source: DeviceItem, target: DeviceItem) -> None:
        super().__init__()
        self.source = source
        self.target = target
        self.overlay=QGraphicsSimpleTextItem(self)
        self.overlay.setBrush(QColor('#263746'))
        self.overlay.setFont(QFont('Segoe UI',8))
        self.overlay.setAcceptedMouseButtons(Qt.MouseButton.NoButton)
        self.overlay.hide()
        self.setZValue(-1)
        self.setPen(QPen(QColor("#60758A"), 3.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable, True)
        self.setAcceptedMouseButtons(Qt.MouseButton.LeftButton)
        source.add_cable(self)
        target.add_cable(self)
        self.update_path()

    def update_path(self) -> None:
        start = self.source.mapToScene(self.source.boundingRect().center())
        end = self.target.mapToScene(self.target.boundingRect().center())
        path = QPainterPath(start)
        midpoint_x = (start.x() + end.x()) / 2.0
        path.cubicTo(midpoint_x, start.y(), midpoint_x, end.y(), end.x(), end.y())
        self.setPath(path)
        self.position_label()

    def position_label(self):
        point=self.path().pointAtPercent(.5)
        self.overlay.setPos(point.x()-self.overlay.boundingRect().width()/2,point.y()-self.overlay.boundingRect().height()-4)

    def set_overlay(self,label):
        self.overlay.setText(label)
        self.overlay.setVisible(bool(label))
        self.position_label()

