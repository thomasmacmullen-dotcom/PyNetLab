"""Classroom dock and staged instructor authoring dialogs."""
from copy import deepcopy
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QDockWidget, QFileDialog, QFormLayout,
    QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMessageBox, QPlainTextEdit,
    QPushButton, QSpinBox, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)
from .activity import CHECKS, assess, completion_report, configuration_snapshot, fingerprint, validate_activity
from .lab_catalog import is_bundled_lab


class ObjectiveEditor(QDialog):
    def __init__(self, topology, objective=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Objective check")
        self.topology = topology
        self.result = None
        form = QFormLayout(self)
        self.label = QLineEdit()
        self.kind = QComboBox()
        for key, (label, _, _) in CHECKS.items():
            self.kind.addItem(label, key)
        self.device = QComboBox()
        for d in topology.devices:
            self.device.addItem(f"{d.name} ({d.device_type})", d.id)
        self.interface = QComboBox()
        self.value = QLineEdit()
        self.points = QSpinBox()
        self.points.setRange(1, 100)
        self.points.setValue(10)
        for name, widget in (("Student objective", self.label), ("Check type", self.kind),
                             ("Device", self.device), ("Interface", self.interface),
                             ("Expected value", self.value), ("Points", self.points)):
            form.addRow(name, widget)
        self.kind.currentIndexChanged.connect(self._update_kind)
        self.device.currentIndexChanged.connect(self._update_ports)
        self._update_ports()
        self._update_kind()
        if objective:
            self.label.setText(objective["label"])
            self.kind.setCurrentIndex(self.kind.findData(objective["kind"]))
            self.device.setCurrentIndex(self.device.findData(objective["device"]))
            self.interface.setCurrentIndex(self.interface.findData(objective["interface"]))
            self.value.setText(objective["value"])
            self.points.setValue(objective["points"])
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)
        self.resize(520, 280)

    def _update_ports(self):
        self.interface.clear()
        if self.device.currentData():
            for p in self.topology.get_device(self.device.currentData()).interfaces:
                self.interface.addItem(p.name, p.id)

    def _update_kind(self):
        _, needs_port, prompt = CHECKS[self.kind.currentData()]
        self.interface.setEnabled(needs_port)
        self.value.setPlaceholderText(prompt)
        self.value.setToolTip(prompt)

    def save(self):
        row = dict(label=self.label.text(), kind=self.kind.currentData(),
                   device=self.device.currentData() or "",
                   interface=(self.interface.currentData() or "") if self.interface.isEnabled() else "",
                   value=self.value.text(), points=self.points.value())
        try:
            self.result = validate_activity(dict(title="Draft", instructions="Draft", objectives=[row]))["objectives"][0]
        except ValueError as exc:
            QMessageBox.warning(self, "Invalid objective", str(exc))
            return
        self.accept()


