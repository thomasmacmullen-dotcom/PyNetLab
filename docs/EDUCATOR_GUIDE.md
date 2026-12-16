
### Beta 1 graphical configuration and operational monitoring

Select a router or switch and click **Advanced configuration** in the device inspector. All tabs are staged together; select OK to validate and commit, or Cancel to discard. ACL rules are processed in the displayed relative order for each ACL number. Standard ACL rows use action, source and wildcard only; extended ACLs additionally specify protocol, destination and optional conditions such as `eq 443` or `range 1024 2048`. An empty address means any; an empty wildcard with an explicit IPv4 address means a host. Use the dedicated ACL bindings tab to attach rules to interfaces.

Open **Teaching → Security and routing status** for a modeless read-only dashboard. Select a router or switch and run traffic in the console; the dashboard updates automatically while visible. Existing console operations still manage clears, sticky-MAC saving and port recovery. Save the topology to retain policy configuration; learned bindings, translations, sessions and counters remain runtime-only. See the lab catalog for graphical activities using labs 52, 55, 61, 63 and 64.
