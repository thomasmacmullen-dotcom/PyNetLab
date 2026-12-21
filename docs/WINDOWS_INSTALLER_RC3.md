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
- Pin all nine build dependency versions, compare the wheel SHA-256 with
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

## Automated validation record: December 21, 2026

Build commit b45f3bdbf1becb391a9b3cfb7a940b9a906e9e83;
[Actions run 50910710719](https://github.com/thomasmacmullen-dotcom/PyNetLab/actions/runs/50910710719).
Installer artifact 17484572479, source candidate artifact 17484233161.

- All 379 automated tests passed.
- All nine wheel hashes verified against PyPI and all three Qt source archive
  hashes verified against the pinned upstream values.
- All 36 bundled DLL/PYD paths match installed wheel or CPython files by SHA-256.
  No unmatched bundled origin remains; 10 retained MSVC DLL paths remain
  subject to redistribution review. No app-local API-set/UCRT DLL is shipped.
- Application payload: 141 files, 36 DLL/PYD paths. Installed payload:
  220 hash-verified files. Both installed offscreen and native Windows
  platform smoke tests, shortcut and uninstall checks passed.
- Installer SHA-256:
  2ded8adaa8f7135512e1d13673dd96bd5d0c61e92e90779a51f7b98212bd9563
  (18,207,729 bytes; downloaded EXE matched the supplied digest).
- The source/archive and wheel verification records, application manifest,
  runtime inventory and validation reports are preserved in
  [license-evidence](license-evidence/) (rc3-*). Underlying source and
  installer evaluation artifacts are retained temporarily by Actions.

## Maintainer acceptance record: December 21, 2026

**Installer RC3 technically accepted for evaluation.** The maintainer reported
passing all eight manual acceptance tests presented with artifact 17484572479:
graphical installation, Start Menu launch, optional desktop shortcut,
representative laboratory projects, topology/packet visualization, project
save/reopen, uninstall with saved-project preservation, and reinstall/reopen.
The accepted artifact is the build and SHA-256 recorded above.

The user's acceptance does not independently establish clean Windows 10/11
testing without Python or MSVC runtimes, rebuilt Qt library substitution,
complete third-party licensing compliance, code signing, or institutional
deployment approval. Public redistribution remains unapproved. RC1, RC2 and
the stable v1.0 source release remain unchanged.
