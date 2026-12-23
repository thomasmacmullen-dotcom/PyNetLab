# Stage E3: final Windows license/source preparation, RC5

**Status: E3A/B passed and evidence reviewed; E3C reconstruction passed and evidence reviewed; E3D engineering packet prepared and institutional review reported complete; exact RC6 package confirmation and delivery pending; public binary distribution HOLD.**
No licensing opinion or release authorization is represented by these records.

Exact candidate from D2: `083d3a1b599030390c56abc4fb9532ce44c4cfffb9a8421006cfc0cb3ec54521`
(unchanged RC5 evaluation installer). E1 native replacement passed;
E2 desktop and both clean VM checks passed as reported by the maintainer,
but exact per-machine versions, checksum outputs and logs remain unrecorded.

## E3A: notice-reference audit (passed, evidence reviewed)

The [reconciliation](license-evidence/rc5-e3a-notice-audit.json) establishes:
- 30 installed notice candidate records match the D2 manifest exactly.
- All 168 original Qt notice ZIP members match the corresponding verified
  source archive members byte-for-byte.
- 65 upstream attribution descriptor entries identify 55 unique explicitly
  referenced files, including plural license references, copyright files,
  and source/header files bearing notices.
- 22 files referenced by those descriptors were omitted from the original
  notice ZIP. All 22 are present in the exact Qt/PySide/Shiboken source
  archives and were recovered without altering bytes. The expanded archive
  contains 190 entries. Local expanded ZIP SHA-256:
  `37785c991e522f23024d2638a12bbd5259e4d02c6737b9f6dfbe869196dcb171`.
  Its hash may differ when generated using a different compression library;
  individual member identities are authoritative.
- Examples of recovered material: FreeType BDF, PCF and zlib notices;
  separate IJG file referenced by the libjpeg descriptor; Qt SVG XSVG
  notice; Shiboken PSF 3.7 notice-bearing material; several platform/example
  notices. Recovery of a file is not proof of its applicability.
- The original RC5 installer is unchanged; the expanded ZIP is separate
  evidence. It is not yet a curated, complete recipient notice package.

The [65-entry reference matrix](license-evidence/rc5-e3a-qt-attribution-reference-review.json)
preserves descriptor hashes, exact license/copyright references, recovered
member hashes, and selected actual D2 build-log evidence. The D2 QtBase log
records compilation and static archive creation for bundled zlib, PCRE2,
FreeType, HarfBuzz, libpng and libjpeg, plus DoubleConversion in Core and
md4c in Gui. The MIME data generation and Unicode/locale compilation
log entries are also retained. The actual D2 payload does not include the
separately built qjpeg or qsqlite plugins or QtSql DLL. A compiled static
archive or configured feature is not proof of final inclusion in a shipped
DLL. Absence of a distinct DLL is not proof of absence of statically linked
code. The historical build lacks final member-level linker maps; do not
make final inclusions/exclusions from these logs alone.

