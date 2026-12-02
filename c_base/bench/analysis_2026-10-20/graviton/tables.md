# Real Graviton2 matrix: BASE 5d5ef505b against NOW (main 4aa1c22e3), epoll and io_uring

Run 2026-10-20 in AWS: the server on a t4g.nano (unlimited credits, production defaults, the root gp3 volume), the load on a c7g.2xlarge, 45 runs (3 rounds x 5 scenarios x BASE, NOW and NOW+uring), each cell the median of 3 with the range in brackets.
The c6g.large side runs (same Neoverse N1 core, full PMU) supplied the instruction counts that NANO_MODEL.md section 2.3 uses.
The per-run output (results.txt, the run directories with perf, bpf, smaps and server logs, and the profile prof2_hum2_NOW) was not kept; OPTIMIZED_DESIGN.md section 1 carries the profile's breakdown.

Measurement notes that any rerun on this box must respect:
- A burstable Graviton exposes only the cycle counter: `instructions` and the other PMU events read as unsupported on the t4g.nano, so IPC comes from a c6g.large running the same build.
- The t4g.nano guest has no cpuidle driver, so idle exits are counted from the `power:cpu_idle` tracepoint (state == -1) across both vCPUs.
- The root filesystem is XFS: per-file bytes come from `xfs:xfs_file_buffered_write` by inode; the journal is mmapped and shows up only as dirtied pages, so the windowed device bytes from the NVMe diskstats are the robust disk number.
- A nano load box cannot saturate the server; the load box is a c7g.2xlarge.
- `perf stat` inflates task-clock on the nano (the hypervisor emulates the PMU; NANO_MODEL.md 2.5), so cycles / 2.5 GHz is the honest CPU per move.

### hum2: 192 two-player games, human pace (think 2-4 s)

runs: BASE 3, NOW 3, NOW+uring 3; backends seen: BASE ['epoll-implicit'], NOW ['epoll'], NOW+uring ['io_uring']

