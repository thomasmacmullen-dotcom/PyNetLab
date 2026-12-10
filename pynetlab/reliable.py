"""Deterministic TCP byte-stream transfer with sliding windows and optional Reno."""
from .services import HOST_TYPES

def configure_reliability(device,mss=500,loss=0,ack_loss=0):
    if type(mss) is not int or not 1<=mss<=1460: raise ValueError("MSS must be 1–1460 bytes.")
    if any(type(x) is not int or not 0<=x<=10000 for x in (loss,ack_loss)): raise ValueError("Loss interval must be 0–10000.")
    if device.device_type not in HOST_TYPES and (mss!=500 or loss or ack_loss): raise ValueError("TCP settings require a host.")
    device.tcp_mss=mss
    device.tcp_loss=loss
    device.tcp_ack_loss=ack_loss

def configure_flow(device,send_window=0,receive_window=65535,auto_read=True):
    if type(send_window) is not int or not 0<=send_window<=65535: raise ValueError("Send window must be 0–65535 bytes (0 = one MSS).")
    if type(receive_window) is not int or not 1<=receive_window<=65535: raise ValueError("Receive buffer must be 1–65535 bytes.")
    if type(auto_read) is not bool: raise ValueError("Auto-read must be boolean.")
    if device.device_type not in HOST_TYPES and (send_window!=0 or receive_window!=65535 or not auto_read): raise ValueError("TCP flow settings require a host.")
    device.tcp_send_window=send_window
    device.tcp_receive_window=receive_window
    device.tcp_auto_read=auto_read

from .congestion import CongestionTCP

