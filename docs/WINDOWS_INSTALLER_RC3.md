# PyNetLab v1.0 Windows Installer RC3 (evaluation)

This packaging-only candidate preserves accepted RC2 and stable v1.0.
The installer is unsigned, uses its own per-user identity, directory and
shortcuts, and targets Windows 10/11 x64. Projects and application settings
remain per-user and shared between PyNetLab versions: save projects outside
the installed folder.

## RC3 changes

- Omit all 42 app-local api-ms-win-* DLLs and ucrtbase.dll from RC2's payload.
  Windows 10/11 includes the Universal CRT as an OS component and Microsoft
  documents that the system version takes precedence even when local copies
  exist. The installer continues to require Windows 10 or newer.
- Retain separately identified wheel/CPython-derived MSVCP and VCRUNTIME
  libraries to avoid silently requiring a separate administrator installation.
  Their origins are hash-matched; rights are not established merely by origin.
- Require that every remaining bundled DLL/PYD matches an installed wheel or
  CPython runtime file, or fail the build. Report actual version, SHA-256,
  imports and origin. Assert prohibited legacy libraries and app-local UCRT
  are absent. OS imports are expected, not a missing-dependency error.
- Pin all eight build dependency versions, compare the wheel SHA-256 with
  PyPI release metadata, then install from those exact local wheel hashes.
  Include wheel names, URLs, versions and metadata in the installed evidence.
  This identifies binary inputs but not their complete corresponding sources.
- Test the installed GUI with both Qt offscreen and native Windows QPA.
  This is CI, not a standard-user Windows 10/11 clean-machine certification.
- Retain LGPL/GPL texts, version-pinned source archives, and notice candidates.
  CI artifacts expire, so source access is not yet a durable public offer.

## Build

On Windows x64 with Python 3.11.9 and Inno Setup 6.7.1:

```powershell
python -m pip download --only-binary=:all: -r requirements-windows-rc3.txt -d wheelhouse
python scripts/record_rc3_wheels.py --wheel-dir wheelhouse --output release/source-candidates
python -m pip install --force-reinstall --no-index --find-links wheelhouse --require-hashes -r release/source-candidates/WHEEL_LOCK.txt
$env:PYNETLAB_RC3_SYSTEM_CRT = '1'
$env:QT_QPA_PLATFORM = 'offscreen'
python -m unittest discover -s test -v
python scripts/fetch_rc2_sources.py --output release/source-candidates
python scripts/build_distribution.py
python scripts/build_windows_installer.py --source-dir release/source-candidates
```

## Proposed redistribution package and unresolved gates

The app remains MIT-licensed. RC3 is not authorized for public release.
The Qt 6.8.3 LGPL route under review retains external DLLs that can be
replaced by compatible rebuilt versions. The precise LGPL/GPL module
conditions and attribution/license requirements must be reviewed.

- [ ] Confirm wheel-supplier build provenance: source revisions, patches,
  compiler/SDK, build configuration, build scripts and relevant dependencies.
  Supplier-provided source archives and PyPI wheel hashes are evidence but
  do not by themselves prove exact corresponding source.
- [ ] Build compatible Qt/PySide/Shiboken libraries using the verified inputs
  and documented Windows build procedure and run PyNetLab with the rebuilt
  interface-compatible replacements, recording the hashes and results.
- [ ] Confirm complete relevant Qt third-party attribution and notices.
- [ ] Confirm rights/conditions on retained MSVC compiler runtime files,
  including CPython Windows-binary additional terms. An origin match is not
  authorization. Obtain review of any terms that apply only to Microsoft
  code and cannot restrict LGPL rights. Do not claim Microsoft approval.
- [ ] Verify Inno Setup engine notices, commercial-use determination and
  original author asset/contribution rights.
- [ ] Select permanent equivalent source access adjacent to approved public
  binary downloads; preserve verified archives, corresponding build scripts,
  patches, and replacement instructions, and maintain availability. The
  regeneration script and upstream URLs are helpful but alone insufficient.
- [ ] Test clean representative Windows 10 and 11 x64 machines without Python,
  including non-administrative installation, desktop UI, all labs and
  saved projects. Separately test machines without existing Visual C++ runtime.
- [ ] Qualified reviewer approves licensing package, then explicit maintainer
  authorization of public binary release.

References (consulted 2026-12-21):
- Microsoft Universal CRT deployment:
  https://learn.microsoft.com/cpp/windows/universal-crt-deployment
- Microsoft redistribution conditions:
  https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files
- Qt for Python 6.8 Windows source build procedure:
  https://doc.qt.io/qtforpython-6.8/building_from_source/windows.html
- Qt for Python LGPL text:
  https://doc.qt.io/qtforpython-6/overviews/qtdoc-lgpl.html
- See WINDOWS_BINARY_LICENSE_REVIEW.md and WINDOWS_INSTALLER_RC2.md
  for preceding evidence and source-access plans.