| metric | BASE | NOW | NOW+uring |
|---|---|---|---|
| task-clock µs/move | 325.6 [321.3-327.0] | 116.0 [115.2-120.3] | 123.8 [119.3-129.8] |
| utime+stime µs/move (/proc) | 338.5 [334.5-343.2] | 124.3 [123.3-128.4] | 131.3 [128.0-138.7] |
| cycles/move | 596343 [591542-597384] | 208220 [208001-217525] | 222771 [217921-237100] |
| cycles / task-clock (GHz) | 1.83 [1.82-1.84] | 1.81 [1.79-1.81] | 1.83 [1.80-1.83] |
| syscalls/move | 21.68 [21.43-21.85] | 3.92 [3.91-3.92] | 1.97 [1.96-1.98] |
| context switches/move (perf) | 3.01 [3.01-3.16] | 0.95 | 0.96 [0.95-0.96] |
| voluntary cs/move (/proc) | 2.99 [2.98-3.06] | 0.95 | 0.96 [0.94-0.96] |
| involuntary cs/move (/proc) | 0.03 [0.03-0.11] | 0.00 | 0.00 |
| cpu-migrations/move | 0.124 [0.120-0.131] | 0.004 [0.002-0.005] | 0.004 [0.000-0.006] |
| idle exits/move (both vCPUs) | 8.89 [8.84-9.12] | 6.48 [6.45-6.53] | 6.55 [6.45-6.65] |
| idle exits/s | 871 [870-892] | 639 [630-642] | 643 [636-647] |
| server cores used | 0.032 [0.031-0.032] | 0.011 [0.011-0.012] | 0.012 [0.012-0.013] |
| moves/s | 98 [98-98] | 98 [98-98] | 98 [97-99] |
| moves in window | 3627 [3624-3741] | 3649 [3619-3739] | 3635 [3602-3750] |
| move p50 ms | 0.563 [0.558-0.565] | 0.333 [0.333-0.344] | 0.345 [0.339-0.355] |
| move p95 ms | 0.732 [0.731-0.758] | 0.413 [0.408-0.417] | 0.424 [0.414-0.430] |
| move p99 ms | 1.101 [1.075-1.284] | 0.485 [0.476-0.509] | 0.509 [0.472-0.537] |
| move max ms | 10.8 [10.3-12.8] | 7.7 [5.2-14.8] | 7.2 [6.0-9.2] |
| push p50 ms | 0.560 [0.554-0.563] | 0.341 [0.341-0.352] | 0.345 [0.339-0.355] |
| push p95 ms | 0.712 [0.708-0.724] | 0.422 [0.419-0.430] | 0.421 [0.414-0.430] |
| push p99 ms | 1.074 [0.985-1.174] | 0.502 [0.482-0.516] | 0.493 [0.471-0.525] |
| push max ms | 10.9 [10.2-12.8] | 7.7 [5.2-14.8] | 7.2 [6.1-9.3] |
| lost pushes | 0 | 0 | 0 |
| journal B/move (page-cache pages dirtied x 4096) | 0 | 1 | 1 |
| WAL B/move (bytes written) | 9293 [9281-9302] | 0 | 0 |
| main db B/move (checkpoint writes) | 1235 [1231-1290] | 0 | 0 |
| device bytes written/move (nvme, windowed) | 10949 [10010-12726] | 1322 [1283-1339] | 1343 [1341-1432] |
| journal logical B/record (whole run) | - | 189.1 [189.0-190.1] | 189.6 [188.5-190.0] |
| RSS max in window (MB) | 10.5 [9.9-10.6] | 12.9 [12.7-12.9] | 13.5 [13.4-13.5] |
| RSS high-water (MB) | 10.2 [9.9-10.4] | 12.7 [12.5-12.7] | 13.3 [13.2-13.4] |
| threads | 5 | 6 | 6 |
| refused moves in window | 0 | 0 | 0 |
| steal ticks in window | 7 [6-8] | 10 [8-12] | 14 [6-14] |
| window s | 37.0 [37.0-38.0] | 37.0 [37.0-38.0] | 37.0 [37.0-38.0] |
| sign-up s (outside window) | 15.2 [14.8-18.9] | 15.0 [15.0-15.2] | 15.1 [14.8-15.2] |

### sat2: 192 two-player games, saturation (think 0-1 ms)

runs: BASE 3, NOW 3, NOW+uring 3; backends seen: BASE ['epoll-implicit'], NOW ['epoll'], NOW+uring ['io_uring']

