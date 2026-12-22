# Windows RC4 frozen payload review: Stage C

**2026-12-22 | Evaluation only | Public binary release HOLD.**

This work is independent of the ongoing Stage B Windows Qt/PySide/Shiboken
native replacement build. It neither changes RC4 nor upgrades or publishes a
new installer. It does not constitute legal approval.

## Evidence already checked

The locally retained RC4 evaluation installer and application manifest match
the frozen SHA-256 values:

- Installer: `60e729d18258545de8b605a8ed25c05bcd3aa88dde336ce8f40ce09e34f0245b`.
- Application manifest: `c61d511815536c714f7cda5652294e8445c43a690c8b2d8b1c8e24b470ef63a9`.
- 141 application files; 26 DLL/PYD files; 76 lab projects. This manifest is
  narrower than the 230 verified files of the complete prior installation,
  because the outer notices and evaluation metadata are outside the app tree.
- Retained RC4 notice directory: 40 files, of which eight are Python code or
  bytecode (not actual notice texts). These were unintentionally copied by the
  broad directory-name collection rule for packages called `licenses`.
  The audit branch now refines the future packaging collector to omit Python
  implementation files and cache folders; the frozen RC4 remains unchanged.
  Embedded source copyright headers must still be reviewed separately.
- The complete retained Python Windows license is 36,874 bytes, SHA-256
  `e502c6b880ff58d614901495a9009c136539cd0b1e2a2abb8fc00b934c203419`.
  It includes the Python terms, Windows-specific Microsoft conditions, and
  the bzip2 1.0.8 notice. A literal scan did not identify separately named
  mpdecimal, liblzma or zlib notices; review the relevant component source
  terms and add applicable notices for the future candidate.
- The retained Qt GPLv3 and LGPLv3 texts, PyInstaller COPYING, Inno Setup
  6.7.1 notice and other candidates are evidence, not a completeness finding.

## CPython source/build mapping

The frozen native inventory associates nine physical DLL/PYD files with
CPython 3.11.9. The following build references were checked at the upstream
v3.11.9 tag, not inferred solely from binary version strings.

