# grid.py BASE_SP DATADIR NAME "track:idx:v1,v2,..." ["track:idx:..."] : full-factorial grid over sp entries (row index counts the name as 0), logs every point
import sys, os, itertools, loop
base, dd, name = sys.argv[1], sys.argv[2], sys.argv[3]; axes = []
for a in sys.argv[4:]:
    tr, ix, vs = a.rsplit(':', 2); axes.append((tr, int(ix), [float(v) for v in vs.split(',')]))
rows0 = loop.read_sp(base); best = None
for combo in itertools.product(*[ax[2] for ax in axes]):
    rows = [list(r) for r in rows0]
    for (tr, ix, _), v in zip(axes, combo):
        r = [r for r in rows if r[0] == tr]
        if not r: rows.append([tr, v] if ix == 1 else None); continue
        while len(r[0]) <= ix: r[0].append(0.0)
        r[0][ix] = v
    p = loop.WORK + '/%s_g.txt' % name; loop.write_sp(rows, p)
    outs, _ = loop.render(name + '_g', os.environ.get('BIN', './score_loop'), p, dd); tot, res = loop.score(name + '_g', outs, chart=False)
    tag = ' '.join('%s[%d]=%g' % (a[0], a[1], v) for a, v in zip(axes, combo))
    print('%s -> %.3f (mix %.3f syn %.3f)' % (tag, tot, res['mix'][0], res['syn'][0]), flush=True)
    with open(loop.OUT + '/loop_log.txt', 'a') as f: f.write('  grid %s: %s -> %.3f\n' % (name, tag, tot))
    if best is None or tot < best[0]: best = (tot, tag); loop.write_sp(rows, loop.WORK + '/%s_best.txt' % name)
print('BEST', best)
