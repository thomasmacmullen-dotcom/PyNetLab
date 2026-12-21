# Windows Installer RC1: evaluation and acceptance

This branch adds a Windows x64 per-user setup wizard to the 1.0.0 source
baseline without modifying the published v1.0 tag or portable distribution.
It is unsigned and not approved for public binary redistribution.

## Build

On Windows x64, install Python 3.11 and Inno Setup 6, then from the project root:

```powershell
python -m pip install -r requirements-build.txt
python scripts/build_distribution.py
python scripts/build_windows_installer.py
```

Set the ISCC environment variable to the full compiler path if automatic
discovery fails. The dedicated GitHub Actions workflow builds an evaluation
artifact, never a release asset. It first runs all source tests, builds the
portable ZIP, verifies its checksum, compiles the installer, silently installs
to an isolated folder, checks installed payload hashes and runs the packaged
GUI smoke test. It verifies the Start Menu shortcut, uninstalls, and checks
that a file outside the installation directory was preserved. The report
does not certify a standard-user desktop installation, clean Windows machine,
or actual student-project retention under all scenarios.

## Acceptance record: December 21, 2026

**Installer RC1 technically accepted by the maintainer.** The maintainer
reported that all eight manual acceptance tests presented with the evaluation
artifact passed: graphical wizard, optional desktop shortcut, Start Menu
launch, saving a working copy of a lab, application restart, uninstall via
Installed Apps, preservation of the saved project, and reinstall/reopen.

The accepted build is commit 13add4d7c172221e7683c49e76576df29e05982a,
[GitHub Actions run 50897233706](https://github.com/thomasmacmullen-dotcom/PyNetLab/actions/runs/50897233706)
with Inno Setup 6.7.1. All 372 source tests and automated installation,
installed-payload integrity, application smoke, shortcut and uninstall checks
passed. Technical acceptance does not establish licensing approval or
institutional deployment clearance.

The extended checklist below remains available for separately confirming
items not explicitly included in the eight-test manual acceptance record.

## Extended maintainer acceptance checklist

- [ ] Verify installer SHA-256 against the supplied checksum.
- [ ] Launch wizard on Windows x64 without Python installed.
- [ ] Verify per-user install without elevation and select a custom path.
- [ ] Verify Start Menu shortcut, optional desktop shortcut and launch option.
- [ ] Open all 76 labs and the student workbook; check version and icon.
- [ ] Save a project outside the installation folder; reopen after restart.
- [ ] Uninstall from Windows Installed Apps; verify shortcuts removed and
      saved project, settings and recovery files preserved.
- [ ] Reinstall; verify saved project opens, no unwanted duplicate shortcuts.
- [ ] Confirm institutional endpoint security accepts the installer or obtain
      guidance from campus IT. Do not disable security software.

## Initial licensing review (not approval)

The MIT project license is distinct from bundled libraries. The installer
preserves the portable payload, dependency notices and manifests. The
PyInstaller onedir arrangement retains external Qt DLLs, rather than sealing
them into a single executable. That helps replacement but does not by itself
establish LGPL compliance.

| Component | Evidence and remaining review |
| --- | --- |
| PyNetLab | MIT LICENSE and source tag; confirm ownership of assets and contributions. |
| Qt/PySide6/Shiboken | Community packages 6.8.3, LGPLv3/GPLv3 options; identify exact DLLs/plugins, source including patches, notices, replacement/relinking and applicable installation-information obligations. |
| Python | PSF and bundled component terms; verify full notices for the actual build. |
| PyInstaller | Build tool exception allows application packaging subject to dependency terms; verify exact version terms and included components. |
| Inno Setup | Compiler 6.7.1 recorded; verify exact applicable license, and terms for generated installers; evaluate vendor commercial-use request if applicable. |
| Microsoft runtimes and other DLLs | Identify actual versions and permitted redistribution, along with required notices. |

Primary reference URLs (consulted December 21, 2026):
- https://doc.qt.io/qtforpython-6/licenses.html
- https://doc.qt.io/qtforpython-6/overviews/qtdoc-lgpl.html
- https://doc.qt.io/qtforpython-6/commercial/index.html
- https://pyinstaller.org/en/stable/license.html
- https://docs.python.org/3/license.html
- https://jrsoftware.org/inno-setup/purchase
- https://jrsoftware.org/inno-setup/documentation/topic_setup_privilegesrequired.htm

Before public distribution, inspect the actual build manifest and notice files,
obtain exact corresponding sources and document a durable compliant delivery
method; check license texts, replacement/relinking rights, and runtime
redistribution, and record reviewer sign-off. Do not publish binaries before
these items are resolved. An evaluation label alone does not waive license
obligations. A qualified licensing reviewer should approve the proposed
distribution. Code signing is a separate security and deployment issue.