| metric | BASE | NOW | NOW+uring |
|---|---|---|---|
| task-clock µs/move | 164.1 [159.0-167.5] | 60.9 [56.7-61.4] | 66.2 [60.8-74.9] |
| utime+stime µs/move (/proc) | 168.3 [162.4-172.9] | 63.0 [58.8-63.3] | 69.1 [62.6-78.9] |
| cycles/move | 308616 [301264-314831] | 118505 [110477-118930] | 121089 [115524-130051] |
| cycles / task-clock (GHz) | 1.88 [1.88-1.89] | 1.95 [1.93-1.95] | 1.83 [1.74-1.90] |
| syscalls/move | 28.27 [26.75-28.32] | 5.69 [5.55-5.71] | 4.41 [3.98-5.10] |
| context switches/move (perf) | 1.57 [1.52-1.69] | 0.52 [0.50-0.53] | 0.78 [0.60-1.02] |
| voluntary cs/move (/proc) | 1.30 [1.27-1.36] | 0.40 [0.38-0.41] | 0.60 [0.46-0.78] |
| involuntary cs/move (/proc) | 0.28 [0.25-0.33] | 0.12 [0.12-0.13] | 0.18 [0.14-0.23] |
| cpu-migrations/move | 0.008 [0.005-0.018] | 0.003 [0.002-0.005] | 0.003 [0.002-0.003] |
| idle exits/move (both vCPUs) | 0.84 [0.79-0.87] | 0.33 [0.30-0.34] | 0.33 [0.26-0.40] |
| idle exits/s | 7402 [6957-7945] | 7527 [7103-8178] | 6811 [6154-7196] |
| server cores used | 1.459 [1.445-1.472] | 1.398 [1.352-1.425] | 1.381 [1.360-1.418] |
| moves/s | 8805 [8785-9174] | 23396 [22770-23830] | 20875 [18148-23311] |
| moves in window | 141054 [140772-147005] | 374845 [342108-381768] | 334375 [290757-373655] |
| move p50 ms | 29.614 [27.876-30.253] | 5.273 [4.321-5.417] | 7.305 [6.318-7.686] |
| move p95 ms | 54.061 [52.253-54.362] | 32.610 [31.999-33.185] | 33.513 [33.079-34.435] |
| move p99 ms | 61.501 [59.993-80.570] | 47.861 [43.436-50.669] | 60.763 [46.057-67.084] |
| move max ms | 186.0 [175.2-205.5] | 550.8 [350.4-777.0] | 632.3 [602.9-674.8] |
| push p50 ms | 29.104 [27.470-29.858] | 5.863 [3.818-6.231] | 6.779 [5.969-6.909] |
| push p95 ms | 53.195 [51.800-53.820] | 31.171 [30.934-32.090] | 32.596 [31.870-33.661] |
| push p99 ms | 61.201 [59.672-80.018] | 41.086 [39.098-45.206] | 54.860 [43.863-64.181] |
| push max ms | 3387.9 [3128.9-3521.9] | 3316.5 [3220.3-3833.4] | 3252.0 [3153.8-4392.9] |
| lost pushes | 0 | 1 [0-5] | 0 [0-1] |
| journal B/move (page-cache pages dirtied x 4096) | 0 | 3 | 3 |
| WAL B/move (bytes written) | 9716 [9692-9739] | 890 [888-896] | 928 [908-931] |
| main db B/move (checkpoint writes) | 4001 [3987-4034] | 422 [415-433] | 451 [439-453] |
| device bytes written/move (nvme, windowed) | 10584 [10558-10593] | 1166 [1159-1188] | 1292 [1271-1298] |
| journal logical B/record (whole run) | - | 54.6 [54.4-54.7] | 57.5 [57.3-57.8] |
| RSS max in window (MB) | 13.8 [13.4-13.8] | 67.8 [67.3-68.6] | 67.4 [66.8-67.6] |
| RSS high-water (MB) | 14.1 [13.7-14.1] | 69.3 [68.4-70.3] | 68.0 [67.5-68.0] |
| threads | 5 | 6 | 6 |
| refused moves in window | 0 | 0 | 0 |
| steal ticks in window | 31 [9-34] | 16 [12-35] | 22 [15-48] |
| window s | 16.0 | 16.0 [15.0-16.0] | 16.0 [16.0-16.0] |
| sign-up s (outside window) | 14.8 [14.8-15.1] | 15.0 [15.0-15.1] | 14.8 [14.8-15.0] |

### hum8: 48 eight-player tables + 3 spectators each, human pace

runs: BASE 3, NOW 3, NOW+uring 3; backends seen: BASE ['epoll-implicit'], NOW ['epoll'], NOW+uring ['io_uring']

