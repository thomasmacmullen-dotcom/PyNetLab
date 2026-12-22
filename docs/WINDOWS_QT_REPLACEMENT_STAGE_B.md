# Windows licensing remediation: Stage A evidence and Stage B native binding validation

**2026-12-22 | RC4 evaluation only | Public binary release: HOLD.**

The frozen RC4 installer and v1.0 stable source release remain unchanged.

## Verified Stage A result

[Windows Actions run 50927970284](https://github.com/thomasmacmullen-dotcom/PyNetLab/actions/runs/50927970284)
succeeded at commit `5c8ecfa2c45a7a147c66c23b333b45caf71b7b09`.
The evidence ZIP (artifact 17494120974) was downloaded and SHA-256 checked
against its published digest. The frozen installer was also retrieved and
verified against its recorded hash. Independently rebuilt QtBase and QtSvg
libraries replaced eleven external C++ DLL/plugin files; both offscreen
and native Windows smoke passed, including 76 lab loads, save/reopen,
IPv4/IPv6 tests, and the classroom activity. All 11 recorded replacement
hashes differ from the frozen originals. The reported paths/hashes of all
19 observed native modules reconcile with the expected staged files;
seven of the 26 audited paths were not observed during startup.
QtBase and QtSvg markers were recorded; the original installation was
reported unchanged and uninstallation passed. These are verified
records of the prior Windows run, not a rerun.

The Stage A source cross-check matched the nine RC3/RC4 wheel identities
and all three version-matched source archive hashes. Although the RC3 and
RC4 notice ZIPs have different container hashes, direct local comparison
confirmed that all 168 member names and member SHA-256 digests agree.
None of this establishes that the upstream wheel binaries were built
from precisely these inputs or which attribution candidates apply.

See the [durable audit summary](license-evidence/rc4-stage-a-evidence-audit.json)
and associated Stage A result, replacement-hash, observed-module,
source/wheel, marker and toolchain records in the same directory. Full
logs remain in the Actions artifact, subject to its expiration.

## Stage B: controlled independent native stack

[Stage B workflow](../.github/workflows/windows-qt-replacement-stage-b.yml)
runs on an isolated Windows x64 runner, not the maintainer's desktop.
It deliberately uses the same frozen RC4 evaluation installer and source
archives, independently compiles QtBase and QtSvg again, and adds a
controlled PySide/Shiboken build using the same Qt prefix. It uses Qt's
published libclang 18.1.5 SDK, verified against Qt's SHA-256, MSVC x64,
CPython 3.11.9, upstream Python build requirements and a fresh venv;
actual resolved dependencies, commands, flags, CMake caches and logs
are retained. The build focuses on Core, Gui and Widgets with limited API.
This is a candidate compatible recipe, not an exact vendor recipe.

### Stage B retry: native-only build correction (2026-12-22)

[Initial Stage B run 51067635206](https://github.com/thomasmacmullen-dotcom/PyNetLab/actions/runs/51067635206)
failed at the PySide6 wheel-package preparation step after the six required
native binding files had linked. The verified retained diagnostics
(artifact 17554205426, SHA-256
`212ada82626c65e5fbfefced60fac0bda9982bee2c6a745adb44ccfcbcf78dce`)
identify WinError 3 for the missing optional `install/plugins/designer`
directory. The two binding CMake caches confirm the same install prefix.
No replacement runtime test had started, so this is neither an observed
ABI failure nor a functional PASS.

The retry uses the upstream PySide 6.8.3 `setup.py build --skip-packaging`
option to keep the actual CMake build and installation while omitting
wheel assembly. The script reads only the unique controlled
`build/<environment>/install` prefix: the two shared DLLs from `bin`
and the four PYD extensions from `Lib/site-packages/PySide6` and
`Lib/site-packages/shiboken6`. It rejects missing, ambiguous, escaping,
duplicate, or stock-file substitutions, checks both DLL export markers,
and records the exact installed source paths and SHA-256 digests in
`binding-install-provenance.json`. No fake Designer directory, wheel
fallback, or application code modification is involved. The existing
17-file replacement and unchanged-payload tests remain required.
The Windows retry must pass before Stage B can be accepted.

The test:

1. Verifies the frozen installer SHA-256, the 141-entry application payload
   manifest, RC4 sources and wheel lock; checks all 26 DLL/PYD originals.
2. Rebuilds eleven Qt C++ DLL/plugin paths and six PySide/Shiboken DLL/PYD
   paths. The four exported markers (QtBase, QtSvg, PySide and Shiboken)
   and different binary hashes distinguish these from stock copies.
3. Swaps only those 17 files in a disposable application copy.
4. Runs fresh native and offscreen smoke tests (76 projects). Requires all
   six rebuilt bindings to be observed from the staged tree at startup;
   validates the observed Qt paths and hashes as well.
5. Rechecks the original application manifest and staged manifest: 17
   authorized differences, 124 other manifest paths unchanged; nine
   CPython DLL/PYD files remain frozen. The installer is not rebuilt.
6. Retains diagnostic evidence only, not installer, built DLLs or wheels.

**Scope limit:** RC4's physical application manifest contains no standalone
non-native files beneath its PySide6 and Shiboken package directories.
Embedded PySide/Shiboken Python code in the frozen executable and any
internal support data are intentionally not replaced by this test.
A native PASS cannot be represented as complete rebuilt-package
replacement, exact vendor source correspondence or legal clearance.
The next controlled packaging phase must inspect the embedded Python
module inventory and support data, then build a separate candidate
from documented complete inputs, including applicable third-party
sources and notices.

## Remaining public release gates

- Inspect Stage B's actual result and logs. If it fails, diagnose the
  failing build/configuration/ABI phase rather than substituting wheel
  binaries.
- Resolve exact source correspondence, or create a separately named
  controlled-rebuild candidate; review all linked and embedded inputs,
  Qt third-party attributions, CPython/embedded dependencies,
  Microsoft rights, PyInstaller bootloader and Inno Setup terms.
- Verify recipient replacement/relinking instructions, applicable notices
  and complete version-specific source availability alongside the
  ultimately approved binary. Expiring Actions artifacts and private
  archives are not durable public source delivery.
- Complete clean Windows prerequisite checks (Windows 10/11, no/old/x86
  runtime, standard-user installation) and final installer acceptance.
- Obtain qualified licensing review tied to the exact release hash and
  maintainer approval. Until then, do not publish a Windows binary.

References: [Qt Windows build](https://doc.qt.io/qt-6.8/windows-building.html),
[Qt for Python Windows build](https://doc.qt.io/qtforpython-6.8/building_from_source/windows.html),
[Qt libclang SDK checksum](https://download.qt.io/development_releases/prebuilt/libclang/libclang-release_18.1.5-based-windows-vs2019_64.7z.mirrorlist),
[Qt open-source obligations](https://www.qt.io/development/open-source-lgpl-obligations).
This is an engineering validation record, not legal advice.
