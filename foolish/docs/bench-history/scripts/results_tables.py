#!/usr/bin/env python3
"""Print the RESULTS.md tables from the kept summary.txt of every trip run.

Usage: results_tables.py RESULTS_DIR

It reads RESULTS_DIR/{trip1,m6,lambda1,sb}/<run>/summary.txt, the lines bh-summary wrote.
A run name is <row>-<shape><games>-<arm>[-shipped]-<stack>-<n>.
The one-game checks (sat1) and the laptop runs (results/local) are not read.
Each cell is the mean of the runs, then the smallest and largest run: "mean [min, max]".
The mean is derived; min and max are measured runs.
lost, refused and errors are sums over the runs.
A run in which no move finished has no latency: its bound is the window
(">60 s"), and its rate is below one move in the window ("<1/60").
A latency cell averages the runs that moved and counts the others ("+1 >60 s").
"""

import os
import re
import sys

TRIPS = ["trip1", "m6", "lambda1", "sb"]
ROW_ORDER = ["M-6", "M-5", "M-5fix", "M-4", "M-3", "M-2", "M-1", "M0", "M1",
             "M2", "M2fix", "M3", "M4", "M5", "M6", "M7"]
PLATFORM = {
    "M-6": "Express + ws, nano",
    "M-5": "Supabase Free",
    "M-5fix": "Supabase Free, M-5 + start patch",
    "M-4": "Supabase Free",
    "M-3": "Supabase Free",
    "M-2": "Supabase Free",
    "M-1": "Supabase Free",
    "M0": "Supabase Free",
    "M1": "Supabase Free",
    "M2": "Lambda + DynamoDB",
    "M2fix": "Lambda + DynamoDB, M2 + stage throttle raised",
    "M3": "Lambda + DynamoDB",
    "M4": "cbase VM, nano",
    "M5": "cbase VM, nano",
    "M6": "cbase VM, nano",
    "M7": "cbase VM, nano",
}
RUN_RE = re.compile(
    r"^(M-?\d+(?:fix)?)-(hum|sat)(\d+)-(r[12])(-shipped)?-(s\d|L|sb)-(\d+)$")
SHAPES = ["hum96", "sat96", "hum192", "sat192", "hum40", "sat40"]


def read_summary(path):
    out = {}
    with open(path) as f:
        for line in f:
            line = line.strip()
            if "=" in line:
                k, v = line.split("=", 1)
                out[k] = v
    return out


def num(d, k):
    v = d.get(k)
    if v is None or v == "" or v == "-":
        return None
    try:
        f = float(v)
    except ValueError:
        return None
    if f != f:
        return None
    return f


def cell(vals, digits):
    vals = [v for v in vals if v is not None]
    if not vals:
        return "-"
    mean = sum(vals) / len(vals)
    fmt = "%%.%df" % digits
    if len(vals) == 1:
        return fmt % mean
    return "%s [%s, %s]" % (fmt % mean, fmt % min(vals), fmt % max(vals))


def window_s(runs):
    w = [num(s, "window_s") for s in runs]
    w = [v for v in w if v]
    return int(max(w)) if w else 60


def moved(s):
    return (num(s, "moves_applied") or 0) > 0


def rate_cell(runs):
    w = window_s(runs)
    if not any(moved(s) for s in runs):
        return "<1/%d" % w
    vals = [num(s, "moves_per_s") for s in runs]
    c = cell(vals, 1)
    still = sum(1 for s in runs if not moved(s))
    if still:
        c = c.replace("[0.0,", "[<1/%d," % w)
    return c


def lat_cell(runs, key):
    w = window_s(runs)
    live = [s for s in runs if moved(s)]
    still = len(runs) - len(live)
    if not live:
        return ">%d s" % w
    vals = [num(s, key) for s in live]
    c = cell(vals, ms_digits(vals))
    if still:
        c += " (+%d >%d s)" % (still, w)
    return c


def ms_digits(vals):
    vals = [v for v in vals if v is not None]
    if not vals:
        return 0
    m = max(vals)
    if m < 10:
        return 2
    if m < 1000:
        return 1
    return 0


def main():
    root = sys.argv[1]
    groups = {}
    for trip in TRIPS:
        tdir = os.path.join(root, trip)
        if not os.path.isdir(tdir):
            continue
        for name in sorted(os.listdir(tdir)):
            m = RUN_RE.match(name)
            if not m:
                continue
            row, kind, games, arm, shipped = m.group(1, 2, 3, 4, 5)
            spath = os.path.join(tdir, name, "summary.txt")
            if not os.path.isfile(spath):
                continue
            shape = kind + games
            key = (shape, arm, "shipped" if shipped else "", row)
            groups.setdefault(key, []).append(read_summary(spath))

    arms = [("r1", "", "arm r1 (us-east-1, in region)"),
            ("r2", "", "arm r2 (us-west-2, through the front door)"),
            ("r1", "shipped", "arm r1, Lambda as shipped (provisioned table; M3 reserves 30 executions)")]
    for shape in SHAPES:
        printed_shape = False
        for arm, variant, title in arms:
            rows = [r for r in ROW_ORDER if (shape, arm, variant, r) in groups]
            if not rows:
                continue
            if not printed_shape:
                print("### %s\n" % shape)
                printed_shape = True
            print("#### %s\n" % title)
            print("| row | platform | n | moves/s | move p50 ms | move p95 ms | move p99 ms | move max ms"
                  " | push p50 ms | push p95 ms | push p99 ms | push max ms"
                  " | lost | refused | errors | server us/move |")
            print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
            for r in rows:
                runs = groups[(shape, arm, variant, r)]
                cells = [r, PLATFORM.get(r, ""), str(len(runs)),
                         rate_cell(runs)]
                for pre in ("move", "push"):
                    for q in ("p50", "p95", "p99", "max"):
                        cells.append(lat_cell(runs, "%s_%s_ms" % (pre, q)))
                for k in ("push_lost", "refused", "errors_in_window"):
                    cells.append("%d" % sum(int(num(s, k) or 0) for s in runs))
                cpu = [num(s, "server_cpu_us_per_move") for s in runs]
                cells.append(cell(cpu, 1))
                print("| " + " | ".join(cells) + " |")
            print()


if __name__ == "__main__":
    main()