| metric | BASE | NOW | NOW+uring |
|---|---|---|---|
| task-clock µs/move | 453.7 [436.1-455.5] | 158.3 [154.4-158.8] | 163.3 [160.1-165.9] |
| utime+stime µs/move (/proc) | 468.3 [444.2-468.5] | 164.2 [162.4-168.1] | 172.9 [168.0-178.4] |
| cycles/move | 888165 [853594-890737] | 311014 [304141-312026] | 323388 [318408-328424] |
| cycles / task-clock (GHz) | 1.96 [1.95-1.96] | 1.97 [1.97-1.97] | 1.98 [1.98-1.99] |
| syscalls/move | 37.95 [36.41-38.41] | 11.47 [11.37-11.55] | 1.94 [1.93-1.95] |
| context switches/move (perf) | 3.11 [3.05-3.19] | 0.87 [0.87-0.88] | 0.87 [0.86-0.88] |
| voluntary cs/move (/proc) | 3.05 [2.97-3.10] | 0.87 [0.87-0.88] | 0.86 [0.86-0.88] |
| involuntary cs/move (/proc) | 0.07 [0.06-0.10] | 0.00 | 0.00 |
| cpu-migrations/move | 0.215 [0.197-0.260] | 0.002 [0.002-0.003] | 0.002 [0.002-0.003] |
| idle exits/move (both vCPUs) | 11.51 [11.40-11.69] | 9.06 [9.00-9.31] | 9.52 [9.21-9.74] |
| idle exits/s | 960 [937-980] | 761 [748-764] | 765 [760-806] |
| server cores used | 0.037 [0.036-0.039] | 0.013 | 0.014 [0.013-0.014] |
| moves/s | 82 [82-85] | 82 [82-85] | 82 [80-83] |
| moves in window | 3045 [3043-3153] | 3132 [3039-3140] | 3057 [2976-3066] |
| move p50 ms | 0.704 [0.690-0.706] | 0.366 [0.363-0.373] | 0.406 [0.404-0.408] |
| move p95 ms | 0.997 [0.946-1.046] | 0.445 [0.443-0.446] | 0.490 [0.488-0.494] |
| move p99 ms | 1.515 [1.339-1.631] | 0.502 [0.496-0.502] | 0.545 [0.533-0.568] |
| move max ms | 10.8 [5.2-12.0] | 7.2 [4.5-8.6] | 4.9 [0.6-8.5] |
| push p50 ms | 0.664 [0.662-0.676] | 0.403 [0.401-0.411] | 0.411 [0.408-0.411] |
| push p95 ms | 0.860 [0.850-0.896] | 0.494 [0.489-0.496] | 0.495 [0.488-0.499] |
| push p99 ms | 1.369 [1.176-1.484] | 0.556 [0.551-0.557] | 0.549 [0.531-0.575] |
| push max ms | 10.9 [5.3-12.1] | 7.3 [4.7-8.8] | 5.0 [0.7-8.6] |
| lost pushes | 0 | 0 | 0 |
| journal B/move (page-cache pages dirtied x 4096) | 0 | 3 | 3 |
| WAL B/move (bytes written) | 9126 [9002-9139] | 0 | 0 |
| main db B/move (checkpoint writes) | 409 [407-412] | 0 | 0 |
| device bytes written/move (nvme, windowed) | 10113 [9924-10405] | 1612 [1541-1744] | 1489 [1486-1604] |
| journal logical B/record (whole run) | - | 266.1 [260.9-267.9] | 264.5 [262.6-271.4] |
| RSS max in window (MB) | 10.3 [10.2-10.6] | 14.2 [14.1-14.6] | 15.0 [14.8-15.1] |
| RSS high-water (MB) | 10.9 [10.2-11.4] | 14.1 [13.9-14.4] | 14.8 [14.7-14.9] |
| threads | 5 | 6 | 6 |
| refused moves in window | 0 | 0 | 0 |
| steal ticks in window | 11 [7-15] | 7 [6-8] | 5 [1-8] |
| window s | 37.0 | 37.0 [37.0-38.0] | 37.0 |
| sign-up s (outside window) | 20.5 [20.5-20.7] | 20.7 [20.5-21.1] | 20.7 [20.5-20.9] |

### sat8: 48 eight-player tables + 3 spectators each, saturation

runs: BASE 3, NOW 3, NOW+uring 3; backends seen: BASE ['epoll-implicit'], NOW ['epoll'], NOW+uring ['io_uring']

