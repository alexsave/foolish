# Lambda trip (2026-12-12): M2 (bea9d1976) and M3 (63d24ea39) on their own Lambda stacks, both arms, 3 runs each

Each stack is the commit's own cbase.yaml with scripts/patches/<M>-bench-stack.patch, in us-east-1; M3's zip has the M3-limits patch.
The window is 10 s warmup and 60 s; the load boxes are those of trip 1. The sat shapes stop at 500 moves/s (client-side ceiling).
"fn duration" is the function's REPORT Duration over the whole run (wall time inside the function; its CPU time cannot be seen).
"billed ms/move" is the billed duration of the whole run (sign-up included) over the moves of the window.
"stalls" is games_stall; "Lambda throttles" and "DDB write throttles" are CloudWatch sums over the run.

Known faults, counted and not worked around:
- M2 pushes go through the API Gateway @connections API, and the shipped WebSocket stage throttles them (429 Too Many Requests, logged as "realtime: push ... 429").
  Lost pushes stall the games: 0 moves/s at sat, 0.4 to 17 moves/s at hum.
- M2 TransactWriteItems is throttled on the on-demand table at the start of each run.
- As shipped, M3 reserves 30 concurrent executions: Lambda throttled the 192-seat start (2077 throttles), and 399 of 576 seats signed up.
- The first runs used one set of seat names, and M3 still reserved 30 executions in the on-demand arms; those runs were removed and run again (see trip.log).

Cold starts (results/lambda1/cold-<M>.txt), 20 first requests at once after a new ColdNonce:
- M2: request p50 158 ms, max 168 ms; 12 new containers, Init Duration p50 26.4 ms, max 28.6 ms.
- M3: request p50 316 ms, max 413 ms; 20 new containers, Init Duration p50 131.4 ms, max 145.5 ms.

### arm r1 (us-east-1, direct to the Function URL and the stream host; on-demand table)

| shape | row | n | moves/s mean [min, max] | move p99 ms mean [min, max] | push p99 ms mean [min, max] | fn duration p50 ms | fn duration p99 ms | billed ms/move | signed up | stalls | lost | errors | Lambda throttles | DDB write throttles |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| hum192 | M2 | 3 | 0.6 [0.0, 1.6] | 121.0 [99.1, 135.8] | 1317.3 [54.4, 2678.9] | 36.8 [36.3, 37.5] | 1440.0 [1348.2, 1526.5] | 129932.0 | 1152/1152 | 1138 | 23 | 1125 | 0 | 9575 |
| hum192 | M3 | 3 | 94.9 [94.6, 95.3] | 32.1 [31.3, 33.1] | 96.3 [87.8, 103.9] | 26.4 [26.3, 26.7] | 626.3 [619.4, 630.3] | 97.5 | 1152/1152 | 4 | 0 | 4 | 0 | 323 |
| sat192 | M2 | 3 | 0.0 [0.0, 0.0] | - | - | 35.3 [35.1, 35.6] | 1420.3 [1400.7, 1459.5] | - | 1152/1152 | 1152 | 0 | 1152 | 0 | 9026 |
| sat192 | M3 | 3 | 393.8 [392.6, 394.8] | 38.6 [37.9, 39.2] | 89.2 [79.8, 99.4] | 25.4 [24.9, 25.6] | 579.8 [579.8, 579.8] | 50.2 | 1152/1152 | 0 | 0 | 0 | 0 | 0 |
| hum96 | M2 | 3 | 12.4 [4.5, 20.4] | 140.6 [133.2, 147.6] | 2918.9 [2218.0, 3439.1] | 46.2 [43.0, 49.6] | 633.1 [619.4, 640.5] | 424.1 | 576/576 | 404 | 71 | 374 | 0 | 79 |
| hum96 | M3 | 3 | 47.3 [47.1, 47.5] | 32.8 [30.9, 34.1] | 115.8 [100.6, 140.8] | 26.7 [25.6, 27.6] | 632.1 [617.5, 649.6] | 93.5 | 576/576 | 2 | 0 | 2 | 0 | 0 |
| sat96 | M2 | 3 | 0.0 [0.0, 0.0] | - | - | 39.6 [38.6, 40.4] | 679.3 [637.3, 761.3] | - | 576/576 | 576 | 0 | 576 | 0 | 1363 |
| sat96 | M3 | 3 | 393.6 [393.1, 394.0] | 39.5 [38.3, 40.5] | 95.8 [87.5, 107.0] | 26.2 [25.6, 26.5] | 151.3 [145.0, 154.4] | 45.1 | 576/576 | 0 | 0 | 0 | 0 | 0 |

