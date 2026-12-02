# The t4g.nano analysis of 2026-10-20

The model of the production t4g.nano, the design it asked for, and the measurements behind both.
These write-ups lived on the branches `perf-analysis` and `xdp-spike` and moved here on 2026-12-02 when those branches were retired.

| file | what it is | source commit |
|---|---|---|
| NANO_MODEL.md | per-primitive CPU costs of the nano against a c6g.large, where the two differ (cross-vCPU wakes, contended lines, the cold start), the IRQ placement and AF_XDP experiments, and the rig-to-nano transform | febfe0b76, b2cecaf4c |
| OPTIMIZED_DESIGN.md | where a move's cycles go on the real nano (the prof2_hum2_NOW profile, section 1) and the server design ranked against that model | febfe0b76, 09f1cf1a1, b2cecaf4c |
| APPLY_RECORD_FLOOR.md | the rule application and the move record against a 500 ns target | abd86a87c |
| CAST_DELTAS.md | whether the per-viewer cast can drop its boards: a 0xC2 delta cast of the move list | af4117fd1 |
| move_path_verdicts.md | Fable's verdicts on the move path, the human-pace cost, and the preliminary rig | be9245255 |
| design_inline_and_one_owner.md | the inline move and one-owner design | be9245255 |
| graviton/tables.md | the real Graviton2 matrix, BASE 5d5ef505b against main 4aa1c22e3, epoll and io_uring, 45 runs | be9245255 |
| rig/final_rig.md, rig/tables.md | the Docker arm64 rig matrix, BASE against NOW, 45 runs | be9245255 |
| XDP_RESULTS.md | the AF_XDP + lwIP spike's 148-run results on a t4g.nano | 40af04231 |
| XDP_DECISION.md | the decision record: AF_XDP + lwIP rejected, and what production uses instead | this move |

The calbench suite and its five-pass t4g.nano and c6g.large results are in c_base/bench/calib/.
The raw run output (per-run results lines, perf, bpf and smaps captures, server logs, the profile's reports, the spike's prototype code and logs) was not kept.
Every number a conclusion rests on is in these files.
Paths in them that start with `scratchpad/`, `final/` or a worktree were session files of the agents that wrote them and were never committed; they name the source, and the tables here carry its numbers.
