# RC4 independent Qt C++ library replacement: Stage A

Status: controlled Windows build/test initiated, evaluation only. A passing
run demonstrates functional replacement of the scoped C++ binaries, not
complete LGPL compliance, upstream wheel build correspondence or complete
PySide/Shiboken replacement. RC4 functional acceptance remains recorded on
the licensing remediation branch. No release or installer rebuild is intended.

## Why two stages?

RC4 ships 11 Qt C++ DLL/plugin paths (8 from QtBase and 3 from QtSvg),
6 PySide/Shiboken DLL/PYD paths, and 9 CPython DLL/PYD paths. Start by
rebuilding the Qt C++ libraries and test them with the existing bindings.
This isolates ABI/configuration incompatibilities from binding generator
or Python-module issues. Stage B independently rebuilds the full compatible
PySide/Shiboken stack, verifies all binding support-file changes and
exercises the full replacement harness. It is not yet executed.

## Reproducible Stage A workflow

The Windows x64 workflow retrieves the already accepted RC4 evaluation
installer (Actions run 50914034309, artifact 17486573585) and source
evidence (artifact 17486237702). No new installer or portable ZIP is built.

- Require the exact frozen installer SHA-256
  `60e729d18258545de8b605a8ed25c05bcd3aa88dde336ce8f40ce09e34f0245b`.
- Verify all three source archive hashes; cross-check the RC4 wheel
  filenames, versions and SHA-256 against the recorded RC3 wheel
  provenance and RC4 lock. A match proves the recorded wheel identity,
  not the vendor's original compilation inputs.
- Build QtBase and QtSvg 6.8.3 from the verified tarballs using release,
  shared MSVC x64 configuration. Exact flags, toolchain details, configure
  cache and logs are evidence; the independent configuration is not
  asserted to reproduce the official wheel build.
- Add one harmless, exported marker to each source tree, retain its patch
  and source hashes, and require the matching export in Qt6Core.dll and
  Qt6Svg.dll. These markers add symbols, not behavioral changes.
- Install frozen RC4 in an isolated runner directory, verify all 26
  original native hashes, stage a copy, and run a fresh baseline GUI smoke.
- Replace all 11 Qt DLL/plugin paths in the staged copy with the locally
  built files. Reject missing or identical stock binaries.
- Run both fresh offscreen and native Windows smoke tests with a 76-lab
  expectation; record the startup process's audited native module paths
  and file hashes. Required startup modules must resolve to the staged
  application, not the build directory or system Qt. Lazily loaded plugin
  paths not observed in the startup process are reported, not marked as
  loaded.
- Verify the original's 26 native hashes and the final staged hashes,
  including unchanged PySide/Shiboken and CPython files. Uninstall the
  original evaluation installation.
- Upload JSON, toolchain/configuration evidence, marker patches and logs only;
  do not publish the rebuilt DLLs, installer or source archives from this
  workflow. A failure retains diagnostics and does not authorize release.

The source and evaluation installer artifacts expire; this workflow will
fail explicitly if unavailable. Retain authorized copies privately and
arrange durable release-specific public source delivery only after review.
A GitHub hosted runner with the MSVC runtime is not a clean-client
prerequisite test; that acceptance gate remains separate.

## Run and inspect

[Workflow](../.github/workflows/windows-qt-replacement-stage-a.yml) is
scoped to the `windows-qt-replacement-validation` branch, also supports
manual dispatch if available. Review `stage-a-result.json`, 
`rc4-wheel-source-crosscheck.json`, marker patches/exports,
`replacement-hashes.json`, baseline and replacement smoke reports,
`loaded-modules.json`, configure caches and logs in the evidence artifact.

The 9 Python preflight unit tests exercise frozen hashes, replacement path
coverage, missing/stock files, lock validation, marker patch generation and
stale-smoke-report prevention. They do not run native Windows or compile Qt.

If Stage A fails, diagnose the specific phase and record the build
configuration/import mismatch before retrying. Do not substitute the
upstream wheel DLLs to obtain a passing independent replacement test.
Stage B remains pending: agree on a supported libclang toolchain and
document actual binding-generator inputs, then independently rebuild and
validate PySide/Shiboken and any support data together with Qt C++.

### References

- Qt Windows source build: https://doc.qt.io/qt-6.8/windows-building.html
- PySide Windows source build: https://doc.qt.io/qtforpython-6.8/building_from_source/windows.html
- GitHub download-artifact: https://github.com/actions/download-artifact
- [Licensing remediation report](WINDOWS_LICENSING_REMEDIATION.md)

Public distribution stays on hold pending exact source correspondence,
complete applicable notices, replacement coverage, source access, clean
Windows prerequisite testing and qualified licensing review.
