# PyNetLab 1.0.0 Windows distribution review

Review date: 2026-12-21. Status: RC3 manual acceptance reported PASS by
maintainer; legal/public distribution gate remains OPEN (not authorized).
This record is technical evidence for qualified review, not legal advice
or a declaration of compliance. Keep the stable MIT source release unchanged.

## Frozen evaluation evidence

- RC3 build: b45f3bdbf1becb391a9b3cfb7a940b9a906e9e83
- Acceptance record: 911fc5f6b4dd64814df3dfe1b760e0a43d4aa856
- Actions run 50910710719; evaluation artifact 17484572479; source evidence artifact 17484233161.
- Installer SHA-256: 2ded8adaa8f7135512e1d13673dd96bd5d0c61e92e90779a51f7b98212bd9563
- 379 automated tests passed; 76 labs; 220 installed files verified;
  36 native DLL/PYD files matched installed origins; native Windows and
  offscreen GUI smoke tests passed. See [RC3 evidence](license-evidence/)
  and [acceptance record](WINDOWS_INSTALLER_RC3.md). No new installer built.
- Windows 10/11 x64; unsigned, per-user evaluation installer.
  No assumption that the reported manual run covered all clean OS/runtime combinations.

## Dependency decision record

| Component | Evidence and decision | Status |
|---|---|---|
| PyNetLab | MIT source, preserve notices and independently confirm ownership of original assets/contributions. | Maintainer confirmation pending |
| CPython 3.11.9 | PSF and bundled-component notices collected. Windows binary includes Microsoft distributable code under additional conditions; see below. | Microsoft terms open |
| PyInstaller 6.16.0 | GPL with bootloader exception; preserve its applicable notices and verify shipped dependency terms. | Review evidence available |
| PySide6 Essentials / Shiboken / Qt 6.8.3 | LGPLv3 route proposed for shipped modules; GPL/LGPL texts collected, matching-version upstream archives verified, external DLLs retained. Exact corresponding source, relevant notices and replacement test outstanding. | Open |
| Inno Setup 6.7.1 | Actual version license collected. Retain attribution, notices, identify unmodified engine and confirm use context; vendor requests a commercial purchase in applicable context but describes it as not strictly required. | Confirm use/attribution |
| Microsoft UCRT | 43 app-local files omitted; supported OS provides UCRT. | Technical evidence complete |
| Microsoft VC runtime | Ten retained DLL copies, five distinct filenames; origin and hashes recorded, but actual redistribution grant/conditions not established. | Open |

### Microsoft decision

