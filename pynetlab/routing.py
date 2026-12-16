"""Connected IPv4 forwarding over recorded Ethernet delivery; no real packets."""
from ipaddress import IPv4Address, ip_network
from .models import make_static_route
from .services import HOST_TYPES
from .subinterfaces import interface_up
from .acl import acl_check,packet_fields
from .firewall import firewall_decide
from .nat import aliases,outbound,inbound,logical_reply

class ConnectedRouting:
    def ospf_area(self, trace=None):
        from .ospf import Area,calculate,signature
        from .networking import SimulationEvent
        if self._ospf_state is None and not any(d.ospf for d in self.topology.devices):
            return Area()
        key=signature(self)
        if key!=self._ospf_signature:
            previous=self._ospf_state
            self._ospf_state=calculate(self)
            # Security state may have been normalized during graph calculation.
            self._ospf_signature=signature(self)
            self._ospf_pending=True
            self._ospf_reconverged=previous is not None
        area=self._ospf_state
        if trace is not None and self._ospf_pending:
            self._ospf_pending=False
            message=f"OSPF area 0: {'reconverged' if self._ospf_reconverged else 'converged'}; Dijkstra SPF calculated for {len(area.routers)} router(s)."
            trace.append(message)
            self.events.append(SimulationEvent("ospf_spf",message))
            for rid in sorted(area.duplicates):
                message=f"OSPF duplicate router ID {rid}; adjacency suppressed."
                trace.append(message)
                self.events.append(SimulationEvent("warning",message))
            for did,d in sorted(area.routers.items()):
                for edge in area.links[did]:
                    message=f"OSPF modeled Hello adjacency: {d.name} -> {area.routers[edge.peer].name}, FULL, cost {edge.cost}."
                    trace.append(message)
                    self.events.append(SimulationEvent("ospf_neighbor",message,did,edge.peer))
                message=f"OSPF link-state database: {d.name} sees {len(area.trees[did].distances)} router LSA(s); SPF selected {len(area.routes[did])} route candidate(s)."
                trace.append(message)
                self.events.append(SimulationEvent("ospf_lsa",message,target_id=did))
        return area

    def connected_routes(self, router):
        routes = []
        for port in router.interfaces:
            if interface_up(router,port) and port.ip_address:
                network = ip_network(f"{port.ip_address}/{port.subnet_mask}", strict=False)
                routes.append((network, port))
        return sorted(routes, key=lambda route: -route[0].prefixlen)

    def routing_entries(self, router):
        entries = [(network, port, None, 0, "C") for network, port in self.connected_routes(router)]
        for route in router.static_routes:
            try:
                make_static_route(router, route.destination, route.next_hop, route.interface_id, route.metric)
                port = router.interface(route.interface_id)
                if interface_up(router,port):
                    entries.append((ip_network(route.destination), port, route.next_hop, route.metric, "S"))
            except ValueError:
                continue
        if router.ospf:
            preferred={net for net,*_ in entries}
            for route in self.ospf_area().routes.get(router.id,[]):
                if route.network not in preferred:
                    entries.append((route.network,router.interface(route.port),route.next_hop,route.cost,"O"))
        preference={"C":0,"S":1,"O":110}
        return sorted(entries, key=lambda e: (-e[0].prefixlen, preference[e[4]], e[3], e[1].name, e[2] or ""))

    def lookup_route(self, router, destination):
        address = IPv4Address(destination)
        return next((e for e in self.routing_entries(router) if address in e[0]), None)

    def routing_table(self, router):
        lines = [f"{router.name} routing table", "C = connected, S = static, S* = default, O = OSPF"]
        active = self.routing_entries(router)
        for net, port, hop, metric, kind in active:
            code = "S*" if kind == "S" and net.prefixlen == 0 else kind
            lines.append(f"{code} {net} via {hop or 'directly connected'}, {port.name}, metric {metric}")
        for route in router.static_routes:
            if not any(k=="S" and str(net)==route.destination and p.id==route.interface_id and hop==route.next_hop for net,p,hop,metric,k in active):
                lines.append(f"Inactive S {route.destination} via {route.next_hop}, {router.interface(route.interface_id).name}")
        return lines

    def _resolve(self, device, port, address, trace, Frame):
        ip = device.ip_address if device.device_type in HOST_TYPES else port.ip_address
        cache = (self.arp_cache.setdefault(device.id, {}) if device.device_type in HOST_TYPES
                 else self.router_arp.setdefault(port.id, {}))
        candidates = []
        for other in self.topology.devices:
            if other.id == device.id:
                continue
            for iface in other.interfaces:
                if other.device_type == "switch" or not interface_up(other,iface):
                    continue
                other_ip = other.ip_address if other.device_type in HOST_TYPES and iface is other.interfaces[0] else iface.ip_address
                if other_ip == address or (other.nat and iface.id==other.nat['outside'] and address in aliases(other)):
                    candidates.append((other, iface))
        if address in cache:
            trace.append(f"{device.name}:{port.name} ARP cache hit: {address} -> {cache[address]}.")
            matches = [(d, i) for d, i in candidates if i.mac_address == cache[address]]
            if len(matches) == 1:
                return matches[0]
            cache.pop(address, None)
        trace.append(f"ARP: {device.name}:{port.name} asks who has {address}.")
        recipients = self._send(device, Frame(port.mac_address, "ff:ff:ff:ff:ff:ff", "ARP request", ip, address), trace, port.id)
        matches = [(d, i) for d, i in candidates if (d.id if d.device_type in HOST_TYPES else i.id) in recipients]
        if len(matches) != 1:
            raise ValueError(f"{device.name}:{port.name}: ARP failed or duplicate address for {address}.")
        other, iface = matches[0]
        reply = self._send(other, Frame(iface.mac_address, port.mac_address, "ARP reply", address, ip), trace, iface.id)
        if (device.id if device.device_type in HOST_TYPES else port.id) not in reply:
            raise ValueError(f"ARP reply for {address} failed.")
        cache[address] = iface.mac_address
        reverse = (self.arp_cache.setdefault(other.id, {}) if other.device_type in HOST_TYPES
                   else self.router_arp.setdefault(iface.id, {}))
        reverse[ip] = port.mac_address
        return other, iface

    def endpoint(self, address):
        address = str(IPv4Address(address))
        matches = []
        for device in self.topology.devices:
            if device.device_type in HOST_TYPES and device.ip_address == address:
                matches.append((device, device.interfaces[0]))
            elif device.device_type == "router":
                matches.extend((device, p) for p in device.interfaces if interface_up(device,p) and p.ip_address == address)
        if len(matches) > 1:
            raise ValueError(f"Duplicate IPv4 address: {address}.")
        return matches[0] if matches else (None, None)

    def _egress(self, device, destination):
        dest = IPv4Address(destination)
        if device.device_type == "router":
            route = self.lookup_route(device, dest)
            if route is None:
                raise ValueError(f"{device.name}: no route to {dest}.")
            net, port, hop, metric, kind = route
            return port, hop or str(dest), route
        ip, net = self._interface(device)
        if dest in net:
            return device.interfaces[0], str(dest), None
        if not device.default_gateway:
            raise ValueError(f"{device.name}: no default gateway configured.")
        gateway = IPv4Address(device.default_gateway)
        if gateway not in net or gateway == ip:
            raise ValueError(f"{device.name}: default gateway is not a valid local next hop.")
        return device.interfaces[0], str(gateway), None

    def _origin_ip(self, device, destination):
        port, _, _ = self._egress(device, destination)
        return device.ip_address if device.device_type in HOST_TYPES else port.ip_address

    def _forward_ip(self, source, source_ip, destination, payload, sequence, ttl, trace, Frame, Event, code=0, quoted=None, udp=None, tcp=None):
        """Return remaining TTL and receiving device/port; raise ForwardingError at a failed hop."""
        self.ospf_area(trace)
        destination = str(IPv4Address(destination))
        device = source
        self.last_ip_frame=None
        protocol,sport,dport=packet_fields(payload,udp,tcp)
        destination,udp,tcp=logical_reply(self,source_ip,destination,protocol,sport,dport,udp,tcp,payload)
        protocol,sport,dport=packet_fields(payload,udp,tcp)
        port, next_ip, route = self._egress(device, destination)
        pending_commit=None
        while True:
            if device.device_type=="router" and device is not source:
                if not acl_check(self,device,port,"out",source_ip,destination,trace,Event,protocol=protocol,source_port=sport,destination_port=dport):
                    raise ForwardingError(f"{device.name}:{port.name}: outbound ACL denied IPv4 packet.",device,port,3,13)
            try:
                next_device, incoming = self._resolve(device, port, next_ip, trace, Frame)
            except ValueError as exc:
                raise ForwardingError(str(exc), device, port, 3, 1) from exc
            frame = Frame(port.mac_address, incoming.mac_address, payload, str(source_ip), destination, sequence, ttl, code, quoted, udp=udp,tcp=tcp)
            delivered = self._send(device, frame, trace, port.id)
            key = next_device.id if next_device.device_type in HOST_TYPES else incoming.id
            if key not in delivered:
                raise ForwardingError(f"{device.name}:{port.name}: frame did not reach next hop {next_ip}.", device, port, 3, 1)
            if pending_commit is not None:
                pending_commit()
                pending_commit=None
            if next_device.device_type in HOST_TYPES:
                if next_device.ip_address != destination:
                    raise ForwardingError("Next hop is not the destination or a router.", device, port, 3, 1)
                self.last_ip_frame=frame
                return ttl, next_device, incoming
            device = next_device
            if not acl_check(self,device,incoming,"in",source_ip,destination,trace,Event,frame,protocol,sport,dport):
                raise ForwardingError(f"{device.name}:{incoming.name}: inbound ACL denied IPv4 packet.",device,incoming,3,13)
            try:
                destination,udp,tcp=inbound(self,device,incoming,source_ip,destination,protocol,sport,dport,udp,tcp,trace,Event,frame)
            except ValueError as exc:
                raise ForwardingError(str(exc),device,incoming,3,13) from exc
            protocol,sport,dport=packet_fields(payload,udp,tcp)
            local = next((p for p in device.interfaces if interface_up(device,p) and p.ip_address == destination), None)
            if local is not None:
                return ttl, device, local
            if ttl <= 1:
                raise ForwardingError(f"{device.name}: TTL expired.", device, incoming, 11, 0)
            try:
                port, next_ip, route = self._egress(device, destination)
            except ValueError as exc:
                raise ForwardingError(str(exc), device, incoming, 3, 0) from exc
            allowed,pending_commit=firewall_decide(self,device,incoming,port,source_ip,destination,protocol,sport,dport,payload,sequence,tcp,trace,Event,frame)
            if not allowed:
                raise ForwardingError(f"{device.name}: stateful firewall denied IPv4 packet.",device,incoming,3,13)
            try:
                source_ip,udp,tcp,nat_commit=outbound(self,device,incoming,port,source_ip,destination,protocol,sport,dport,udp,tcp,trace,Event,frame)
            except ValueError as exc:
                raise ForwardingError(str(exc),device,incoming,3,13) from exc
            protocol,sport,dport=packet_fields(payload,udp,tcp)
            firewall_commit=pending_commit
            pending_commit=lambda f=firewall_commit,n=nat_commit:(f(),n())
            net, _, _, metric, kind = route
            message = f"{device.name}: longest-prefix match {destination} -> {net} ({kind}), next hop {next_ip}, {port.name}, metric {metric}."
            trace.append(message)
            from dataclasses import replace
            from .subinterfaces import wire_tag
            self.events.append(Event("route", message, target_id=device.id, frame=replace(frame,vlan_tag=wire_tag(incoming) if incoming.parent_id else None), vlan=incoming.vlan_id))
            ttl -= 1
            message = f"{device.name}: TTL {ttl+1} -> {ttl}."
            trace.append(message)
            self.events.append(Event("ttl", message, target_id=device.id))
            message = f"{device.name}: re-encapsulate IPv4 on {port.name}; resolve {next_ip}."
            trace.append(message)
            self.events.append(Event("encapsulate", message, target_id=device.id))

    def _icmp_error(self, failure, origin_ip, destination, sequence, trace, Frame, Event):
        """Send a simulated ICMP error back through the routing engine, not a synthetic successful reply."""
        if failure.device.device_type != "router":
            return None
        payload = "ICMP Time Exceeded" if failure.icmp_type == 11 else "ICMP Destination Unreachable"
        try:
            error_ip = self._origin_ip(failure.device, origin_ip)
            quoted = f"ICMP Echo; {origin_ip} -> {destination}; sequence {sequence}"
            message = f"{failure.device.name}: generates {payload} (type {failure.icmp_type}, code {failure.code})."
            trace.append(message)
            self.events.append(Event("icmp_error", message, target_id=failure.device.id))
            self._forward_ip(failure.device, error_ip, origin_ip, payload, sequence, 128, trace, Frame, Event, failure.code, quoted)
            return error_ip
        except ValueError as exc:
            trace.append(f"ICMP error could not return: {exc}")
            return None

    def _probe(self, source, destination, sequence, ttl, trace, Frame, Event):
        origin_ip = self._origin_ip(source, destination)
        try:
            _, target, target_port = self._forward_ip(source, origin_ip, destination, "ICMP Echo Request", sequence, ttl, trace, Frame, Event)
        except ForwardingError as exc:
            trace.append(str(exc))
            responder = self._icmp_error(exc, origin_ip, destination, sequence, trace, Frame, Event)
            self.events.append(Event("drop", str(exc), target_id=exc.device.id))
            return False, responder, str(exc), None, exc.icmp_type
        try:
            reply_ttl, _, _ = self._forward_ip(target, destination, origin_ip, "ICMP Echo Reply", sequence, 128, trace, Frame, Event)
            return True, destination, "", reply_ttl, 0
        except ValueError as exc:
            trace.append(f"Echo reply failed: {exc}")
            self.events.append(Event("drop", str(exc), target_id=source.id))
            return False, None, str(exc), None, None

    def diagnostic_ping(self, source, destination, count, ttl, trace, Frame, Event, Result):
        destination = str(IPv4Address(destination))
        if not 1 <= ttl <= 255:
            raise ValueError("TTL must be from 1 to 255.")
        target, _ = self.endpoint(destination)
        if target is not None and target.id == source.id:
            raise ValueError("Source and destination are the same device.")
        sent = max(1, min(int(count), 10))
        received = 0
        lines = [f"Pinging {destination} with 32 bytes of data (initial TTL={ttl}):"]
        for sequence in range(1, sent+1):
            try:
                ok, responder, reason, reply_ttl, kind = self._probe(source,destination,sequence,ttl,trace,Frame,Event)
                if ok:
                    received += 1
                    lines.append(f"Reply from {destination}: bytes=32 (simulated) TTL={reply_ttl}")
                elif responder:
                    lines.append(f"Reply from {responder}: {'TTL expired' if kind==11 else 'Destination unreachable'} ({reason})")
                else:
                    lines.append(f"Request failed: {reason}")
            except ValueError as exc:
                trace.append(str(exc))
                lines.append(f"Request failed: {exc}")
                self.events.append(Event("drop",str(exc),target_id=source.id))
        lost = sent-received
        lines += ["",f"Ping statistics for {destination}:",f"    Packets: Sent = {sent}, Received = {received}, Lost = {lost} ({lost*100//sent}% loss)"]
        trace.append(f"Simulation complete: {received}/{sent} ICMP replies delivered.")
        self.events.append(Event("complete",trace[-1],target_id=source.id))
        return Result(received==sent,lines,trace,list(self.events))

    def routed_ping(self, source, target, count, trace, Frame, Event, Result):
        return self.diagnostic_ping(source,target.ip_address,count,128,trace,Frame,Event,Result)

    def trace_route(self, source_id, destination, max_hops=30):
        from .networking import EthernetFrame, SimulationEvent, SimulationResult
        self.events = []
        trace = []
        try:
            source = self.topology.get_device(source_id)
            destination = str(IPv4Address(destination))
            if source.device_type not in (*HOST_TYPES,"router"):
                raise ValueError("Traceroute requires a PC or router.")
            if not 1 <= max_hops <= 30:
                raise ValueError("Maximum hops must be from 1 to 30.")
            target,_ = self.endpoint(destination)
            if target is not None and target.id == source.id:
                raise ValueError("Source and destination are the same device.")
            lines = [f"Tracing route to {destination} over a maximum of {max_hops} hops:"]
            success = False
            for ttl in range(1,max_hops+1):
                try:
                    ok, responder, reason, _, kind = self._probe(source,destination,ttl,ttl,trace,EthernetFrame,SimulationEvent)
                except ValueError as exc:
                    lines.append(f"{ttl:3}  *  {exc}")
                    break
                if responder:
                    device,_ = self.endpoint(responder)
                    suffix = " destination unreachable" if kind==3 else ""
                    lines.append(f"{ttl:3}  {responder:<15} {device.name if device else ''}{suffix}")
                else:
                    lines.append(f"{ttl:3}  *  Request timed out ({reason})")
                if ok:
                    success = True
                    break
                if kind==3:
                    break
            lines.append("Trace complete." if success else "Trace ended without reaching destination.")
            self.events.append(SimulationEvent("complete",lines[-1],target_id=source.id))
            return SimulationResult(success,lines,trace,list(self.events))
        except (ValueError,KeyError) as exc:
            return SimulationResult(False,[f"Traceroute failed: {exc}"],trace,list(self.events))


class ForwardingError(ValueError):
    def __init__(self,message,device,port,icmp_type,code):
        super().__init__(message)
        self.device,self.port,self.icmp_type,self.code = device,port,icmp_type,code

