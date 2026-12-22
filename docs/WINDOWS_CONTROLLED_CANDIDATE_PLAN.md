# Stage D: controlled Windows installer candidate plan

**2026-12-22 • Evaluation only • Public binary distribution HOLD**

The stable source-only v1.0 release and frozen RC4 installer are unchanged.
The validated Stage B rebuild is evidence of functional native replacement,
not the final release build. The Stage C audit is an origin screen, not final
licensing approval. The next installer must be a new, hash-identified
evaluation artifact; proposed name: **RC5-Controlled-Evaluation**.

## Entry gates

- Reconcile Stage A, B and C results. Stage B and C reconciliation is recorded
  in [the combined audit](license-evidence/rc4-stage-b-c-evidence-audit.json).
- Stage C helper-source retry completed and evidence reconciled:
  [159/159 PYZ source matches](license-evidence/rc4-stage-c-follow-up-audit.json).
  Both previously unmatched PyInstaller 6.16.0 helper files declare Apache-2.0.
  Review their applicable terms, notice inclusion and any exception scope
  separately.
- Review source delivery and notice scope by component, not by inference from
  the fact that a wheel installs. Decide how to resolve any unresolved
  license terms before producing a publicly distributable binary.

## D1: independent packaging environment

1. Start from the exact approved v1.0 source baseline, in a new isolated
   branch and short clean Windows x64 build location. Record source commit,
   tool versions, dependency hashes, commands, environment, and configuration.
2. Reuse the tested Qt 6.8.3 QtBase/QtSvg and PySide/Shiboken native install
   recipe from [Stage B](https://github.com/thomasmacmullen-dotcom/PyNetLab/tree/windows-qt-bindings-validation).
   Preserve verified archive bytes and any patches; a shipping candidate
   should omit test-only validation markers, with that change recorded and
   separately tested. Fail if an upstream Qt/PySide wheel binary is silently
   substituted.
3. Assemble a controlled PySide6/Shiboken Python package tree from the
   CMake-installed extensions, DLLs, Python support modules/data, and required
   Qt plugins; resolve PyInstaller discovery/metadata requirements explicitly.
   Do not merely swap DLLs into the old executable. Compare the package's
   Python/support inventory to RC4 and account for differences and licenses.
4. Pin all build inputs (including CPython, PyInstaller, hooks, Inno Setup
   and resolved build-only requirements); retain acquisition and verification
   records. Record all dynamic and static link inputs and toolchain version
   changes. Build a new onedir app rather than modifying RC4.
5. Verify the entire new manifest, PE dependency imports, embedded archive
   module inventory, new native hashes and actual loaded paths. Require
   both native/offscreen passes over all 76 labs and the project regression
   suite. Preserve source/recipe provenance and test results. No assumption
   of bit-for-bit reproducibility merely because versions match.

## D2: component-specific source and notice review

| Component | Evidence now | Remaining disposition |
| --- | --- | --- |
| QtBase/QtSvg | Verified versioned archives, controlled Stage A/B rebuild | Actual build configuration, applicable third-party/static notices, complete corresponding source and instructions for resulting candidate |
| PySide/Shiboken | Verified archive and native install paths; Stage B six bindings pass | Generated/native and Python support files from controlled tree; review signature support notice candidates |
| CPython 3.11.9 | Nine native byte matches to audit interpreter; module matches | Exact versioned source plus external component notices; review zlib 1.3.1, bzip2 1.0.8, libmpdec 2.5.1, XZ/liblzma source, Unicode 14.0.0 and Windows terms |
| PyInstaller and hooks | Pinned wheels, PE section match, embedded-code screen | Helper-source retry, version-specific exception scope and any source/notice obligations |
| Microsoft runtimes | RC4 used system MSVC and OS UCRT | Validate new imports and redistribution rights for any prerequisites; do not silently bundle DLLs |
| Inno Setup | RC4 compiler version and license candidate retained | Pin actual new compiler and review current installer-engine redistribution terms |
| Other wheel/build inputs | Nine frozen wheel identities known | Confirm candidate's actual embedded/build-only content; include applicable notices only after checking scope |

Reconcile the 65 Qt attribution descriptor candidates against the controlled
configuration, linked libraries and embedded/generated data. Preserve the
initial conservative triage; any exclusion requires recorded rationale and
review. Refine the notice collector to omit Python implementation/cache
files incorrectly copied as notice files. Keep complete applicable license
texts and component-level copyright acknowledgments. Identify exact source,
patches, verified build commands and delivery locations for recipients;
expiring Actions artifacts do not provide durable public source access.

## D3: installer acceptance and release decision

- Build an evaluation-only installer from the newly hash-bound onedir
  application, notices and source-delivery instructions.
- Repeat silent per-user install, GUI smoke, shortcut, file-hash verification,
  uninstall and outside-install sentinel checks on an isolated runner.
- Complete manual Windows 10/11 tests including standard user, fresh
  prerequisites, missing/old/x86 runtime handling, clean upgrade/uninstall,
  and documented library replacement without relying on developer paths.
- Inspect final artifact evidence, hash, license/source package, replacement
  instructions, prerequisite distribution policy and digital-signing decision.
- Qualified licensing review and explicit maintainer approval must apply to
  this exact candidate hash before publishing. Until then all binaries remain
  evaluation-only and all public releases remain source-only.

**Current status:** Stage C source lookup and evidence review completed.
Stage D remains a plan only. This document neither executes Stage D nor
creates an RC5 installer. Controlled Python package assembly and candidate
validation are the next implementation tasks.

References: [Qt LGPL obligations](https://www.qt.io/development/open-source-lgpl-obligations),
[PyInstaller 6.16.0 license](https://pyinstaller.org/en/v6.16.0/license.html),
[CPython 3.11 license](https://docs.python.org/3.11/license.html).
