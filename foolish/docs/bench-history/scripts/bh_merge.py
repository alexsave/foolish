#!/usr/bin/env python3
# bh_merge.py RUNDIR - joins the event files of one run (RUNDIR/ev.head and
# RUNDIR/ev.<seat>, harness/bh_core.c gives the format) into RUNDIR/ev.txt and
# adds a P or an L line for every applied move.
#
# THE PUSH RULE (as foolish/docs/memtest/nano-2026-11/campaign/trip2/scripts/pushlat.py):
# for an applied move of seat S in game GID with v_after V, take the R lines of
# the other seat of the pair (S xor 1) for GID in time order; the first one with
# a version >= V gives the push latency t_recv - t_send. None: a lost push (L).
# Both seats stamp CLOCK_MONOTONIC on the same box, so the difference needs no
# cross-process clock. A move answered later than its push still gets its P line.
import bisect
import collections
import glob
import os
import sys

d = sys.argv[1]
head = open(os.path.join(d, 'ev.head')).read().splitlines()
moves = []
recv = collections.defaultdict(list)   # (seat, gid) -> [(t_recv, v)] in file order (time order within one process)
lines = []
seat_files = sorted(glob.glob(os.path.join(d, 'ev.[0-9]*')), key=lambda p: int(p.rsplit('.', 1)[1]))
for f in seat_files:
    for l in open(f):
        p = l.split()
        if not p:
            continue
        lines.append(l.rstrip('\n'))
        if p[0] == 'M' and p[8] == '1':
            moves.append((int(p[1]), int(p[2]), p[3], int(p[7]), int(p[5]), int(p[6])))
        elif p[0] == 'R':
            recv[(int(p[1]), p[3])].append((int(p[5]), int(p[4])))

# Per receiver and game: the running highest version, so the first receipt of a
# version >= V is one bisect.
index = {}
nonmono = 0
for key, rs in recv.items():
    top, tops = -1, []
    for t, v in rs:
        if v < top:
            nonmono += 1
        top = max(top, v)
        tops.append(top)
    index[key] = (tops, [t for t, _ in rs])

added = []
lost = 0
for seat, k, gid, v, t_send, t_ack in moves:
    other = seat ^ 1
    tops, ts = index.get((other, gid), ([], []))
    i = bisect.bisect_left(tops, v)
    if i < len(tops):
        added.append(f"P {other} {k} {gid} {v} {t_send} {t_ack} {ts[i]}")
    else:
        added.append(f"L {other} {k} {gid} {v} {t_send} {t_ack}")
        lost += 1

with open(os.path.join(d, 'ev.txt'), 'w') as out:
    pre = [l for l in head if not l.startswith(('Q ', 'D '))]
    post = [l for l in head if l.startswith(('Q ', 'D '))]
    out.write('\n'.join(pre + lines + added + [f"C merge_seat_files {len(seat_files)}", f"C merge_r_nonmono {nonmono}"] + post) + '\n')
print(f"bh_merge: {len(seat_files)} seat files, {len(moves)} applied moves, {lost} lost pushes, {nonmono} receipts below an earlier version")
