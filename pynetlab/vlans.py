"""Access VLAN configuration for the educational switching model."""
def validate_config(device, vlans, ports):
    if 1 not in vlans:
        raise ValueError("Default VLAN 1 must exist.")
    for vid,name in vlans.items():
        if type(vid) is not int or not 1 <= vid <= 4094:
            raise ValueError("VLAN ID must be an integer from 1 to 4094.")
        if not isinstance(name,str) or not name.strip() or len(name)>64:
            raise ValueError("VLAN name must contain 1 to 64 characters.")
    if device.device_type != "switch" and (vlans != {1:"Default"} or ports):
        raise ValueError("Access VLAN configuration requires a switch.")
    valid = {p.id for p in device.interfaces}
    for iid,vid in ports.items():
        if iid not in valid or type(vid) is not int or vid not in vlans:
            raise ValueError("Invalid switch port or undefined VLAN.")

def access_vlan(device, interface_id):
    return device.access_vlans.get(interface_id,1)

def apply_config(device, vlans, ports):
    validate_config(device,vlans,ports)
    device.vlans = dict(vlans)
    device.access_vlans = {iid:vid for iid,vid in ports.items() if vid != 1}

def vlan_lines(device):
    return ["VLAN  Name                Access ports", *[
        f"{vid:<5} {name:<19} "+", ".join(p.name for p in device.interfaces if access_vlan(device,p.id)==vid)
        for vid,name in sorted(device.vlans.items())]]

def port_lines(device):
    return ["Port       Mode      VLAN    State", *[
        f"{p.name:<10} access    {access_vlan(device,p.id):<7} {'enabled' if p.enabled else 'disabled'}"
        for p in device.interfaces]]

def change_vlan(device, vid, name):
    new = dict(device.vlans)
    new[vid] = name.strip()
    apply_config(device,new,device.access_vlans)

def delete_vlan(device, vid):
    if vid==1:
        raise ValueError("Cannot remove default VLAN 1.")
    if vid not in device.vlans:
        raise ValueError("VLAN not found.")
    if vid in device.access_vlans.values():
        raise ValueError("Reassign ports before removing this VLAN.")
    new=dict(device.vlans)
    del new[vid]
    apply_config(device,new,device.access_vlans)

def assign_port(device, name, vid):
    port=next((p for p in device.interfaces if p.name==name),None)
    if port is None:
        raise ValueError("Unknown switch port.")
    new=dict(device.access_vlans)
    new[port.id]=vid
    apply_config(device,device.vlans,new)
