# Decision: AF_XDP + lwIP in cbase - no

Decided 2026-10-20 on the spike's measurements; recorded here 2026-12-02 when the `xdp-spike` branch was retired.

## The question

Can a user-space TCP stack (lwIP 2.2.1) on an AF_XDP socket cut the network cost of a move on the production t4g.nano from the kernel's 100+ us to about 10-15 us, and is that worth building into cbase in place of Linux TCP?

## Verdict

No.
AF_XDP works on the nano, and it saves CPU, but the saving is small in absolute terms at production's pace, it leaves the dominant cost (the cold start of a parked vCPU) untouched, and lwIP's loss recovery lost moves under conditions Linux TCP rode out.
cbase keeps the kernel's TCP.

Sources: the spike's prototype and results, commits 3525fff68 (prototype), fd021a3ca (harness fix) and 40af04231 (148-run AWS results and RESULTS.md, kept here as XDP_RESULTS.md); the fold-in to the model and the design, commit b2cecaf4c (NANO_MODEL.md 1.6, OPTIMIZED_DESIGN.md section 10).

## The numbers that decided it

From XDP_RESULTS.md (t4g.nano, kernel 6.18, ENA 2.17.4g, a c7g.large client, mean of 3 repetitions):

| | kernel TCP | AF_XDP + lwIP |
|---|---|---|
| box CPU per move at human pace (about 100 moves/s), K=2 / K=8 | 118 / 188 us | 83 / 112 us |
| context switches per move, K=2 / K=8 | 0.95 / 0.95 | 2.09 / 2.78 |
| idle exits per move, K=2 / K=8 | 6.8 / 9.7 | 5.8 / 8.7 |
| move p50 at human pace, K=2, spin 0 | 193 us | 175 us |
| box CPU per move warm (saturation), K=2 / K=8, spin 0 | 10.5 / 32.6 us | 6.6 / 24.3 us |
| whole-box CPU at 100 moves/s | 0.57 to 1.18% | 0.47 to 0.81% |
| server CPU at idle with 300 connections | 7 to 11 us/s | 254 to 275 us/s (lwIP's 250 ms timer) |
| moves lost after the nano's network allowance ran out (32 Mbit/s shaping) | 0 (p99 311 ms) | 89 and 16, after a 10 s drain |
| p99 with 1% outbound loss | (Linux: 200 ms minimum RTO) | 1.5 s (no SACK, 500 ms timer tick) |

- The hypothesis of 10-15 us per move fails at human pace: the move still costs 83 to 146 us of box CPU, because every move arrives at a parked vCPU and the cold start stays.
- The saving, 26 to 76 us per move (25 to 40%), is mostly softirq; at production's few moves a minute it is nothing, and at 100 moves/s both stacks sit far under the t4g.nano's 5% per vCPU credit baseline.
- lwIP wakes the server for every client ACK that the kernel absorbs in softirq.
- XDP itself costs nothing measurable (the kernel backend with the XDP program attached is within noise of the plain one).

## What building it would have taken

The IO layer rebuilt on lwIP callbacks for every connection, HTTP upgrade and WebSocket frame; TCP hardening cbase would then own (SACK, RACK/TLP or a finer timer, window scaling, keepalive, SYN-flood protection, PMTU, fuzzing); IPv6 neighbour discovery; an XDP program and an MTU capped at 3502 on the production NIC; a second TCP stack on the box with its own tools in place of `ss`, `tcpdump` at the socket and the kernel's TCP stats.
That is a large, permanent surface for a saving production does not need.

## What production uses instead

Linux TCP with epoll, and interrupt placement set by provisioning:

- The IRQ and pinning experiment of 2026-10-20 (NANO_MODEL.md 2.8, 98 runs over seven placements) found that no placement moves latency, box CPU or credits at human pace; the one gain was C2 (the loop alone on one vCPU, every other server thread on the other), worth +6% moves/s, -11% box CPU per move and -30% push p95 at saturation only, which became the CBASE_LOOP_CPU / CBASE_BG_CPU knob (OPTIMIZED_DESIGN.md section 9, step 5).
- The nano campaign of 2026-11 (foolish/docs/memtest/nano-2026-11/campaign/NOTES.md, "where the ENA interrupts go") showed irqbalance moving the two ENA queue interrupts between boots, an uncontrolled plus or minus 10% at saturation.
  Commit b347e977e set `CBASE_VM_IRQ = split` in foolish/cbase.conf: one queue's interrupt on each vCPU and irqbalance stopped, which costs nothing at human pace and makes the box deterministic.
- io_uring batched sends, the other lever the spike named, were measured and are off on the nano (OPTIMIZED_DESIGN.md section 6).

## What would make it worth revisiting

- Production at sustained saturation, where the warm saving (a third to a half of the per-move network cost, syscalls 3 to 0.7 per move at K=2) turns into throughput that a bigger instance cannot buy more cheaply.
- A user-space TCP with Linux-grade loss recovery (SACK, RACK-TLP, a 200 ms minimum RTO) that cbase can adopt without owning it.
- A box where the ENA XDP MTU cap of 3502 and the out-of-tree driver's zero-copy path are not a coupling risk.
Any revisit starts by reading `bw_out_allowance_exceeded` at the end of every run, which the spike did not, and by parallelising the load client, which bounded the spike's spin-0 saturation throughput.
