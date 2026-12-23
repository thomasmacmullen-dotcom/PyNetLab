# Stage E3D review closeout and RC6 package preparation

**Recorded 2026-12-23 (Eastern).** Maintainer-reported institutional review
complete; engineering review-form recipient ZIP assembled; exact new
package confirmation, signed-out source retrieval and explicit controlled build
authorization remain pending. Source-only prerelease published; GitHub asset
digests match our local copies. Public Windows binary redistribution HOLD.

## Reported institutional disposition

The maintainer reports that IU does not claim ownership of PyNetLab, that
the original MIT-licensed source and Windows installer may be distributed
subject to applicable third-party terms, and that IU reviewed the Stage
E3D licensing documentation, third-party notices and corresponding source
package with no additional required corrections or conditions.

This is a report by the maintainer, not an independent legal opinion or
a verified institutional sign-off. Reviewer identity and any written
correspondence belong in the maintainer's private records, not the public
repository. Neither the review date nor the reviewer's capacity/reference
has been independently confirmed. The exact **new** RC6 ZIP hash and
delivery layout below did not exist at the time of the previously reported
review; do not claim it was specifically approved.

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
The repository is public; credential-free retrieval and byte-level readback
could not be verified in this session. No installer or real approval/request
file was created.

## Exact remaining activation steps

1. Retain the written IU determination privately and fill in the actual
   reviewer role/capacity, review date and correspondence reference. Confirm
   the exact new ZIP hash and final notice/recipient-source arrangement with
   the reviewer or documented disposition. Do not represent a report about
   E3D as specific review of bytes produced later.
2. The **source-only** asset and matching SHA-256 have been published at the
   selected version-specific location; the platform's asset digests match.
   Confirm the exact package, and verify download/byte digest while signed out.
   Preserve redundant backups and maintain availability under the agreed
   source-access policy. If the package changes, use a new hash and
   version-specific source asset; do not silently overwrite reviewed bytes.
3. Set up the restricted private evaluation repository and supply actual
   approved `APPROVAL.json` there using the documented gate schema.
   Preserve public redistribution HOLD.
4. Separately authorize the controlled RC6 build by committing
   `BUILD_REQUEST.json` bound to that approval record, following the
   [RC6 workflow instructions](WINDOWS_RC6_GATED_BUILD.md).
5. Build, verify and manually test the exact RC6 candidate, including
   replacement/reconstruction validation as specified by E3D, and obtain
   separate explicit E4 public Windows release authorization.

The public source-only v1.0 release and frozen RC5 remain unchanged.
