# PyNetLab v1.0 Windows Installer RC1: third-party redistribution review

**Review date:** 2026-12-21  
**Technical conclusion:** Accepted by the maintainer.  
**Redistribution conclusion:** HOLD. The reviewed installer has incomplete
third-party notices and unresolved distribution obligations. This is an
engineering review, not a legal opinion or authorization to distribute.

## Evidence and scope

The review is scoped to Windows x64, not Linux or macOS. Actual installer
artifact 17480110490, Actions run 50897233706, commit
13add4d7c172221e7683c49e76576df29e05982a:
- https://github.com/thomasmacmullen-dotcom/PyNetLab/actions/runs/50897233706
- Installer SHA-256: bdd10b89faaa81d2fcbe798d59f3c7a2b4c4c7ef66b9dfc4f42a8f4caa8149b6
- The downloaded EXE matches its supplied checksum. Its report records
  324 verified installed files and successful install/smoke/uninstall testing.
- Native application manifest: 291 files, including 86 DLLs, 13 PYDs,
  94 compiled translation catalogs, and the executable.
- The earlier v1.0 portable artifact 17399453712 was downloaded, extracted,
  and all 99 DLL/PYD hashes compared to the accepted installer manifest.
  All matched. Binary strings and the portable notice contents were inspected;
  the actual installer was not unpacked independently on Linux.
- Build: CPython 3.11.9, PySide6 Essentials and Shiboken 6.8.3,
  PyInstaller 6.16.0, hooks 2026.11, Inno Setup 6.7.1.
- The artifact's build-info, manifest, installer report and cross-check
  evidence are preserved under [license-evidence](license-evidence/).
  Artifact retention alone is not a durable evidence strategy.

## Findings

| Component | Evidence | Assessment/action |
| --- | --- | --- |
| Original PyNetLab | MIT LICENSE and 1.0 source tag | Keep MIT and copyright notices for original work. Maintainer confirms original artwork/code and external contributions have appropriate rights. |
| PyInstaller 6.16.0 | COPYING.txt included; upstream bootloader exception | Packaging under chosen application license is permitted subject to dependency terms. Not a blocker by itself. |
| CPython 3.11.9 | Python-LICENSE.txt included, with PSF, bundled library notices and Windows-specific conditions | Preserve the complete notice. Check coverage of each actual extension/library and Microsoft conditions below. |
| PySide6 Essentials 6.8.3 | Wheel installed per CI but missing entirely from recorded dependency list and notices | Correct collector normalization; collect actual wheel evidence, LGPL/GPL texts and required copyright / third-party attributions. |
| Shiboken6 6.8.3 | Only LicenseRef-Qt-Commercial.txt in collected notices | A commercial license text is not evidence of a purchased commercial license; LGPL/community compliance route needs actual GPLv3/LGPLv3 texts, corresponding source and required notices. |
| Qt 6.8.3 | Qt6Core/Gui/Network/Svg/Widgets, 20 plugins, translation catalogs in actual manifest | Verify each shipped component and translation license; Qt modules may differ. Review Qt third-party code attribution (e.g. image codecs, text shaping, compression). Obtain corresponding source, patches, build scripts/configuration and installation/replacement instructions. |
| OpenSSL | libcrypto-3.dll strings: 3.0.13; libcrypto-3-x64.dll strings: 3.5.9; libssl-3-x64.dll also present | Apache-2.0 applies to 3.x. Verify provenance and matching libssl/crypto versions, include exact license and any required NOTICE/attributions. 3.0 is end of public support; avoid unnecessary inclusion and assess security/upgrade separately. |
| Mesa / LLVM | opengl32sw.dll contains strings Mesa 11.2.2 and LLVM 3.6.2 | Mesa is predominantly MIT; historical LLVM uses NCSA/UIUC-style terms with some dual-licensed code. Verify build provenance, embedded components, copyrights and notice requirements; remove only if verified unnecessary on target machines. |
| Microsoft | 42 api-ms-win-* DLLs, ucrtbase, MSVCP140 family and VCRUNTIME140 family (including duplicates); Python Windows license imposes additional conditions | Verify origin and redistribution rights of each actual copy against the applicable toolchain/REDIST list. Python's supplied Windows notice calls for downstream terms protecting Microsoft Distributable Code. Obtain qualified review of narrow terms that apply only to Microsoft code and do not restrict LGPL rights. Consider removing unnecessary DLL copies only after clean-machine validation. |
| Inno Setup 6.7.1 | Compiler log; installer report says inno_license_copied=false | Standard license is permissive and vendor separately requests commercial-user purchases when applicable. Capture exact version license and bundled installer-engine component notices; preserve required copyright/URL notices. Record whether commercial request applies. |

The recorded notice set contains only five files: Python LICENSE, altgraph
LICENSE, PyInstaller COPYING, hooks LICENSE, and Shiboken commercial text.
This is not adequate as a complete public redistribution package.
A commercial Qt license is not assumed. No new license purchases are
authorized by this review.

