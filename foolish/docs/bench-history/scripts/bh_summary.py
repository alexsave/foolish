#!/usr/bin/env python3
# bh_summary.py - the numbers of one bench-history run, from its event file
# (harness/bh_core.c says the line format).
#
#   bh_summary.py EVFILE [--warmup 10] [--window 60] [--cpu-mac LOG | --cpu-linux LOG]
#   bh_summary.py --table SUMMARY...     one Markdown row per summary.txt
#
# The window is [t_go + warmup, t_go + warmup + window] on the client's
# CLOCK_MONOTONIC. A move is in the window when its answer (t_ack) is; a push
# or a lost push when the answer of the move it carries is. Sign-ups come
# before the go, so they are outside every window and reported apart.
# Prints key=value lines; the run script keeps them as summary.txt.
import argparse
import collections
import sys


def pct(v, q):
    return v[min(len(v) - 1, int(q * (len(v) - 1) + .5))] if v else float('nan')


def interp(series, t):
    # series: [(t, value)], t ascending
    if not series:
        return float('nan')
    if t <= series[0][0]:
        return series[0][1]
    for (t0, v0), (t1, v1) in zip(series, series[1:]):
        if t1 >= t:
            return v0 + (v1 - v0) * (t - t0) / (t1 - t0) if t1 > t0 else v1
    return series[-1][1]


def cpu_mac(path, e0, e1, moves):
    s = [(float(p[1]), float(p[2])) for p in (l.split() for l in open(path)) if p and p[0] == 'P']
    c = interp(s, e1) - interp(s, e0)
    return [f"cpu_source=mac_ps_rig_only", f"server_cpu_s={c:.3f}",
            f"server_cpu_us_per_move={c * 1e6 / moves if moves else float('nan'):.1f}",
            f"server_cpu_of_one_core_pct={100 * c / (e1 - e0):.1f}"]


def cpu_linux(path, e0, e1, moves):
    clk = 100.0
    ser = collections.defaultdict(list)
    comm = {}
    for l in open(path):
        p = l.split()
        if not p:
            continue
        if p[0] == 'K':
            clk = float(p[1])
        elif p[0] == 'S':
            ser['S'].append((float(p[1]), [float(x) for x in p[2:10]]))
        elif p[0] == 'P':
            ser['P'].append((float(p[1]), float(p[2]) + float(p[3])))
        elif p[0] == 'T':
            ser['T' + p[2]].append((float(p[1]), float(p[3]) + float(p[4])))
            comm['T' + p[2]] = p[6] if len(p) > 6 else '?'
    pt = (interp(ser['P'], e1) - interp(ser['P'], e0)) / clk
    out = ["cpu_source=linux_proc", f"server_cpu_s={pt:.3f}",
           f"server_cpu_us_per_move={pt * 1e6 / moves if moves else float('nan'):.1f}",
           f"server_cpu_of_one_core_pct={100 * pt / (e1 - e0):.1f}"]
    if ser['S']:
        d = [interp([(t, v[f]) for t, v in ser['S']], e1) - interp([(t, v[f]) for t, v in ser['S']], e0) for f in range(8)]
        tot = sum(d)
        out.append(f"box_busy_pct={100 * (tot - d[3] - d[4]) / tot if tot else float('nan'):.2f}")
    for k in sorted(x for x in ser if x.startswith('T')):
        dt = (interp(ser[k], e1) - interp(ser[k], e0)) / clk
        if dt > 0:
            out.append(f"thread_{k[1:]}_{comm[k]}_cpu_s={dt:.3f}")
            out.append(f"thread_{k[1:]}_{comm[k]}_cpu_us_per_move={dt * 1e6 / moves if moves else float('nan'):.1f}")
    return out


