# Windows licensing remediation and validation: RC4 review

**Date:** 2026-12-21. **Public binary release: HOLD.** This engineering
evidence is not legal advice or a declaration of redistribution compliance.
No new installer, source release, or dependency upgrade was produced.

## Technical baseline

- Frozen RC4 commit: `eec60b5df6b9e32b2a8880d6cccc90302dec9437`.
- RC4 review branch snapshot: `dfc6d1eb60993a6b3edbadb37b1beb3516d8ec60`.
- [Windows Actions run 50914034309](https://github.com/thomasmacmullen-dotcom/PyNetLab/actions/runs/50914034309).
- Evaluation installer artifact 17486573585; installer SHA-256:
  `60e729d18258545de8b605a8ed25c05bcd3aa88dde336ce8f40ce09e34f0245b`.
- Existing CI evidence: 380 source tests; 230 installed files verified;
  26 native DLL/PYD files; zero unmatched origins; zero app-local MSVC
  runtime DLLs; native and offscreen GUI smoke; 76 labs; uninstall passed.
- RC4 functional acceptance was reported by the maintainer on 2026-12-21;
  broader clean-machine prerequisite coverage remains outstanding.
  RC4 was not rebuilt or re-run by the review agent.

See [RC4 manual acceptance](WINDOWS_INSTALLER_RC4.md).

## Newly validated evidence

The maintainer's retained RC3 source-candidate ZIP was examined locally.
Its 67,703,128 bytes and SHA-256
`c4d8a8aa0cd82fe0beb2dcd58f00679be3d87bbf66d9732375ee692000142e90`
match the frozen evidence. All four inner archive hashes and CRCs
verified. RC4's recorded source-candidate entries agree with the retained
RC3 archive on filenames, URLs, hashes, sizes, and notice counts.

A software inventory screen linked all 26 recorded RC4 DLL/PYD paths and
hashes to their documented origins. All 17 Qt/PySide/Shiboken binaries
have a version-matched source-tree CMake marker verified inside the
candidate tarballs:

| Origin | Count | Candidate source |
|---|---:|---|
| Qt Base DLLs and plugins | 8 | qtbase 6.8.3 |
| Qt SVG DLL and plugins | 3 | qtsvg 6.8.3 |
| PySide6 bindings and support DLL | 4 | pyside-setup 6.8.3 |
| Shiboken bindings and support DLL | 2 | pyside-setup 6.8.3 |
| CPython runtime and extensions | 9 | 3.11.9; source not in private archive |

The notice audit compared each of the 168 collected notice-candidate files
byte-for-byte with the corresponding tarball member. It indexed 65
attribution entries from 54 Qt attribution descriptors. Eight descriptors
contain control characters rejected by a strict JSON parser; their
unmodified originals were preserved, and the screen explicitly flags
lenient parsing. These are candidates, not the list of licenses proven
applicable to an RC4 binary.

Artifacts and reproducible command:

- [RC4 source screen](license-evidence/rc4-source-screen.json) (per-binary
  hash, source marker, origin, status, attribution descriptor hash,
  module, candidate scope and parsing caveat).
- Run from repository root with the privately retained (unmodified) ZIP:

```powershell
python scripts/review_rc4_source_candidates.py PATH\TO\PyNetLab_RC3_Verified_Upstream_Source_Candidates.zip --output rc4-source-screen-local.json
```

The script verifies evidence only; any mismatched source identity,
notice bytes, missing marker, ambiguous origin or unmapped native file
fails the screen. The report's scope does not include Python archive
contents, assets, all installer members or the PyInstaller bootloader.
This phase did not independently unpack RC4 or download/compare the RC4
wheel lock, and does not confirm the exact source or shipped feature set.

## Final licensing remediation work

| Gate | Outstanding evidence and action | Owner |
|---|---|---|
| Qt source correspondence | Compare retained RC3 wheel lock with RC4 artifact 17486237702; obtain exact Qt/PySide 6.8.3 source revisions, CI configuration, patches, CMake features, toolchain, and all linked third-party inputs for the actual wheel hashes. If not obtainable, build a controlled compatible stack, record all source/configuration inputs, and make a distinct installer RC. | Build maintainer / upstream |
| Qt notice completeness | Review the 65 candidate entries; mark each included/excluded/unknown with source and build evidence. Pay special attention to QtCore/Gui embedded text, compression, hashing, font, image, graphics, Windows platform/plugin code; XSVG and Shiboken's adapted Python code. Reconcile with actual wheel notices and all payload contents. GPL-only components must not be assumed LGPL. | Maintainer / reviewer |
| Compatible replacement | Independently rebuild a coherent Qt/PySide/Shiboken stack from authorized sources; exercise the disposable-copy procedure below and inspect loaded module paths. | Windows build/test operator |
| CPython and Microsoft | Obtain exact 3.11.9 installed license including any Windows-specific conditions, original source package and actual build provenance including external dependencies (bzip2, libmpdec, liblzma, etc.). Determine applicable Microsoft rights/terms for embedded code separately. RC4 no longer redistributes separate MSVC DLLs; do not treat that as clearance of embedded code. | Qualified reviewer |
| Installer/other components | Verify PyInstaller bootloader exception and notices, Inno Setup 6.7.1 exact license/engine notices, attribution and use context; confirm rights to application code/artwork/contributions. Reconcile remaining non-native contents against full payload manifest. | Maintainer / reviewer |
| Source delivery | After exact correspondence and notices are confirmed, attach versioned complete source, build/installation instructions, applicable notices and checksums adjacent to the approved binary. Verify signed-out download and maintain availability. Private ZIP and expiring CI artifacts are insufficient. | Maintainer |
| Windows acceptance | Complete RC4 clean-machine checklist, including absence/outdated runtime, then test the final changed binary again if applicable. | Tester |
| Release | Qualified review of records against a named artifact hash plus explicit maintainer approval. No release until all gates pass. | Maintainer / reviewer |

Qt's [LGPL guidance](https://www.qt.io/development/open-source-lgpl-obligations)
addresses source delivery, user replacement/relinking and license notices.
Microsoft's [redistribution guidance](https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files)
describes licensed redistribution, while the exact license materials shipped
with CPython and other files still need review. Inno Setup's
[commercial-use policy](https://jrsoftware.org/inno-setup/purchase)
requests purchases in qualifying commercial use; determine applicability from
actual usage rather than assuming a purchase obligation or exemption.

## Windows replacement validation procedure (not yet executed)

This is a technical validation of the external-library approach, not a
substitute for exact corresponding source. Perform it on a disposable VM
or test system, not an active classroom installation. Do not remove
system runtimes. Back up student projects; the normal GUI may use existing
user settings.

1. Preserve the exact evaluation installer, archive, artifact hashes,
   wheel lock, and source records. Install RC4 on a VM with the official
   x64 Microsoft runtime prerequisite. Review the maintainer's functional acceptance and complete outstanding
   clean-machine scenarios before release.
2. Acquire appropriate build tools and rights (no purchases authorized).
   Use Qt's [Windows build guide](https://doc.qt.io/qt-6.8/windows-building.html)
   and [Qt for Python Windows build guide](https://doc.qt.io/qtforpython-6.8/building_from_source/windows.html).
   Prepare QtBase/QtSvg 6.8.3 and PySide/Shiboken 6.8.3 from recorded inputs.
   Keep the exact compatible compiler, architecture, ABI, build flags,
   required build dependencies and source revisions/patches; keep configure
   output, CMakeCache, build logs, wheel artifacts and SHA-256. Use a
   compatible, harmless documented modification in each source tree so
   a stock-copy swap cannot be mistaken for a rebuild.
   These guides are starting points, not an exact verified RC4 recipe.
3. Stage all 17 rebuilt Qt/PySide/Shiboken DLL/PYD files in a separate
   replacement tree mirroring `_internal` and the paths in the
   [runtime inventory](license-evidence/rc4-runtime-inventory.json).
   Retain any additional required Python binding support files and document
   compatibility; the harness covers the frozen DLL/PYD set only. Do not
   import unrelated libraries from another installed Qt stack.
4. Write a provenance text record with source hashes, exact toolchain,
   patches, configuration, commands, and resulting binary hashes. Run
   this harness from a checked-out review branch, with a newly named
   output directory and Python available to the *test operator*:

```powershell
python scripts/validate_rc4_replacement.py `
  --original "C:\path\to\installed\PyNetLab" `
  --replacements "C:\path\to\rebuilt-stack" `
  --destination "C:\tests\rc4-replacement-validation" `
  --provenance "C:\tests\build-provenance.txt"
```

The harness checks all 26 original native hashes, rejects missing
replacement files and stock copies, copies the application into a new
folder, runs the native baseline smoke, replaces the 17 DLL/PYD files in
the copy, runs both offscreen and native Windows GUI smoke, and checks
hashes afterwards. A failure leaves the staged test folder for diagnosis;
do not run it in production. It never intentionally edits the original
installation. If the rebuild requires additional support-file changes,
review and extend the harness explicitly instead of ignoring them.

5. Launch the staged PyNetLab GUI interactively. Verify loaded Qt/PySide/
   Shiboken modules point to the staged tree (e.g. Windows Process Explorer
   DLL view, record module locations and compare hashes); verify Qt
   plugins actually load in native mode. Run representative LAN, IPv4,
   IPv6, VLAN and routing/service labs, save and reopen a disposable
   project, and visually check text/icons/rendering. Record failures,
   screenshots/logs, OS and prerequisite versions. Retain the baseline,
   modified and original hashes and smoke reports together.
6. A qualified reviewer verifies the reconstruction inputs and results,
   then reviews user-facing replacement instructions and distribution
   permissions. The functional smoke alone does not close the gate.

## Maintainer functional acceptance (2026-12-21)

Professor MacMullen reported: "RC4 installs, launches, runs simulations, and
uninstalls correctly."

Result: PASS for the reported functional smoke/acceptance scope (installation,
launch, simulation execution, uninstallation). This is a maintainer-reported
result, not a new automated test. OS edition/build, runtime version, locally
computed installer hash, particular scenarios/labs, project preservation,
missing/outdated runtime rejection, clean-client combinations and coexistence
were not separately reported; those checklist items remain outstanding.
The reported functional acceptance does not establish complete clean-machine
coverage, independently rebuilt library replacement, source correspondence,
or legal clearance. Public redistribution remains on hold.

### Validation performed during this phase

- Private source archive checksum, membership and CRC verification: PASS.
- Candidate mapping and notice byte comparison: PASS.
- Replacement harness local platform-independent preflight unit tests: 6 PASS
  (original hash drift, missing replacement, stock copies, traversal,
  existing destination and full set coverage).
- Windows replacement execution and loaded-module review: NOT RUN.
- RC4 maintainer functional acceptance: PASS (reported scope only).
- Complete clean-machine RC4 prerequisite and environment coverage: NOT REPORTED.
- Exact build correspondence, legal review, public equivalent source access:
  OPEN.

## Review recommendation

Continue with RC4 as an unsigned evaluation build only. Do not promote it
to a public binary or rebuild simply to change its label. Complete outstanding clean-machine acceptance scenarios and obtain exact
upstream build evidence. If the wheel provenance
cannot be established, a controlled Qt rebuild and newly validated candidate
(or retaining source-only distribution) is preferable to relying on
version-matched tarballs alone. Keep the accepted stable source release
and frozen RC4 evidence unchanged.
