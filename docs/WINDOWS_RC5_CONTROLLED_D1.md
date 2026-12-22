# RC5 controlled native build, Stage D1

**Evaluation only. Public binary redistribution HOLD.**

This is the first implementation of the [controlled candidate plan](WINDOWS_CONTROLLED_CANDIDATE_PLAN.md).
It attempts a new independently built and frozen Windows onedir application;
it does not compile, publish or distribute an installer. The workflow retains
only diagnostic evidence. On success we must inspect the evidence and extend
the validated recipe into RC5 installer assembly, revalidating the exact new
build outputs rather than presuming identical hashes across rebuilds.

- Separate branch: `windows-rc5-controlled-evaluation`. Frozen application
  checkout: `eec60b5df6b9e32b2a8880d6cccc90302dec9437`, the baseline used for RC4.
- Verify the exact three Qt 6.8.3 and PySide/Shiboken source archives against
  the existing RC4 evidence before extraction.
- Reuse Stage B's tested Qt flags and native-only binding build command.
  Omit the four artificial replacement-test markers. Record all build
  commands and configuration caches and acquire the hash-pinned Qt
  libclang SDK. Binding build inputs are pinned to the successful Stage B
  pip report in `packaging/rc5-binding-build-lock.txt`.
- Build in a fresh venv. Create a separate freezing venv using the seven
  non-Qt wheel hashes from the original build lock. Never install stock
  PySide6 or Shiboken wheels in the freezer.
- Assemble PySide6 and Shiboken from the CMake-installed non-native support
  files and exact six native binding outputs; add eleven exact Qt C++ DLLs
  and plugins. Exclude other native build outputs and caches. Record all
  copied byte hashes and origins. Add local distribution metadata and RECORD
  entries solely for installed-package discovery; these are not vendor wheel
  provenance.
- Run source tests with the controlled package, then create a new onedir
  application using the isolated RC5 spec and original app checkout. Require
  all 17 Qt/binding payload entries to hash-match the controlled CMake outputs,
  and the other nine native entries to match the reviewed CPython identities.
  Preserve PE-import inventory with no bundled MSVC/UCRT DLLs, standalone
  startup module load paths/hashes, frozen binding Python code matches,
  entire PYZ origin screen and full app manifest. Run both smoke platforms
  with only OS directories on PATH, verify 76 labs and ensure the payload
  does not change. Not every optional plugin necessarily loads at startup.
- Retain candidate notices from the packaging environment. These are
  incomplete, not the final notices. Source archive attributions, static
  inputs, Python support, exact source delivery, Microsoft runtime terms,
  PyInstaller, Inno Setup and all other obligations still require review.

The Windows runner is required for actual compilation, import discovery and
runtime execution. Local unit tests exercise strict file selection,
controlled package assembly, metadata, and rejection of missing, stock or
additional native payload files. A passing local test is not a Windows pass.

## Subsequent gate

**Verified 2026-12-22:** [Stage D1 run 51094128902](https://github.com/thomasmacmullen-dotcom/PyNetLab/actions/runs/51094128902)
and the separate regression workflow passed. Artifact 17565026808 matched
its recorded SHA-256. The [durable reconciliation](license-evidence/rc5-d1-evidence-audit.json)
records all 17 controlled native hashes, nine unchanged CPython hashes,
19 observed startup module paths/hashes (all six bindings), 159/159 PYZ
source matches (including both CMake-built binding package initializers),
14 binding-build and seven freezer wheel hash matches, and both 76-lab
smoke reports. The controlled source regression log reports 380 passing
tests. The 141 new app-manifest paths match RC4's path set; 19 byte hashes
differ, comprising the new executable, 17 Qt/binding native files, and
base_library.zip. The latter and the new CArchive still need a complete
version-specific source screen for the actual evaluation candidate.

A successful D1 run is a recipe validation milestone, not an installer
release. The retained evidence was reviewed, but the actual binary bytes
were not exported. Prepare component notices, precise source-delivery
evidence and installer prerequisites; then rebuild and validate the
RC5 Controlled Evaluation installer in a gated workflow. Verify the
exact new manifest and full embedded contents rather than reusing D1 hashes.
Public release remains source-only until the exact candidate passes
installer acceptance and qualified licensing review.
