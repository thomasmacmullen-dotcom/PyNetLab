"""Application entry point, including a noninteractive distribution smoke test."""

import json
import sys
import tempfile
import traceback
from pathlib import Path

from PySide6.QtCore import QSettings, QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from . import __version__, display_version
from .main_window import MainWindow
from .resources import resource_path


def create_application(args):
    app = QApplication(args)
    app.setApplicationName("PyNetLab")
    app.setApplicationVersion(__version__)
    app.setOrganizationName("PyNetLab")
    app.setWindowIcon(QIcon(str(resource_path("assets", "pynetlab.png"))))
    return app


def distribution_smoke(app):
    """Exercise the actual GUI, bundled resources and engine in isolated settings."""
    from hashlib import sha256
    if sha256(b"abc").hexdigest() != "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad":
        raise RuntimeError("SHA-256 fallback failed")
    from .lab_catalog import discover_labs, is_bundled_lab
    from .storage import load_topology, save_topology
    from .activity import assess
    from .networking import NetworkSimulator
    from .diagnostics import subnet_details
    from .welcome import WelcomeDialog

    labs = discover_labs()
    if len(labs) != 76 or not all(is_bundled_lab(lab.path) for lab in labs):
        raise RuntimeError(f"Expected 76 bundled labs, got {len(labs)}")
    topologies = {lab.number: load_topology(lab.path) for lab in labs}
    for guide in ("STUDENT_GUIDE.md", "EDUCATOR_GUIDE.md", "LAB_CATALOG.md", "DIAGNOSTICS_GUIDE.md",
                  "STUDENT_WORKBOOK.md", "INSTRUCTOR_WORKBOOK.md", "CURRICULUM_MAP.md",
                  "CLASSROOM_DEPLOYMENT.md", "ACCESSIBILITY.md", "RELEASE_CHECKLIST.md"):
        if not resource_path("docs", guide).is_file():
            raise RuntimeError(f"Missing bundled guide: {guide}")
    if not resource_path("LICENSE").is_file():
        raise RuntimeError("Original project license missing")
    if app.windowIcon().isNull():
        raise RuntimeError("Application icon not available")
    with tempfile.TemporaryDirectory(prefix="pynetlab-smoke-") as folder:
        root = Path(folder)
        settings = QSettings(str(root / "settings.ini"), QSettings.Format.IniFormat)
        window = MainWindow(settings=settings, recovery_dir=root / "recovery")
        try:
            window.show()
            app.processEvents()
            welcome = WelcomeDialog(settings, window)
            if welcome.results.count() != len(labs):
                raise RuntimeError("Welcome browser does not display every bundled lab")
            welcome.close()
            guide = window._show_learning_guide("Student workbook", "STUDENT_WORKBOOK.md")
            if guide is None or not guide.isVisible():
                raise RuntimeError("Bundled workbook viewer failed")
            guide.close()
            if display_version() not in window.windowTitle():
                raise RuntimeError("Window version mismatch")
            lab72 = next(lab for lab in labs if lab.number == "72")
            if not window._load_project(lab72.path) or window.current_file is not None:
                raise RuntimeError("Bundled lab working-copy protection failed")
            if assess(window.topology)["earned"] != 0:
                raise RuntimeError("Classroom activity score mismatch")
            project = root / "project.json"
            save_topology(window.topology, project)
            if load_topology(project).to_dict() != window.topology.to_dict():
                raise RuntimeError("Project round trip failed")
            t = topologies["01"]
            if not NetworkSimulator(t).ping(t.devices[0].id,t.devices[1].ip_address,1).success:
                raise RuntimeError("IPv4 ping failed")
            t = topologies["68"]
            if not NetworkSimulator(t).ping6(t.devices[0].id,"2001:db8:1::11").success:
                raise RuntimeError("IPv6 ping failed")
            if subnet_details("192.168.1.70/26")["usable_count"] != 62:
                raise RuntimeError("Subnet calculation failed")
        finally:
            window.close()
            settings.sync()
    return {"status":"passed", "version":__version__, "display_version":display_version(),
            "labs":len(labs), "frozen":bool(getattr(sys,"frozen",False)),
            "checks":["SHA-256", "GUI startup", "branding", "lab browser", "all project loads",
                      "bundled guides", "original project license", "workbook viewer", "protected working copy", "classroom activity",
                      "save / reopen", "IPv4 ping", "IPv6 ping", "subnet calculator"]}


def main() -> int:
    # A report file rather than console output also works with Windows GUI executables.
    if len(sys.argv) == 3 and sys.argv[1] == "--smoke-test":
        report = Path(sys.argv[2]).resolve()
        try:
            app = create_application([sys.argv[0]])
            result = distribution_smoke(app)
            code = 0
        except Exception:
            result = {"status":"failed", "error":traceback.format_exc()}
            code = 1
        report.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        return code
    app = create_application(sys.argv)
    window = MainWindow()
    window.show()
    QTimer.singleShot(0, window.start_session)
    return app.exec()
