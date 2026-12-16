"""Application entry point."""

import sys

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from . import __version__
from .main_window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("PyNetLab")
    app.setApplicationVersion(__version__)
    app.setOrganizationName("PyNetLab")
    window = MainWindow()
    window.show()
    if window.show_welcome_at_startup():
        QTimer.singleShot(0, window._show_welcome)
    return app.exec()