| metric | BASE | NOW | NOW+uring |
|---|---|---|---|
| task-clock µs/move | 232.7 [227.3-235.2] | 60.9 [59.2-61.0] | 56.6 [55.3-59.2] |
| utime+stime µs/move (/proc) | 237.5 [231.8-239.8] | 61.2 [59.5-61.3] | 54.6 [53.6-57.1] |
| cycles/move | 467957 [457232-473920] | 139999 [136227-140000] | 131572 [129872-137606] |
| cycles / task-clock (GHz) | 2.01 [2.01-2.02] | 2.30 [2.30-2.30] | 2.33 [2.33-2.35] |
| syscalls/move | 47.96 [47.75-50.04] | 6.15 [6.11-6.16] | 1.93 [1.90-1.93] |
| context switches/move (perf) | 1.53 [1.51-1.54] | 0.11 [0.10-0.11] | 0.10 |
| voluntary cs/move (/proc) | 1.24 [1.23-1.26] | 0.08 [0.07-0.08] | 0.07 [0.07-0.08] |
| involuntary cs/move (/proc) | 0.29 [0.28-0.29] | 0.03 | 0.03 [0.02-0.03] |
| cpu-migrations/move | 0.011 [0.009-0.012] | 0.000 | 0.000 [0.000-0.001] |
| idle exits/move (both vCPUs) | 0.81 [0.81-0.82] | 0.63 [0.61-0.63] | 0.35 [0.32-0.35] |
| idle exits/s | 5590 [5586-5695] | 12400 [12050-12897] | 7058 [6815-7567] |
| server cores used | 1.606 [1.595-1.611] | 1.208 [1.206-1.209] | 1.210 [1.206-1.211] |
| moves/s | 6902 [6852-7017] | 19830 [19790-20406] | 21374 [20379-21885] |
| moves in window | 110560 [109770-112425] | 317684 [317065-326910] | 342438 [326609-350600] |
| move p50 ms | 22.481 [22.371-22.804] | 5.165 [5.012-5.186] | 6.658 [6.537-6.984] |
| move p95 ms | 30.762 [29.967-30.821] | 9.700 [9.371-9.777] | 10.519 [10.094-11.058] |
| move p99 ms | 37.832 [37.666-38.226] | 13.112 [11.146-13.167] | 12.525 [11.604-12.794] |
| move max ms | 115.8 [115.4-119.8] | 94.6 [85.7-108.6] | 162.9 [79.0-172.0] |
| push p50 ms | 20.704 [20.571-21.050] | 6.029 [5.868-6.155] | 6.269 [6.217-6.685] |
| push p95 ms | 28.873 [28.164-29.039] | 10.639 [10.336-10.687] | 9.575 [9.499-10.277] |
| push p99 ms | 35.922 [35.900-36.485] | 12.661 [12.251-12.675] | 11.133 [10.848-11.800] |
| push max ms | 5205.3 [4194.1-5267.1] | 1879.3 [1863.4-2132.8] | 1824.0 [1714.7-1964.1] |
| lost pushes | 0 | 2 | 0 [0-1] |
| journal B/move (page-cache pages dirtied x 4096) | 0 | 3 | 3 |
| WAL B/move (bytes written) | 8319 [8274-8329] | 333 [333-335] | 341 [335-342] |
| main db B/move (checkpoint writes) | 1339 [1331-1353] | 119 [116-119] | 122 [120-124] |
| device bytes written/move (nvme, windowed) | 8657 [8606-8669] | 420 [412-454] | 411 [396-412] |
| journal logical B/record (whole run) | - | 57.0 [56.6-57.1] | 57.7 [57.4-57.7] |
| RSS max in window (MB) | 15.0 [14.3-15.4] | 44.2 [43.7-45.7] | 49.5 [47.5-50.5] |
| RSS high-water (MB) | 15.9 [15.9-15.9] | 49.0 [48.3-49.4] | 51.2 [50.9-51.6] |
| threads | 5 | 6 | 6 |
| refused moves in window | 0 | 0 | 0 |
| steal ticks in window | 8 [5-14] | 12 [5-14] | 27 [3-28] |
| window s | 16.0 | 16.0 | 16.0 [16.0-16.0] |
| sign-up s (outside window) | 20.7 [20.5-20.7] | 20.7 [20.5-21.3] | 20.7 [20.5-20.7] |

