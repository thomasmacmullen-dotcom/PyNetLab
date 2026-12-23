# PyNetLab RC5 recipient reconstruction candidate (Stage E3C)

**Engineering review candidate. Public Windows binary redistribution HOLD.**
This is not a final license disposition, a release, or a promise of bit-identical
native binaries. No prebuilt PyNetLab installer or application is in this
source-only package. The original RC5 SHA-256 remains
`083d3a1b599030390c56abc4fb9532ce44c4cfffb9a8421006cfc0cb3ec54521`.

## Package layout

- `native/`: exact corrected 44-member RC5 D2 source/recipe companion,
  including three upstream Qt/PySide archives, locks, configure records,
  freezer spec, installer recipe and the original build scripts.
- `external/`: eight exact E3B candidate archives including the application
  source, CPython plus three external libraries, PyInstaller, Inno Setup and
  PascalScript. Some are candidates for review, not inputs to this refreeze.
- `baseline/`: hash-pinned D2 application and installed payload inventories
  and both original embedded support source hashes.
- `notices/`: independently checked expanded Qt notice candidate archive
  (190 members; not a final curated notice package).
- `review/`: reconciliation records, pinned source inventories and attribution
  reference matrix.
- `tools/`: recipient package preparation and reconstruction scripts, including
  the previously validated E1 helpers. The exact original recipes remain in
  the nested companion; E3C tools are copied into a disposable work tree.
- `recipient-manifest.json`: SHA-256 for every other package member.
  A separate SHA-256 text file binds the entire ZIP.

## Reconstruct on a disposable Windows x64 machine

Do not run against an existing installation. Use a fresh Windows 10/11
or Windows Server 2022 x64 VM, an x64 Visual Studio 2022 developer shell with
MSVC 14.44.35207, Windows SDK 10.0.26100.0, CPython 3.11.9 x64,
CMake, Ninja, Git, 7-Zip and internet availability for the exact
hash-pinned build/freezer wheels and Qt-hosted libclang 18.1.5-based
archive. Install the compatible x64 Microsoft runtime separately.
The recipe verifies the compiler build, wheel hashes, libclang and
source inputs; it requires substantial disk space and build time.
No proprietary compiler, Microsoft runtime files, or third-party binaries
are bundled in the candidate package. The original dependency lock files
and libclang provenance in the companion provide the versions/hashes.
Tool availability and applicable terms remain recipient/reviewer concerns.

Obtain the ZIP and its matching .sha256 file from the evaluation artifact.
Check the SHA-256 independently with PowerShell `Get-FileHash -Algorithm SHA256`
and compare to the recorded digest from the reviewed source package. Extract
the ZIP to a new short directory, for example `C:\pnlr`, using the verified
archive contents. From the x64 developer shell:

```powershell
python C:\pnlr\tools\assemble_rc5_recipient.py prepare --bundle C:\pnlr --work C:\pnlc
python C:\pnlc\source\recipe\scripts\reconstruct_rc5_recipient.py --bundle C:\pnlr --work C:\pnlc --evidence C:\pnlev --jobs 4
```

All three directories must be separate; use new work and evidence directories.
Preparation rechecks every packaged member and the original companion
manifest. Before building, an isolated interpreter preflight checks that
verification imports the exact extracted application and recipe directories,
not the repository checkout or a host-installed PyNetLab. Both frozen
verification passes use that same explicit path setup; their smoke-test
processes still run with only the system runtime environment.
Before the native build, the hash-pinned freezer is installed and used
for a small two-module frozen marker probe. The probe checks exact
compiled source with independent compiler flags, opt-in marker execution
and absence of marker files in a non-opt-in run. Probe evidence is retained;
the probe is not installed or published. This catches verifier regressions
before the prolonged Qt build. The reconstruction builds marked native binaries from the
provided native source and recorded recipe, verifies four exports, and
validates the generated binding support source against the original
hashes. It appends a small opt-in test marker to each of
`PySide6/__init__.py` and `shiboken6/__init__.py`; the patches and hashes are
recorded. It then assembles the modified packages in a new freezer venv,
runs the original source regression tests and freezes the unchanged
application source with the original spec. It does not use prebuilt
PyNetLab application objects or an installer from RC5.

The resulting local application is at `C:\pnlc\dist\PyNetLab\PyNetLab.exe`.
The same D1 audit must verify the native payload, observed loaded module
paths/hashes, both frozen binding modules and all 159 PYZ entries, and both
native Windows and offscreen GUI smoke tests (76 labs each). E3C additionally
requires a changed EXE, all 17 native outputs changed relative to RC5,
the same 141 application file paths and same nine CPython binaries,
two exact matches to compiled **modified** source and separate marker
files proving both modified embedded modules executed during each fresh
smoke. Successful local validation is not equivalent to final licensing
approval. The original RC5 is not used or modified in this workflow.
The E1 report separately demonstrates replacement of external DLLs in a
copy of an actual RC5 installation; the E3C workflow does not repeat E1.

The marker patches are examples of modifications. Recipients can edit their
own extracted support and native code, adapt the open-source build scripts,
refreeze the application and inspect/debug the rebuilt result; they need not
retain the demonstration marker checks when validating different edits.
The automated test is deliberately strict about the reviewed versions and
does not claim that arbitrary modifications will remain ABI-compatible.

## Delivery and remaining review

The GitHub Actions ZIP and SHA-256 are temporary engineering artifacts.
After qualified review, a future version-specific public binary and its
corresponding approved source package should be placed together on a stable
release page, with version, binary checksum, source checksum and instructions
visible without a time-limited artifact URL. Maintain a second backed-up
copy of the exact archives, keep a retained evidence record, and verify
availability from a clean, signed-out recipient context. Do not publish the
candidate or rely on Actions retention as permanent source delivery.

The qualified reviewer must resolve version-specific notices and
applicable source/rights dispositions, including static/generated input
review, Unicode license evidence, PyInstaller bootloader and Inno engine
correspondence, the LGPL combined-work route and relevant tool/runtime
terms. Downloadable build tools remain external dependencies; this package
does not claim their source/binary reconstruction. The approved notice
package and durable delivery still need review and implementation.
If the final review changes the installer, construct a distinct new
candidate and validate it before E4. No change to RC5 or public release
authorization is made here.
