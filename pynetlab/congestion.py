"""Simplified deterministic TCP Reno, with byte-oriented windows and per-direction history."""
from dataclasses import dataclass,field
from .services import HOST_TYPES
import csv
import io

def configure_congestion(device,mode="off",initial=1,threshold=16,drop_once=0):
    if mode not in ("off","reno"): raise ValueError("Congestion mode must be off or reno.")
    if any(type(v) is not int or not 1<=v<=128 for v in (initial,threshold)): raise ValueError("Initial cwnd and ssthresh must be 1–128 MSS.")
    if type(drop_once) is not int or not 0<=drop_once<=16384: raise ValueError("Drop-once attempt must be 0–16384.")
    if device.device_type not in HOST_TYPES and (mode,initial,threshold,drop_once)!=("off",1,16,0): raise ValueError("Congestion settings require a host.")
    device.tcp_congestion=mode
    device.tcp_initial_cwnd=initial
    device.tcp_ssthresh=threshold
    device.tcp_drop_once=drop_once

@dataclass
class Reno:
    mss:int
    cwnd:float
    ssthresh:float
    history:list=field(default_factory=list)
    duplicate_acks:int=0
    fast_retransmits:int=0
    recovery:bool=False
    recovery_end:int=0
    attempts:int=0
    drop_consumed:bool=False

    @property
    def phase(self):
        return "fast recovery" if self.recovery else "slow start" if self.cwnd<self.ssthresh else "congestion avoidance"

    def record(self,time,reason,ack,flight):
        row=(time,reason,round(self.cwnd,3),round(self.ssthresh,3),self.phase,ack,flight)
        self.history.append(row)
        # Bound educational history, retaining newest observations.
        if len(self.history)>20000: del self.history[:-20000]
        return row

    def advance(self,new_bytes,ack):
        self.duplicate_acks=0
        if self.recovery:
            # Single-loss Reno model; partial ACK exits recovery, unlike NewReno.
            self.cwnd=self.ssthresh
            self.recovery=False
            return "exit fast recovery"
        if self.cwnd<self.ssthresh:
            self.cwnd+=min(new_bytes,self.mss)
            return "slow start ACK"
        self.cwnd+=self.mss*min(new_bytes,self.mss)/self.cwnd
        return "congestion avoidance ACK"

    def fast(self,flight,end):
        self.ssthresh=max(2*self.mss,flight/2)
        self.cwnd=self.ssthresh+3*self.mss
        self.recovery=True
        self.recovery_end=end
        self.fast_retransmits+=1

    def timeout(self,flight):
        self.ssthresh=max(2*self.mss,flight/2)
        self.cwnd=float(self.mss)
        self.duplicate_acks=0
        self.recovery=False

def new_reno(device):
    if device.tcp_congestion!="reno": return None
    return Reno(device.tcp_mss,float(device.tcp_initial_cwnd*device.tcp_mss),float(device.tcp_ssthresh*device.tcp_mss))

class CongestionTCP:
    def tcp_congestion_lines(self,device,history=False):
        rows=[]
        for c in self.tcp_connections.values():
            if device.id not in (c.client_id,c.server_id): continue
            side="client" if device.id==c.client_id else "server"
            state=getattr(c,side+"_reno")
            if state is None:
                rows.append(f"ID {c.id}: congestion control off.")
                continue
            rows.append(f"ID {c.id}: Reno; cwnd {state.cwnd:.2f} bytes ({state.cwnd/state.mss:.2f} MSS); ssthresh {state.ssthresh:.2f} bytes; {state.phase}; fast retransmits {state.fast_retransmits}")
            if history:
                rows.extend(f"t={ms} ms; {reason}; cwnd={cw}; ssthresh={ss}; {phase}; ACK={ack}; flight={flight}" for ms,reason,cw,ss,phase,ack,flight in state.history)
        return rows or ["No TCP connections."]

    def tcp_congestion_csv(self):
        out=io.StringIO(newline="")
        writer=csv.writer(out)
        writer.writerow(("connection_id","direction","simulated_ms","event","cwnd_bytes","ssthresh_bytes","phase","ack","bytes_in_flight","mss_bytes"))
        for c in self.tcp_connections.values():
            for side in ("client","server"):
                state=getattr(c,side+"_reno")
                if state:
                    for row in state.history: writer.writerow((c.id,side,*row,state.mss))
        return out.getvalue()