| Runtime path | Source/build reference and evidence | Review remaining |
| --- | --- | --- |
| python311.dll | [pythoncore.vcxproj](https://github.com/python/cpython/blob/v3.11.9/PCbuild/pythoncore.vcxproj) includes optional statically built zlib; [python.props](https://github.com/python/cpython/blob/v3.11.9/PCbuild/python.props) specifies zlib 1.3.1 | Confirm native bytes and actual feature/configuration; review zlib [LICENSE](https://github.com/python/cpython-source-deps/blob/zlib-1.3.1/LICENSE). |
| _bz2.pyd | [_bz2.vcxproj](https://github.com/python/cpython/blob/v3.11.9/PCbuild/_bz2.vcxproj) compiles bzip2 sources; python.props specifies bzip2 1.0.8 | Compare frozen binary; preserve [bzip2 license](https://github.com/python/cpython-source-deps/blob/bzip2-1.0.8/LICENSE), already represented in Python Windows notice. |
| _decimal.pyd | [_decimal.vcxproj](https://github.com/python/cpython/blob/v3.11.9/PCbuild/_decimal.vcxproj) compiles bundled libmpdec; [mpdecimal.h](https://github.com/python/cpython/blob/v3.11.9/Modules/_decimal/libmpdec/mpdecimal.h) declares 2.5.1 and contains BSD-style terms | Compare actual native hash/version and include applicable copyright and terms. |
| _lzma.pyd | [_lzma.vcxproj](https://github.com/python/cpython/blob/v3.11.9/PCbuild/_lzma.vcxproj) links static [liblzma](https://github.com/python/cpython/blob/v3.11.9/PCbuild/liblzma.vcxproj); python.props specifies XZ 5.2.5 | Check individual compiled source licenses and [XZ COPYING](https://github.com/python/cpython-source-deps/blob/xz-5.2.5/COPYING); do not conflate the liblzma library with every XZ tool. |
| python3.dll, _socket.pyd, _uuid.pyd, select.pyd, unicodedata.pyd | CPython 3.11.9 build/source candidates; frozen native inventory lists Windows imports where applicable. | Compare exact runtime files and relevant embedded source/data notices (including Unicode data), and resolve Windows terms. |

[CPython 3.11.9 release](https://www.python.org/downloads/release/python-3119/)
and [get_externals.bat](https://github.com/python/cpython/blob/v3.11.9/PCbuild/get_externals.bat)
identify the version-specific upstream source and external versions. A
source tag or project file is not proof of actual compiler configuration,
build provenance or correspondence. The exact source archive was not
downloaded in this phase. The Windows audit below compares native identities
and records independently observed runtime version markers; use those markers
for RC4 only when the associated native hashes match.

## Qt third-party notice triage

The 65 entries from 54 attribution descriptor files in the frozen RC4
[source screen](license-evidence/rc4-source-screen.json) have been classified
in [rc4-qt-notice-triage.json](license-evidence/rc4-qt-notice-triage.json):

- 43 runtime-priority entries (including QtCore, QtGui, QtSvg and bindings).
- 4 upstream-example candidates.
- 3 build/tool candidates.
- 8 other-platform candidates.
- 7 no-matching-standalone-shipped-module candidates.

All 65 remain **UNVERIFIED** for final inclusion. The latter four categories
are screening priorities only, never legally established exclusions. Example
assets, generated data, static incorporation and source-package tooling
must still be checked. In particular the Shiboken signature support
references adapted Python code; one entry lacks an explicit license ID.
The original descriptor bytes and prior lenient JSON parsing caveats
remain preserved in the source evidence.

## Stage C workflow

[Workflow](../.github/workflows/windows-rc4-frozen-payload-audit.yml) runs
on Windows using CPython 3.11.9; it installs the exact nine
hash-pinned recorded wheels in a fresh environment and retrieves the
frozen RC4 installer, 141-file manifest and retained notice evidence.
The independently downloaded wheel identities must match all nine
recorded hashes. The workflow also checks out the exact RC4 build commit
separately, solely for comparing application bytecode against source.

It installs the frozen evaluation installer at an isolated location,
checks the installed 141-file manifest, compares every retained notice with
its installed counterpart and:

1. Inventories and hashes every PyInstaller CArchive member.
2. Lists all PYZ modules, identifies namespace entries and compares
   compiled code objects (including nested functions) against candidate
   original application, CPython or pinned-wheel .py files. Differences
   in packaging filenames are ignored; unresolved code remains unresolved.
3. Inventories and compares the base_library.zip bytecode members.
4. Checks the nine CPython native file hashes against the audit interpreter.
5. Compares PE section hashes of the frozen executable with available
   PyInstaller runw.exe bootloader candidates. Resource changes and
   embedded archive append mean a whole-file match is not expected.
6. Rechecks the application tree and uninstalls it, then preserves only
   audit JSON and logs. No installer or library binaries are published.

These checks are intentionally read/compare-only and do not execute
embedded module bytecode. The installer itself runs on a disposable
Windows runner. Bytecode equality is a source **screen**, not conclusive
source completeness or a substitute for build provenance. Some PyInstaller
runtime hooks transform code, and unmatched entries require follow-up.

## Status and decision

At preparation time all seven audit preflight unit tests and five notice collector regression tests passed locally.
Windows Stage C has not yet completed, and Stage B remains a separate
running or subsequent validation. Neither functional replacement nor this
inventory proves complete license applicability, equivalent access or legal
compliance. Do not publish RC4 or a new native installer.

Next: review both actual Windows result artifacts; resolve the unmatched
embedded modules and static inputs; refine notice collection, retain exact
corresponding-source packages and scripts from a controlled packaging build
if upstream wheel provenance cannot be established; validate the new
candidate on clean Windows 10/11 systems. A qualified licensing reviewer
must resolve the Windows-specific Microsoft terms in the actual Python
notice and the Qt/PySide LGPL/GPL obligations before approving the exact
hash-identified release. See [Qt LGPL guidance](https://www.qt.io/development/open-source-lgpl-obligations),
[Python license](https://docs.python.org/3.11/license.html) and
[PyInstaller licensing](https://pyinstaller.org/en/v6.16.0/license.html).