### bot: 192 tables, one human (think 2-4 s) against one octogen bot, CBASE_BOT_SPEEDUP=100

runs: BASE 3, NOW 3, NOW+uring 3; backends seen: BASE ['epoll-implicit'], NOW ['epoll'], NOW+uring ['io_uring']

| metric | BASE | NOW | NOW+uring |
|---|---|---|---|
| task-clock µs/table version | 18974.6 [18506.8-19076.9] | 18542.9 [18279.4-19037.2] | 18905.8 [18235.1-19394.0] |
| utime+stime µs/table version | 19019.5 [18544.9-19119.2] | 18484.6 [18288.6-19038.0] | 18915.9 [18215.6-19401.8] |
| cycles/table version | 47047023 [45806612-47252178] | 45931232 [45501998-47360625] | 47024592 [45197131-48166278] |
| cycles / task-clock (GHz) | 2.48 [2.48-2.48] | 2.49 [2.48-2.49] | 2.48 [2.48-2.49] |
| syscalls/table version | 28.51 [28.48-28.67] | 5.40 [5.38-5.50] | 4.50 [4.48-4.51] |
| context switches/table version | 6.42 [6.39-6.49] | 1.96 [1.94-1.98] | 2.00 [1.98-2.01] |
| voluntary cs/table version | 4.09 [4.06-4.09] | 1.88 [1.87-1.93] | 1.93 [1.91-1.94] |
| involuntary cs/table version | 2.34 [2.33-2.38] | 0.06 [0.05-0.09] | 0.07 [0.06-0.08] |
| cpu-migrations/table version | 0.002 [0.000-0.002] | 0.009 [0.000-0.009] | 0.005 [0.001-0.005] |
| idle exits/table version | 4.00 [3.17-4.03] | 4.86 [4.60-4.87] | 4.06 [3.97-4.86] |
| idle exits/s | 213 [174-216] | 257 [253-264] | 219 [216-252] |
| server cores used | 1.017 | 1.005 | 1.005 [1.005-1.006] |
| human moves/s | 33 [33-34] | 34 [32-34] | 32 [32-34] |
| human moves in window | 1082 [1063-1091] | 1080 [1060-1099] | 1040 [1014-1076] |
| move p50 ms | 0.663 [0.656-0.670] | 0.315 [0.311-0.317] | 0.317 [0.313-0.319] |
| move p95 ms | 0.792 [0.767-0.798] | 0.365 [0.354-0.368] | 0.366 [0.361-0.374] |
| move p99 ms | 1.152 [1.102-1.336] | 0.543 [0.419-0.779] | 0.469 [0.398-0.629] |
| move max ms | 10.6 [5.8-16.9] | 5.1 [2.8-16.2] | 3.1 [2.1-9.0] |
| lost pushes | 0 | 0 | 0 |
| journal B/table version (pages dirtied) | 0 | 2 | 2 |
| WAL B/table version | 9419 [9328-9509] | 0 | 0 |
| main db B/table version | 1053 [1048-1094] | 0 | 0 |
| device bytes/table version | 10745 [10460-10949] | 2421 [2382-2588] | 2362 [2210-2566] |
| journal logical B/record (whole run) | - | 198.1 [196.3-200.3] | 199.9 [198.8-204.0] |
| RSS max in window (MB) | 10.1 [10.1-10.1] | 11.3 [11.3-11.5] | 12.0 [11.8-12.0] |
| RSS high-water (MB) | 10.0 [9.8-10.0] | 11.2 [11.1-11.4] | 11.8 [11.8-11.8] |
| threads | 5 | 6 | 6 |
| refused moves in window | 0 | 0 | 0 |
| steal ticks in window | 6 [3-10] | 3 [2-21] | 3 [2-11] |
| window s | 32.1 [32.0-33.0] | 32.0 [32.0-33.0] | 32.0 |
| sign-up s (outside window) | 7.7 [7.5-7.7] | 7.5 [7.5-7.7] | 7.5 |
