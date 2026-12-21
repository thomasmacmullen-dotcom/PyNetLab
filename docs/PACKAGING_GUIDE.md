# PyNetLab 1.0: Native evaluation distribution

Native evaluation builds target Windows x86-64, Linux x86-64 and macOS Apple silicon (arm64).
Native packages include the Python interpreter, Qt runtime, all 76 labs,
classroom activities, documentation and the application icon. No separate
Python install is required to start a compatible package. They are portable
folder builds, not system installers or single-file executables.

## Evaluation and testing (not public release assets)

Authorized evaluators can find the **Native packages** workflow run on GitHub
Actions. Sign in to GitHub, download the artifact for your platform and
extract the outer artifact ZIP. The artifact contains the native archive,
SHA-256 checksum and packaged smoke-test report. Extract the native archive
as well and follow START_HERE.txt.

- Windows: launch PyNetLab/PyNetLab.exe. Keep its _internal directory with it.
- Linux: extract with tar, then launch PyNetLab/PyNetLab from the extracted
  folder. A compatible desktop environment and system libraries are required.
- macOS: extract the tar.gz with Archive Utility or tar, then open
  PyNetLab.app. The archive preserves app bundle symlinks.

Native builds are unsigned for public distribution (the macOS bundler may
apply an ad hoc signature but no Developer ID or notarization is provided).
If local security policy prevents launch, consult your administrator or use
the source version. Do not disable OS security protections. No installer,
automatic updater, file association, or other architecture is supplied.

## Data and resources

Bundled labs remain protected working copies. Save your own projects to a
writable folder outside the examples directory. Settings, recovery snapshots
and recent files use the existing per-user Qt locations. Application
resources are located relative to the runtime bundle, not the working
directory. Help > Open documentation folder and Help > About PyNetLab
are available from the main window.

## Build on the target operating system

Requires Python 3.11 and a compatible OS. In a fresh virtual environment:

```sh
python -m pip install -r requirements-build.txt
python scripts/build_distribution.py
```

The script uses PyInstaller to generate a native onedir distribution. The
result, checksum and smoke-test report appear in release/. Build outputs use
the version and the detected target architecture in their names. Run on each
target OS rather than cross-compiling. The GitHub matrix uses Windows 2022,
Ubuntu 22.04 and macOS 15 runners. Top-level tool/runtime versions are pinned;
this does not promise bit-for-bit reproducible builds.

The smoke test launches the packaged application from an unrelated working
directory in Qt offscreen mode using isolated settings and validates the GUI,
icon, lab browser, all bundled project loads, documentation, working-copy
protection, classroom scoring, file round trip, IPv4 and IPv6 pings and
subnet calculation. This does not replace manual platform acceptance testing.

For the source checkout, continue using requirements.txt and python run.py.

## Release gates

The v1.0 stable release is source-only. Native artifacts are evaluation builds, not published production releases.
The original PyNetLab source code and documentation are MIT-licensed; the
third-party licenses for Python, Qt and related components still apply.
Native distributions contain LICENSE, THIRD_PARTY_NOTICES.md, available
dependency notices, BUILD_INFO.json, BUNDLE_MANIFEST.json and SMOKE_TEST.json.
The outer workflow artifact also contains the standalone JSON reports and
archive checksum for review without extracting the native package.

The inventory is a record of files and installed-package notices, not a
complete compliance or security audit. Verify corresponding dependency
sources, license notices, replacement/relinking and other applicable
redistribution requirements before approving stable binaries. See
[release checklist](RELEASE_CHECKLIST.md). Unsigned builds require manual
platform acceptance; no signing or notarization is provided.
