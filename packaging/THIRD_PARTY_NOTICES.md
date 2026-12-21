# Third-party components and distribution review

Original PyNetLab code and accompanying documentation are licensed under MIT
(see LICENSE). The MIT grant does not apply to third-party components.

## Component references for 1.0

The native build uses Python 3.11, PySide6-Essentials and Shiboken6 6.8.3,
and PyInstaller 6.16.0. Actual versions appear in BUILD_INFO.json.

- Qt for Python: https://doc.qt.io/qtforpython-6/licenses.html
- Qt LGPLv3 text: https://doc.qt.io/qtforpython-6/overviews/qtdoc-lgpl.html
- Qt 6.8.3 upstream source archives: https://download.qt.io/archive/qt/6.8/6.8.3/single/
- PySide6/Shiboken 6.8.3 upstream source archives: https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.8.3-src/
- Python licensing: https://docs.python.org/3/license.html
- Python source releases: https://www.python.org/downloads/source/
- PyInstaller licensing and bundled-application exception: https://pyinstaller.org/en/stable/license.html
- PyNetLab source and build scripts: https://github.com/thomasmacmullen-dotcom/PyNetLab

Qt for Python and Qt include components with their own licenses, including
LGPLv3 and other terms. PyInstaller's exception addresses bundled
applications, not the obligations of their dependencies. The Python runtime
also carries its own license and notices. System and compiler runtime
libraries may appear in platform-specific distributions.

## Inventory and remaining review

The build records installed component versions and copies available upstream
license/notice files into dependency-notices/. BUILD_INFO.json records the
files collected; BUNDLE_MANIFEST.json lists actual application files (including
native libraries and symlinks). Neither inventory proves that every required
notice or corresponding source has been supplied. Upstream source references
are starting points for identifying exact corresponding source, including
patches and build information if applicable.

Native evaluation artifacts are for evaluation, not approved for unrestricted public
redistribution. Before public stable binary publication, review every target's
manifest, notices, exact corresponding source and any applicable source
delivery, replacement/relinking, reverse-engineering and other license
requirements. Document the chosen compliance method and obtain any necessary
review. A source-only release can be considered separately from native binaries.

No claim of comprehensive legal compliance, security certification, or
third-party endorsement is made.
