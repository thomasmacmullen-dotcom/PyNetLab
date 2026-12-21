# PyNetLab 1.0 Windows Installer RC2 (evaluation)

RC2 is a packaging-only experiment based on the accepted RC1 and audit. It
does not replace the stable v1.0 source release or certify redistribution
compliance. The Windows x64 package stays unsigned and evaluation-only.
It uses a separate installer identity, default install directory and shortcut
group so that installing it does not overwrite RC1. Application per-user
settings remain shared with PyNetLab; save projects outside both installations.

## Changes

- Normalize distribution metadata names and collect wheel notices and SBOM candidates.
- Keep only the Qt widgets-related runtime and the desktop/offscreen/minimal
  platform plugins, modern Windows style, ICO and SVG image/icon support.
  PNG is built into Qt. No QTranslator is installed, so remove compiled
  localization catalogs. Remove unused QtNetwork, TLS, image plugins, and
  Mesa software OpenGL renderer. Python SHA-256 uses its built-in fallback
  instead of the OpenSSL module. No simulator networking features depend on
  real socket/TLS operations. Validate actual Windows display/graphics behavior
  on different machines; removal is experimental.
- Preserve external Qt DLL layout. Validate no prohibited legacy DLLs remain
  or are named in native imports, and record actual PE versions, imports,
  hashes and matched wheel/Python origins. An unmatched origin is not approval.
- Acquire upstream QtBase, QtSvg and PySide/Shiboken 6.8.3 source candidate
  archives with pinned SHA-256 from official Qt mirror listings. Include GPL
  and LGPL texts and a ZIP of upstream notice/attribution candidates in the
  installer and provide the full source candidates as a separate CI artifact.
  These are candidates, not yet proven exact corresponding wheel build source.
- Include the Inno Setup 6.7.1 upstream license from tag is-6_7_1
  https://github.com/jrsoftware/issrc/blob/is-6_7_1/license.txt
  and verify compiler version. Additional installer engine notices and
  commercial-use determination remain to be reviewed.

## Build and validation

Run the Windows RC2 workflow or from Windows x64 with Python 3.11.9 and Inno Setup 6.7.1:

```powershell
python -m pip install -r requirements-build.txt
$env:PYNETLAB_RC2_LEAN = '1'
$env:QT_QPA_PLATFORM = 'offscreen'
python -m unittest discover -s test -v
python scripts/fetch_rc2_sources.py --output release/source-candidates
python scripts/build_distribution.py
python scripts/build_windows_installer.py --source-dir release/source-candidates
```

The automated smoke test now includes a known SHA-256 value alongside
76 labs, classroom scoring, file round trip, IPv4/IPv6, GUI and documentation.
The installed payload is validated byte-for-byte and uninstalled silently.

## Acceptance record: December 21, 2026

**Installer RC2 technically accepted by the maintainer.** The maintainer
reported that all eight manual acceptance checks presented with the evaluation
artifact passed: graphical installation, Start Menu launch, desktop shortcut,
representative labs, graphical topology/icons/packet visualization, project
save/reopen, uninstall with saved project preservation, and reinstall/reopen.

Accepted build: commit aff5d4aa02ac94a4de30adff007df78c952bb1d1,
[Actions run 50905637744](https://github.com/thomasmacmullen-dotcom/PyNetLab/actions/runs/50905637744),
artifact 17483455655. Installer SHA-256:
8eed3bb298ab2603e46507f8620e47d946713521fbc11242d4a73aef2fe4559e.
CI passed 378 tests, installed-file verification, application smoke test,
shortcut check and uninstall. The actual application manifest contained
183 files, including 79 DLL/PYD files; no targeted OpenSSL or Mesa payload
remained. The 43 unmatched native origins were Microsoft API-set DLLs and
ucrtbase.dll. Source candidate archive artifact 17483825224 is temporary
evaluation evidence, not durable public source access.

Separate testing on clean representative Windows machines and actual rebuilt
Qt library replacement is not established by the maintainer report.
Licensing and public redistribution remain unapproved.

## Qt replacement and source access plan (not proven yet)

The application installs Qt6Core.dll, Qt6Gui.dll, Qt6Widgets.dll and Qt6Svg.dll
as external files in PyNetLab/_internal/PySide6. To test a compatible
rebuilt library on an authorized evaluation machine, close PyNetLab, create
a backup of the evaluation installation, then replace the relevant libraries
and matching plugins/bindings with an ABI- and toolchain-compatible rebuilt
set. Start the application and exercise the GUI and lab suite. Restore the
backup afterward. Do not substitute arbitrary internet DLLs.

Independent rebuilding and compatibility testing must establish what exact
sources, patches, compiler, configuration, and wheel/build scripts are needed.
Keep source archives with hashes and any required source/build materials
available next to the public binary download at no additional charge under
the chosen license method once the reviewer approves. CI artifacts expire
and do not establish durable public source availability.

## Remaining review gate

- Confirm exact wheel build provenance and applicable notices for shipped
  components (including embedded Qt third-party code); candidate notice archive
  may cover a superset of components and is not a reviewed attribution list.
- Resolve remaining Microsoft runtime origin and redistributable terms, any
  installer engine attribution needs, and author contribution/asset rights.
- Validate compatible-library substitution with actual rebuilt libraries.
- Establish durable equivalent source access; obtain qualified review.
- [x] Maintainer completed the eight manual acceptance checks described above.
- [ ] Verify representative clean Windows machines without Python, independent
  of the maintainer acceptance environment.
- No public binary release until explicitly authorized after all review gates.

See WINDOWS_BINARY_LICENSE_REVIEW.md for the original RC1 evidence.
