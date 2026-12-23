# Stage E: RC5 acceptance and release disposition

**Public Windows binary distribution HOLD.** This stage is bound to the
unchanged unsigned RC5 evaluation installer SHA-256
`083d3a1b599030390c56abc4fb9532ce44c4cfffb9a8421006cfc0cb3ec54521`
from [D2](https://github.com/thomasmacmullen-dotcom/PyNetLab/actions/runs/51110131959).

## Source companion correction (verified)

The initial completeness-correction job failed at setup-python because
Ubuntu 26.04 did not offer Python 3.11.9. The correction only handles ZIP
archives and hashes, not Python runtime code; it now uses the system Python
on ubuntu-24.04. The [corrected run 51140643346](https://github.com/thomasmacmullen-dotcom/PyNetLab/actions/runs/51140643346)
passed. Its [complete companion artifact](https://github.com/thomasmacmullen-dotcom/PyNetLab/actions/runs/51140643346/artifacts/17580513590)
was downloaded and independently verified:

- Actions outer ZIP SHA-256: `41228e129ca7e7df2432d957b8c04d449d54434160d8984611e636abf7cc1fae`.
- Complete inner ZIP SHA-256: `9ca9fe5eb3d61e401c4d63759265a3d39307abf744296c8c051f51d7ad1fffad`.
- Original manifest SHA-256: `9ff5a394d9296198f7ae714dfaa95ed3c2c2f4c51eadc08cbb519f49d4584027`.
- Every one of the 44 original member hashes, including the hidden workflow
  recovered from the original build checkout, matched the manifest.
- No RC5 installer file was regenerated or modified.

The Actions artifact is temporary, with an expiry of 2027-01-21. It is
not a durable recipient distribution mechanism.

## E1: actual RC5 native replacement (passed, evidence reviewed)

The new workflow retrieves the exact D2 installer, both D2 manifests,
and the corrected source companion, and checks immutable hashes before
building. The source inputs are those retained for D2; the binding build
uses the exact companion's hash-pinned lock. It rebuilds Qt and PySide/Shiboken
on Windows independently using the recorded compiler version and Qt
configuration, reusing four previously validated source marker patches.
The patches retain their historic RC4 marker symbol names; their presence
in the new libraries proves they are not the unmodified D2 outputs.

The workflow installs the original RC5 only in a disposable runner,
checks all 227 installed files and all 141 application files, and makes
a separate application copy. The baseline and replacement copies must
pass both native Windows and offscreen smoke tests (76 labs in each).
All 17 external native Qt/PySide/Shiboken files must change, while all
124 other application files, including the executable and nine CPython
native files, remain unchanged. It validates the paths/hashes of the
observed loaded modules, requiring all six bindings. The independent
CMake install's two embedded binding support-package source files
must also match the D2 source-screen hashes. This is a source-byte
comparison, not a demonstration of replacing or relinking embedded code.

The original installed payload is rechecked; uninstall must remove its
files and shortcut but preserve a project sentinel outside the installation.
Only logs, hashes, configurations, marker patches and results are uploaded.
No altered application, installer, release, tag or main branch is published.
The [E1 workflow run 51141490869](https://github.com/thomasmacmullen-dotcom/PyNetLab/actions/runs/51141490869)
completed successfully on 2026-12-22. The separate [regression run](https://github.com/thomasmacmullen-dotcom/PyNetLab/actions/runs/51141490415)
passed all 428 tests. The retained [E1 evidence artifact](https://github.com/thomasmacmullen-dotcom/PyNetLab/actions/runs/51141490869/artifacts/17584912417)
was downloaded and verified against its SHA-256:

`d54d37db6ecd7b83dc368e2b92fccdb79dc748b2d25f68342f7803ef9e64515a`.

The [independent reconciliation](license-evidence/rc5-e1-evidence-audit.json)
matched all 17 before-replacement hashes to the exact D2 app manifest; all
17 replacement hashes differ, and the runner reported all 124 remaining
files unchanged. Every observed startup module hash matched the expected
replacement/original bytes (19 observed, including 14 replacements and
all six binding modules). The three remaining replacement plugins were
not observed at native startup; this is not proof of loading them all.
All four baseline/replacement Windows/offscreen smoke reports passed with
76 labs each. The two generated binding support sources and all 14 build
wheel hashes match D2; the four marker patches were independently reproduced
from the original source archives and their exported symbols were confirmed
in the retained logs. Uninstall and the outside-project preservation
checks passed on the runner.

This establishes compatible native functional replacement on the runner.
The independent review verified the downloaded records and original inputs,
not the replacement DLL bytes separately (the workflow retained evidence
only); the embedded executable was not relinked. Legal compliance, complete
corresponding source, and real desktop acceptance remain unapproved.

## E2: manual Windows acceptance (maintainer-reported pass; details incomplete)

Use the [hash-specific checklist](WINDOWS_RC5_MANUAL_ACCEPTANCE.md) and
[Stage E2 acceptance test record](WINDOWS_RC5_STAGE_E2_TEST_RECORD.md).
The record contains read-only Windows preflight commands, 11 desktop checks,
a clean Windows 10/11 runtime matrix and a maintainer report. On 2026-12-22,
the maintainer reported that all desktop and clean Windows 10/11 VM checks
passed. See the [reported acceptance outcome](WINDOWS_RC5_STAGE_E2_MAINTAINER_REPORT.md).
Exact per-environment Windows builds, runtime versions and raw test records
were not supplied; this report must not be treated as independent verification.
Record the actual Windows version, runtime and installation permissions,
installer SHA-256, individual outcome and observations for each test.
Perform clean Windows 10 and 11 x64 prerequisite/repeat-installer tests
in disposable VMs. Do not mark unperformed items as passed.

## E3: final source, notices and distribution review (engineering packet ready; qualified review pending)

See the [E3 licensing review dossier](WINDOWS_RC5_STAGE_E3_LICENSE_REVIEW.md).
E3A/B passed on 2026-12-22 in [workflow run 51200568743](https://github.com/thomasmacmullen-dotcom/PyNetLab/actions/runs/51200568743).
The [independent evidence review](license-evidence/rc5-e3ab-evidence-audit.json)
verified the two downloaded artifact hashes, all 190 notice members, 65
descriptor entries, eight pinned source archives and the embedded
source-screen comparisons. The separate regression workflow passed
431 tests. Line-ending variants are explicitly recorded. E3C recipient
source/reconstruction completed the native builds and refreeze in the first
[workflow run](https://github.com/thomasmacmullen-dotcom/PyNetLab/actions/runs/51215439336),
but its separate verifier failed to import the extracted application source.
The corrected import bootstrap passed on the [second workflow run](https://github.com/thomasmacmullen-dotcom/PyNetLab/actions/runs/51221416368).
Its original D1-style verification passed, including both 76-lab smoke
tests, but the redundant E3C embedded-code check inherited the verifier's
future-annotations compile flag. The [reconciled evidence](license-evidence/rc5-e3c-second-attempt-audit.json)
confirms both modified source hashes matched embedded code under the
correct compiler flags. A corrected exact bytecode check and fast frozen
marker probe passed in the [third workflow run](https://github.com/thomasmacmullen-dotcom/PyNetLab/actions/runs/51225992736).
The [final evidence reconciliation](license-evidence/rc5-e3c-final-evidence-audit.json)
confirms all 141 application paths, 17 changed native files, nine unchanged
CPython binaries, 159 resolved screened PYZ entries, and both modified
embedded support markers executing in each native and offscreen smoke
run (76 labs per run). The exact source candidate was downloaded, verified
and extracted. E3C technical reconstruction validation passed on
2026-12-22 (local date).
See the [recipient candidate and rebuild instructions](WINDOWS_RC5_STAGE_E3C_RECIPIENT.md).
The [E3D engineering review packet](WINDOWS_RC5_STAGE_E3D_REVIEW_PACKET.md) is prepared,
including a verified supplemental notice matrix, review-only notice draft, and
proposed isolated RC6 acceptance plan. Qualified review, final notice/source
approval and durable delivery remain pending. No RC6 installer was built.

The [installed source and notice review](../packaging/RC5_SOURCE_AND_NOTICE_REVIEW.md)
is a starting inventory and not a final conclusion. For every applicable
component, record the binary or embedded path, version, source/archive
hash, actual linked/static/generated input evidence, license text and
notice delivery or rights disposition. In particular:

| Review area | Existing evidence | Outstanding disposition |
| --- | --- | --- |
| Qt 6.8.3 and PySide/Shiboken | Controlled source archives, locks, local CMake outputs and configurations; passed E1 native functional replacement and E3C modified embedded-source reconstruction | Confirm applicable terms, remaining generated/build inputs, final recipient materials, instructions and durable source delivery |
| Qt third-party inputs | 65 descriptor candidates and actual configure summaries | Determine which static, linked and generated inputs are present; verify their version-specific notices and source coverage individually |
| CPython 3.11.9 | Nine native identities, standard library source screen, Python license candidate | Review incorporated zlib, bzip2, libmpdec, XZ/liblzma and Unicode/data licenses against actual bundled files |
| PyInstaller 6.16.0 | Pinned wheel identity, embedded helper audit and PE-section screen | Review bootloader/runtime hook terms, Apache-2.0 helper notices and exact bootloader source correspondence |
| Inno Setup 6.7.1 | Exact compiler hash/version and notice candidate | Review bundled installer-engine rights and notice/source requirements, not merely the compiler identity |
| Microsoft compiler/runtime | Actual v14.44.35207 toolchain and external x64 runtime floor | Review compiler/redistribution terms and prerequisite policy; verify supported deployment on actual systems |

Reference official [Qt LGPL guidance](https://www.qt.io/development/open-source-lgpl-obligations),
[Python license](https://docs.python.org/3.11/license.html),
[PyInstaller licensing](https://pyinstaller.org/en/v6.16.0/license.html), and
[Microsoft runtime guidance](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist).
The exact version-specific license texts and source archives, not this
summary, must support each disposition. No pending item implies approval.

## RC6: initial private build stopped; correction prepared (public binary HOLD)

[Stage E3D closeout](WINDOWS_RC5_STAGE_E3D_CLOSEOUT.md) records that the maintainer
reports IU review complete, with no additional conditions or ownership claim.
The review-form recipient ZIP has been assembled and its 248 manifest-listed
members and 26 recipe inputs verified. A dedicated [source-only prerelease](https://github.com/thomasmacmullen-dotcom/PyNetLab/releases/tag/windows-rc6-recipient-source)
was published on 2026-12-23 after the maintainer authorized source publication.
Both GitHub asset digests match the exact local ZIP/checksum; see the
[publication receipt](license-evidence/rc6-source-release-receipt.json).
The maintainer subsequently confirmed the exact recipient ZIP and delivery
arrangement; [source preflight run 51344108908](https://github.com/thomasmacmullen-dotcom/PyNetLab/actions/runs/51344108908)
verified credential-free retrieval, archive digest, all 248 manifest-listed
members and the 26 pinned recipe files.

The [RC6 gated workflow and operating instructions](WINDOWS_RC6_GATED_BUILD.md)
are prepared, including non-activating example approval/request records.
Seventeen local synthetic tests passed. Actual maintainer-confirmed approval
and hash-bound build authorization were recorded in a separate private
full-history evaluation mirror on 2026-12-23; the RC6 workflow passed its
approval gate and entered the Windows controlled evaluation job. The Windows job passed the signed-out recipient-source verification,
checkout of the frozen application and exact MSVC/SDK/Inno pins, then stopped
at the original RC4 input crosscheck because the historical native companion
omitted `BUILD_WHEELS.json` and `WHEEL_LOCK.txt`. No RC6 installer was built.
The exact original records were recovered from the retained baseline source
candidates. A corrected R2 source package and recipe were prepared privately;
20 local gate tests and the exact original archive/wheel/lock reconciliation
passed. R2 requires exact-package confirmation, version-specific source-only
publication, credential-free verification and a new hash-bound private build
request; the first source release must remain unchanged. The public Windows release remains on
HOLD; existing RC5 remains frozen.

## E4: release gate (HOLD)

Require independently reviewed E1 evidence, a documented manual acceptance
record, resolved E3 notices/source/relinking/rights dispositions, a durable
recipient delivery mechanism, qualified license review of the exact final
candidate, and explicit maintainer approval. A revised candidate must be
hash-bound and revalidated as appropriate. Do not publish a public Windows
binary until all gates are satisfied.
