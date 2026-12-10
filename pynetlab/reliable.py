"""Stop-and-wait TCP byte-stream transfer using deterministic simulated timers."""
from .services import HOST_TYPES

def configure_reliability(device,mss=500,loss=0,ack_loss=0):
    if type(mss) is not int or not 1<=mss<=1460: raise ValueError("MSS must be 1–1460 bytes.")
    if any(type(x) is not int or not 0<=x<=10000 for x in (loss,ack_loss)): raise ValueError("Loss interval must be 0–10000.")
    if device.device_type not in HOST_TYPES and (mss!=500 or loss or ack_loss): raise ValueError("TCP settings require a host.")
    device.tcp_mss=mss
    device.tcp_loss=loss
    device.tcp_ack_loss=ack_loss

class ReliableTCP:
    def tcp_received_lines(self,device):
        rows=[]
        for c in self.tcp_connections.values():
            if device.id==c.client_id: data=c.client_received
            elif device.id==c.server_id: data=c.server_received
            else: continue
            if data: rows.append(f"ID {c.id}: {len(data)} bytes: {bytes(data).decode('utf-8',errors='replace')}")
        return rows or ["No received TCP data."]

    def tcp_statistics_lines(self,device):
        rows=[]
        for c in self.tcp_connections.values():
            if device.id not in (c.client_id,c.server_id): continue
            rows.append(f"ID {c.id}: data attempts {c.data_attempts}; ACK attempts {c.ack_attempts}; data dropped {c.data_dropped}; ACK dropped {c.ack_dropped}; retransmissions {c.retransmissions}; duplicate segments {c.duplicates}; timeouts {c.timeouts}; simulated ms {c.simulated_ms}; client bytes received {len(c.client_received)}; server bytes received {len(c.server_received)}; client SND.UNA {c.client_acked}; server SND.UNA {c.server_acked}")
        return rows or ["No TCP connections."]

    def tcp_send(self,device_id,connection_id,text):
        from .tcp import TCPSegment
        from .networking import SimulationResult,SimulationEvent
        self.events=[]
        trace=[]
        conn=None
        started=False
        def event(kind,message,target):
            trace.append(message)
            self.events.append(SimulationEvent(kind,message,target_id=target))
        try:
            conn=self.tcp_connections.get(connection_id)
            if conn is None or device_id not in (conn.client_id,conn.server_id): raise ValueError("Connection not found for this endpoint.")
            if conn.client_state!= "ESTABLISHED" or conn.server_state!="ESTABLISHED": raise ValueError("Both endpoints must be established.")
            if not isinstance(text,str): raise ValueError("TCP message must be text.")
            data=text.encode("utf-8")
            if not 1<=len(data)<=16384: raise ValueError("TCP message must contain 1–16384 UTF-8 bytes.")
            first,last=("client","server") if device_id==conn.client_id else ("server","client")
            a=self.topology.get_device(getattr(conn,first+"_id"))
            z=self.topology.get_device(getattr(conn,last+"_id"))
            if (a.ip_address,z.ip_address)!=(getattr(conn,first+"_ip"),getattr(conn,last+"_ip")): raise ValueError("Endpoint address changed; abort connection.")
            ap,zp=getattr(conn,first+"_port"),getattr(conn,last+"_port")
            send_next=getattr(conn,first+"_next")
            peer_next=getattr(conn,last+"_next")
            received=getattr(conn,last+"_received")
            if len(received)+len(data)>1048576: raise ValueError("Receive history limit (1 MiB) reached; establish a new connection.")
            if send_next+len(data)+1>0xffffffff: raise ValueError("Sequence wrap is not modeled.")
            if getattr(conn,first+"_acked")!=send_next: raise ValueError("Unacknowledged data remains; abort connection.")
            for offset in range(0,len(data),a.tcp_mss):
                chunk=data[offset:offset+a.tcp_mss]
                seq=send_next
                end=seq+len(chunk)
                expected=seq
                started=True
                setattr(conn,first+"_next",end)
                segment=TCPSegment(ap,zp,("PSH","ACK"),seq,peer_next,payload=chunk)
                for attempt in range(5):
                    if attempt:
                        conn.retransmissions+=1
                        event("tcp_retransmit",f"Retransmit SEQ={seq} LEN={len(chunk)}",a.id)
                    conn.data_attempts+=1
                    delivered=False
                    try:
                        self._tcp_wire(a,z,segment,trace)
                        if a.tcp_loss and conn.data_attempts%a.tcp_loss==0:
                            conn.data_dropped+=1
                            event("drop",f"Controlled TCP data loss SEQ={seq} before receiver acceptance.",z.id)
                        else: delivered=True
                    except ValueError as exc:
                        event("drop",f"TCP data forwarding failed: {exc}",z.id)
                    conn.simulated_ms+=1
                    if delivered:
                        if seq==expected:
                            received.extend(chunk)
                            expected=end
                            event("tcp_data",f"Accepted {len(chunk)} bytes; next expected SEQ={expected}",z.id)
                        else:
                            conn.duplicates+=1
                            event("tcp_duplicate",f"Duplicate SEQ={seq}; bytes not delivered twice.",z.id)
                        ack=TCPSegment(zp,ap,("ACK",),peer_next,expected)
                        conn.ack_attempts+=1
                        try:
                            self._tcp_wire(z,a,ack,trace)
                            if z.tcp_ack_loss and conn.ack_attempts%z.tcp_ack_loss==0:
                                conn.ack_dropped+=1
                                event("drop",f"Controlled TCP ACK loss ACK={expected} before sender acceptance.",a.id)
                            else:
                                setattr(conn,first+"_acked",expected)
                                conn.simulated_ms+=1
                                event("tcp_ack",f"Cumulative ACK={expected}; SND.UNA advanced.",a.id)
                                break
                        except ValueError as exc:
                            event("drop",f"TCP ACK forwarding failed: {exc}",a.id)
                    conn.timeouts+=1
                    conn.simulated_ms+=1000
                    event("tcp_timeout",f"Simulated retransmission timeout (1000 ms), SEQ={seq}",a.id)
                else:
                    raise ValueError("Retry limit reached; connection requires abort.")
                send_next=end
            return SimulationResult(True,[f"TCP connection {conn.id}: {len(data)} bytes acknowledged.",*self.tcp_statistics_lines(a)],trace,list(self.events))
        except (ValueError,KeyError) as exc:
            if started and conn is not None:
                self._tcp_state(conn,first,"ERROR",trace)
            msg=f"TCP send failed: {exc}"
            event("drop",msg,device_id)
            return SimulationResult(False,[msg],trace,list(self.events))