The [E3 workflow run 51200568743](https://github.com/thomasmacmullen-dotcom/PyNetLab/actions/runs/51200568743)
passed both automated jobs on 2026-12-22. The [E3A artifact](https://github.com/thomasmacmullen-dotcom/PyNetLab/actions/runs/51200568743/artifacts/17607152513)
was downloaded and its outer SHA-256 verified:
`fafda53093a283bf006226d6c9661a109d23fc99406c182b1ff0a3512ba47a6c`.
All 190 expanded notice member byte identities and all 65 descriptor
entries matched the local audit. The inner expanded ZIP SHA-256 also
matched the value above. The [regression workflow](https://github.com/thomasmacmullen-dotcom/PyNetLab/actions/runs/51200568693)
passed all 431 tests. See the [independent E3A/B reconciliation](license-evidence/rc5-e3ab-evidence-audit.json).

## E3B: pinned external source acquisition (passed, evidence reviewed)

The new source-candidate job fetches exact immutable Git commit IDs, archives
the committed trees, records tree/anchor/blob/archive hashes, compares the
nine PyInstaller loader/hook/helper source records to D2, and matches the
license texts against installed notice hashes. It retains the Inno
PascalScript submodule's exact gitlink tree separately. Candidate sources:

| Component | Exact verified Git ref/commit |
| --- | --- |
| CPython 3.11.9 | python/cpython v3.11.9, de54cf5be371a6f5e2e9f208c38def5f81d3ef02 |
| CPython bzip2 1.0.8 | python/cpython-source-deps bzip2-1.0.8, 05301997b2f9590f49c672cf3dfd3d3dfa7ad521 |
| CPython XZ 5.2.5 | python/cpython-source-deps xz-5.2.5, c6bc0c612605622aaef101a33a751f9de2ecc193 |
| CPython zlib 1.3.1 | python/cpython-source-deps zlib-1.3.1, 4dc98e1909830e2bdc2a9cc2236e3c5d5037335b |
| PyInstaller 6.16.0 | pyinstaller/pyinstaller v6.16.0, 7f2ae63f703ae27955722eac4891678b546d513a |
| Inno Setup 6.7.1 | jrsoftware/issrc is-6_7_1, cfdf48923178df4b4f040e038b423aa555a61ffc |
| Inno PascalScript | exact Inno gitlink d6e25439080c37e15af23badb48c39760a2b8d4d |
| PyNetLab application source | original exact D2 source baseline eec60b5df6b9e32b2a8880d6cccc90302dec9437 |

The [E3B artifact](https://github.com/thomasmacmullen-dotcom/PyNetLab/actions/runs/51200568743/artifacts/17607104100)
was downloaded and its outer SHA-256 verified:
`ffbcc16d4cb891c101ca1e61db1c2c54ae898083a0f7d31d9e75712eb67bd668`.
All eight source archive SHA-256 values, sizes and embedded Git commit IDs
were verified against the [workflow source record](license-evidence/rc5-e3b-external-source-candidates.json).
Fourteen of nineteen inspected file anchors exactly match their Git blobs;
the other five CPython PCbuild recipes match after CRLF-to-LF normalization.
The D2 embedded source-screen hashes match the archive members for all nine
PyInstaller source records exactly, and for 263 CPython (one exact, 262
CRLF variants) and 49 application (CRLF variants) source records, with no
unresolved discrepancies in this comparison. The installed PyInstaller
COPYING and Inno license hashes match the archived texts, and the
PascalScript gitlink was verified. This remains a source-byte crosscheck;
neither the compiled PyInstaller bootloader nor Inno setup engine was
reconstructed from source.

These are source candidates, not automatically complete corresponding
source or a reproducible compiler build. The workflow produced no installer.
The Actions source/notice artifacts are temporary engineering evidence,
not a durable recipient delivery mechanism.

## Component-level disposition register (reviewer action required)

| Area | Evidence and issue | Required disposition |
| --- | --- | --- |
| PyNetLab app assets, code and labs | 48 PYZ modules plus one CArchive app entry matched pinned source; 76 labs and application MIT license in payload | Review content/assets attribution and retain exact source snapshot and original license |
| Qt 6.8.3 QtBase/QtSvg | 11 native DLL/plugins; E1 marker/replacement and original source archives; explicit reference recovery | Validate applicable per-file/module license choices and actual linked/generated inputs, then curate attribution/notice and source package |
| PySide/Shiboken 6.8.3 | Six native files, two frozen Python support modules, E1 hashes matched; notice-bearing Python 3.7 references recovered | Resolve support code licensing and recipient reconstruction/relinking; include source/build instructions and version-specific notices |
| Third-party Qt static/generated inputs | 65 descriptors; 55 explicit references all accounted for; 15 descriptor IDs have selected actual build-log hits | Review actual final linked inputs or conservatively retain applicable supported notices with justified decisions; do not treat all 65 as included or excluded |
| CPython 3.11.9 | Nine native binary identities; 107 PYZ plus 155 base plus one CArchive module match Python source | Review PSF and incorporated software; exact CPython source candidate |
| CPython bzip2 1.0.8 | Actual _bz2 native hash and v3.11.9 PCbuild recipe; bzip2 notice appears in installed Python-LICENSE | Review upstream LICENSE and version-specific build source |
| CPython zlib 1.3.1 | Matching Python runtime version marker and pythoncore VC project compiles zlib; Qt also builds zlib separately | Obtain and explicitly attribute CPython external source separately from Qt's bundled copy |
| CPython libmpdec 2.5.1 | Matching _decimal hash and runtime version; v3.11.9 _decimal project and libmpdec header | Capture two-clause license/copyright text from actual source headers and verify notice completeness |
| CPython XZ/liblzma 5.2.5 | Matching _lzma native hash and v3.11.9 PCbuild dependency pin/linked project | Inspect relevant liblzma source files and XZ licensing; do not infer a single license for every XZ file |
| CPython Unicode 14.0.0 | Matching unicodedata native hash, runtime marker, and generated header version | Obtain version-specific Unicode data license/attribution and investigate other incorporated data as applicable |
| PyInstaller 6.16.0 | Five loader modules, two Apache-2.0 runtime hooks, two Apache-2.0 fake-module helpers; bootloader PE-section identity only | Inspect exact source and license/exception; retain Apache notices and applicable upstream copyrights; confirm exact engine and dependency terms |
| Other freezer packages | 30 notice records include build-time distributions; no corresponding ordinary package PYZ origins in D2 | Account for copied notice texts, build tools and any vendored/embedded code; do not assert redistribution based on installation in build venv |
| Inno Setup 6.7.1 | Exact compiler file hash/version, retained license; actual setup engine source still not reconstructed | Compare license and source tag/submodule, engine components and notices; verify retained copyright/site addresses, applicable terms and rights |
| Microsoft compiler/runtime | Five x64 v14 imports, version floor 14.44.35207, no packaged runtime binaries/redist in 227 installed-record set | Review compiler terms and permitted external prerequisite policy; do not distribute Microsoft runtime files without separate rights review |

The CPython installed Python-LICENSE includes the bzip2 section, but a
text search found no zlib, libmpdec/Krah, Unicode or liblzma/XZ names.
That is a screening finding, not a determination of unsatisfied license
terms. Review specific applicable texts before claiming notice completeness.

## E3C: recipient source and replacement/relinking validation (passed)

The [recipient reconstruction instructions](WINDOWS_RC5_STAGE_E3C_RECIPIENT.md)
and new source-only assembly/reconstruction workflow implement the plan below.
A local preflight verified ZIP generation, hash-checked extraction and
preparation of the exact native and application source. Three new tests
passed for unsafe paths, tamper/case-collision rejection and both opt-in
modified-support markers. The first [E3C workflow run](https://github.com/thomasmacmullen-dotcom/PyNetLab/actions/runs/51215439336)
passed source assembly, rebuilt Qt and both bindings, verified all four
native marker exports, passed the original app source tests, and refroze
the modified application. The verifier then stopped before native or
embedded verification with `ModuleNotFoundError: No module named 'pynetlab'`.
The unchanged D2 recipe assumed its application package was alongside
the recipe root, but the E3C package intentionally separates them.
The failed run's [diagnostic artifact](https://github.com/thomasmacmullen-dotcom/PyNetLab/actions/runs/51215439336/artifacts/17615992371)
is retained; its outer ZIP SHA-256 reported by Actions is
`4052c2c75e6e0a261581485fc56e8162211ae2e9b290f27d6b4cd76514826228`.
The separate regression run passed all 434 tests.

The retry adds an isolated Python verifier bootstrap explicitly bound to
the two extracted source paths, validates the imported PyNetLab module
location, and checks the actual recipe imports before the expensive native
build. It does not relax any native, source, smoke, or marker checks.
All four local E3C unit tests and the exact extracted package import
preflight passed. The [second workflow run](https://github.com/thomasmacmullen-dotcom/PyNetLab/actions/runs/51221416368)
passed the extracted recipe preflight, native rebuild, source tests,
refreeze, and full original D1-style onedir verification. The [downloaded
and independently reconciled evidence](license-evidence/rc5-e3c-second-attempt-audit.json)
matches the expected 141 application paths (17 changed Qt/binding files,
nine unchanged CPython files, changed EXE), 19 observed startup modules,
159 screened embedded PYZ entries without unresolved sources and both
native and offscreen smoke tests with 76 labs each. The original D1 code
comparison matched the two modified support source hashes exactly.
The subsequent redundant E3C compiled-code comparator failed on PySide6
because it inherited the verifier's `__future__.annotations` flag instead
of using `dont_inherit=True`, as the successful D1 comparator does.
The actual marker execution tests were not reached. The third attempt
uses the exact source comparison with the same compiler flag isolation,
adds positive and negative regression tests and a small real frozen
two-module probe before the expensive native build. Six local unit tests
passed, and the two actual marker patch additions were checked unchanged
against the second-attempt evidence.

The [third workflow run](https://github.com/thomasmacmullen-dotcom/PyNetLab/actions/runs/51225992736)
passed both jobs on 2026-12-22 (local date). The probe independently matched
and executed both synthetic markers with no marker writes when opt-in
was absent. Windows source tests passed all 380 tests and the separate
[regression workflow](https://github.com/thomasmacmullen-dotcom/PyNetLab/actions/runs/51225992833)
passed all 437. The unchanged D2 application source was refrozen using
the rebuilt/modified libraries, then underwent the original D1 audit
and explicit E3C compiled-code and marker execution checks.

The [final independently reconciled evidence](license-evidence/rc5-e3c-final-evidence-audit.json)
records all 141 application paths, 17 changed native outputs, nine unchanged
CPython files; 19 observed startup native modules matched recorded paths
and hashes, 159 screened PYZ entries had no unresolved source matches,
and both actual modified binding support sources matched frozen code.
All four smoke reports passed, 76 labs each, with both modified markers
observed in each opt-in test. The reconstructed EXE SHA-256 is
`f4db5537a7b91aaea1aff8b7c3c3f63ceaf877ce7b24dc9426b10dcb251c5762`.
The native and freezer wheel hashes match D2. No reconstructed EXE or
installer was uploaded and the verified RC5 installer was not modified.

The [source candidate artifact](https://github.com/thomasmacmullen-dotcom/PyNetLab/actions/runs/51225992736/artifacts/17616784668)
and [reconstruction evidence](https://github.com/thomasmacmullen-dotcom/PyNetLab/actions/runs/51225992736/artifacts/17620321514)
were both downloaded and verified against the reported outer SHA-256
digests. The inner source ZIP SHA-256 is
`f2133d6b06fe77cf895e3ca908d6814606e6f9fa136b243bef23015a3d7d487d`.
All 22 package members were verified and exact native/application sources
were prepared successfully. These Actions artifacts expire on 2027-01-21
(local date); the package is not approved durable recipient distribution.
The downloaded evidence proves the recorded compatible reconstruction
and test results, not independent examination of the reconstructed
binary bytes or legal clearance. E3D qualified review and durable
delivery remain required before a new final candidate and E4.

Before E4, assemble one version-specific, hash-manifested recipient source
package, separate from the installer, containing:
1. Original exact QtBase, QtSvg and PySide source archives; corrected
   44-member controlled recipe/configuration evidence; reviewed applicable
   notices.
2. Exact app source, build scripts/spec/installer recipe, dependency lock
   files, required generated source inputs/patches and documented toolchain
   prerequisites. Preserve exact version/hash IDs from the validated build.
3. Reviewed version-specific CPython, PyInstaller, Inno and incorporated
   source and license texts to the extent applicable; resolved source gaps
   and binary/source correspondence limitations.
4. Recipient instructions to rebuild PyNetLab from its MIT source plus the
   matching controlled stack, reproduce the 17-file external replacement
   in a disposable installation, and change/rebuild the embedded binding
   support modules. Provide an actually demonstrated full compatible
   refreeze/reconstruction workflow, not only source-byte matching.
   Do not restrict a recipient's ability to rebuild or debug a modified
   library. Review which LGPL combined-work route applies to each component.

Use stable version-specific release-hosted source assets with manifests and
the exact candidate hash, made available alongside any future public binary
without relying on expiring Actions artifacts. Keep backed-up exact copies,
verify access from a clean recipient context, and document the maintenance
policy and contact. The source-delivery mechanism and license terms require
review; no public source/binary release is made by E3A/B.

## E3D: institutional review reported; final RC6 approval and candidate pending

The [E3D closeout](WINDOWS_RC5_STAGE_E3D_CLOSEOUT.md) records the maintainer's report
of completed IU review with no additional conditions and the exact new review-form
RC6 recipient ZIP. It preserves the distinction between reported review and
confirmation of the later assembled package, signed-out source delivery, private
build authorization and public release. The technical screening context follows.

The [E3D engineering packet](WINDOWS_RC5_STAGE_E3D_REVIEW_PACKET.md) covers 26
specific source/license records, 17 hash-verified review files and a proposed
corrected RC6 notice and acceptance plan. It remains review-only, not approval of
source completeness or rights. The recovered 22 files demonstrate that the original
RC5 notice inventory needs correction/review. Recommend preparing a revised, hash-bound final
evaluation installer only after the applicable notice and source package
are approved, rather than silently editing the frozen RC5. Retest any
revised artifact and obtain explicit authorization at E4. Record exactly
which version/file hash was reviewed and which requirements remain pending.

Primary references (specific version texts and legal review control):
- [Qt open-source obligations](https://www.qt.io/development/open-source-lgpl-obligations)
- [Qt LGPL v3 text](https://doc.qt.io/qtforpython-6/overviews/qtdoc-lgpl.html)
- [Python 3.11.9 source release](https://www.python.org/downloads/release/python-3119/)
- [CPython 3.11.9 external source pins](https://github.com/python/cpython/blob/v3.11.9/PCbuild/get_externals.bat)
- [PyInstaller 6.16.0 license](https://pyinstaller.org/en/v6.16.0/license.html)
- [Inno Setup 6.7.1 license](https://github.com/jrsoftware/issrc/blob/is-6_7_1/license.txt)
- [Microsoft compiler/runtime redistribution guidance](https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files)
- [Microsoft runtime version guidance](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist)

No action in E3A/B changes main, a release tag, the actual RC5 installer, or
the public redistribution HOLD.