## Proposed LGPL redistribution route

Retain MIT for the original PyNetLab code. Keep Qt runtime libraries external
in the onedir layout. A single installer EXE may unpack them into separate
files, but external DLLs alone do not prove compatibility with replacement
or relinking obligations. Do not impose restrictions on modifications or
reverse engineering for debugging those modifications.

For public network distribution, use an equivalent-access source method
under GPLv3 section 6(d) as applicable through LGPLv3. Place direct,
version-specific directions adjacent to every approved binary download,
not merely in the installed application. The maintainer must maintain
access to actual corresponding source for as long as required even when
using third-party servers. Prefer versioned source archives with hashes,
including all build/install scripts, configurations and any patches needed
for the exact distributed libraries. Source links to generic latest
versions, or wheel links alone, do not establish compliance. Validate on a
clean system that an interface-compatible rebuilt library can be substituted
and the application works. Document instructions and any applicable
installation information. Preserve license notices in the installed app,
download and relevant user-facing documentation.

Version-specific upstream source candidates (verified upstream indexes; not
asserted to be the exact corresponding source until wheel build provenance
is mapped):
- Qt 6.8.3 submodules: https://download.qt.io/archive/qt/6.8/6.8.3/submodules/
  - qtbase, qtsvg, qtimageformats and qttranslations; confirm additional
    source including qttools if required by actual translation catalog provenance.
- Qt for Python 6.8.3:
  https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.8.3-src/
  (pyside-setup-everywhere-src-6.8.3.tar.xz, includes Shiboken).
- CPython: https://www.python.org/downloads/release/python-3119/
- OpenSSL: https://www.openssl-library.org/source/
- Mesa/LLVM: obtain exact vendor software renderer build source and notices
  from the component supplier rather than assuming upstream version strings
  establish provenance.

## Required remediation and release gates

- [x] Download installer and confirm SHA-256.
- [x] Inventory actual installed payload from the manifest and compare binary
      hashes with the portable artifact.
- [x] Identify missing notices and unexpected libraries.
- [x] Review upstream licensing categories and identify version-specific
      source candidates.
- [x] Fix the build metadata/notice collector and add regression tests on
      the review branch. This is a partial technical fix, not release approval.
- [ ] Confirm exact Qt/PySide/Shiboken wheel license texts and Qt module/plugin
      and embedded third-party notices, with actual complete build SBOM or
      equivalent evidence. Resolve compiled translations.
- [ ] Establish exact corresponding-source delivery, including actual build
      inputs, required scripts, patches and replacement instructions.
- [ ] Document and exercise compatible-library replacement.
- [ ] Resolve OpenSSL and Mesa/LLVM origins, notices and security posture.
- [ ] Resolve Microsoft distributable code terms and rights; confirm no
      conflict with LGPL permissions.
- [ ] Capture Inno Setup 6.7.1 license, engine notices and commercial-use
      determination.
- [ ] Confirm author asset/contribution rights, and have a qualified reviewer
      approve the proposed notices, source delivery and public distribution.
- [ ] Build a new evaluation candidate with complete reviewed materials;
      compare the resulting manifest, repeat CI and manual acceptance.
- [ ] Publish binary and equivalent source access only upon explicit approval.

Code signing and classroom deployment approval are separate from licensing.
If a complete rights and source-delivery chain cannot be established, keep
the stable source-only release, or consider repackaging with a smaller
runtime/dependency set and a new round of validation.

## Primary references

Consulted 2026-12-21:
- Qt 6.8 licensing: https://doc.qt.io/qt-6.8/licensing.html
- Qt open source FAQ: https://www.qt.io/faq/qt-open-source-licensing
- Qt third-party code (6.8 series; current patch differs from 6.8.3):
  https://doc.qt.io/qt-6.8/licenses-used-in-qt.html
- Qt for Python LGPL text: https://doc.qt.io/qtforpython-6/overviews/qtdoc-lgpl.html
- Qt SBOM: https://wiki.qt.io/SBOM
- GPLv3 section 6: https://www.gnu.org/licenses/gpl-3.0.html
- PyInstaller 6.16 docs: https://pyinstaller.org/en/v6.16.0/license.html
- Python license: https://docs.python.org/3.11/license.html
- Microsoft redistributable files:
  https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files
- OpenSSL license: https://www.openssl-library.org/source/license/
- OpenSSL 3.0 EOL: https://openssl-library.org/post/2026-09-16-eol30/
- Mesa licensing: https://docs.mesa3d.org/license.html
- Historical LLVM 3.6.2 policy: https://releases.llvm.org/3.6.2/docs/DeveloperPolicy.html
- Inno Setup current license source: https://github.com/jrsoftware/issrc/blob/main/license.txt
- Inno Setup commercial request: https://jrsoftware.org/inno-setup/purchase
