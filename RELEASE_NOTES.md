# PyNetLab v0.7: Network Services

Stable release prepared December 8, 2026. The v0.6 tag remains the frozen CCSC Central Plains 2027 research baseline.

## Highlights
- DHCP server/client, DORA, pools, exclusions, MAC reservations, runtime leases and routed relay.
- DNS A, CNAME and PTR records, routed UDP queries/replies, positive TTL caching and hostname diagnostics.
- Graphical service editors, helper configuration, runtime lease/cache/relay tables.
- Five topology views, eleven playback filters, 34 classroom labs, project format 7.

## Validation
Both RC1 GitHub Actions workflows completed successfully; RC1 contains 126 automated test methods. The maintainer accepted the release candidate. Stable metadata changes do not introduce protocol changes.

## Known limitations
All traffic is modeled. DHCP lease duration is metadata; renew repeats DORA; one helper per interface; no relay chaining or Option 82. DNS is local authoritative simulation with positive cache; no external recursion, TCP fallback or DNSSEC. Runtime leases and cache are not saved. UDP probes do not check application listeners. Formal software license selection remains pending.
