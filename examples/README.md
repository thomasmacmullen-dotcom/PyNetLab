# Example topologies

Open JSON files using File > Open. Run ping from PC 1 to PC 2 (192.168.1.11 for 01, 02, 09; otherwise 192.168.2.10). Use tracert on routed examples. 07, 08 and 09 intentionally fail; use ping <IP> -i 4 on 08 to observe a short routing loop. 06 demonstrates a /32 winning over a /24 and /16 despite its metric. 10 is a small two-LAN campus illustration. These files are isolated simulations, not real networks.

## VLAN labs (0.6)

11 and 12: access VLAN isolation and broadcast containment. 13: VLAN 10 and 20 both cross the trunk. 14: VLAN 10 is native (untagged), VLAN 20 tagged. 15: Switch 2 excludes VLAN 10 from its trunk; PC 1 to PC 2 fails, PC 3 to PC 4 works. All use 192.168.1.10–13. Restore VLAN 10 with `switchport port24 trunk allowed vlan 10,20` on Switch 2.

16: router-on-a-stick, PC 1 192.168.10.10 to PC 2 192.168.20.10 should succeed, TTL 127. 16b: VLAN 20 router subinterface incorrectly native; repair with `subinterface eth0 20 192.168.20.1 255.255.255.0`. 16c: PC 1 to PC 2 (192.168.30.10) crosses two routers, TTL 126. PC 3 is in VLAN 20.

17: triangle, Switch 1 root, redundant Switch 2–3 link blocked. 18: Switch 3 root due to lower priority. 19: Switch 1–2 link initially disabled; alternate link forwards. 20: segmented campus with three redundant switches, two VLANs, trunks and router-on-a-stick. PC 1 to PC 2 succeeds in all four labs.
