# M-6 trip (2026-12-12): the Express + ws server of e4245f12e, three stacks, one round each

The boxes, window (10 s warmup, 60 s window), shapes, tags and guards are those of trip 1.
Stacks 1 and 2 ran at the same time (20:27 to 20:51 UTC), and stack 3 ran after them (20:53 to 21:15 UTC).
Arm r1 goes direct to the nano: HTTP on 3009 and ws on 3001.
Arm r2 goes through a CloudFront distribution over HTTPS: /ws* goes to 3001, every other path to 3009.
The server is the commit's tree as it is (`npm run start:server`, node 20.19.3), unpacked from a checked tarball.
"stalls" is games_stall (a game with no move for 30 s) summed over the 3 runs; "502s" is CloudFront 502 answers summed over the 3 runs.

Known server faults, counted and not worked around:
- Pushes leave on a 1 s timer, so push p99 is about 1000 ms on every run; the 60 s window is the same as the other rows.
- Every server (24 of 24) ended with "TypeError: Cannot read properties of undefined (reading 'send')" in broadcast_to_game from refill, about 78 s after the go.
  The window ends at 70 s; the clients close their sockets at 75 s, and the next timer tick sends to a closed socket.
  The window numbers are before the crash.
- Arm r2 got CloudFront 502 answers on the sat shapes (14 to 16 a run); each is an error and a move not sent.
- M-6-sat96-r2-s3-1 is an outlier: 38.8 moves/s and push p99 14775 ms; its stack-mates gave 53.5 and 56.5 moves/s and about 1003 ms.

### arm r1 (direct to the nano, us-east-1)

| shape | row | n | moves/s mean [min, max] | move p99 ms mean [min, max] | push p99 ms mean [min, max] | srv us/move mean | spread moves/s % | lost | errors | refused | stalls | 502s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| hum192 | M-6 | 3 | 49.1 [47.6, 50.0] | 4.56 [4.27, 4.82] | 991.75 [990.43, 992.90] | 1344.9 | 4.9 | 0 | 0 | 22 | 0 | 0 |
| sat192 | M-6 | 3 | 108.4 [106.0, 110.8] | 43.96 [41.23, 48.30] | 1001.63 [1001.27, 1002.33] | 826.9 | 4.4 | 0 | 0 | 0 | 0 | 0 |
| hum96 | M-6 | 3 | 25.2 [24.9, 25.6] | 3.87 [3.58, 4.08] | 993.32 [992.60, 994.58] | 1681.8 | 2.8 | 0 | 0 | 13 | 0 | 0 |
| sat96 | M-6 | 3 | 55.5 [53.9, 58.3] | 27.48 [24.46, 29.66] | 1001.28 [1001.04, 1001.45] | 1148.2 | 7.9 | 0 | 0 | 0 | 0 | 0 |

### arm r2 (CloudFront, us-west-2)

| shape | row | n | moves/s mean [min, max] | move p99 ms mean [min, max] | push p99 ms mean [min, max] | srv us/move mean | spread moves/s % | lost | errors | refused | stalls | 502s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| hum192 | M-6 | 3 | 47.9 [47.3, 49.1] | 81.12 [78.19, 83.22] | 1061.04 [1059.56, 1063.21] | 1185.2 | 3.8 | 0 | 2 | 22 | 2 | 2 |
| sat192 | M-6 | 3 | 105.4 [101.7, 109.0] | 130.63 [129.79, 131.58] | 1003.72 [1003.28, 1004.04] | 826.9 | 6.9 | 0 | 98 | 1448 | 8 | 49 |
| hum96 | M-6 | 3 | 25.3 [24.6, 26.2] | 80.12 [78.07, 81.16] | 1059.67 [1058.59, 1060.57] | 1678.7 | 6.3 | 0 | 0 | 8 | 0 | 0 |
| sat96 | M-6 | 3 | 49.6 [38.8, 56.5] | 146.30 [133.22, 172.00] | 5594.13 [1003.49, 14774.68] | 1325.9 | 35.7 | 0 | 74 | 666 | 0 | 41 |
