#!/usr/bin/env python3
"""sb_table.py RESDIR - TABLE.md of the Supabase trip from results/sb/<RUN>/.

One line a row, shape and arm: mean [min, max] over the runs of moves/s, move
p99, push p50, push p99, lost pushes, refused moves and errors in the window
(load/summary.txt), the function time p50/p99 of the window (fn.txt), and the
Realtime messages a move (load/rt.txt). Runs: LABEL-SHAPE-ARM-sb-ROUND.
"""
import json
import os
import re
import sys

ROWS = ["M-5", "M-5fix", "M-4", "M-3", "M-2", "M-1", "M0", "M1"]
SHAPES = ["hum96", "hum40", "sat40"]
ARMS = ["r1", "r2"]
KEYS = [("moves_per_s", "moves/s", 1), ("move_p99_ms", "move p99 ms", 0), ("push_p50_ms", "push p50 ms", 0),
        ("push_p99_ms", "push p99 ms", 0), ("push_lost", "lost pushes", 0), ("refused", "refused", 0),
        ("errors_in_window", "errors", 0)]


def kv(path):
    d = {}
    if os.path.exists(path):
        for line in open(path):
            if "=" in line:
                k, v = line.strip().split("=", 1)
                d[k] = v
    return d


def fn_all(path):
    if not os.path.exists(path):
        return None
    lines = open(path).read().split("\n")
    for i, line in enumerate(lines):
        if line.startswith("# all functions") and i + 1 < len(lines):
            try:
                return json.loads(lines[i + 1])
            except ValueError:
                return None
    return None


def rt(path):
    d = {}
    if os.path.exists(path):
        for line in open(path):
            p = line.split()
            if len(p) >= 2:
                d[p[0]] = p[1]
    return d


def num(v):
    try:
        x = float(v)
        return None if x != x else x
    except (TypeError, ValueError):
        return None


def agg(xs, dec):
    xs = [x for x in xs if x is not None]
    if not xs:
        return "-"
    f = "%.1f" if dec else "%.0f"
    return (f + " [" + f + ", " + f + "]") % (sum(xs) / len(xs), min(xs), max(xs))


def main():
    res = sys.argv[1]
    runs = {}
    for name in sorted(os.listdir(res)):
        m = re.match(r"^(M-?\d(?:fix)?)-(hum96|hum40|sat40)-(r[12])-sb-(\d+)$", name)
        if m:
            runs.setdefault((m.group(1), m.group(2), m.group(3)), []).append(os.path.join(res, name))
    out = ["# The Supabase trip: hosted Free projects (us-east-1), two load boxes", "",
           "Each cell is the mean [min, max] over the runs (n). r1: us-east-1, r2: us-west-2; both go to the project's supabase.co URL.",
           "fn p50/p99: function_edge_logs execution_time_ms of the window (the function's wall time; hosted Supabase shows no server CPU).",
           "rt/move: Realtime messages a move (server broadcasts + frames the seats received) over the run.", "",
           "| row | shape | arm | n | " + " | ".join(k[1] for k in KEYS) + " | fn p50 ms | fn p99 ms | rt/move |",
           "|---" * (len(KEYS) + 7) + "|"]
    for r in ROWS:
        for s in SHAPES:
            for a in ARMS:
                ds = runs.get((r, s, a), [])
                if not ds:
                    continue
                sm = [kv(os.path.join(d, "load", "summary.txt")) for d in ds]
                cells = [agg([num(x.get(k)) for x in sm], dec) for k, _, dec in KEYS]
                fa = [fn_all(os.path.join(d, "fn.txt")) for d in ds]
                p50 = agg([num(f.get("p50_ms")) if f else None for f in fa], 0)
                p99 = agg([num(f.get("p99_ms")) if f else None for f in fa], 0)
                rm = agg([num(rt(os.path.join(d, "load", "rt.txt")).get("rt_per_move")) for d in ds], 1)
                out.append("| %s | %s | %s | %d | %s | %s | %s | %s |" % (r, s, a, len(ds), " | ".join(cells), p50, p99, rm))
    notes = os.path.join(res, "table_notes.txt")
    if os.path.exists(notes):
        out += ["", open(notes).read().rstrip()]
    print("\n".join(out))


if __name__ == "__main__":
    main()
