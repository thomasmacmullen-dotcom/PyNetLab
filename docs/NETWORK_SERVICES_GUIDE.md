# Network Services Teaching Guide (v0.7 Beta 1)

## Learning goals
Trace DHCP DORA; distinguish broadcasts from relayed UDP; configure pools, exclusions and reservations; explain DNS A/CNAME/PTR, TTL and caching; diagnose addressing, routing and name resolution separately.

## Suggested 75-minute lab
1. (10 min) Open 21_dhcp_basics.json. Select Services view. On PC 1 run ipconfig /renew and inspect the DHCP playback filter.
2. (10 min) Open 23_dhcp_pool_exhaustion.json. Renew PC 1 then PC 2; inspect Teaching > Network service status. Release PC 1 and renew PC 2.
3. (15 min) Open 28_dhcp_campus.json. Inspect helper settings on Router 1 and renew both PCs. Inspect giaddr and UDP 67→67 in playback. Remove a helper, release and renew, then restore the helper.
4. (15 min) Open 30_dns_aliases.json. Ping www.campus.test twice; observe cache hit. Inspect DNS cache status; flush with ipconfig /flushdns. Compare nslookup, which bypasses cache.
5. (15 min) Open 31_dns_troubleshooting.json. Demonstrate IP ping succeeds while name lookup fails. Repair DNS server address; verify and explain.
6. (10 min) Open 32_campus_network_services.json. Renew clients, resolve hostnames, ping and export trace.

## Evidence and assessment
Collect a saved topology, exported trace showing relevant protocol fields, and a short explanation of a failure and repair. Grade reasoning, correctness and evidence, not just successful ping. Suggested rubric: configuration 30%, protocol explanation 30%, troubleshooting 30%, evidence 10%.

## Limits
All messages are modeled, not real traffic. DHCP leases do not expire automatically; renew repeats DORA. DNS is local authoritative simulation with positive TTL cache, no recursive external resolution. Runtime state is not saved. Service status is a refreshable snapshot, not live monitoring.
