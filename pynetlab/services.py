"""Service configuration and immutable modeled UDP datagrams; no real traffic."""
from dataclasses import dataclass
from ipaddress import IPv4Address
HOST_TYPES=("pc","server")
SERVICE_PORTS={"dhcp":67,"dns":53}

@dataclass(frozen=True)
class UDPDatagram:
    source_port:int
    destination_port:int
    message_type:str
    transaction_id:int=0
    data:tuple[tuple[str,str],...]=()
    def __post_init__(self):
        if any(type(p) is not int or not 1<=p<=65535 for p in (self.source_port,self.destination_port)):
            raise ValueError("UDP ports must be 1–65535.")
        if not isinstance(self.message_type,str) or not self.message_type.strip():
            raise ValueError("Message type required.")
        if type(self.transaction_id) is not int or not 0<=self.transaction_id<=0xffffffff:
            raise ValueError("Invalid transaction ID.")
        if not isinstance(self.data,tuple) or any(not isinstance(p,tuple) or len(p)!=2 or not all(isinstance(v,str) for v in p) for p in self.data):
            raise ValueError("UDP data must be immutable string pairs.")

def configure_services(device,services):
    if not isinstance(services,dict) or set(services)-set(SERVICE_PORTS) or any(type(v) is not bool for v in services.values()):
        raise ValueError("Services must contain boolean dhcp/dns settings.")
    if device.device_type!="server" and services:
        raise ValueError("Only servers can provide services.")
    device.services={name:services.get(name,False) for name in SERVICE_PORTS} if device.device_type=="server" else {}

def configure_client(device,mode,dns):
    if mode not in ("static","dhcp") or (device.device_type!="pc" and mode!="static"):
        raise ValueError("Invalid address mode.")
    if not isinstance(dns,str) or (device.device_type not in HOST_TYPES and dns):
        raise ValueError("Invalid DNS configuration.")
    dns=dns.strip()
    if dns:
        addr=IPv4Address(dns)
        if addr.is_unspecified or addr.is_multicast or str(addr)=="255.255.255.255":
            raise ValueError("DNS must be a unicast IPv4 address.")
        dns=str(addr)
    if mode=="dhcp" and device.address_mode!="dhcp":
        device.ip_address=device.default_gateway=""
        device.interfaces[0].ip_address=""
        device.subnet_mask=device.interfaces[0].subnet_mask="255.255.255.0"
        dns=""
    device.address_mode,device.dns_server=mode,dns

def service_lines(device):
    lines=[f"{device.name} service configuration (DHCP operational; DNS handler pending)"]
    if device.device_type=="server":
        lines.extend(f"{name.upper()} (UDP {port}): {'enabled' if device.services.get(name) else 'disabled'}" for name,port in SERVICE_PORTS.items())
    return lines+[f"Address mode: {device.address_mode}",f"DNS server: {device.dns_server or 'not configured'}"]