class ActivityEditor(QDialog):
    def __init__(self, topology, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Instructor: author activity")
        self.topology = topology
        self.result = None
        activity = deepcopy(topology.activity) or dict(title="", instructions="", objectives=[])
        self.rows = activity["objectives"]
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.title = QLineEdit(activity["title"])
        self.instructions = QPlainTextEdit(activity["instructions"])
        self.instructions.setAccessibleName("Activity instructions")
        self.instructions.setPlaceholderText("Describe the student tasks without exposing solution checks.")
        form.addRow("Activity title", self.title)
        form.addRow("Student instructions", self.instructions)
        layout.addLayout(form)
        self.table = QTableWidget(0, 4)
        self.table.setAccessibleName("Activity objectives")
        self.table.setHorizontalHeaderLabels(["Objective", "Check", "Expected value", "Points"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        layout.addWidget(self.table)
        actions = QHBoxLayout()
        for title, callback in (("Add objective", self.add), ("Edit selected", self.edit), ("Remove selected", self.remove)):
            button = QPushButton(title)
            button.clicked.connect(callback)
            actions.addWidget(button)
        layout.addLayout(actions)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.refresh()
        self.resize(770, 510)

    def refresh(self):
        self.table.setRowCount(len(self.rows))
        for i, row in enumerate(self.rows):
            for j, data in enumerate((row["label"], CHECKS[row["kind"]][0], row["value"], row["points"])):
                self.table.setItem(i, j, QTableWidgetItem(str(data)))

    def add(self):
        if len(self.rows) >= 50 or not self.topology.devices:
            QMessageBox.information(self, "Add objective", "Add devices first; maximum 50 objectives.")
            return
        dialog = ObjectiveEditor(self.topology, parent=self)
        if dialog.exec():
            self.rows.append(dialog.result)
            self.refresh()

    def edit(self):
        i = self.table.currentRow()
        if i >= 0:
            dialog = ObjectiveEditor(self.topology, self.rows[i], self)
            if dialog.exec():
                self.rows[i] = dialog.result
                self.refresh()

    def remove(self):
        i = self.table.currentRow()
        if i >= 0:
            del self.rows[i]
            self.refresh()

    def save(self):
        try:
            self.result = validate_activity(dict(title=self.title.text(),
                                            instructions=self.instructions.toPlainText(), objectives=self.rows))
        except ValueError as exc:
            QMessageBox.warning(self, "Invalid activity", str(exc))
            return
        self.accept()


class ActivityDock(QDockWidget):
    def __init__(self, window):
        super().__init__("Classroom activity", window)
        self.window = window
        self.result = None
        self._key = None
        widget = QWidget()
        layout = QVBoxLayout(widget)
        self.mode = QComboBox()
        self.mode.setAccessibleName("Activity view")
        self.mode.addItems(["Student view", "Instructor view"])
        self.mode.currentIndexChanged.connect(self.render)
        layout.addWidget(self.mode)
        self.heading = QLabel()
        self.heading.setTextFormat(Qt.TextFormat.PlainText)
        self.heading.setWordWrap(True)
        layout.addWidget(self.heading)
        self.instructions = QPlainTextEdit()
        self.instructions.setAccessibleName("Activity instructions")
        self.instructions.setReadOnly(True)
        layout.addWidget(self.instructions)
        self.table = QTableWidget(0, 3)
        self.table.setAccessibleName("Activity objectives")
        self.table.setHorizontalHeaderLabels(["Objective", "Status", "Points"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table.setWordWrap(True)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        layout.addWidget(self.table)
        self.score = QLabel()
        self.score.setAccessibleName("Activity score")
        self.score.setWordWrap(True)
        layout.addWidget(self.score)
        self.check = QPushButton("Check objectives")
        self.check.clicked.connect(self.run_checks)
        layout.addWidget(self.check)
        self.student = QLineEdit()
        self.student.setAccessibleName("Student identifier")
        self.student.setPlaceholderText("Student name (optional)")
        layout.addWidget(self.student)
        self.export = QPushButton("Export completion report")
        self.export.clicked.connect(self.export_report)
        layout.addWidget(self.export)
        self.author = QPushButton("Create / edit activity")
        self.author.clicked.connect(self.author_activity)
        layout.addWidget(self.author)
        self.remove = QPushButton("Remove activity")
        self.remove.clicked.connect(self.remove_activity)
        layout.addWidget(self.remove)
        note = QLabel("Practice feedback only. Instructor view is not password protected.")
        note.setWordWrap(True)
        layout.addWidget(note)
        self.setWidget(widget)
        widget.setMinimumWidth(310)
        self.refresh()

    def reset_project(self):
        self.mode.setCurrentIndex(0)
        self.student.clear()
        self.result = None
        self._key = None
        self.refresh()

    def refresh(self):
        key = fingerprint(configuration_snapshot(self.window.topology))
        if key != self._key:
            self.result = None
            self._key = key
        self.render()

    def render(self, *_):
        activity = self.window.topology.activity
        instructor = self.mode.currentIndex() == 1
        self.author.setVisible(instructor)
        self.remove.setVisible(instructor and bool(activity))
        self.check.setEnabled(bool(activity))
        self.export.setEnabled(bool(activity))
        self.student.setEnabled(bool(activity))
        self.heading.setText(activity["title"] if activity else "No classroom activity")
        self.instructions.setPlainText(activity["instructions"] if activity else
                                       "Open a classroom lab or switch to Instructor view to create an activity.")
        rows = activity["objectives"] if activity else []
        self.table.setRowCount(len(rows))
        for i, row in enumerate(rows):
            result = self.result["objectives"][i] if self.result else None
            label = row["label"]
            if instructor:
                try:
                    device = self.window.topology.get_device(row["device"])
                    target = device.name + (f" / {device.interface(row['interface']).name}" if row["interface"] else "")
                except (KeyError, ValueError):
                    target = "Missing device/interface"
                label += f"\n{CHECKS[row['kind']][0]} · {target} · {row['value']}"
            for j, value in enumerate((label, "PASS" if result and result["passed"] else "Not yet" if result else "Unchecked",
                                       f"{result['earned']}/{row['points']}" if result else str(row["points"]))):
                self.table.setItem(i, j, QTableWidgetItem(value))
        self.table.resizeRowsToContents()
        self.score.setText(f"Score: {self.result['earned']}/{self.result['possible']}" if self.result else
                           "Check objectives to calculate current progress." if activity else "")

    def run_checks(self):
        self.refresh()
        if self.window.topology.activity:
            self.result = assess(self.window.topology)
            self.render()

    def export_report(self):
        if not self.window.topology.activity:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Export completion report", "activity_report.txt", "Text files (*.txt)")
        if not path:
            return
        path = Path(path)
        if path.suffix.lower() != ".txt":
            path = path.with_suffix(".txt")
        if is_bundled_lab(path) or path.resolve() == self.window.current_file:
            QMessageBox.warning(self, "Invalid destination", "Choose a separate report file.")
            return
        try:
            self.run_checks()
            path.write_text(completion_report(self.result, self.student.text()), encoding="utf-8")
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, "Report export failed", str(exc))
            return
        self.window.statusBar().showMessage(f"Exported {path.name}", 4000)

    def author_activity(self):
        if self.mode.currentIndex() != 1:
            return
        dialog = ActivityEditor(self.window.topology, self)
        if dialog.exec():
            self.window._record_edit()
            self.window.topology.activity = dialog.result
            self.window._record_edit()

    def remove_activity(self):
        if self.mode.currentIndex() != 1 or not self.window.topology.activity:
            return
        if QMessageBox.question(self, "Remove activity", "Remove activity instructions and objectives?") == QMessageBox.StandardButton.Yes:
            self.window._record_edit()
            self.window.topology.activity = None
            self.window._record_edit()
