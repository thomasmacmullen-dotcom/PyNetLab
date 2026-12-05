# Example topologies

Open JSON files using File > Open. Run ping from PC 1 to PC 2 (192.168.1.11 for 01, 02, 09; otherwise 192.168.2.10). Use tracert on routed examples. 07, 08 and 09 intentionally fail; use ping <IP> -i 4 on 08 to observe a short routing loop. 06 demonstrates a /32 winning over a /24 and /16 despite its metric. 10 is a small two-LAN campus illustration. These files are isolated simulations, not real networks.

## VLAN labs (0.6)

11 and 12: access VLAN isolation and broadcast containment. 13: VLAN 10 and 20 both cross the trunk. 14: VLAN 10 is native (untagged), VLAN 20 tagged. 15: Switch 2 excludes VLAN 10 from its trunk; PC 1 to PC 2 fails, PC 3 to PC 4 works. All use 192.168.1.10–13. Restore VLAN 10 with `switchport port24 trunk allowed vlan 10,20` on Switch 2.
