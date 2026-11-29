"""Application entry point."""

import sys

from PySide6.QtWidgets import QApplication

from .main_window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("PyNetLab")
    app.setOrganizationName("PyNetLab")
    window = MainWindow()
    window.show()
    return app.exec()