The [Microsoft redistribution guide](https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files)
and [VS 2022 REDIST list](https://learn.microsoft.com/en-us/visualstudio/releases/2022/redistribution)
condition distribution on the applicable licensed Visual Studio terms. The actual
CPython Windows binary license additionally requires protection of Microsoft
distributable code in downstream terms, including code embedded in binaries.
Do not extend those restrictions to PyNetLab, Python or LGPL components.

Recommended route: confirm an applicable license entitlement and terms with the
maintainer/reviewer; map each shipped file to the licensed REDIST supply and
verify unmodified authorized copies. If replacing indirect copies with
officially obtained binaries, build a separate RC, rehash, re-test and obtain
manual acceptance. Review the embedded Microsoft code in CPython separately.
Alternative: no separately bundled runtime DLLs and documented official
Microsoft runtime prerequisite, tested on clean machines both with and
without runtime; this still does not itself clear Microsoft's embedded code
conditions in CPython. No assumption that a free VS edition or CI runner
automatically supplies the required redistribution grant.

| Retained path | PE version | SHA-256 | Origin |
|---|---|---|---|
| `_internal/PySide6/MSVCP140.dll` | 14.39.33520.0 | `2a2aef1d8ccb312edb33554e3db0ac8c158957dc3e31faf5de02b3eab340afcc` | PySide6_Essentials 6.8.3 |
| `_internal/PySide6/MSVCP140_1.dll` | 14.39.33520.0 | `b5730e2601752205a35b5ea8b387942aafec3485f8b602749fc50a9a8fc13a41` | PySide6_Essentials 6.8.3 |
| `_internal/PySide6/MSVCP140_2.dll` | 14.39.33520.0 | `5a3acd58b316ea45fccd2e4d707a919f009d66eb5588e3dbacf8c3fbab8f4649` | PySide6_Essentials 6.8.3 |
| `_internal/PySide6/VCRUNTIME140.dll` | 14.39.33520.0 | `7516a369770fce4c993c0aa6a91f872e8e97873e85866851ae7351eb1dfed528` | PySide6_Essentials 6.8.3 |
| `_internal/PySide6/VCRUNTIME140_1.dll` | 14.39.33520.0 | `ac1a338047211cc6def2330b7e9f866260ce4ab50c43b858f156960b39846ca5` | PySide6_Essentials 6.8.3 |
| `_internal/shiboken6/MSVCP140.dll` | 14.39.33520.0 | `38ea04a8369a8d578f194d50f9d050cd04821ce09ee1bc92aff755d12e8421ed` | shiboken6 6.8.3 |
| `_internal/shiboken6/VCRUNTIME140.dll` | 14.39.33520.0 | `578472ddb6ca711f866b4b355198989348d7c62348fcc9c314c20aea48f5434f` | shiboken6 6.8.3 |
| `_internal/shiboken6/VCRUNTIME140_1.dll` | 14.39.33520.0 | `68b277fd42d3a482e8284ca3fc0d68644857283b76eaaee33297c6d30b142e4a` | shiboken6 6.8.3 |
| `_internal/VCRUNTIME140.dll` | 14.38.33126.1 | `4d292623516f65c80482081e62d5dadb759dc16e851de5db24c3cbb57b87db83` | CPython installation 3.11.9 |
| `_internal/VCRUNTIME140_1.dll` | 14.38.33126.1 | `a113f192195f245f17389e6ecbed8005990bcb2476ddad33f7c4c6c86327afe5` | CPython installation 3.11.9 |

### Qt source and replacement decision

See [source access plan](WINDOWS_SOURCE_ACCESS.md). Obtain wheel build input
revisions, patches, build recipes/configuration, applicable toolchain and
bundled third-party source and attribution information from upstream or
rebuild the complete compatible stack from documented, controlled inputs.
The released archive hashes prove identity of candidates, not correspondence
to every binary. Map actual QtCore/Gui/Widgets/Svg and plugin/PySide/Shiboken
components to their applicable notices and source. Review Qt's LGPL
obligations and the text of LGPLv3 and GPLv3 as incorporated.

Test on a disposable copy of the RC3 portable or installed application:
record original library hashes; replace with compatible independently
rebuilt libraries and associated bindings/plugins as needed; record source,
build commands, new hashes and loaded modules; launch native Windows GUI,
open topology, run representative simulations and all 76 labs, save/reopen
project and restore original files. Provide Windows instructions for users.
A stock DLL swap or passing existing native smoke tests alone is insufficient.
No replacement build or test has yet been performed.

## Release authorization checklist (all mandatory)

- [ ] Qualified reviewer records Microsoft entitlement, applicable terms,
  authorized file/source mapping, treatment of embedded Microsoft code and
  downstream agreement text restricted to Microsoft code.
- [ ] Reviewer confirms applicable Qt module licenses, exact corresponding
  source including relevant third-party files and build information, and
  complete notices.
- [ ] Rebuilt compatible library replacement validated, instructions delivered.
- [ ] Source access hosted independently of expiring CI; public equivalent
  download tested from signed-out session and hash verified.
- [ ] Inno Setup attribution/use determination and asset/contribution rights recorded.
- [ ] Clean Windows 10 and 11 x64 acceptance covering standard users,
  no Python and absent/existing VC runtime, saved projects and uninstall.
- [ ] If installer bits change, new RC CI and maintainer manual acceptance
  recorded against its new hash. Re-evaluate notices and sources.
- [ ] Signing decision and unsigned installer disclosure or verified signature.
- [ ] Qualified review approval recorded by name, date, scope, artifact hash,
  and supporting evidence; maintainer explicitly authorizes public release.

Until these conditions are resolved, no public EXE, portable binary, or
release tag promotion. The review branch is evidence only. Retain RC3
evaluation labeling and do not modify the accepted source build.

## References

- https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files
- https://learn.microsoft.com/en-us/visualstudio/releases/2022/redistribution
- https://www.qt.io/development/open-source-lgpl-obligations
- https://www.qt.io/development/download-open-source
- https://www.gnu.org/licenses/lgpl-3.0.html
- https://www.gnu.org/licenses/gpl-3.0.html
- https://doc.qt.io/qt-6.8/windows-building.html
- https://doc.qt.io/qtforpython-6.8/building_from_source/windows.html
- https://jrsoftware.org/inno-setup/purchase
- Actual installed license materials and RC3 evidence take precedence over
  general summaries when mapping the shipped versions.
