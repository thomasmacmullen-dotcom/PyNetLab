# PyNetLab 1.0 release validation

RC1 was accepted by the maintainer on December 20, 2026, after the 372-test
CI suite passed on the RC1 commit (4fb2cfa8c191d32d0f8b5c65adaf713f9a72fa65).
The maintainer separately authorized source-only stable publication. This record
does not certify classroom pilot, assistive-technology or binary redistribution
review. The checklist remains reusable for future changes.

## Technical and instructional acceptance

- [ ] Confirm all source and native build jobs pass on the RC commit.
- [ ] Check the reported version (1.0.0 for stable), About and LICENSE.
- [ ] Extract the correct platform archive; verify its SHA-256 checksum.
- [ ] Start from a new directory without an installed Python runtime.
- [ ] Browse all 76 labs; open the student workbook and accessibility guide.
- [ ] Save a bundled lab as a working copy; reopen and verify its settings.
- [ ] Check undo/redo, dirty project prompt and unsaved recovery.
- [ ] Test lab 02 IPv4 ping and ARP, lab 46 DHCP/DNS/UDP/TCP, lab 67 Dijkstra,
      and lab 68 IPv6 Neighbor Discovery.
- [ ] Check lab 74's activity objectives, repair and report export.
- [ ] Inspect a packet field, export a filtered CSV and use subnet calculator.
- [ ] Select and connect devices and toggle links with keyboard dialogs.
- [ ] Verify representative older project formats open without overwriting
      their originals; format 11 remains the current format.

## Stable source release

- [x] Maintainer reports all RC1 acceptance tests passed.
- [ ] Confirm copyright authority to license original materials and review
      separately licensed contributions/assets, if any.
- [x] Maintainer selected MIT; stable citation, docs and release notes prepared.
- [ ] Set stable version, rerun tests, merge development branch and tag
      the stable commit only after approval.
- [ ] Preserve v0.9 and the frozen v0.6 research baseline.

## Additional stable binary distribution review

- [ ] Review the actual manifest and notices for all target systems.
- [ ] Verify dependency license texts, exact corresponding source and
      delivery/access method, and any replacement/relinking requirements.
- [ ] Review applicable OS/compiler runtime licensing and binary signing policy.
- [ ] Record reviewer, conclusion, outstanding requirements and approved
      distribution channels. Do not assume source MIT licensing clears binaries.
- [ ] Test representative student machines and accessibility alternatives.

The source-only stable release and public native-binary publication may be
approved separately. Signing/notarization, formal classroom pilot and full
assistive-technology testing have not been performed by the automated suite.