def summarize(a):
    conf = {}
    t_go = go_epoch = None
    U, M, P, L, E, G = [], [], [], [], [], []
    for l in open(a.evfile):
        p = l.split()
        if not p:
            continue
        k = p[0]
        if k == 'C':
            conf[p[1]] = ' '.join(p[2:])
        elif k == 'O':
            t_go, go_epoch = int(p[1]), float(p[2])
        elif k == 'U':
            U.append((int(p[2]), int(p[3]), int(p[4])))
        elif k == 'M':
            M.append(dict(t_send=int(p[5]), t_ack=int(p[6]), applied=int(p[8]), why=int(p[9]), status=int(p[10]), code=int(p[11])))
        elif k == 'P':
            P.append((int(p[5]), int(p[6]), int(p[7])))
        elif k == 'L':
            L.append((int(p[5]), int(p[6])))
        elif k == 'E':
            E.append((int(p[2]), p[3], p[4]))
        elif k == 'G':
            G.append(p[6])
    if t_go is None:
        sys.exit("bh_summary: no O line (the run never started)")
    w0 = t_go + a.warmup * 1e6
    w1 = w0 + a.window * 1e6
    inw = lambda t: w0 <= t < w1
    mw = [m for m in M if inw(m['t_ack'])]
    rtt = sorted((m['t_ack'] - m['t_send']) / 1000 for m in mw)
    applied = [m for m in mw if m['applied']]
    refused = collections.Counter(f"why{m['why']}_status{m['status']}_code{m['code']}" for m in mw if not m['applied'])
    push = sorted((r - s) / 1000 for s, ack, r in P if inw(ack))
    lost = sum(1 for s, ack in L if inw(ack))
    errs_w = collections.Counter(kind for t, kind, code in E if inw(t))
    errs_all = collections.Counter(kind for t, kind, code in E)
    su = sorted((t1 - t0) / 1000 for t0, t1, ok in U)
    out = [f"label={conf.get('label', '')}", f"adapter={conf.get('adapter', '')}", f"games={conf.get('games', '')}",
           f"think_us={conf.get('think_min_us', '')}..{conf.get('think_max_us', '')}", f"seed={conf.get('seed', '')}",
           f"warmup_s={a.warmup:g}", f"window_s={a.window:g}",
           f"moves={len(mw)}", f"moves_applied={len(applied)}", f"moves_per_s={len(applied) / a.window:.1f}",
           f"move_p50_ms={pct(rtt, .5):.2f}", f"move_p95_ms={pct(rtt, .95):.2f}", f"move_p99_ms={pct(rtt, .99):.2f}",
           f"move_max_ms={rtt[-1] if rtt else float('nan'):.2f}",
           f"push_n={len(push)}", f"push_p50_ms={pct(push, .5):.2f}", f"push_p95_ms={pct(push, .95):.2f}",
           f"push_p99_ms={pct(push, .99):.2f}", f"push_max_ms={push[-1] if push else float('nan'):.2f}",
           f"push_lost={lost}", f"push_neg={sum(1 for x in push if x < 0)}",
           f"refused={sum(refused.values())}"]
    out += [f"refused_{k}={v}" for k, v in sorted(refused.items())]
    out.append(f"errors_in_window={sum(v for k, v in errs_w.items() if k != 'cast_refetch')}")
    out.append(f"cast_refetch_in_window={errs_w.get('cast_refetch', 0)}")
    out += [f"err_run_{k}={v}" for k, v in sorted(errs_all.items())]
    out += [f"signup_n={len(U)}", f"signup_ok={sum(ok for _, _, ok in U)}",
            f"signup_p50_ms={pct(su, .5):.1f}", f"signup_max_ms={su[-1] if su else float('nan'):.1f}",
            f"games_over={G.count('over')}", f"games_stall={G.count('stall')}", f"games_deadline={G.count('deadline')}"]
    e0 = go_epoch + a.warmup
    e1 = e0 + a.window
    if a.cpu_mac:
        out += cpu_mac(a.cpu_mac, e0, e1, len(applied))
    if a.cpu_linux:
        out += cpu_linux(a.cpu_linux, e0, e1, len(applied))
    print('\n'.join(out))


COLS = ['label', 'games', 'moves_per_s', 'move_p50_ms', 'move_p99_ms', 'move_max_ms', 'push_p50_ms', 'push_p99_ms',
        'push_max_ms', 'push_lost', 'refused', 'errors_in_window', 'cast_refetch_in_window', 'server_cpu_us_per_move',
        'server_cpu_of_one_core_pct', 'cpu_source']


def table(paths):
    print('| ' + ' | '.join(COLS) + ' |')
    print('|' + '---|' * len(COLS))
    for p in paths:
        d = dict(l.rstrip('\n').split('=', 1) for l in open(p) if '=' in l)
        print('| ' + ' | '.join(d.get(c, '') for c in COLS) + ' |')


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--table':
        table(sys.argv[2:])
        sys.exit(0)
    ap = argparse.ArgumentParser()
    ap.add_argument('evfile')
    ap.add_argument('--warmup', type=float, default=10)
    ap.add_argument('--window', type=float, default=60)
    ap.add_argument('--cpu-mac')
    ap.add_argument('--cpu-linux')
    summarize(ap.parse_args())
