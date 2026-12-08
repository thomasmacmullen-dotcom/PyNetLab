# PyNetLab v0.7 RC1

Release candidate for network services. Stable v0.6 remains unchanged and is the research baseline.

## Highlights
DHCP client/server, pools, exclusions, MAC reservations, runtime leases, DORA and relay; DNS A/CNAME/PTR, positive TTL cache, hostname ping/traceroute; graphical configuration and service status; five topology modes and eleven filters; 34 labs; format 7 compatibility.

## Validation
Beta 1 push and pull request workflows completed successfully. RC1 adds three GUI test methods (126 total expected) and more faithful migration fixtures. RC1 CI and manual acceptance must be confirmed before publication. Beta 1 manual MAC reservation check was not marked complete; RC1 includes a targeted automated reservation/exclusion test.

## Known limits
Modeled traffic only; DHCP duration metadata, one helper per interface, no relay chaining, simplified renew; local DNS only, no TCP fallback or recursion. Runtime state is not persisted. Formal license decision remains pending.

## Release gate
Confirm CI, complete manual MAC reservation and integrated campus checks, verify docs and tag stable v0.7 only after acceptance.
