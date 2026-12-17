"""Welcome dialog and lab browser for PyNetLab."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QHBoxLayout, QLabel, QLineEdit,
    QListWidget, QListWidgetItem, QPushButton, QVBoxLayout, QWidget,
)

from . import display_version
from .lab_catalog import discover_labs, filter_labs, recent_paths

ROLE = Qt.ItemDataRole.UserRole


class WelcomeDialog(QDialog):
    def __init__(self, settings, parent=None, labs=None):
        super().__init__(parent)
        self.setWindowTitle(f"Welcome to PyNetLab {display_version()}")
        self.resize(880, 570)
        self.setMinimumSize(680, 450)
        self.settings = settings
        self.labs = discover_labs() if labs is None else tuple(labs)
        self.choice = None
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 16)
        root.setSpacing(12)
        title = QLabel("PyNetLab")
        title.setStyleSheet("font-size: 25pt; font-weight: 700;")
        root.addWidget(title)
        root.addWidget(QLabel(f"{display_version()}  |  Network simulator"))
        columns = QHBoxLayout()
        columns.setSpacing(22)
        root.addLayout(columns, 1)
        left = QWidget()
        left.setMinimumWidth(220)
        left.setMaximumWidth(290)
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)
        columns.addWidget(left)
        new = QPushButton("New blank topology")
        new.clicked.connect(lambda: self.choose("new"))
        left_layout.addWidget(new)
        open_file = QPushButton("Open project file…")
        open_file.clicked.connect(lambda: self.choose("open"))
        left_layout.addWidget(open_file)
        left_layout.addSpacing(12)
        left_layout.addWidget(QLabel("Recent projects"))
        self.recent = QListWidget()
        for path in recent_paths(settings.value("recentProjects", [])):
            item = QListWidgetItem(path.name)
            item.setToolTip(str(path))
            item.setData(ROLE, str(path))
            self.recent.addItem(item)
        left_layout.addWidget(self.recent, 1)
        self.recent_hint = QLabel("No recent projects." if not self.recent.count() else
                                  "Select a project to reopen it.")
        self.recent_hint.setWordWrap(True)
        left_layout.addWidget(self.recent_hint)
        self.reopen = QPushButton("Open selected project")
        self.reopen.setEnabled(False)
        self.reopen.clicked.connect(self.open_recent)
        self.recent.currentItemChanged.connect(lambda current, _: self.reopen.setEnabled(current is not None))
        self.recent.itemDoubleClicked.connect(lambda _: self.open_recent())
        left_layout.addWidget(self.reopen)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)
        columns.addWidget(right, 1)
        heading = QLabel("Classroom lab browser")
        heading.setStyleSheet("font-size: 15pt; font-weight: 600;")
        right_layout.addWidget(heading)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search lab number, topic or protocol")
        self.search.setAccessibleName("Search laboratories")
        right_layout.addWidget(self.search)
        self.category = QComboBox()
        self.category.setAccessibleName("Laboratory category")
        self.category.addItem("All topics", None)
        for category in dict.fromkeys(lab.category for lab in self.labs):
            self.category.addItem(category, category)
        right_layout.addWidget(self.category)
        self.count = QLabel()
        right_layout.addWidget(self.count)
        self.results = QListWidget()
        self.results.setAccessibleName("Matching laboratories")
        right_layout.addWidget(self.results, 1)
        self.detail = QLabel()
        self.detail.setWordWrap(True)
        self.detail.setMinimumHeight(48)
        right_layout.addWidget(self.detail)
        self.open_lab = QPushButton("Open lab as working copy")
        self.open_lab.clicked.connect(self.open_selected_lab)
        right_layout.addWidget(self.open_lab)
        self.search.textChanged.connect(self.refresh)
        self.category.currentIndexChanged.connect(self.refresh)
        self.results.currentItemChanged.connect(self.selection_changed)
        self.results.itemDoubleClicked.connect(lambda _: self.open_selected_lab())
        self.search.returnPressed.connect(self.open_selected_lab)
        self.refresh()

        footer = QHBoxLayout()
        self.startup = QCheckBox("Show welcome screen on startup")
        self.startup.setChecked(settings.value("showWelcome", True, type=bool))
        footer.addWidget(self.startup)
        footer.addStretch()
        close = QPushButton("Continue to editor")
        close.clicked.connect(self.reject)
        footer.addWidget(close)
        root.addLayout(footer)
        self.finished.connect(lambda _: settings.setValue("showWelcome", self.startup.isChecked()))
        for button in (new, open_file, self.reopen, self.open_lab, close):
            button.setAutoDefault(False)
        self.search.setFocus()

    def refresh(self, *_):
        self.results.clear()
        labs = filter_labs(self.labs, self.search.text(), self.category.currentData())
        self.count.setText(f"{len(labs)} of {len(self.labs)} labs")
        for lab in labs:
            item = QListWidgetItem(lab.label)
            item.setData(ROLE, lab)
            item.setToolTip(lab.category)
            self.results.addItem(item)
        if labs:
            self.results.setCurrentRow(0)
        else:
            self.selection_changed(None)

    def selection_changed(self, item, *_):
        lab = item.data(ROLE) if item else None
        self.open_lab.setEnabled(lab is not None)
        self.detail.setText(f"{lab.category}\nOriginal example remains unchanged; Save asks for a new file."
                            if lab else "No matching labs. Change the search or category.")

    def choose(self, action, path=None):
        self.choice = (action, path)
        self.accept()

    def open_recent(self):
        item = self.recent.currentItem()
        if item:
            self.choose("recent", item.data(ROLE))

    def open_selected_lab(self):
        item = self.results.currentItem()
        if item:
            self.choose("lab", str(item.data(ROLE).path))
