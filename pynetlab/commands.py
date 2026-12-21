"""Small command interpreter for the simulated workstation console."""
from __future__ import annotations

import shlex
from .networking import NetworkSimulator
from .ipv6 import execute_ipv6, IPV6_HELP
from .transport import configure_transport,port_number
from .tcp import configure_tcp
from .reliable import configure_reliability,configure_flow
from .congestion import configure_congestion
from .acl import acl_number,rule,configure_acls,acl_lines,binding_lines,parse_extended
from .firewall import configure_firewall,clear_firewall,firewall_lines,session_lines
from ipaddress import IPv4Address
from .dns import configure_records,record_lines,hostname,reverse_name
from .dhcp import configure_pools,pool_lines
from .relay import configure_helpers,helper_lines
from .services import HOST_TYPES,UDPDatagram,service_lines,configure_services,configure_client
from .stp import apply_config as apply_stp, show as show_stp
from .subinterfaces import configure_subinterface, remove_subinterface, interface_lines, interface_up
from .vlans import (vlan_lines, port_lines, change_vlan, delete_vlan, assign_port,
                    trunk_lines, set_mode, set_trunk, parse_allowed)


class CommandProcessor:
    def __init__(self, simulator: NetworkSimulator) -> None:
        self.simulator = simulator
        self.interface_context = {}

    def execute(self, device_id: str, command: str) -> tuple[list[str], list[str]]:
        self.simulator.events = []
        try:
            parts = shlex.split(command)
        except ValueError as exc:
            return [f"Command parse error: {exc}"], []
        if not parts:
            return [], []
        verb = parts[0].lower()
        try:
            device = self.simulator.topology.get_device(device_id)
        except KeyError as exc:
            return [str(exc)], []
        ipv6 = execute_ipv6(self.simulator, device, parts)
        if ipv6 is not None:
            return ipv6
        if device.device_type in HOST_TYPES:
            try:
                if parts in (["show","tcp","congestion"],["show","tcp","congestion-history"]):
                    return self.simulator.tcp_congestion_lines(device,parts[-1]=="congestion-history"),[]
                if verb=="tcp" and len(parts)==3 and parts[1] in ("congestion","cwnd","ssthresh","drop-once"):
                    configure_congestion(device,parts[2] if parts[1]=="congestion" else device.tcp_congestion,int(parts[2]) if parts[1]=="cwnd" else device.tcp_initial_cwnd,int(parts[2]) if parts[1]=="ssthresh" else device.tcp_ssthresh,int(parts[2]) if parts[1]=="drop-once" else device.tcp_drop_once)
                    return [f"TCP congestion {device.tcp_congestion}; initial cwnd {device.tcp_initial_cwnd} MSS; ssthresh {device.tcp_ssthresh} MSS; drop-once {device.tcp_drop_once}. Mode and initial windows apply to new connections."],[]
                if parts==["show","tcp","window"]:
                    return self.simulator.tcp_window_lines(device),[]
                if verb=="tcp" and len(parts)==3 and parts[1] in ("window","buffer","auto-read"):
                    if parts[1]=="auto-read" and parts[2] not in ("on","off"): raise ValueError("Use tcp auto-read on|off.")
                    configure_flow(device,int(parts[2]) if parts[1]=="window" else device.tcp_send_window,int(parts[2]) if parts[1]=="buffer" else device.tcp_receive_window,parts[2]=="on" if parts[1]=="auto-read" else device.tcp_auto_read)
                    return [f"TCP send window {device.tcp_send_window or device.tcp_mss}; receive buffer {device.tcp_receive_window}; auto-read {device.tcp_auto_read}. Buffer changes advertised on next ACK or tcp read."],[]
                if verb=="tcp" and len(parts) in (3,4) and parts[1]=="read":
                    result=self.simulator.tcp_read(device_id,int(parts[2]),int(parts[3]) if len(parts)==4 else None)
                    return result.lines,result.trace
                if verb=="tcp" and len(parts)==3 and parts[1]=="resume":
                    result=self.simulator.tcp_resume(device_id,int(parts[2]))
                    return result.lines,result.trace
                if parts==["show","tcp","received"]:
                    return self.simulator.tcp_received_lines(device),[]
                if parts==["show","tcp","statistics"]:
                    return self.simulator.tcp_statistics_lines(device),[]
                if verb=="tcp" and len(parts)==4 and parts[1]=="send":
                    result=self.simulator.tcp_send(device_id,int(parts[2]),parts[3])
                    return result.lines,result.trace
                if verb=="tcp" and len(parts)==3 and parts[1] in ("mss","loss","ack-loss"):
                    value=int(parts[2])
                    configure_reliability(device,value if parts[1]=="mss" else device.tcp_mss,value if parts[1]=="loss" else device.tcp_loss,value if parts[1]=="ack-loss" else device.tcp_ack_loss)
                    return [f"TCP MSS {device.tcp_mss}; data loss interval {device.tcp_loss}; ACK loss interval {device.tcp_ack_loss}."],[]
                if parts==["show","tcp","listeners"]:
                    return self.simulator.tcp_listener_lines(device),[]
                if parts==["show","tcp","connections"]:
                    return self.simulator.tcp_connection_lines(device),[]
                if verb=="tcp" and len(parts)==3 and parts[1] in ("listen","unlisten"):
                    port=port_number(int(parts[2]))
                    listeners=set(device.tcp_listeners)
                    if parts[1]=="listen": listeners.add(port)
                    else: listeners.discard(port)
                    configure_tcp(device,list(listeners))
                    return self.simulator.tcp_listener_lines(device),[]
                if verb=="tcp" and len(parts) in (4,5) and parts[1]=="connect":
                    result=self.simulator.tcp_connect(device_id,parts[2],int(parts[3]),int(parts[4]) if len(parts)==5 else None)
                    return result.lines,result.trace
                if verb=="tcp" and len(parts)==3 and parts[1]=="close":
                    result=self.simulator.tcp_close(device_id,int(parts[2]))
                    return result.lines,result.trace
                if verb=="tcp" and len(parts)==3 and parts[1]=="abort":
                    return self.simulator.tcp_abort(device_id,int(parts[2])),[]
                if parts==["tcp","clear"]:
                    for key,conn in list(self.simulator.tcp_connections.items()):
                        if device_id in (conn.client_id,conn.server_id) and conn.client_state==conn.server_state=="CLOSED": del self.simulator.tcp_connections[key]
                    return ["Closed TCP connection history cleared."],[]
                if parts==["show","udp","listeners"]:
                    return self.simulator.udp_listener_lines(device),[]
                if parts==["show","udp","received"]:
                    return self.simulator.udp_received_lines(device),[]
                if parts==["udp","clear"]:
                    self.simulator.udp_received.pop(device_id,None)
                    return ["UDP inbox cleared."],[]
                if verb=="udp" and len(parts)==3 and parts[1] in ("listen","close","loss"):
                    port=int(parts[2])
                    listeners=list(device.udp_listeners)
                    interval=device.udp_drop_every
                    if parts[1]=="listen": listeners=sorted(set(listeners+[port]))
                    elif parts[1]=="close":
                        port_number(port)
                        listeners=[p for p in listeners if p!=port]
                    else: interval=port
                    configure_transport(device,listeners,interval)
                    if parts[1]=="loss": self.simulator.udp_attempts.pop(device_id,None)
                    return self.simulator.udp_listener_lines(device)+[f"Controlled UDP loss: every {interval}th datagram" if interval else "Controlled UDP loss disabled."],[]
                if verb=="udp" and len(parts) in (5,6) and parts[1]=="send":
                    result=self.simulator.udp_send(device_id,parts[2],int(parts[3]),parts[4],int(parts[5]) if len(parts)==6 else None)
                    return result.lines,result.trace
                if verb=="nslookup" and len(parts) in (2,3):
                    result,_=self.simulator.dns_lookup(device_id,parts[1],server_ip=parts[2] if len(parts)==3 else None,use_cache=False)
                    return result.lines,result.trace
                if parts==["ipconfig","/displaydns"]:
                    return self.simulator.dns_cache_lines(device),[]
                if parts==["ipconfig","/flushdns"]:
                    self.simulator.dns_cache.pop(device_id,None)
                    return ["DNS cache cleared."],[]
                if parts==["show","services"]:
                    return service_lines(device),[]
                if verb=="service" and len(parts)==3 and device.device_type=="server":
                    if parts[1] not in ("dhcp","dns") or parts[2] not in ("enable","disable"):
                        raise ValueError("Use service dhcp|dns enable|disable.")
                    configure_services(device,{**device.services,parts[1]:parts[2]=="enable"})
                    return service_lines(device),[]
                if verb=="dns-server" and len(parts)==2:
                    configure_client(device,device.address_mode,"" if parts[1]=="none" else parts[1])
                    return service_lines(device),[]
                if verb=="udp-probe" and len(parts)==4:
                    result=self.simulator.udp_probe(device_id,parts[1],UDPDatagram(int(parts[2]),int(parts[3]),"UDP probe"))
                    return result.lines,result.trace
                if verb=="ipconfig" and parts[1:] in (["/renew"],["/release"]):
                    result=self.simulator.dhcp_renew(device_id) if parts[1]=="/renew" else self.simulator.dhcp_release(device_id)
                    return result.lines,result.trace
                if verb=="address-mode" and len(parts)==2:
                    if device.address_mode=="dhcp" and parts[1]=="static":
                        self.simulator.dhcp_release(device_id)
                    configure_client(device,parts[1],device.dns_server)
                    return service_lines(device),[]
                if device.device_type=="server":
                    if parts==["show","dns","records"]:
                        return record_lines(device),[]
                    if verb=="dns-record" and len(parts) in (4,5):
                        name,kind,value=parts[1:4]
                        kind=kind.upper()
                        name=reverse_name(name) if kind=="PTR" else hostname(name)
                        record=dict(name=name,type=kind,value=value,ttl=int(parts[4]) if len(parts)==5 else 300)
                        configure_records(device,[r for r in device.dns_records if (r["name"],r["type"])!=(name,kind)]+[record])
                        return record_lines(device),[]
                    if parts[:2]==["no","dns-record"] and len(parts)==4:
                        kind=parts[3].upper()
                        name=reverse_name(parts[2]) if kind=="PTR" else hostname(parts[2])
                        configure_records(device,[r for r in device.dns_records if (r["name"],r["type"])!=(name,kind)])
                        return record_lines(device),[]
                    if parts==["show","dhcp","pools"] or parts==["show","dhcp","reservations"]:
                        return pool_lines(device),[]
                    if parts==["show","dhcp","leases"]:
                        return self.simulator.dhcp_lease_lines(device),[]
                    if verb=="dhcp-pool" and len(parts)==8:
                        name,network,start,end,gateway,dns,duration=parts[1:]
                        pool=dict(name=name,network=network,start=start,end=end,gateway="" if gateway=="none" else gateway,dns="" if dns=="none" else dns,lease_seconds=int(duration))
                        configure_pools(device,[p for p in device.dhcp_pools if p["name"]!=name]+[pool])
                        return pool_lines(device),[]
                    if verb in ("dhcp-reserve","dhcp-exclude") and len(parts)==4:
                        from copy import deepcopy
                        pools=deepcopy(device.dhcp_pools)
                        pool=next((p for p in pools if p["name"]==parts[1]),None)
                        if pool is None: raise ValueError("Pool not found.")
                        if verb=="dhcp-reserve": pool["reservations"][parts[2]]=parts[3]
                        else: pool["exclusions"].append(parts[2:4])
                        configure_pools(device,pools)
                        return pool_lines(device),[]
            except ValueError as exc:
                return [str(exc)],[]
        if device.device_type == "switch" and verb != "reset":
            return self.switch_command(device, parts), []
        if verb in ("ping", "tracert", "traceroute"):
            try:
                if len(parts) == 2:
                    value = 128 if verb == "ping" else 30
                elif len(parts) == 4 and parts[2] == ("-i" if verb == "ping" else "-h"):
                    value = int(parts[3])
                else:
                    raise ValueError("Use ping <IP> [-i TTL] or tracert <IP> [-h max-hops].")
                destination=parts[1]
                dns=None
                try: IPv4Address(destination)
                except ValueError:
                    if device.device_type not in HOST_TYPES: raise ValueError("Hostname diagnostics require a PC or server.")
                    dns,destination=self.simulator.dns_lookup(device_id,destination,"A")
                    if not dns.success: return dns.lines,dns.trace
                result = (self.simulator.ping(device_id,destination,ttl=value) if verb=="ping"
                          else self.simulator.trace_route(device_id,destination,value))
                if dns:
                    self.simulator.events=dns.events+result.events
                    return dns.lines+result.lines,dns.trace+result.trace
                return result.lines,result.trace
            except ValueError as exc:
                return [str(exc)],[]
        if verb == "route" and parts[1:] == ["print"] and device.device_type in HOST_TYPES:
            try:
                ip, net = self.simulator._interface(device)
                return [f"{device.name} routing table",f"{net} on-link via {ip}",
                        f"0.0.0.0/0 via {device.default_gateway}" if device.default_gateway else "No default route."],[]
            except ValueError as exc:
                return [str(exc)],[]
        if device.device_type == "router" and verb != "reset":
            return self.router_command(device, parts), []
        if verb in {"help", "?"}:
            return ["Available commands:", *IPV6_HELP, "  show services", "  tcp listen|unlisten <port>", "  tcp connect <IPv4> <port> [source-port]", "  tcp close|abort <connection-id>", "  show tcp listeners", "  show tcp connections", "  tcp send <connection-id> \"message\"", "  tcp mss <bytes>", "  tcp loss <every-N|0>", "  tcp ack-loss <every-N|0>", "  show tcp received", "  show tcp statistics", "  tcp window <bytes|0>", "  tcp buffer <bytes>", "  tcp auto-read on|off", "  tcp read <id> [bytes]", "  tcp resume <id>", "  show tcp window", "  tcp congestion off|reno", "  tcp cwnd <MSS>", "  tcp ssthresh <MSS>", "  tcp drop-once <attempt|0>", "  show tcp congestion", "  show tcp congestion-history", "  tcp clear", "  udp listen|close <port>", "  udp send <IPv4> <port> \"message\" [source-port]", "  udp loss <every-N|0>", "  show udp listeners", "  show udp received", "  udp clear", "  nslookup <name|IP> [server-IP]", "  ipconfig /displaydns|/flushdns", "  address-mode static|dhcp", "  ipconfig /all|/release|/renew", "  dns-server <IPv4|none>", "  udp-probe <IP> <source-port> <destination-port>", *(["  service dhcp|dns enable|disable","  show dns records","  dns-record <name> <A|CNAME|PTR> <value> [TTL]","  no dns-record <name> <type>","  show dhcp pools|leases|reservations","  dhcp-pool <name> <CIDR> <start> <end> <gateway|none> <dns|none> <seconds>","  dhcp-reserve <pool> <MAC> <IP>","  dhcp-exclude <pool> <start> <end>"] if device.device_type=="server" else []), "  ping <IPv4 address or hostname> [-i TTL]", "  tracert <IPv4 address or hostname> [-h max-hops]", "  route print", "  ipconfig", "  arp -a", "  arp -d", "  arp demo-claim <claimed-IP> <recipient-IP>", "  reset", "  help"], []
        if verb == "reset" and len(parts) == 1:
            self.simulator.reset()
            return ["Simulation tables cleared."], []
        if verb == "arp" and len(parts)==4 and parts[1]=="demo-claim":
            result=self.simulator.arp_demo_claim(device_id,parts[2],parts[3])
            return result.lines,result.trace
        if verb == "arp" and parts[1:] == ["-d"]:
            self.simulator.arp_cache.pop(device_id, None)
            return ["ARP cache cleared."], []
        if verb == "ipconfig":
            try:
                return self.simulator.ipconfig(device_id), []
            except KeyError as exc:
                return [str(exc)], []
        if verb == "arp" and len(parts) == 2 and parts[1].lower() == "-a":
            try:
                return self.simulator.arp_table(device_id), []
            except KeyError as exc:
                return [str(exc)], []
        return [f"Unknown command or arguments: {command}", "Type 'help' for available commands."], []

    def router_command(self, device, parts):
        cmd = [p.lower() for p in parts]
        sim = self.simulator
        if cmd in (["help"], ["?"]):
            return [*IPV6_HELP, "ospf enable <router-id>","ospf disable","ospf interface <interface> cost <1-65535>","ospf interface <interface> remove","ospf passive <interface> on|off","show ip ospf [neighbor|database|route|spf]","nat static <inside-interface> <outside-interface> <private-IP> <alias-IP>","nat dynamic <inside-interface> <outside-interface> <alias-IP> [alias-IP ...]","nat pat <inside-interface> <outside-interface> <alias-IP>","nat disable","show ip nat translations","clear ip nat translations","firewall inside <interface>","no firewall inside <interface>","firewall enable|disable","firewall policy <100-199>|none","show firewall","show firewall sessions","clear firewall sessions","clear firewall counters","access-list <1-99> permit|deny any|host <IP>|<IP> <wildcard>","access-list <100-199> permit|deny ip|icmp|tcp|udp <source> [port-op] <destination> [port-op]","no access-list <number>","ip access-group <number> in|out [interface]","no ip access-group <number> in|out [interface]","show access-lists","show ip interface","clear access-list counters","show dhcp relay","ip helper-address <interface> <server-IP>","no ip helper-address <interface>", "show ip route", "show ip interface brief", "show interfaces", "show arp",
                    "show running-config", "ip route <CIDR> <next-hop> <interface> [metric]",
                    "no ip route <CIDR> <next-hop> <interface>", "ping <IPv4 address or hostname> [-i TTL]", "tracert <IPv4 address or hostname> [-h max-hops]", "reset",
                    "interface <parent.VLAN>", "encapsulation dot1q <id> [native]", "ip address <IP> <mask>", "exit",
                    "subinterface <parent> <VLAN> <IP> <mask> [native]", "no interface <parent.VLAN>"]
        from .nat import configure_nat,nat_lines,clear_nat
        from .ospf import command as ospf_command, config_lines as ospf_config_lines
        if cmd[0]=="ospf" or cmd[:3]==["show","ip","ospf"]:
            try: return ospf_command(sim,device,cmd)
            except ValueError as exc: return [f"OSPF configuration error: {exc}"]
        if cmd==["show","ip","nat","translations"] or cmd==["show","ip","nat"]: return nat_lines(sim,device)
        if cmd==["clear","ip","nat","translations"]:
            clear_nat(sim,device)
            return ["NAT translations cleared."]
        if cmd==["show","firewall"]: return firewall_lines(sim,device)
        if cmd==["show","firewall","sessions"]: return session_lines(sim,device)
        if cmd==["clear","firewall","sessions"]:
            clear_firewall(sim,device)
            return ["Firewall sessions cleared."]
        if cmd==["clear","firewall","counters"]:
            sim.firewall_stats.pop(device.id,None)
            return ["Firewall counters cleared."]
        if cmd==["show","access-lists"]: return acl_lines(device,sim.acl_hits)
        if cmd==["show","ip","interface"]: return binding_lines(device)
        if cmd==["clear","access-list","counters"]:
            for key in list(sim.acl_hits):
                if key[0]==device.id: del sim.acl_hits[key]
            return ["ACL counters cleared."]
        if cmd == ["show","dhcp","relay"]:
            return helper_lines(device)
        if cmd == ["show", "ip", "route"]:
            return sim.routing_table(device)
        if cmd in (["show", "ip", "interface", "brief"], ["show", "interfaces"]):
            return interface_lines(device)
        if cmd == ["show", "arp"]:
            return [f"{p.name} {ip} {mac}" for p in device.interfaces for ip,mac in sim.router_arp.get(p.id,{}).items()] or ["No ARP entries found."]
        if cmd == ["show", "running-config"]:
            return [device.name, *interface_lines(device), *helper_lines(device), *acl_lines(device), *binding_lines(device), *firewall_lines(sim,device), *ospf_config_lines(device),
                    *[f"ip route {r.destination} {r.next_hop} {device.interface(r.interface_id).name} {r.metric}" for r in device.static_routes]]
        try:
            if cmd[0]=="nat":
                if cmd==["nat","disable"]: configure_nat(device,{})
                else:
                    if len(parts)<5 or cmd[1] not in ("static","dynamic","pat"): raise ValueError("Invalid NAT command.")
                    inside=[p.id for p in device.interfaces if p.name in parts[2].split(",")]
                    outside=next((p.id for p in device.interfaces if p.name==parts[3]),None)
                    if outside is None or len(inside)!=len(parts[2].split(",")): raise ValueError("Unknown NAT interface.")
                    mode=cmd[1]
                    if mode=="static" and len(parts)!=6: raise ValueError("Static NAT requires private and alias IP.")
                    configure_nat(device,{"mode":mode,"inside":inside,"outside":outside,"static":{parts[4]:parts[5]} if mode=="static" else {},"pool":parts[4:] if mode!="static" else []})
                clear_nat(sim,device)
                return nat_lines(sim,device)
            if cmd[0]=="firewall" or cmd[:2]==["no","firewall"]:
                enabled,inside,policy=device.firewall_enabled,list(device.firewall_inside),device.firewall_policy
                if cmd in (["firewall","enable"],["firewall","disable"]):
                    enabled=cmd[1]=="enable"
                elif len(cmd)==3 and cmd[:2]==["firewall","policy"]:
                    policy=None if cmd[2]=="none" else int(cmd[2])
                elif (len(cmd)==3 and cmd[:2]==["firewall","inside"]) or (len(cmd)==4 and cmd[:3]==["no","firewall","inside"]):
                    port=next((p for p in device.interfaces if p.name==parts[-1]),None)
                    if port is None: raise ValueError("Unknown interface.")
                    if cmd[0]=="no": inside=[iid for iid in inside if iid!=port.id]
                    elif port.id not in inside: inside.append(port.id)
                else: raise ValueError("Invalid firewall command.")
                configure_firewall(device,enabled,inside,policy)
                clear_firewall(sim,device)
                return firewall_lines(sim,device)
            if cmd[0]=="access-list":
                if len(parts)<4: raise ValueError("Use access-list <number> permit|deny <source>.")
                num=acl_number(int(parts[1]))
                if num>=100: entry=parse_extended(cmd[2],parts[3:])
                elif cmd[3:]==["any"]: entry=rule(cmd[2])
                elif len(parts)==5 and cmd[3]=="host": entry=rule(cmd[2],parts[4])
                elif len(parts)==5: entry=rule(cmd[2],parts[3],parts[4])
                else: raise ValueError("Use any, host IP or IP wildcard.")
                lists={k:list(v) for k,v in device.access_lists.items()}
                lists.setdefault(num,[]).append(entry)
                configure_acls(device,lists,device.acl_bindings)
                return acl_lines(device,sim.acl_hits)
            if cmd[:2]==["no","access-list"] and len(parts)==3:
                num=acl_number(int(parts[2]))
                if device.firewall_policy==num: raise ValueError("Remove firewall policy reference before deleting ACL.")
                if any(num in v.values() for v in device.acl_bindings.values()): raise ValueError("Detach ACL before deleting it.")
                lists=dict(device.access_lists)
                lists.pop(num,None)
                configure_acls(device,lists,device.acl_bindings)
                for key in list(sim.acl_hits):
                    if key[:2]==(device.id,num): del sim.acl_hits[key]
                return ["ACL removed."]
            if cmd[:2]==["ip","access-group"] or cmd[:3]==["no","ip","access-group"]:
                removing=cmd[0]=="no"
                offset=3 if removing else 2
                if len(parts) not in (offset+2,offset+3): raise ValueError("Use ip access-group <number> in|out [interface].")
                num=acl_number(int(parts[offset]))
                direction=cmd[offset+1]
                if direction not in ("in","out"): raise ValueError("Direction must be in or out.")
                ctx=self.interface_context.get(device.id,{})
                name=parts[offset+2] if len(parts)==offset+3 else ctx.get("name",f"{ctx.get('parent','')}.{ctx.get('vid','')}")
                port=next((p for p in device.interfaces if p.name==name),None)
                if port is None: raise ValueError("Select an existing interface first.")
                bindings={k:dict(v) for k,v in device.acl_bindings.items()}
                dirs=bindings.setdefault(port.id,{})
                if removing:
                    if dirs.get(direction)!=num: raise ValueError("ACL is not attached in this direction.")
                    del dirs[direction]
                    if not dirs: del bindings[port.id]
                else: dirs[direction]=num
                configure_acls(device,device.access_lists,bindings)
                return binding_lines(device)
            if cmd[:2]==["ip","helper-address"] and len(parts)==4 or cmd[:3]==["no","ip","helper-address"] and len(parts)==4:
                removing=cmd[0]=="no"
                name=parts[3] if removing else parts[2]
                port=next((p for p in device.interfaces if p.name==name),None)
                if port is None: raise ValueError("Unknown interface.")
                helpers=dict(device.dhcp_helpers)
                if removing: helpers.pop(port.id,None)
                else: helpers[port.id]=parts[3]
                configure_helpers(device,helpers)
                return helper_lines(device)
            if cmd==["exit"]:
                self.interface_context.pop(device.id,None)
                return ["Exited interface configuration."]
            if cmd[0]=="interface" and len(parts)==2:
                physical=next((p for p in device.interfaces if p.name==parts[1] and not p.parent_id),None)
                if physical:
                    self.interface_context[device.id]={"name":physical.name}
                    return [f"Selected {physical.name}; use ip access-group to configure ACLs."]
                parent,separator,vid=parts[1].rpartition(".")
                if not separator or not any(p.name==parent and not p.parent_id for p in device.interfaces):
                    raise ValueError("Use interface <physical-port.VLAN>.")
                from .vlans import check_vid
                vid=int(vid)
                check_vid(vid)
                existing=next((p for p in device.interfaces if p.name==parts[1] and p.parent_id),None)
                self.interface_context[device.id]={"parent":parent,"vid":vid,"native":existing.native if existing else False}
                return [f"Selected {parts[1]}; configure encapsulation and IPv4 address."]
            if cmd[:2]==["encapsulation","dot1q"] and len(parts) in (3,4):
                ctx=self.interface_context.get(device.id)
                if ctx is None or "vid" not in ctx or int(parts[2])!=ctx["vid"] or (len(parts)==4 and cmd[3]!="native"):
                    raise ValueError("Select a matching subinterface first.")
                ctx["native"]=len(parts)==4
                return ["Encapsulation staged; ip address applies configuration."]
            if cmd[:2]==["ip","address"] and len(parts)==4:
                ctx=self.interface_context.get(device.id)
                if ctx is None or "vid" not in ctx:
                    raise ValueError("Select a subinterface first.")
                configure_subinterface(device,ctx["parent"],ctx["vid"],parts[2],parts[3],ctx["native"])
                sim.reset()
                return ["Subinterface configured; physical parent unnumbered."]
            if cmd[0]=="subinterface" and len(parts) in (5,6):
                if len(parts)==6 and cmd[5]!="native":
                    raise ValueError("Optional argument must be native.")
                configure_subinterface(device,parts[1],int(parts[2]),parts[3],parts[4],len(parts)==6)
                sim.reset()
                return ["Subinterface configured; physical parent unnumbered."]
            if cmd[:2]==["no","interface"] and len(parts)==3:
                remove_subinterface(device,parts[2])
                self.interface_context.pop(device.id,None)
                sim.reset()
                return ["Subinterface removed."]
            if cmd[:2] == ["ip", "route"] and len(parts) in (5,6):
                port = next((p for p in device.interfaces if p.name == parts[4]), None)
                if port is None:
                    raise ValueError("Unknown interface.")
                route = sim.topology.add_static_route(device.id, parts[2], parts[3], port.id, int(parts[5]) if len(parts)==6 else 1)
                sim.reset()
                return [f"Static route added: {route.destination} via {route.next_hop}."]
            if cmd[:3] == ["no", "ip", "route"] and len(parts)==6:
                port = next((p for p in device.interfaces if p.name == parts[5]), None)
                if port is None:
                    raise ValueError("Unknown interface.")
                sim.topology.remove_static_route(device.id, parts[3], parts[4], port.id)
                sim.reset()
                return ["Static route removed."]
        except (ValueError, KeyError) as exc:
            return [f"Route configuration error: {exc}"]
        return ["Unknown router command. Type help."]

    def switch_command(self, device, parts):
        from .port_security import configure_port_security,default_policy,security_lines,state,recover,mac_address
        from .arp_security import command as arp_security_command, security_lines as arp_security_lines
        cmd=[p.lower() for p in parts]
        sim=self.simulator
        if cmd in (["help"],["?"]):
            return ["show arp-security","show ip dhcp snooping binding","dhcp-snooping vlan <id> enable|disable","arp-inspection vlan <id> enable|disable","arp-trust <port> on|off","arp-binding <vlan> <IP> <MAC> <port>","no arp-binding <vlan> <IP>","clear arp-security counters","show port-security","port-security <port> enable|disable","port-security <port> maximum <1-128>","port-security <port> violation protect|restrict|shutdown","port-security <port> sticky on|off","port-security <port> mac <MAC>","no port-security <port> mac <MAC>","port-security <port> save-sticky","port-security <port> recover","port-security <port> clear","show vlan brief","show mac address-table","show interfaces switchport",
                    "show running-config","vlan <id> <name>","no vlan <id>",
                    "switchport <port> access vlan <id>","switchport <port> mode access|trunk",
                    "switchport <port> trunk allowed vlan <list|all>","switchport <port> trunk native vlan <id>",
                    "show interfaces trunk","show spanning-tree [root|detail]",
                    "spanning-tree priority <priority>","spanning-tree <port> cost <cost>",
                    "spanning-tree enable|disable","reset"]
        if cmd and (cmd[0] in ("dhcp-snooping","arp-inspection","arp-trust","arp-binding") or cmd[:2] in (["show","arp-security"],["show","ip"],["no","arp-binding"],["clear","arp-security"])):
            try: return arp_security_command(sim,device,cmd)
            except ValueError as exc: return [f"ARP security error: {exc}"]
        if cmd==["show","port-security"]: return security_lines(sim,device)
        if cmd == ["show","vlan","brief"]:
            return vlan_lines(device)
        if cmd == ["show","mac","address-table"]:
            return sim.mac_table(device.id)
        if cmd == ["show","interfaces","switchport"]:
            return port_lines(device)
        if cmd == ["show","interfaces","trunk"]:
            return trunk_lines(device,sim.topology)
        if cmd[:2]==["show","spanning-tree"] and (len(cmd)==2 or cmd[2:] in (["root"],["detail"])):
            return show_stp(sim.topology,device,sim.spanning_tree(),detail=cmd[2:]==["detail"],root_only=cmd[2:]==["root"])
        if cmd == ["show","running-config"]:
            return [device.name,*vlan_lines(device),*port_lines(device),*trunk_lines(device,sim.topology),*security_lines(sim,device),*arp_security_lines(sim,device),
                    f"spanning-tree {'enable' if device.stp_enabled else 'disable'}",f"spanning-tree priority {device.bridge_priority}",
                    *[f"spanning-tree {device.interface(iid).name} cost {value}" for iid,value in device.stp_costs.items()]]
        try:
            if cmd[0]=="port-security" or cmd[:2]==["no","port-security"]:
                removing=cmd[0]=="no"
                args=cmd[2:] if removing else cmd[1:]
                if len(args)<2: raise ValueError("Select a port and security operation.")
                port=next((p for p in device.interfaces if p.name==args[0]),None)
                if port is None: raise ValueError("Unknown switch port.")
                iid=port.id
                settings={k:{**val,"static":list(val["static"])} for k,val in device.port_security.items()}
                op=args[1]
                if not removing and args[1:]==["enable"]:
                    settings.setdefault(iid,default_policy())
                elif not removing and args[1:]==["disable"]:
                    settings.pop(iid,None)
                else:
                    if iid not in settings: raise ValueError("Enable port security first.")
                    cfg=settings[iid]
                    if not removing and args[1:]==["recover"]: return recover(sim,device,iid)
                    if not removing and args[1:]==["clear"]:
                        sim.port_security_state.pop((device.id,iid),None)
                        return security_lines(sim,device)
                    if not removing and args[1:]==["save-sticky"]:
                        if not cfg["sticky"]: raise ValueError("Enable sticky learning first.")
                        cfg["static"]=sorted(set(cfg["static"])|state(sim,device,iid)["learned"])
                    elif not removing and op=="maximum" and len(args)==3: cfg["maximum"]=int(args[2])
                    elif not removing and op=="violation" and len(args)==3: cfg["mode"]=args[2]
                    elif not removing and op=="sticky" and len(args)==3 and args[2] in ("on","off"): cfg["sticky"]=args[2]=="on"
                    elif op=="mac" and len(args)==3:
                        mac=mac_address(args[2])
                        if removing:
                            if mac not in cfg["static"]: raise ValueError("Static secure MAC not found.")
                            cfg["static"].remove(mac)
                        else: cfg["static"].append(mac)
                    else: raise ValueError("Invalid port security command.")
                configure_port_security(device,settings)
                state(sim,device,iid)
                return security_lines(sim,device)
            if cmd[0]=="spanning-tree":
                enabled,priority,costs=device.stp_enabled,device.bridge_priority,dict(device.stp_costs)
                if len(cmd)==2 and cmd[1] in ("enable","disable"):
                    enabled=cmd[1]=="enable"
                elif len(cmd)==3 and cmd[1]=="priority":
                    priority=int(cmd[2])
                elif len(cmd)==4 and cmd[2]=="cost":
                    port=next((p for p in device.interfaces if p.name==cmd[1]),None)
                    if port is None:
                        raise ValueError("Unknown switch port.")
                    costs[port.id]=int(cmd[3])
                else:
                    raise ValueError("Invalid spanning-tree command.")
                apply_stp(device,enabled,priority,costs)
                sim.reset()
                trace=[]
                sim.spanning_tree(trace)
                return ["STP configuration updated.",*trace]
            if cmd[0]=="vlan" and len(parts)>=3:
                change_vlan(device,int(parts[1])," ".join(parts[2:]))
            elif cmd[:2]==["no","vlan"] and len(parts)==3:
                delete_vlan(device,int(parts[2]))
            elif cmd[0]=="switchport" and len(parts)==5 and cmd[2:4]==["access","vlan"]:
                assign_port(device,cmd[1],int(parts[4]))
            elif cmd[0]=="switchport" and len(parts)==4 and cmd[2]=="mode":
                set_mode(device,cmd[1],cmd[3])
            elif cmd[0]=="switchport" and len(parts)==6 and cmd[2:5]==["trunk","allowed","vlan"]:
                set_trunk(device,cmd[1],allowed=parse_allowed(parts[5]))
            elif cmd[0]=="switchport" and len(parts)==6 and cmd[2:5]==["trunk","native","vlan"]:
                set_trunk(device,cmd[1],native=int(parts[5]))
            else:
                return ["Unknown switch command. Type help."]
            sim.reset()
            return ["VLAN configuration updated; learned tables cleared."]
        except ValueError as exc:
            return [f"VLAN configuration error: {exc}"]