### arm r2 (us-west-2, through the stack's CloudFront; on-demand table)

| shape | row | n | moves/s mean [min, max] | move p99 ms mean [min, max] | push p99 ms mean [min, max] | fn duration p50 ms | fn duration p99 ms | billed ms/move | signed up | stalls | lost | errors | Lambda throttles | DDB write throttles |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| hum192 | M2 | 3 | 0.4 [0.2, 0.7] | 340.3 [291.6, 406.3] | 2487.5 [267.1, 3710.2] | 34.1 [33.0, 35.1] | 982.2 [901.2, 1054.9] | 26765.8 | 1152/1152 | 1144 | 16 | 1132 | 0 | 4290 |
| hum192 | M3 | 3 | 92.2 [91.7, 92.9] | 238.0 [234.4, 241.5] | 259.1 [256.4, 261.7] | 25.7 [24.9, 26.5] | 624.1 [617.5, 637.3] | 85.7 | 1152/1152 | 0 | 0 | 0 | 0 | 0 |
| sat192 | M2 | 3 | 0.0 [0.0, 0.0] | - | - | 34.8 [34.1, 35.1] | 1125.0 [1054.9, 1196.6] | - | 1152/1152 | 1152 | 0 | 1152 | 0 | 5307 |
| sat192 | M3 | 3 | 392.9 [391.9, 393.7] | 241.6 [240.1, 242.9] | 264.0 [261.2, 266.5] | 26.2 [25.6, 26.5] | 561.8 [561.8, 561.8] | 49.3 | 1152/1152 | 0 | 0 | 0 | 0 | 0 |
| hum96 | M2 | 3 | 14.9 [10.8, 17.1] | 312.1 [311.4, 312.9] | 3133.4 [2993.3, 3293.3] | 47.6 [44.4, 49.6] | 628.0 [625.3, 629.3] | 268.6 | 576/576 | 368 | 55 | 340 | 0 | 0 |
| hum96 | M3 | 3 | 46.3 [46.1, 46.5] | 241.1 [236.7, 243.7] | 262.2 [259.1, 264.6] | 25.8 [24.7, 26.3] | 629.3 [619.4, 639.4] | 84.6 | 576/576 | 0 | 0 | 0 | 0 | 0 |
| sat96 | M2 | 3 | 0.0 [0.0, 0.0] | - | - | 37.9 [37.3, 38.5] | 632.6 [629.3, 639.4] | - | 576/576 | 576 | 0 | 576 | 0 | 0 |
| sat96 | M3 | 3 | 391.6 [391.4, 391.7] | 242.0 [240.6, 242.8] | 262.7 [262.1, 263.9] | 25.6 [25.6, 25.6] | 145.1 [140.5, 149.6] | 43.1 | 576/576 | 0 | 0 | 0 | 0 | 0 |

### arm r1, as shipped (the provisioned 15/15 table, indexes 5/5; M3 reserves 30 executions)

| shape | row | n | moves/s mean [min, max] | move p99 ms mean [min, max] | push p99 ms mean [min, max] | fn duration p50 ms | fn duration p99 ms | billed ms/move | signed up | stalls | lost | errors | Lambda throttles | DDB write throttles |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| hum96 | M2 | 3 | 2.8 [2.0, 3.2] | 5382.5 [3408.8, 6459.2] | 8047.6 [6137.3, 9111.5] | 56.5 [51.3, 60.0] | 3460.5 [3174.7, 3603.5] | 4256.7 | 576/576 | 319 | 42 | 856 | 0 | 15742 |
| hum96 | M3 | 3 | 0.7 [0.5, 1.0] | 34.2 [27.2, 46.7] | 75.6 [40.9, 132.7] | 20.9 [15.4, 23.9] | 648.7 [645.6, 650.5] | 2466.4 | 399/576 | 149 | 0 | 149 | 2077 | 0 |

Spend from list prices: total 7.89 boxes 1.681 lambda 0.237 (req 597982, ms 34545314) dynamodb 1.476 (wru 2031694, rru 757707) cloudfront 0.294 (req 262233) stream 4.041 (apigw msg 123320, iot msg 3904940) logs 0.164
