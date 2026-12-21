"""Logical router interfaces and 802.1Q encapsulation.

A physical port with subinterfaces is an unnumbered trunk parent. Logical
interfaces have independent simulated MACs, addresses and ARP caches.
"""
from ipaddress import IPv4Address, IPv4Network
from .vlans import check_vid

def validate_subinterfaces(device):
    physical={p.id:p for p in device.interfaces if not p.parent_id}
    if not physical or device.interfaces[0].parent_id:
        raise ValueError("A device must have physical interfaces first.")
    keys=set()
    native_parents=set()
    addresses=set()
    for p in device.interfaces:
        if type(p.native) is not bool or not isinstance(p.parent_id,str):
            raise ValueError("Invalid logical interface metadata.")
        if not p.parent_id:
            if p.vlan_id is not None or p.native:
                raise ValueError("Physical interface cannot have VLAN encapsulation.")
        else:
            if device.device_type!="router" or p.parent_id not in physical:
                raise ValueError("Subinterface requires a physical router parent.")
            check_vid(p.vlan_id)
            parent=physical[p.parent_id]
            if parent.ip_address:
                raise ValueError("Clear the physical parent IPv4 address before configuring subinterfaces.")
            if p.name!=f"{parent.name}.{p.vlan_id}":
                raise ValueError("Subinterface name must match parent and VLAN ID.")
            key=(p.parent_id,p.vlan_id)
            if key in keys:
                raise ValueError("Duplicate VLAN on physical parent.")
            keys.add(key)
            if p.native:
                if p.parent_id in native_parents:
                    raise ValueError("Only one native subinterface is allowed per parent.")
                native_parents.add(p.parent_id)
        if p.ip_address and device.device_type=="router":
            address=IPv4Address(p.ip_address)
            IPv4Network(f"{address}/{p.subnet_mask}",strict=False)
            if address in addresses:
                raise ValueError("Duplicate router interface IPv4 address.")
            addresses.add(address)

def interface_up(device,p):
    return p.enabled and (not p.parent_id or device.interface(p.parent_id).enabled)

def children(device,parent_id):
    return [p for p in device.interfaces if p.parent_id==parent_id]

def wire_tag(p):
    return p.vlan_id if p.parent_id and not p.native else None

def router_ingress(device,parent_id,tag):
    parent=device.interface(parent_id)
    subs=children(device,parent_id)
    if not subs:
        return parent if tag is None and parent.enabled else None
    return next((p for p in subs if interface_up(device,p) and wire_tag(p)==tag),None)

def configure_subinterface(device,parent_name,vid,ip,mask,native=False,enabled=True):
    from .models import make_interface
    if device.device_type!="router":
        raise ValueError("Select a router.")
    check_vid(vid)
    if type(native) is not bool or type(enabled) is not bool:
        raise ValueError("Invalid interface state.")
    parent=next((p for p in device.interfaces if p.name==parent_name and not p.parent_id),None)
    if parent is None:
        raise ValueError("Unknown physical router interface.")
    if not ip:
        raise ValueError("Configure an IPv4 address on the subinterface.")
    ip=str(IPv4Address(ip))
    mask=str(IPv4Network(f"0.0.0.0/{mask}").netmask)
    name=f"{parent.name}.{vid}"
    previous=list(device.interfaces)
    previous_ip=parent.ip_address
    previous_device_ip=device.ip_address
    previous_mask=device.subnet_mask
    port=make_interface(device.id,name,ip,mask)
    port.parent_id,port.vlan_id,port.native,port.enabled=parent.id,vid,native,enabled
    existing=next((p for p in previous if p.name==name),None)
    if existing:
        port.id,port.mac_address=existing.id,existing.mac_address
    # Explicit subinterface configuration converts the parent to an unnumbered trunk.
    if any(r.interface_id==parent.id for r in device.static_routes):
        raise ValueError("Remove static routes using the physical parent first.")
    if parent.id in device.ipv6.get("interfaces", {}):
        raise ValueError("Disable IPv6 on the physical parent before configuring subinterfaces.")
    parent.ip_address=""
    if parent is device.interfaces[0]:
        device.ip_address=""
    device.interfaces=[port if p.name==name else p for p in previous] if existing else previous+[port]
    try:
        validate_subinterfaces(device)
    except ValueError:
        device.interfaces=previous
        parent.ip_address=previous_ip
        device.ip_address=previous_device_ip
        device.subnet_mask=previous_mask
        raise
    return port

def remove_subinterface(device,name):
    port=next((p for p in device.interfaces if p.name==name and p.parent_id),None)
    if port is None:
        raise ValueError("Subinterface not found.")
    if any(r.interface_id==port.id for r in device.static_routes):
        raise ValueError("Remove static routes using this subinterface first.")
    if port.id in device.dhcp_helpers:
        raise ValueError('Remove DHCP helper from this subinterface first.')
    if port.id in device.acl_bindings:
        raise ValueError('Remove ACL bindings from this subinterface first.')
    if port.id in device.firewall_inside:
        raise ValueError('Remove firewall inside designation from this subinterface first.')
    if device.nat and (port.id==device.nat['outside'] or port.id in device.nat['inside']):
        raise ValueError('Remove NAT configuration before deleting this interface.')
    if port.id in device.ospf.get('interfaces',{}):
        raise ValueError('Remove OSPF interface configuration before deleting this interface.')
    if port.id in device.ipv6.get("interfaces", {}):
        raise ValueError("Disable IPv6 on this subinterface before deleting it.")
    device.interfaces.remove(port)

def interface_lines(device):
    lines=[]
    for p in device.interfaces:
        encap=(f" dot1q {p.vlan_id}"+(" native" if p.native else "")) if p.parent_id else ""
        lines.append(f"{p.name} {p.ip_address or 'unassigned'} / {p.subnet_mask} {'enabled' if interface_up(device,p) else 'disabled'}{encap} {p.mac_address}")
    return lines

