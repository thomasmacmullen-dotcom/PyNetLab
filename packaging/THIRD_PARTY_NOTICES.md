# Third-party components and distribution review

PyNetLab uses Qt for Python (PySide6 and Shiboken), Python, and PyInstaller.
The beta build script records dependency versions and collects license and
notice files available in the installed build environment. The inventory is
not a complete legal or redistributable-component audit.

- Qt for Python: https://doc.qt.io/qtforpython-6/licenses.html
- Qt LGPL information: https://doc.qt.io/qtforpython-6/overviews/qtdoc-lgpl.html
- Qt source: https://code.qt.io/ and https://download.qt.io/official_releases/QtForPython/
- Python licensing: https://docs.python.org/3/license.html
- PyInstaller licensing: https://pyinstaller.org/en/stable/license.html
- PyNetLab source: https://github.com/thomasmacmullen-dotcom/PyNetLab

Separate dependency licenses remain applicable. Before publishing stable
binary releases, review the exact bundled Qt libraries and other components,
required notices and source availability, and applicable license obligations.
A project source-code license alone does not address dependency redistribution.
