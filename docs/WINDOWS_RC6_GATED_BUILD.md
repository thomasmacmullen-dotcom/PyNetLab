# RC6 Windows controlled evaluation: gated workflow (prepared, not activated)

**Status: HOLD.** No approval, real build request, RC6 installer, release, or
tag exists. Stage E3D remains subject to qualified review. The source-only
v1.0 release and unchanged RC5 remain independent. This workflow does not
certify compliance, authenticate legal advice, or grant public release rights.

## Why this workflow is gated

The public PyNetLab repository is not a suitable place to upload an unsigned
evaluation binary intended only for the maintainer. This recipe is committed
for review on the existing controlled evaluation branch. The actual future
build must run in a separate **private** evaluation repository with restricted
access, mirroring this branch and its full history (including pinned source
commit `eec60b5df6b9e32b2a8880d6cccc90302dec9437`). A private repository is
not being created or configured at this stage. The workflow rejects the
original public repo even if its visibility is later changed. No installer
upload occurs on the public repository.

No workflow is triggered by preparing the YAML or editing the example
records. Later, only a deliberate commit of `packaging/rc6/BUILD_REQUEST.json`
to the designated branch in the private repository (or manual dispatch on
that branch, if enabled) triggers it. GitHub's Run workflow control normally
requires the workflow on the default branch; the explicit request commit
avoids needing to change the public main branch. See
[GitHub's workflow-dispatch instructions](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow).
Do not add either actual record until its prerequisites have been fulfilled.

## A. Prepare and review exact recipient materials (no installer)

1. Preserve the [E3C inner source ZIP](https://github.com/thomasmacmullen-dotcom/PyNetLab/actions/runs/51225992736/artifacts/17616784668)
   with SHA-256 `f2133d6b06fe77cf895e3ca908d6814606e6f9fa136b243bef23015a3d7d487d`.
   Extract it from the outer Actions download. The original artifact expires
   January 21, 2027 (Eastern). This archive is evidence, not final recipient
   distribution approval. The workflow uses its exact native source and
   provenance materials; it does not depend on the old Actions artifacts.
2. Work with a qualified reviewer on the [E3D review package](WINDOWS_RC5_STAGE_E3D_REVIEW_PACKET.md).
   Resolve applicability, rights, corresponding source, complete notices
   (including historical Unicode material), ownership, and delivery. Do not use
   the draft notice text as if approved. Preserve the reviewer-approved
   exact files. Provide any additional required sources in a separate
   directory, not inside the installation payload.
3. Agree a stable, version-specific, signed-out HTTPS ZIP URL and maintenance
   policy for the approved recipient source. The eventual ZIP, reviewed
   notice presentation and URL must agree. It is possible to assemble
   the review material locally before uploading anything. Make the final
   source archive available at that URL only after source distribution is
   approved; do not replace it with an expiring Actions artifact.
4. Prepare a directory named `delivery` (not committed to the public
   repository) with these reviewed files:
   - `INSTALLER_RC6_EVALUATION.txt`: setup-visible approved notice and
     instructions for the controlled evaluation; include the approved source URL.
   - `THIRD_PARTY_NOTICES.md`: installed prominent third-party notice index,
     including Qt/LGPL, RemObjects Pascal Script and its upstream URL.
   - `SOURCE_DELIVERY.txt`: durable source access, rebuild/replacement and
     maintenance instructions including the same approved source URL.
   - `dependency-notices/`: reviewed, exact license and notice texts.
     Include the byte-exact original `Python-LICENSE.txt`,
     `Inno-Setup-6.7.1-LICENSE.txt`, `GPL-3.0-only.txt`,
     `LGPL-3.0-only.txt` and `RemObjects-Pascal-Script-LICENSE.md` from
     the E3D pinned record. The gate enforces these five specific hashes;
     this is not a determination that other notices are optional. Include
     all other applicable reviewer-approved texts as plain notice documents,
     not binaries or nested archives. Original review evidence remains
     in the baseline archive.
5. Prepare a recipient README explaining the exact reviewed source, toolchain,
   replacement and rebuild instructions. Include all extra corresponding
   inputs and notices that the reviewer identifies in `additional-source/`. Include the original
   `BUILD_WHEELS.json` and `WHEEL_LOCK.txt` copied byte-for-byte from the
   retained RC3/RC4 source candidate, which the original D2 native companion
   omitted. The gate independently pins and stages both records for the
   existing RC4 archive/wheel/lock reconciliation. Do not regenerate them.
   Original application code and upstream archives are contained in the
   E3C baseline embedded in the new source ZIP.
6. From a byte-preserving checkout of this reviewed recipe, create the exact
   ZIP for review (replace the example paths and URL with the actual approved
   material and planned durable URL). The command only assembles source files,
   it never invokes a compiler or produces an installer:

   ```bash
   python scripts/prepare_rc6_build.py assemble-review-zip \
     --baseline PyNetLab-RC5-E3C-Recipient-Source-Candidate.zip \
     --delivery delivery --readme RECIPIENT_README.md \
     --additional-source additional-source \
     --url https://YOUR-APPROVED-HOST/path/PyNetLab-RC6-Recipient-Source.zip \
     --output PyNetLab-RC6-Recipient-Source.zip
   ```

   `--additional-source` is required for the pinned original wheel records. The ZIP includes the E3C baseline, exact notice files,
   reviewed RC6 workflow and build recipe, README, additional inputs and
   SHA-256 manifest covering every member. Assembly checks for safe paths,
   case collisions, required texts, all member hashes and recipe equality.
   It does not generate any approval. Any change to a reviewed input,
   URL or recipe requires a new source ZIP, digest and review disposition.
   Store backup copies and preserve the reviewed digest.
7. Have the qualified reviewer confirm the **specific** ZIP hash and exact
   notice/recipient delivery plans, not merely a previous draft. Resolve all
   dispositions and conditions before moving to B.

## B. Record approval, then separately activate the workflow

Only after review and source access are approved:

- Create the separate private evaluation mirror with restricted access
  and full history. Keep its evaluation branch named
  `windows-rc5-controlled-evaluation`; do not change the public repository.
- Copy `packaging/rc6/APPROVAL.example.json` to `APPROVAL.json` **only in
  the private mirror**. Complete the actual reviewer, capacity, reference,
  review date, retention policy, exact repo, URL and recipient-source ZIP
  hash. Every disposition must be truly resolved and referenced. Set
  `status` to `approved_for_controlled_evaluation`; set every disposition
  status to `approved` only when supported by the reviewed record. Preserve
  `public_redistribution: HOLD`. Keep any confidential advice in protected
  records; use a reference to it rather than publishing the advice.
- Confirm the reviewed source ZIP can be retrieved without credentials
  from its approved durable URL and the hash is correct. The Windows job
  will repeat this independently and compare the reviewed recipe against
  the checkout.
- When the maintainer explicitly authorizes **the private controlled build**,
  copy `BUILD_REQUEST.example.json` to `BUILD_REQUEST.json` in the same
  private mirror. Fill in the actual maintainer/date, the SHA-256 of the
  exact approval JSON bytes and authorization
  `AUTHORIZE_RC6_CONTROLLED_EVALUATION_ONLY`. Commit and push this file to
  the evaluation branch. That specific request is the future build trigger.
  Do not treat a template, test success, or source upload as authorization.

The gate rejects missing records, non-private evaluation destinations,
the public/original repository, a different branch, outdated/wrong input
hashes, incomplete review dispositions, unapproved source URLs and a
request not bound to the exact approval bytes. It verifies a real review
record's structure and bindings, not the truth of legal advice; a maintainer
must retain the actual review. Do not bypass the gate by manually compiling
the Inno recipe or editing the build logic.

## C. Future build and acceptance

When authorized, the workflow will:

1. Test the gate without building, verify the approval, and re-check it on
   Windows before downloading reviewed materials.
2. Verify the signed-out recipient source ZIP and every member, compare all
   26 recipe files to the checkout, and recover the three controlled native
   source inputs from the exact E3C baseline.
3. Verify the existing compiler/runtime pins: CPython 3.11.9, MSVC
   14.44.35207, SDK 10.0.26100.0, Inno Setup 6.7.1 compiler hash and exact
   locked dependency wheels. Fail rather than silently accept runner drift.
4. Rebuild the original unmodified Qt/PySide/Shiboken and pinned PyNetLab
   application through the D1 recipe, run original source tests, and audit
   native DLLs, embedded modules, and the actual application manifest.
5. Stage only the approved notice bytes, source-delivery instructions and
   the unchanged application/docs plus build evidence, with no distributed
   Microsoft runtime or E1/E3C test modifications. Use the RC6 AppId,
   independent install/Start Menu directory, version resource 1.0.0.6
   and distinct output filename. Reconcile file differences with RC5.
6. Compile the unsigned evaluation installer, verify installed files and
   loaded-module hashes, run both native and offscreen 76-lab smokes, and
   verify uninstall, shortcut removal and preservation of a project file
   outside the installation directory.
7. Retain installer/checksum and build evidence only on the approved private
   repository, with no release API permissions or automatic publication.

The new workflow has not been run on Windows. The local tests are synthetic
gate and source ZIP validation only. If the runner/toolchain has changed,
the build will fail closed and require review of the new inputs rather
than automatically relaxing a pin. Success does not replace RC6-specific
manual desktop/Windows 10/11 clean-VM testing, prerequisite scenarios,
E1/E3C replacement/reconstruction acceptance, review of each manifest
delta, final source/notice/hash reconciliation or separate E4 publication
authorization. A retained private Actions artifact is only the controlled
evaluation binary, not durable public source delivery.
