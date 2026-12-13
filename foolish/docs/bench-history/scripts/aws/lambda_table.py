#!/usr/bin/env python3
# lambda_table.py RESULTS_DIR - the Lambda trip's tables, from each kept run's
# summary.txt (bh-summary of the load box records) and lambda.txt (the
# function's REPORT lines and CloudWatch sums). Prints Markdown.
# A run's name is M-SHAPE-ARM-L-K, with ARM r1, r2 or r1-shipped.
import os
import re
import sys

root = sys.argv[1]
NAME = re.compile(r"^(M\d+)-(hum192|hum96|sat192|sat96)-(r1-shipped|r1|r2)-L-(\d+)$")


def kv_eq(path):
    d = {}
    for line in open(path):
        k, _, v = line.strip().partition("=")
        d[k] = v
    return d


def kv_lambda(path):
    d = {}
    if not os.path.exists(path):
        return d
    for line in open(path):
        p = line.split()
        if len(p) == 2 and "\t" in line:
            d[p[0]] = p[1]
        elif p and p[0] in ("lambda_throttles", "lambda_errors") and len(p) == 2:
            d[p[0]] = p[1]
        elif p and p[0] == "ddb" and len(p) == 4:
            d["%s %s" % ("shipped" if p[1].endswith("-shipped") else "ondemand", p[2])] = p[3]
    return d


def num(s):
    try:
        x = float(s)
        return None if x != x else x
    except (TypeError, ValueError):
        return None


runs = {}
for name in sorted(os.listdir(root)):
    m = NAME.match(name)
    sp = os.path.join(root, name, "summary.txt")
    if not m or not os.path.exists(sp):
        continue
    s = kv_eq(sp)
    s.update({"lam " + k: v for k, v in kv_lambda(os.path.join(root, name, "lambda.txt")).items()})
    runs.setdefault((m.group(3), m.group(2), m.group(1)), []).append(s)


def mmm(rs, key, fmt):
    xs = [num(r.get(key)) for r in rs]
    xs = [x for x in xs if x is not None]
    if not xs:
        return "-"
    return (fmt + " [" + fmt + ", " + fmt + "]") % (sum(xs) / len(xs), min(xs), max(xs))


def tot(rs, key):
    xs = [num(r.get(key)) for r in rs]
    return "%d" % sum(x for x in xs if x is not None)


ARMS = [("r1", "arm r1 (us-east-1, direct to the Function URL and the stream host; on-demand table)"),
        ("r2", "arm r2 (us-west-2, through the stack's CloudFront; on-demand table)"),
        ("r1-shipped", "arm r1, as shipped (the provisioned 15/15 table, indexes 5/5; M3 reserves 30 executions)")]
for arm, title in ARMS:
    keys = sorted((k for k in runs if k[0] == arm), key=lambda k: (["hum192", "sat192", "hum96", "sat96"].index(k[1]), k[2]))
    if not keys:
        continue
    print("### %s\n" % title)
    print("| shape | row | n | moves/s mean [min, max] | move p99 ms mean [min, max] | push p99 ms mean [min, max] | "
          "fn duration p50 ms | fn duration p99 ms | billed ms/move | signed up | stalls | lost | errors | "
          "Lambda throttles | DDB write throttles |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for k in keys:
        rs = runs[k]
        tbl = "shipped" if arm == "r1-shipped" else "ondemand"
        bpm = []
        for r in rs:
            b, mv = num(r.get("lam billed_ms")), num(r.get("moves"))
            if b is not None and mv:
                bpm.append(b / mv)
        print("| %s | %s | %d | %s | %s | %s | %s | %s | %s | %s/%s | %s | %s | %s | %s | %s |" % (
            k[1], k[2], len(rs), mmm(rs, "moves_per_s", "%.1f"), mmm(rs, "move_p99_ms", "%.1f"),
            mmm(rs, "push_p99_ms", "%.1f"), mmm(rs, "lam duration_p50_ms", "%.1f"), mmm(rs, "lam duration_p99_ms", "%.1f"),
            "%.1f" % (sum(bpm) / len(bpm)) if bpm else "-",
            tot(rs, "signup_ok"), tot(rs, "signup_n"), tot(rs, "games_stall"), tot(rs, "push_lost"),
            tot(rs, "errors_in_window"), tot(rs, "lam lambda_throttles"), tot(rs, "lam %s write_throttle_events" % tbl)))
    print()
