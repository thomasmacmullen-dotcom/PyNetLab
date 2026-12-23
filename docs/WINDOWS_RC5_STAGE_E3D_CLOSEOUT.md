# Stage E3D review closeout and RC6 package preparation

**Updated 2026-12-23 (Eastern).** Maintainer-reported institutional review and exact RC6 recipient package confirmation received. Credential-free source retrieval verified. The initial private RC6 controlled evaluation passed approval, source and toolchain gates but stopped during input reconciliation. A review-form R2 correction is prepared; public Windows binary redistribution HOLD.

## Reported institutional disposition

The maintainer reports that IU does not claim ownership of PyNetLab, that
the original MIT-licensed source and Windows installer may be distributed
subject to applicable third-party terms, and that IU reviewed the Stage
E3D licensing documentation, third-party notices and corresponding source
package with no additional required corrections or conditions.

This is a report by the maintainer, not an independent legal opinion or
a verified institutional sign-off. Reviewer identity and any written
correspondence belong in the maintainer's private records, not the public
repository. The maintainer reports the review date as 2026-12-22 and confirmed on
2026-12-23 that the exact published RC6 ZIP, notices and GitHub delivery
arrangement are covered with no outstanding conditions. The exact package
confirmation is a maintainer report, not independently authenticated
correspondence or a verified legal determination.

## Recipient ZIP prepared and published (source only)

The maintainer selected a dedicated source-only GitHub release as the
durable host. Published version-specific prerelease: [`windows-rc6-recipient-source`](https://github.com/thomasmacmullen-dotcom/PyNetLab/releases/tag/windows-rc6-recipient-source).
Published recipient asset:

`https://github.com/thomasmacmullen-dotcom/PyNetLab/releases/download/windows-rc6-recipient-source/PyNetLab-RC6-Recipient-Source.zip`

| Item | Verified value |
|---|---|
| File | PyNetLab-RC6-Recipient-Source.zip |
| Size | 110,369,953 bytes |
| SHA-256 | `ced1c821ab8c2f550d680f044c367cb00584a8e21c3ae189a2dd9949d6bf3288` |
| ZIP entries | 249 (248 manifest-listed members plus manifest) |
| Recipe source commit | `d6faa119811d1fe847965e1f1132e65e28610979` |
| Recipe files | 26 exact Git blob bytes verified |
| Delivery files | 217 (includes 3 recipient-facing notice/instruction texts) |
| Baseline E3C SHA-256 | `f2133d6b06fe77cf895e3ca908d6814606e6f9fa136b243bef23015a3d7d487d` |

The source ZIP was assembled using the unchanged gated-build recipe and
read back independently; every member matched the SHA-256 manifest.
Seventeen local gate tests passed again from the exact fetched recipe.
The package contains **no RC6 installer**. The 30 original RC5 notice
candidate records are accounted for: 29 loose files are preserved
byte-exact, and the original upstream notice ZIP remains inside the E3C
baseline. The package also preserves 15 exact E3D supplemental
notice/header records and 169 selected Qt source-license, descriptor and
reference texts (65 descriptor entries, 54 unique descriptor files and
55 referenced files). The complete expanded 190-member archive stays
in the nested baseline. The installed attribution provenance index maps
each preserved byte-exact text to its source path and SHA-256.
These are conservative attributions, not a claim that every upstream
example, optional module or tool is incorporated into PyNetLab.

The source ZIP includes the frozen original application and upstream
source baseline, exact RC6 recipe, final-form proposed setup/installed
notice texts, corresponding-source access instructions, an approved-build
ingredient manifest, the demonstrated E3C recipient reconstruction
instructions, supplemental notice provenance and Unicode source references.
It does not assert that historical CPython UCD 14.0.0 and 3.2.0 release-
specific license texts were independently retrieved; this limitation was
already recorded in E3D and is retained in the preparation evidence.
Version-specific obligations and the sufficient final content are
controlled by the qualified reviewer, not by this engineering inventory.

See [preparation evidence and every ZIP-member hash](license-evidence/rc6-preparation-evidence.json).
A private exact copy, matching checksum and reported-review record have
been retained for the maintainer. On 2026-12-23 the maintainer authorized
source-only publication. The matching ZIP and checksum were published as a
prerelease at the selected tag, targeting `9cdc8dd813769ca500c0257c8af0e7958fa1d757`.
Both GitHub-displayed asset digests exactly matched the local files. See the
[publication receipt](license-evidence/rc6-source-release-receipt.json).
A subsequent [credential-free source preflight](https://github.com/thomasmacmullen-dotcom/PyNetLab/actions/runs/51344108908)
passed on 2026-12-23: the runner retrieved the exact 110,369,953-byte ZIP,
verified its SHA-256, all 248 manifest-listed members, and the 26 checked-out
recipe files. The run did not create an installer. The maintainer confirmed
retention of the exact source ZIP and checksum with redundant backups for
the period required by applicable third-party licensing obligations.

## Controlled RC6 evaluation activation

1. Maintainer-reported review and exact package confirmation: recorded
   privately; external correspondence identifier not supplied.
2. Public source-only delivery: prerelease published, snapshot and matching
   checksum preserved; credential-free byte/manifest/recipe verification passed.
3. A separate private full-history evaluation repository was imported;
   the controlled branch and pinned application source commit were verified.
4. A private approval record and hash-bound explicit maintainer build request
   were committed; the private RC6 approval gate passed. No approval/request
   record or evaluation binary belongs on the public repository.
5. The first build stopped before native compilation because the D2 native
   companion omitted two exact historical wheel comparison records. Both
   originals are retained, and the private R2 preparation has restored and
   tested their byte-exact staging. Do not change or overwrite the R1 source
   release. R2 requires a new exact package confirmation, public source-only
   delivery and credential-free verification, and a new private build request.
6. Remaining: complete the private RC6 build, verify the exact installer,
   perform RC6-specific manual acceptance and applicable reconstruction
   validation, and obtain separate E4 public Windows release authorization.

The public source-only v1.0 release and frozen RC5 remain unchanged.
