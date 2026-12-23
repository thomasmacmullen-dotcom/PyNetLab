# Stage E3D: engineering review packet and proposed RC6 disposition

**2026-12-23 | Engineering screening complete; institutional review reported complete by maintainer; exact RC6 package confirmation pending; E4 HOLD.**

See the [E3D closeout and RC6 package preparation](WINDOWS_RC5_STAGE_E3D_CLOSEOUT.md) for the maintainer-reported review disposition, exact prepared ZIP checksum and planned source-only delivery. The new package has not been published or independently approved. Historical review requirements below remain the engineering basis.

This document is not a legal opinion, a distribution authorization or a new
installer. RC5 remains frozen at SHA-256
`083d3a1b599030390c56abc4fb9532ce44c4cfffb9a8421006cfc0cb3ec54521`
(D2 run [51110131959](https://github.com/thomasmacmullen-dotcom/PyNetLab/actions/runs/51110131959),
application source commit `eec60b5df6b9e32b2a8880d6cccc90302dec9437`).
The MIT source-only release is unaffected.

## Evidence presented to the reviewer

- D2: 141 application files, 26 native files (17 Qt/binding and nine CPython),
  227 installed payload paths, 159 PYZ entries, 155 base library entries,
  nine CArchive script/module entries. No redistributed MSVC runtime.
- E1: 17 external files replaced, 124 unchanged; 19 native modules observed.
  Four 76-lab smoke reports passed. Not all replacement plugins were observed.
- E2: maintainer reported desktop, clean Windows 10 and clean Windows 11
  acceptance passed. Exact OS builds, actual runtime versions and raw records
  unavailable; these are not independently verified manual results.
- E3A/B: 30 original notice candidate records, 65 Qt descriptor entries,
  55 unique referenced files, 22 recovered omitted files, 190 expanded Qt
  notice members; eight pinned external source archives.
- E3C: [successful run 51225992736](https://github.com/thomasmacmullen-dotcom/PyNetLab/actions/runs/51225992736),
  437 regression and 380 pinned application source tests passed; both actual
  modified binding support markers executed in native/offscreen smoke tests.
  Compatible modified refreeze demonstrated; not byte-identical rebuilding or
  a conclusion of legal compliance.

Consult the [E3 dossier](WINDOWS_RC5_STAGE_E3_LICENSE_REVIEW.md),
[E3C recipe](WINDOWS_RC5_STAGE_E3C_RECIPIENT.md), and
[original E2 checklist](WINDOWS_RC5_STAGE_E2_TEST_RECORD.md).
The exact E3C [recipient source artifact](https://github.com/thomasmacmullen-dotcom/PyNetLab/actions/runs/51225992736/artifacts/17616784668)
has outer digest `8eab00a7ccc53bcb7912c62c6b08c25952318a4f7ddcb64836b4fd7ae7e4ddce`
and inner digest `f2133d6b06fe77cf895e3ca908d6814606e6f9fa136b243bef23015a3d7d487d`.
The [E3C evidence artifact](https://github.com/thomasmacmullen-dotcom/PyNetLab/actions/runs/51225992736/artifacts/17620321514)
has outer digest `5688983f4d35f49eaf81ef6d96ab9deebe7cf84bff798fee2e8219390749d3fd`.
Both expire January 21, 2027 (Eastern). Preserve exact copies now.

## Specific notice corrections proposed

The [supplement matrix](license-evidence/rc5-e3d-review-notice-matrix.json)
binds every selected member to the exact E3C source archive and member
digest, including original installed notice hashes. Use
`scripts/prepare_rc5_e3d_review.py` to recreate the review texts from the verified
inner source ZIP and the D2 original Python-LICENSE.txt from the
D1 evidence directory in the D2 evidence. It verifies all package member
hashes, extracts selected notices and byte-exact leading copyright headers,
and retains the expanded Qt notice ZIP. Local execution verified all 22
manifest-listed members plus the manifest (23 ZIP entries), 26 source
records and 17 retained review files, including the unchanged expanded Qt
ZIP. All 17 output hashes were reconciled and both deliberately invalid
input digests were rejected without generating output.

Example (extract the inner source ZIP from the E3C Actions download first):

```bash
python scripts/prepare_rc5_e3d_review.py \
  --source PyNetLab-RC5-E3C-Recipient-Source-Candidate.zip \
  --python-notice rc5-d1-evidence/dependency-notice-candidates/Python-LICENSE.txt \
  --output rc5-e3d-review
```

Use a new output directory; compare the generated JSON to the committed
matrix with SHA-256 `10d7a129f2853fb0e8afcfccd525742c3f706b9c20a84a545cae77a107cbe947`.
No draft is final installer content.

| Area | Engineering finding | Required reviewer disposition |
|---|---|---|
| Qt/PySide/Shiboken 6.8.3 | Original 22 omitted referenced files recovered; 15 descriptors have positive build activity evidence, but activity is not proof of incorporation. E1/E3C demonstrate modification/replacement and embedded rebuild. | Determine per-component terms and LGPL combined-work route; identify actual compiled/generated/static/linked inputs; verify notice/source completeness and rights to modify/debug. Review all 65 descriptors, not just positive log hits. |
| CPython 3.11.9 | Nine native binaries and screened embedded sources; original Python notice includes bzip2 but text screen does not find zlib, libmpdec, XZ/liblzma, Unicode, Keccak, BLAKE2 or dtoa tokens. Missing names are a triage signal, not a legal conclusion. | Preserve installed license and exact source license; review zlib, bzip2, libmpdec, liblzma, SHA3, BLAKE2, dtoa and any other source-file terms. |
| CPython compiled inputs | PCbuild project/source anchors identify libmpdec in _decimal, liblzma in _lzma, and zlib/SHA3/BLAKE2 in pythoncore source configuration. No standalone DLL is needed for incorporation. | Trace exact build configuration and artifact correspondence. Determine applicable rights and full notice set, including external archive versions and source headers. |
| Unicode | CPython generator specifies UCD 14.0.0 and legacy 3.2.0; generated data is in the pinned source. | Locate and verify exact historical data/terms, their provenance and applicable notice(s); do not substitute current copyright terms without confirmation. |
| PyInstaller 6.16.0 | Screened bootloader PE sections match the pinned wheel (not full binary/source identity); loader/helper source screen includes GPL-exception and Apache candidates. Bootloader contains its own zlib source license. | Approve exception applicability, per-file terms/notices, source correspondence and distribution of any modifications. |
| Inno Setup 6.7.1 / RemObjects Pascal Script | RC5 installer contains a Pascal Script prerequisite check and uses LZMA2 compression. Inno source and pinned Pascal Script snapshot contain separate license texts; Pascal Script requires visible acknowledgment and where found. | Verify installer/uninstaller engine rights, component provenance, compression and other third-party notices/source, and any tool-use/commercial eligibility conditions. Add approved visible Pascal Script credit, preserve Inno notice. |
| Microsoft toolchain | D2 pins v14.44.35207 x64 toolchain/runtime floor; no MSVC binaries in payload. | Confirm actual compiler/SDK terms and external runtime prerequisite policy; no assumption of Microsoft redistribution permission. |
| PyNetLab and teaching assets | MIT application source, 76 labs and packaged resources. | Verify ownership/license provenance and attribution for actual shipped assets and labs; identify third-party files in frozen payload separately from build-only dependencies. |

Conservative retention: all previously collected texts and references remain
review inputs, including descriptors with no build-log match. Do not assert
they are all shipped, or omit a component just because it has no standalone
DLL or a matching log line. Review all 30 original notice records; include
applicable extra component-specific terms and required notices without rewriting
copyright text. Cross-check the final installed copies byte-for-byte.

## Proposed recipient-facing notice and candidate

See [draft notice structure](../packaging/RC6_NOTICE_DRAFT.md).
Before building, obtain a qualified review of the **exact** final intended
notice set and source package. Record reviewer, review date, each component's
disposition, reviewed artifact SHA-256, rationale, open issues, and any
conditions. An unanswered or unresolved entry stays HOLD.

Proposed candidate is RC6, a new isolated controlled evaluation installer
with version resource 1.0.0.6, new AppId, separately named output file,
application folder, start-menu group, shortcut and uninstall record. Do not
alter RC5. Keep application feature source and controlled toolchain/dependency
pins unchanged unless an approved compliance correction requires change.
Do not ship E1/E3C test modifications or marker payloads. Keep Microsoft x64
runtime externally acquired. Integrate the reviewed notices into setup
and installed documentation, prominently identify Qt/PySide/Shiboken and
Pascal Script, retain license texts, and provide exact recipient-source
instructions and stable version-specific delivery URLs. Do not build with
placeholder legal or source-delivery text.

## RC6 workflow preparation (not activated)

The [gated RC6 build workflow](WINDOWS_RC6_GATED_BUILD.md) is prepared on the
controlled evaluation branch. It requires a separate private mirror, actual
qualified-review record, hash-bound approved recipient source and notice
materials, and a separate exact maintainer build request. Seventeen local
synthetic gate and source-package tests passed. No real approval record,
build request, private mirror, Windows execution, installer or release was
created. All review and public release HOLD gates remain unchanged.

## New candidate acceptance

After review disposition, run a new isolated controlled workflow: restore and
verify all exact inputs; build a hash-manifested source companion and RC6
installer; reconcile every installed file, external/embedded dependency,
notice text and actual source/rebuild material against the approved inventory.
Compare application/native/embedded hashes with RC5 and explain every
difference; verify no test marker or bundled runtime. Repeat regression,
source tests, install/uninstall and native/offscreen 76-lab smoke checks;
repeat E1/E3C replacement and reconstruction checks for the exact candidate
and relevant final material. Test missing/outdated/present runtime paths,
repair/reinstall, shortcuts, clean removal and project sentinel preservation.
Manually exercise desktop and clean Windows 10/11 x64 VMs, recording OS
build, actual installed runtime, permissions, installer digest and individual
results. New candidate acceptance is not inherited from RC5.

## Durable source access and authorization

Keep offline redundant copies of all exact artifacts and their checksums.
For any future approved Windows distribution, identify durable
version-specific recipient source assets, including approved notices, build
recipe, required toolchain inputs/instructions and corresponding sources.
Host them alongside the binary or through a qualified-review-approved
mechanism, bind them to the binary and each other by SHA-256, verify
download and integrity as a signed-out recipient, and document who maintains
availability and for how long under applicable terms. GitHub Actions
artifacts expire and do not constitute the proposed durable delivery.
Do not publish a release asset, tag or installer before the final
candidate's legal and engineering gates and explicit maintainer release approval.

## Reviewer record (maintainer report received; exact RC6 approval not yet recorded)

| Gate | Status |
|---|---|
| Engineering source and notice screening | Completed, candidate only |
| Stage E3D notices and source review | Maintainer reports IU reviewed without further conditions; exact newly assembled RC6 ZIP confirmation pending |
| Third-party rights, terms and applicability reviewed | Maintainer reports IU review complete; private written reference and exact new package disposition not verified |
| Durable source delivery approved and verified | Pending |
| RC6 build and acceptance | Not started |
| Explicit public binary release approval | HOLD |

Primary references are version-specific archived source texts in the matrix,
the [Qt LGPL guidance](https://www.qt.io/development/open-source-lgpl-obligations),
[PyInstaller 6.16.0 license](https://pyinstaller.org/en/v6.16.0/license.html),
[CPython 3.11.9 source](https://www.python.org/downloads/release/python-3119/),
[Unicode 14.0.0](https://www.unicode.org/versions/Unicode14.0.0/),
[Inno Setup license](https://github.com/jrsoftware/issrc/blob/is-6_7_1/license.txt),
and [Microsoft runtime guidance](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist).
Qualified review, version-specific component evidence and exact final texts
control over this high-level engineering summary.
