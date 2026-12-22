# RC5 Controlled Evaluation installer: Stage D2

**Evaluation only. Public binary distribution HOLD.**

The successful [Stage D1 verified results](WINDOWS_RC5_CONTROLLED_D1.md)
validated a source-built Qt/PySide/Shiboken stack and new frozen executable.
This separate Windows workflow uses the same controlled recipe but rebuilds
all inputs anew on the runner and hash-binds the new package. It is not a
conversion of an RC4 bundle or a claim of bit-for-bit D1 reproducibility.

## Gated workflow

1. Run RC5 installer, controlled package and native replacement unit tests.
2. Rebuild Qt/PySide/Shiboken from the three verified native source archives
   and pin the recorded build and freezer dependencies. Pass D1 application
   checks (26 native files, 141 app files, 159 PYZ modules and 76 labs in
   offscreen/native modes) for this exact build.
3. Screen every PYZ and base-library Python module and non-PYZ CArchive
   script/module against candidate source, preserving native and PE
   bootloader section evidence. Fail any unresolved module. This is an
   engineering origin screen, not legal/source correspondence approval.
4. Stage a fresh per-user, distinct RC5 evaluation installer payload, notice
   candidates, exact source input references and hash-bound build records.
   The installed package includes the [source and notice review notes](../packaging/RC5_SOURCE_AND_NOTICE_REVIEW.md).
5. Derive the minimum MSVC runtime from the actual toolchain version, at
   least the D1 baseline 14.44.35207. Verify the five expected system MSVC
   DLL imports; no local Microsoft CRT DLLs or automatic redist installer.
   Pin the Inno Setup 6.7.1 compiler release and record actual compiler-file
   SHA-256 and notice hash. Compiler version/one-file hash do not by
   themselves establish complete installer engine source correspondence.
6. Compile, install in a clean disposable path, verify all installed
   expected hashes and exact app tree, native/offscreen smoke of all labs,
   observed native module paths and hashes, Start Menu shortcut, silent
   uninstall and preservation of an outside-install sentinel. Strip
   developer Qt paths during installation and runtime validation.
7. Hash the successful EXE. Retain full diagnostics, exact Qt source inputs
   and recipe companion, and evaluation installer artifact only after
   successful test gates. No GitHub Release, tag, main-branch changes or
   public distribution approval.

The two evaluation artifacts (installer and source companion) are temporary
Actions downloads, not a durable public corresponding-source delivery plan.
The source companion contains the controlled native archives, hashes, build
scripts, locks, actual toolchain/configuration records and notice candidates.
Additional source and notice/rights dispositions are still outstanding.

## Manual acceptance pending

After evidence review, the maintainer must verify the exact hash-identified
evaluation installer on clean Windows 10/11 x64 systems. Test an appropriate
installed runtime, missing/old/x86 runtime rejection (without changing the
real machine just to simulate failure), standard-user install, repeat/upgrade
behavior, shortcut, labs, save/reopen, uninstall and user-file preservation.
Use disposable VMs for missing/old-runtime scenarios. Evaluate replacement
of the actual RC5 native stack and final recipient source/replacement
instructions. Qualified licensing review and explicit approval must precede
any public binary release. Code and build artifacts remain unsigned.

Microsoft's [official runtime guidance](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist)
requires the installed runtime to be at least as recent as the compiler tools.
The installer version floor is therefore derived from the actual new build,
not the former RC4 floor.
