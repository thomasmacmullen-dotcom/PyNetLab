# Transport laboratory teaching guide

## Objectives
Compare UDP best effort with TCP stateful reliable delivery; explain cumulative ACKs, flow control, congestion control and recovery using exported traces.

## Suggested 90-minute session
1. Labs 33–35 (15 min): configure UDP listener, inspect received datagrams and closed-port ICMP; compare loss.
2. Labs 36–39 and 45 (20 min): handshake, refusal, segmentation, retransmission and close.
3. Labs 40–41 (20 min): compare send limits and receiver capacity. Use tcp read and tcp resume after zero window.
4. Labs 42–44 (20 min): compare slow start, avoidance and fast retransmit; export CSV. Open Teaching > Transport status, select the client direction and inspect actual cwnd and ssthresh history.
5. Lab 46 (15 min): renew both PCs, resolve web.campus.test, send UDP to 192.168.30.2:9000, connect TCP to 192.168.30.2:8080 and send 40 ASCII bytes from PC 1. Inspect fast retransmit and receiver data. Close connections.

## Assessment (100 points)
Configuration 25; protocol reasoning 30; troubleshooting 30; exported evidence 15. Require predictions before commands and explanations after observations. Save project configuration separately from trace and CSV evidence; runtime data is not saved.

## Scope
Deterministic educational batches, simplified single-loss Reno, fixed timeout, controlled endpoint acceptance loss, explicit zero-window resume, no real sockets or live protocol timers. Native chart shows recorded simulated time in milliseconds, window in bytes. Initial settings should be set before connection establishment.