class ReliableTCP(CongestionTCP):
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

    def tcp_window_lines(self,device):
        rows=[]
        for c in self.tcp_connections.values():
            if device.id not in (c.client_id,c.server_id): continue
            side="client" if device.id==c.client_id else "server"
            peer="server" if side=="client" else "client"
            rows.append(f"ID {c.id}: SND.UNA {getattr(c,side+'_acked')}; SND.NXT {getattr(c,side+'_next')}; peer rwnd {getattr(c,side+'_peer_window')}; bytes in flight {getattr(c,side+'_next')-getattr(c,side+'_acked')}; peak in flight {c.peak_flight}; pending {len(getattr(c,side+'_pending'))}; unread {getattr(c,side+'_unread')}; out-of-order bytes {sum(map(len,getattr(c,side+'_ooo').values()))}; local rwnd {max(0,device.tcp_receive_window-getattr(c,side+'_unread')-sum(map(len,getattr(c,side+'_ooo').values())))}")
        return rows or ["No TCP connections."]

    def tcp_read(self,device_id,connection_id,count=None):
        from .tcp import TCPSegment
        from .networking import SimulationResult,SimulationEvent
        self.events=[]
        trace=[]
        try:
            c=self.tcp_connections.get(connection_id)
            if c is None or device_id not in (c.client_id,c.server_id): raise ValueError("Connection not found for this endpoint.")
            if c.client_state!=c.server_state or c.client_state!="ESTABLISHED": raise ValueError("Both endpoints must be established.")
            side="client" if device_id==c.client_id else "server"
            peer="server" if side=="client" else "client"
            a=self.topology.get_device(device_id)
            z=self.topology.get_device(getattr(c,peer+"_id"))
            if (a.ip_address,z.ip_address)!=(getattr(c,side+"_ip"),getattr(c,peer+"_ip")): raise ValueError("Endpoint address changed; abort connection.")
            unread=getattr(c,side+"_unread")
            if count is not None and (type(count) is not int or count<1): raise ValueError("Read count must be positive.")
            n=unread if count is None else min(count,unread)
            setattr(c,side+"_unread",unread-n)
            rwnd=max(0,a.tcp_receive_window-getattr(c,side+"_unread")-sum(map(len,getattr(c,side+"_ooo").values())))
            ack=TCPSegment(getattr(c,side+"_port"),getattr(c,peer+"_port"),("ACK",),getattr(c,side+"_next"),getattr(c,side+"_expected"),window=rwnd)
            try:
                self._tcp_wire(a,z,ack,trace)
            except ValueError as exc:
                # Local application read succeeded; the peer did not learn the new window.
                msg=f"Application read {n} bytes; window update failed: {exc}. Retry tcp read after restoring path."
                trace.append(msg)
                self.events.append(SimulationEvent("drop",msg,target_id=z.id))
                return SimulationResult(False,[msg],trace,list(self.events))
            setattr(c,peer+"_peer_window",rwnd)
            msg=f"Application read {n} bytes; window update rwnd={rwnd}."
            trace.append(msg)
            self.events.append(SimulationEvent("tcp_window",msg,target_id=z.id))
            return SimulationResult(True,[msg],trace,list(self.events))
        except (ValueError,KeyError) as exc:
            return SimulationResult(False,[f"TCP read failed: {exc}"],trace,list(self.events))

    def tcp_resume(self,device_id,connection_id):
        return self._tcp_transfer(device_id,connection_id,None)

    def tcp_send(self,device_id,connection_id,text):
        return self._tcp_transfer(device_id,connection_id,text)

    def _tcp_transfer(self,device_id,connection_id,text):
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
            first,last=("client","server") if device_id==conn.client_id else ("server","client")
            a=self.topology.get_device(getattr(conn,first+"_id"))
            z=self.topology.get_device(getattr(conn,last+"_id"))
            if (a.ip_address,z.ip_address)!=(getattr(conn,first+"_ip"),getattr(conn,last+"_ip")): raise ValueError("Endpoint address changed; abort connection.")
            ap,zp=getattr(conn,first+"_port"),getattr(conn,last+"_port")
            pending=getattr(conn,first+"_pending")
            received=getattr(conn,last+"_received")
            ooo=getattr(conn,last+"_ooo")
            reno=getattr(conn,first+"_reno")
            if reno is not None and a.tcp_mss!=reno.mss: raise ValueError("MSS changed during Reno connection; restore MSS or reconnect.")
            if getattr(conn,first+"_acked")!=getattr(conn,first+"_next"): raise ValueError("Unacknowledged data remains; abort connection.")
            if text is not None:
                if not isinstance(text,str): raise ValueError("TCP message must be text.")
                data=text.encode("utf-8")
                if not 1<=len(data)<=16384: raise ValueError("TCP message must contain 1–16384 UTF-8 bytes.")
                if pending: raise ValueError("Pending data remains; use tcp resume.")
                if len(received)+len(data)>1048576: raise ValueError("Receive history limit (1 MiB) reached.")
                if getattr(conn,first+"_next")+len(data)+1>0xffffffff: raise ValueError("Sequence wrap is not modeled.")
                pending.extend(data)
            elif not pending: raise ValueError("No pending TCP data.")
            initial=len(pending)
            def congestion(reason):
                if reno is None: return
                ack=getattr(conn,first+"_acked")
                flight=getattr(conn,first+"_next")-ack
                reno.record(conn.simulated_ms,reason,ack,flight)
                event("tcp_congestion",f"{reason}: cwnd={reno.cwnd:.2f} bytes; ssthresh={reno.ssthresh:.2f}; {reno.phase}; flight={flight}",a.id)
            def rwnd():
                return max(0,z.tcp_receive_window-getattr(conn,last+"_unread")-sum(map(len,ooo.values())))
            def own_window():
                return max(0,a.tcp_receive_window-getattr(conn,first+"_unread")-sum(map(len,getattr(conn,first+"_ooo").values())))
            def deliver(seq,chunk,retry=False):
                if retry:
                    conn.retransmissions+=1
                    event("tcp_retransmit",f"Retransmit SEQ={seq} LEN={len(chunk)}",a.id)
                conn.data_attempts+=1
                if reno is not None: reno.attempts+=1
                seg=TCPSegment(ap,zp,("PSH","ACK"),seq,getattr(conn,first+"_expected"),window=own_window(),payload=chunk)
                try:
                    self._tcp_wire(a,z,seg,trace)
                    one_loss=reno is not None and a.tcp_drop_once and not reno.drop_consumed and reno.attempts==a.tcp_drop_once
                    if one_loss: reno.drop_consumed=True
                    if one_loss or (a.tcp_loss and conn.data_attempts%a.tcp_loss==0):
                        conn.data_dropped+=1
                        event("drop",f"Controlled TCP data loss SEQ={seq} before receiver acceptance.",z.id)
                        return None
                except ValueError as exc:
                    event("drop",f"TCP data forwarding failed: {exc}",z.id)
                    return None
                finally: conn.simulated_ms+=1
                expected=getattr(conn,last+"_expected")
                if seq<expected or seq in ooo:
                    conn.duplicates+=1
                    event("tcp_duplicate",f"Duplicate SEQ={seq}; bytes not delivered twice.",z.id)
                elif len(chunk)>rwnd():
                    event("tcp_window",f"Receive buffer rejected SEQ={seq}; rwnd={rwnd()}.",z.id)
                else:
                    ooo[seq]=chunk
                    if seq!=expected: event("tcp_buffer",f"Buffered out-of-order SEQ={seq} LEN={len(chunk)}; ACK remains {expected}.",z.id)
                    while expected in ooo:
                        part=ooo.pop(expected)
                        received.extend(part)
                        expected+=len(part)
                        if not z.tcp_auto_read: setattr(conn,last+"_unread",getattr(conn,last+"_unread")+len(part))
                        event("tcp_data",f"Accepted {len(part)} bytes; next expected SEQ={expected}",z.id)
                    setattr(conn,last+"_expected",expected)
                return (expected,rwnd())
            def acknowledge(reply):
                expected,window=reply
                ack=TCPSegment(zp,ap,("ACK",),getattr(conn,last+"_next"),expected,window=window)
                conn.ack_attempts+=1
                try:
                    self._tcp_wire(z,a,ack,trace)
                    if z.tcp_ack_loss and conn.ack_attempts%z.tcp_ack_loss==0:
                        conn.ack_dropped+=1
                        event("drop",f"Controlled TCP ACK loss ACK={expected} before sender acceptance.",a.id)
                        return
                    old=getattr(conn,first+"_acked")
                    old_window=getattr(conn,first+"_peer_window")
                    if expected>=old:
                        setattr(conn,first+"_acked",expected)
                        setattr(conn,first+"_peer_window",window)
                    conn.simulated_ms+=1
                    if reno is not None:
                        if expected>old:
                            congestion(reno.advance(expected-old,expected))
                        elif expected==old and getattr(conn,first+"_next")>old and (window==old_window or window<old_window):
                            # Buffered out-of-order bytes reduce this model’s advertised free capacity; count these gap ACKs, not standalone window updates.
                            reno.duplicate_acks+=1
                            if reno.recovery:
                                reno.cwnd+=reno.mss
                                congestion("additional duplicate ACK")
                            else: congestion(f"duplicate ACK {reno.duplicate_acks}")
                    event("tcp_ack",f"Cumulative ACK={expected}; rwnd={window}; bytes in flight={getattr(conn,first+'_next')-getattr(conn,first+'_acked')}",a.id)
                except ValueError as exc:
                    event("drop",f"TCP ACK forwarding failed: {exc}",a.id)
            while pending:
                base=getattr(conn,first+"_next")
                cap=a.tcp_send_window or (65535 if reno is not None else a.tcp_mss)
                limit=min(cap,getattr(conn,first+"_peer_window"),len(pending),max(1,int(reno.cwnd)) if reno is not None else 65535)
                if limit==0:
                    msg=f"TCP zero window: {len(pending)} bytes pending; receiver tcp read then sender tcp resume."
                    event("tcp_window",msg,a.id)
                    return SimulationResult(True,[f"TCP connection {conn.id}: {initial-len(pending)} bytes acknowledged.",msg],trace,list(self.events))
                batch=bytes(pending[:limit])
                outstanding={}
                replies=[]
                started=True
                for offset in range(0,len(batch),a.tcp_mss):
                    chunk=batch[offset:offset+a.tcp_mss]
                    seq=base+offset
                    outstanding[seq]=chunk
                    setattr(conn,first+"_next",seq+len(chunk))
                    flight=getattr(conn,first+"_next")-getattr(conn,first+"_acked")
                    conn.peak_flight=max(conn.peak_flight,flight)
                    event("tcp_window",f"Send SEQ={seq}; bytes in flight={flight}; send limit={limit}.",a.id)
                    reply=deliver(seq,chunk)
                    if reply is not None: replies.append(reply)
                for reply in replies:
                    acknowledge(reply)
                    if reno is not None and not reno.recovery and reno.duplicate_acks>=3:
                        missing=getattr(conn,first+"_acked")
                        if missing in outstanding and missing<getattr(conn,first+"_next"):
                            reno.fast(getattr(conn,first+"_next")-missing,getattr(conn,first+"_next"))
                            congestion("fast retransmit after three duplicate ACKs")
                            recovered=deliver(missing,outstanding[missing],True)
                            if recovered is not None: acknowledge(recovered)
                end=base+len(batch)
                attempts={}
                while getattr(conn,first+"_acked")<end:
                    seq=getattr(conn,first+"_acked")
                    if seq not in outstanding: raise ValueError("Invalid cumulative acknowledgment.")
                    attempts[seq]=attempts.get(seq,0)+1
                    conn.timeouts+=1
                    conn.simulated_ms+=1000
                    if reno is not None:
                        reno.timeout(getattr(conn,first+"_next")-seq)
                        congestion("retransmission timeout")
                    event("tcp_timeout",f"Simulated retransmission timeout (1000 ms), SEQ={seq}",a.id)
                    if attempts[seq]>=5: raise ValueError("Retry limit reached; connection requires abort.")
                    reply=deliver(seq,outstanding[seq],True)
                    if reply is not None: acknowledge(reply)
                del pending[:len(batch)]
            return SimulationResult(True,[f"TCP connection {conn.id}: {initial} bytes acknowledged.",*self.tcp_statistics_lines(a)],trace,list(self.events))
        except (ValueError,KeyError) as exc:
            if started and conn is not None: self._tcp_state(conn,first,"ERROR",trace)
            msg=f"TCP send failed: {exc}"
            event("drop",msg,device_id)
            return SimulationResult(False,[msg],trace,list(self.events))
