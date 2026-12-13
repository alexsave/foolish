# The Supabase trip: hosted Free projects (us-east-1), two load boxes

Each cell is the mean [min, max] over the runs (n). r1: us-east-1, r2: us-west-2; both go to the project's supabase.co URL.
fn p50/p99: function_edge_logs execution_time_ms of the window (the function's wall time; hosted Supabase shows no server CPU).
rt/move: Realtime messages a move (server broadcasts + frames the seats received) over the run.

| row | shape | arm | n | moves/s | move p99 ms | push p50 ms | push p99 ms | lost pushes | refused | errors | fn p50 ms | fn p99 ms | rt/move |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| M-5 | hum96 | r1 | 3 | 0.0 [0.0, 0.0] | - | - | - | 0 [0, 0] | 0 [0, 0] | 8 [4, 15] | 555 [180, 1043] | 74078 [48453, 101927] | 183.6 [183.6, 183.6] |
| M-5 | hum96 | r2 | 2 | 0.0 [0.0, 0.0] | - | - | - | 0 [0, 0] | 0 [0, 0] | 4 [0, 8] | 882 [281, 1482] | 85583 [64543, 106622] | 1274.0 [1274.0, 1274.0] |
| M-5 | hum40 | r1 | 2 | 0.1 [0.0, 0.1] | 34631 [34631, 34631] | 22499 [22499, 22499] | 34579 [34579, 34579] | 0 [0, 0] | 0 [0, 0] | 4 [3, 5] | 722 [396, 1049] | 58728 [41748, 75708] | 18.9 [18.9, 18.9] |
| M-5 | hum40 | r2 | 2 | 0.7 [0.4, 0.9] | 3275 [2535, 4014] | 1412 [1377, 1446] | 3522 [2451, 4593] | 0 [0, 0] | 0 [0, 1] | 10 [6, 13] | 896 [887, 905] | 24854 [14355, 35352] | 18.0 [14.8, 21.2] |
| M-5 | sat40 | r1 | 2 | 6.0 [3.5, 8.6] | 7181 [5076, 9285] | 1541 [1153, 1930] | 9987 [6571, 13403] | 1 [0, 2] | 79 [33, 125] | 10 [9, 12] | 562 [425, 698] | 21224 [9066, 33381] | 6.8 [6.0, 7.7] |
| M-5 | sat40 | r2 | 2 | 2.1 [1.2, 3.1] | 9184 [3237, 15132] | 2018 [1960, 2076] | 17600 [5211, 29988] | 4 [0, 7] | 34 [9, 60] | 14 [10, 18] | 1046 [962, 1130] | 18054 [5927, 30181] | 10.2 [8.0, 12.4] |
| M-2 | hum96 | r1 | 3 | 31.2 [25.5, 42.1] | 8326 [1167, 19650] | 134 [128, 138] | 8293 [1157, 19727] | 0 [0, 1] | 31 [17, 40] | 8 [0, 19] | 90 [88, 93] | 7802 [1004, 19022] | 5.6 [5.5, 5.7] |
| M-2 | hum96 | r2 | 3 | 31.5 [28.6, 33.9] | 3715 [1177, 5927] | 502 [495, 513] | 3803 [1328, 5949] | 0 [0, 0] | 75 [60, 89] | 0 [0, 0] | 329 [326, 333] | 4807 [3956, 5632] | 5.7 [5.6, 5.7] |
| M-2 | hum40 | r1 | 3 | 16.0 [14.8, 17.4] | 5272 [1207, 7747] | 125 [118, 131] | 5404 [1392, 8138] | 0 [0, 0] | 15 [14, 16] | 0 [0, 0] | 82 [79, 86] | 4884 [1913, 7212] | 5.6 [5.5, 5.6] |
| M-2 | hum40 | r2 | 3 | 10.4 [2.8, 14.4] | 2076 [902, 2954] | 560 [505, 669] | 2129 [1081, 2939] | 0 [0, 0] | 23 [6, 36] | 2 [0, 5] | 352 [331, 394] | 5014 [3917, 7089] | 5.9 [5.6, 6.6] |
| M-2 | sat40 | r1 | 3 | 39.0 [30.1, 55.0] | 7330 [6395, 8136] | 959 [860, 1031] | 12284 [8536, 18959] | 6 [0, 17] | 639 [465, 909] | 0 [0, 0] | 595 [566, 647] | 18458 [5546, 29012] | 5.2 [5.1, 5.3] |
| M-2 | sat40 | r2 | 3 | 56.9 [51.5, 64.1] | 3860 [3162, 4522] | 851 [833, 875] | 4865 [4165, 5348] | 0 [0, 0] | 1270 [1104, 1470] | 0 [0, 0] | 473 [465, 483] | 3602 [2698, 4363] | 5.1 [5.1, 5.1] |
| M-1 | hum96 | r1 | 3 | 21.0 [14.7, 27.4] | 5460 [1456, 10909] | 917 [130, 2468] | 6388 [2446, 12335] | 0 [0, 0] | 34 [21, 47] | 22 [14, 32] | 91 [46, 166] | 7000 [1522, 11973] | 8.0 [7.5, 8.7] |
| M-1 | hum96 | r2 | 3 | 17.3 [16.2, 18.7] | 4575 [668, 10240] | 516 [497, 546] | 6506 [3173, 11890] | 0 [0, 0] | 40 [27, 50] | 32 [27, 38] | 136 [134, 140] | 6028 [4740, 7768] | 9.0 [9.0, 9.1] |
| M-1 | hum40 | r1 | 3 | 10.9 [5.2, 14.1] | 2549 [1250, 4009] | 170 [141, 223] | 3231 [2371, 4635] | 1 [0, 4] | 10 [6, 12] | 11 [6, 20] | 58 [48, 72] | 22690 [3029, 59303] | 9.0 [8.8, 9.3] |
| M-1 | hum40 | r2 | 3 | 8.3 [5.7, 12.0] | 2116 [779, 3499] | 455 [422, 502] | 3351 [2905, 4057] | 0 [0, 0] | 17 [8, 30] | 17 [2, 27] | 124 [121, 127] | 6152 [2388, 10695] | 9.0 [8.9, 9.1] |
| M-1 | sat40 | r1 | 3 | 27.7 [21.4, 35.1] | 12701 [5054, 20193] | 1155 [1055, 1237] | 17073 [7547, 25235] | 0 [0, 0] | 521 [396, 675] | 2 [0, 4] | 451 [433, 461] | 13113 [5838, 18544] | 7.0 [6.2, 7.4] |
| M-1 | sat40 | r2 | 3 | 36.1 [20.8, 49.1] | 3959 [3149, 4949] | 919 [815, 1089] | 5085 [4149, 5941] | 11 [0, 24] | 728 [423, 994] | 5 [1, 8] | 352 [307, 404] | 25170 [3390, 53670] | 5.9 [5.6, 6.3] |

## Why M-5 nearly stops on hosted Free (local stack: 15.5 moves/s at hum96)

Checked on foolish-bench-M-5 over M-5-hum96-r1-sb-1 (03:02:51Z, 3 min), with the logs API and pg_stat_statements.
The commit's code was not changed.

- The time goes to queues in front of the database, not to the database.
  The SQL statements take 6 to 9 ms on average (pg_stat_statements).
  At the API gateway (edge_logs response.origin_time) the same REST calls take p50 300 to 750 ms and p99 7 to 8 s, max 13 s.
- GoTrue is the worst queue: auth/v1/user (each function call checks the token) has p50 1.4 s, p99 23.5 s and 7 answers of 5xx.
  The "Invalid token: {}" errors in function_logs are these timeouts.
- M-5 makes many REST calls a move.
  The game lock is a row in game_locks, polled with up to 9 retries: 6,130 game_locks calls in 3 min, against 2,126 games calls.
  After each game call, wrap400 starts lockedBotLoop without await: 3.5 s later it takes the lock again and saves the whole game again, also when the game has no bots.
  Each broadcast goes to one private channel a player, one after the other; realtime.authorize is the top statement by database time (16,281 calls, 148 s).
- A function call makes about 10 of these calls in sequence, so a call waits from 7 s up to 88 s.
- Not the cause: worker boots (72 in 3 min, 36 to 72 ms each, all stops "EarlyDrop" with about 130 ms of CPU), and the supabase-js pin (2.54.0; the calls are plain REST).
- Between runs the database is idle (pg_stat_activity), so one run does not carry load into the next.
