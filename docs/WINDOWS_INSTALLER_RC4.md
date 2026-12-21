# Windows Installer RC4: system MSVC runtime evaluation

Status: evaluation only; CI passed and maintainer reported functional
acceptance. Comprehensive clean-machine coverage remains outstanding against
the frozen artifact below. RC3 and v1.0 stable source are unchanged.
Public redistribution remains blocked.

## Remediation

RC4 removes the ten app-local MSVCP/VCRUNTIME copies in RC3. It retains the
OS UCRT approach and introduces a mandatory separately installed Microsoft
Visual C++ v14 Redistributable x64 prerequisite, version 14.39.33520 or
newer (conservative floor based on the 14.39.33520 Qt wheel DLLs). Setup
checks the x64 registry installation marker/version and required five system
DLL files before installing; it does not download, install, redistribute or
remove the runtime. Users obtain the package directly from Microsoft's
[official download page](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist).
Runtime installation may require an administrator; PyNetLab installation
still uses per-user privileges. Institutional IT can preinstall it.

The packaging audit rejects app-local Microsoft runtime DLLs and UCRT files,
unrecognized origins and unexpected MSVC runtime imports. CI verifies
installation, all payload hashes, offscreen and native Windows smoke tests,
and uninstall on a runner with the prerequisite. A successful hosted runner
is not proof of clean Windows client machine behavior.

## Manual acceptance (Windows 10 and 11 x64)

Use clean/disposable VMs, snapshots or IT-managed test computers. Do NOT
remove system runtimes from a production computer to simulate absence.

- [ ] Without x64 runtime: installer refuses before writing the application;
  useful message points to Microsoft; no PyNetLab RC4 shortcuts created.
- [ ] With x86 runtime only or old x64 runtime: same refusal.
- [ ] In a snapshot, install/update Microsoft x64 runtime from Microsoft's
  own site; rerun RC4 as standard user with no standalone Python.
- [ ] Accept license/evaluation information, test default and custom path,
  Start Menu and optional desktop shortcut, launch and main window.
- [ ] Verify all 76 labs are discoverable; run representative topology, IPv4,
  IPv6, switching, routing and service simulations; save/reopen project.
- [ ] Uninstall; ensure saved projects and Microsoft runtime are unchanged.
- [ ] RC3 and RC4 can coexist and run independently with separate installer
  identities. Settings and user projects are shared; back up before testing.
- [ ] Record OS versions, runtime version, artifact SHA-256, tester/date and
  problems. Missing/old-runtime cases may be deferred only as explicitly
  outstanding; not silently marked passed.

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

## Remaining licensing gates

No claim of Microsoft redistribution clearance: CPython's Windows binaries
may contain embedded Microsoft distributable code and carry additional
conditions. Removing the separate DLLs does not remove these obligations.
Review the relevant rights and downstream terms with a qualified reviewer.
Do not apply Microsoft-only restrictions to the MIT or LGPL portions.

Qt/PySide/Shiboken exact corresponding-source mapping and complete notice
review, a compatible independently rebuilt library replacement test, and
public equivalent source access are also outstanding. The source archives
and build recipe evidence are candidates, not proof of exact correspondence.
See WINDOWS_DISTRIBUTION_REVIEW.md and WINDOWS_SOURCE_ACCESS.md. Inno Setup
attribution and applicable use context remain under review. Public release
requires a qualified review and explicit maintainer authorization.

References: https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files
and https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist.

## RC4 CI validation record (2026-12-21)

- Source commit: eec60b5df6b9e32b2a8880d6cccc90302dec9437
- Actions run: 50914034309 completed successfully; 380 source tests passed.
- Installer artifact: 17486573585; candidate source artifact: 17486237702.
- Installer SHA-256: 60e729d18258545de8b605a8ed25c05bcd3aa88dde336ce8f40ce09e34f0245b
- Downloaded artifact ZIP SHA-256 matched Actions digest and the installer
  SHA-256 matched the contained checksum. 230 installed files verified.
- 26 native DLL/PYD files, all matched wheel or CPython origins; zero app-local
  MSVC runtime DLLs. The required five imported MSVC runtime library names
  match the installer prerequisite check. The native and offscreen packaged
  smoke tests passed and 76 labs were loaded.
- Uninstall check passed; external project sentinel remained intact.
- [Report](license-evidence/rc4-report.json), [runtime inventory](license-evidence/rc4-runtime-inventory.json),
  [native GUI smoke](license-evidence/rc4-windows-gui-smoke.json).
- Manual testing on clean Windows clients, Qt replacement validation and
  licensing clearance remain outstanding. No public release authorized.
