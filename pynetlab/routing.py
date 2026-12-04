"""Connected IPv4 forwarding over recorded Ethernet delivery; no real packets."""
from ipaddress import IPv4Address, ip_network
from .models import make_static_route

class ConnectedRouting:
    def connected_routes(self, router):
        routes = []
        for port in router.interfaces:
            if port.enabled and port.ip_address:
                network = ip_network(f"{port.ip_address}/{port.subnet_mask}", strict=False)
                routes.append((network, port))
        return sorted(routes, key=lambda route: -route[0].prefixlen)

    def routing_entries(self, router):
        entries = [(network, port, None, 0, "C") for network, port in self.connected_routes(router)]
        for route in router.static_routes:
            try:
                make_static_route(router, route.destination, route.next_hop, route.interface_id, route.metric)
                port = router.interface(route.interface_id)
                if port.enabled:
                    entries.append((ip_network(route.destination), port, route.next_hop, route.metric, "S"))
            except ValueError:
                continue
        return sorted(entries, key=lambda e: (-e[0].prefixlen, e[4] != "C", e[3], e[1].name, e[2] or ""))

    def lookup_route(self, router, destination):
        address = IPv4Address(destination)
        return next((e for e in self.routing_entries(router) if address in e[0]), None)

    def routing_table(self, router):
        lines = [f"{router.name} routing table", "C = connected, S = static, S* = default"]
        active = self.routing_entries(router)
        for net, port, hop, metric, kind in active:
            code = "S*" if kind == "S" and net.prefixlen == 0 else kind
            lines.append(f"{code} {net} via {hop or 'directly connected'}, {port.name}, metric {metric}")
        for route in router.static_routes:
            if not any(k=="S" and str(net)==route.destination and p.id==route.interface_id and hop==route.next_hop for net,p,hop,metric,k in active):
                lines.append(f"Inactive S {route.destination} via {route.next_hop}, {router.interface(route.interface_id).name}")
        return lines

    def _resolve(self, device, port, address, trace, Frame):
        ip = device.ip_address if device.device_type == "pc" else port.ip_address
        cache = (self.arp_cache.setdefault(device.id, {}) if device.device_type == "pc"
                 else self.router_arp.setdefault(port.id, {}))
        candidates = []
        for other in self.topology.devices:
            if other.id == device.id:
                continue
            for iface in other.interfaces:
                if other.device_type == "switch" or not iface.enabled:
                    continue
                other_ip = other.ip_address if other.device_type == "pc" and iface is other.interfaces[0] else iface.ip_address
                if other_ip == address:
                    candidates.append((other, iface))
        if address in cache:
            trace.append(f"{device.name}:{port.name} ARP cache hit: {address} -> {cache[address]}.")
            matches = [(d, i) for d, i in candidates if i.mac_address == cache[address]]
            if len(matches) == 1:
                return matches[0]
            cache.pop(address, None)
        trace.append(f"ARP: {device.name}:{port.name} asks who has {address}.")
        recipients = self._send(device, Frame(port.mac_address, "ff:ff:ff:ff:ff:ff", "ARP request", ip, address), trace, port.id)
        matches = [(d, i) for d, i in candidates if (d.id if d.device_type == "pc" else i.id) in recipients]
        if len(matches) != 1:
            raise ValueError(f"{device.name}:{port.name}: ARP failed or duplicate address for {address}.")
        other, iface = matches[0]
        reply = self._send(other, Frame(iface.mac_address, port.mac_address, "ARP reply", address, ip), trace, iface.id)
        if (device.id if device.device_type == "pc" else port.id) not in reply:
            raise ValueError(f"ARP reply for {address} failed.")
        cache[address] = iface.mac_address
        reverse = (self.arp_cache.setdefault(other.id, {}) if other.device_type == "pc"
                   else self.router_arp.setdefault(iface.id, {}))
        reverse[ip] = port.mac_address
        return other, iface

    def _deliver_ip(self, source, target, payload, sequence, trace, Frame, Event):
        ip, network = self._interface(source)
        destination = IPv4Address(target.ip_address)
        port = source.interfaces[0]
        if destination in network:
            next_ip = str(destination)
        else:
            if not source.default_gateway:
                raise ValueError(f"{source.name}: no default gateway configured.")
            gateway = IPv4Address(source.default_gateway)
            if gateway not in network or gateway == ip:
                raise ValueError(f"{source.name}: default gateway is not a valid local next hop.")
            next_ip = str(gateway)
        device = source
        ttl = 128
        while True:
            next_device, incoming = self._resolve(device, port, next_ip, trace, Frame)
            frame = Frame(port.mac_address, incoming.mac_address, payload, str(ip), str(destination), sequence, ttl)
            delivered = self._send(device, frame, trace, port.id)
            key = next_device.id if next_device.device_type == "pc" else incoming.id
            if key not in delivered:
                raise ValueError(f"{device.name}:{port.name}: frame did not reach next hop {next_ip}.")
            if next_device.device_type == "pc":
                if next_device.id != target.id:
                    raise ValueError("Next hop is not the destination or a router.")
                return ttl
            device = next_device
            route = self.lookup_route(device, destination)
            if route is None:
                raise ValueError(f"{device.name}: no route to {destination}.")
            if ttl <= 1:
                raise ValueError(f"{device.name}: TTL expired.")
            network, port, hop, metric, kind = route
            next_ip = hop or str(destination)
            message = f"{device.name}: longest-prefix match {destination} -> {network} ({kind}), next hop {next_ip}, {port.name}, metric {metric}."
            trace.append(message)
            self.events.append(Event("route", message, target_id=device.id, frame=frame))
            ttl -= 1
            message = f"{device.name}: TTL {ttl+1} -> {ttl}."
            trace.append(message)
            self.events.append(Event("ttl", message, target_id=device.id))
            message = f"{device.name}: re-encapsulate IPv4 on {port.name}; resolve {next_ip}."
            trace.append(message)
            self.events.append(Event("encapsulate", message, target_id=device.id))
 
    def routed_ping(self, source, target, count, trace, Frame, Event, Result):
        sent = max(1, min(int(count), 10))
        received = 0
        lines = [f"Pinging {target.ip_address} from {source.ip_address} with 32 bytes of data:"]
        for sequence in range(1, sent+1):
            try:
                self._deliver_ip(source, target, "ICMP Echo Request", sequence, trace, Frame, Event)
                ttl = self._deliver_ip(target, source, "ICMP Echo Reply", sequence, trace, Frame, Event)
                lines.append(f"Reply from {target.ip_address}: bytes=32 (simulated) TTL={ttl}")
                received += 1
            except ValueError as exc:
                trace.append(str(exc))
                lines.append(f"Request failed: {exc}")
                self.events.append(Event("drop", str(exc), target_id=source.id))
        lost = sent-received
        lines += ["", f"Ping statistics for {target.ip_address}:",
                  f"    Packets: Sent = {sent}, Received = {received}, Lost = {lost} ({lost*100//sent}% loss)"]
        trace.append(f"Simulation complete: {received}/{sent} ICMP replies delivered.")
        self.events.append(Event("complete", trace[-1], target_id=source.id))
        return Result(received == sent, lines, trace, list(self.events))
