#!/usr/bin/env python3
# loop.py: residual-guided analysis-by-synthesis loop for Seoul 11, 0-12 s.
#   python3 loop.py eval NAME [SCORE_BIN] [SP_FILE]   render the 12 s with that parameter set and score it against the original
#   python3 loop.py search NAME BASE_SP N             seeded random local search around BASE_SP (N trials, keeps improvements)
# The render reads ONLY data files (notes .ev, gain tables, sp.txt) through the engine score; the original audio is read here,
# on the fitting side only.
import os, sys, shutil, subprocess, time, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lab
SEED = 20261116                                   # the one seeded random source of the loop (search moves): fix here
RNG = np.random.default_rng(SEED)
HERE = os.path.dirname(os.path.abspath(__file__)); ENGINE = os.path.abspath(HERE + '/../engine')
OUT = '/Users/alex/Music/foolish_cities_v5/seoul11_own/loop_0-12'; WORK = HERE + '/work'
ORIG_MIX = '/Users/alex/Dev/lyria-cities/3_seoul/se_11_song_club_mix.mp3'
ORIG_SYN = '/Users/alex/Music/foolish_cities_v5/seoul11_own/synth_only/seoul11_synths_only_0-42.m4a'
DRUMS = ['kick', 'clap', 'hat', 'sub', 'perc']   # the synths-only target has no sub bass (30-70 Hz 28-36 dB under the mix): the sub is scored with the drums
SYNTHS = ['oct', 'pew0', 'sweep', 'quack', 'pew', 'pad', 'glidy', 'glidylo', 'glidyhi', 'columns', 'root', 'root2', 'kickduck', 'col2', 'sweep', 'quack2']
CUT_BEAT = 13.0 / 0.375

def orig_specs():
    c = WORK + '/orig_specs.npz'
    if os.path.exists(c):
        z = np.load(c, allow_pickle=True); return z['mix'].item(), z['syn'].item(), z['xm'], z['xs']
    xm = lab.load(ORIG_MIX); xs = lab.load(ORIG_SYN); Sm = lab.specs(xm); Ss = lab.specs(xs)
    os.makedirs(WORK, exist_ok=True); np.savez(c, mix=np.array(Sm, dtype=object), syn=np.array(Ss, dtype=object), xm=xm, xs=xs); return Sm, Ss, xm, xs

def render(name, score_bin, sp_file, data_dir=None):
    w = WORK + '/' + name; shutil.rmtree(w, ignore_errors=True); os.makedirs(w + '/data')
    src = data_dir or HERE + '/data'
    for f in os.listdir(src):
        if f.endswith('.ev') and f not in ('holes.ev', 'lpcurve.ev'):   # keep only the events that can sound in 0-13 s
            ls = [l for l in open(src + '/' + f) if l.strip() and float(l.split()[0]) < CUT_BEAT]
            open(w + '/data/' + f, 'w').writelines(ls)
        elif not os.path.isdir(src + '/' + f): shutil.copy(src + '/' + f, w + '/data/' + f)
    shutil.copy(sp_file, w + '/data/sp.txt')
    outs = {}
    for tag, solo in (('mix', SYNTHS + DRUMS), ('syn', SYNTHS)):
        env = dict(os.environ, ENGINE=ENGINE, SOLO=','.join(solo))
        r = subprocess.run(['nice', '-n', '10', os.path.abspath(score_bin), 'full', 'o_' + tag], cwd=w, env=env, capture_output=True, text=True)
        if r.returncode: print(r.stderr[-2000:]); raise SystemExit('render failed')
        outs[tag] = lab.load(w + '/o_%s/full_solo.wav' % tag)
    return outs, w

def score(name, outs, chart=True, tag=''):
    Sm, Ss, xm, xs = orig_specs(); res = {}
    for k, S, xo in (('mix', Sm, xm), ('syn', Ss, xs)):
        # one global gain: power match, then shifted so the weighted median of the FFT 2048 diff is 0 dB (the loud low end must not set the level of everything else)
        g = lab.gain_match(xo, outs[k]); xr = outs[k] * g; Sr = lab.specs(xr); D = lab.diffs(S, Sr)
        d2, _, lo2 = D[2048]; sh = float(np.median(d2[lo2 > -60])); xr = xr * 10 ** (sh / 20); Sr = lab.specs(xr); D = lab.diffs(S, Sr); tot, per = lab.loss(D)
        res[k] = (tot, per, D, Sr, xr)
        if chart:
            d = OUT + '/charts/' + name; os.makedirs(d, exist_ok=True)
            lab.chart(D, d + '/diff_%s_small.png' % k, '%s %s: diff, FFT 256-2048' % (name, k), keys=[256, 512, 1024, 2048])
            lab.chart(D, d + '/diff_%s_large.png' % k, '%s %s: diff, FFT 8192, 32768, CQT' % (name, k), keys=[8192, 32768, 'cqt'])
    total = res['mix'][0] + res['syn'][0]
    return total, res

def report(name, total, res, note=''):
    lines = ['%s  TOTAL %.3f  (mix %.3f, syn %.3f) %s' % (name, total, res['mix'][0], res['syn'][0], note)]
    for k in ('mix', 'syn'):
        per = res[k][1]
        lines.append('  %s  ' % k + '  '.join('%s:l1 %.2f s %.2f fl %.3f lo %+.1f mid %+.1f hi %+.1f' % (kk, v['l1'], v['s'], v['flat'], v['lo'], v['mid'], v['hi']) for kk, v in per.items() if kk in (256, 2048, 32768, 'cqt')))
    for k in ('mix', 'syn'):
        bl = lab.blobs(res[k][2], 2048)[:10]
        lines.append('  blobs %s (FFT 2048, top 10): ' % k + '; '.join('%s %+.0fdB %.2f-%.2fs %.0f-%.0fHz sl%.1f' % (b['kind'], b['db'], b['t0'], b['t1'], b['f0'], b['f1'], b['slope']) for b in bl))
    txt = '\n'.join(lines); print(txt)
    with open(OUT + '/loop_log.txt', 'a') as f: f.write(time.strftime('%H:%M ') + txt + '\n')
    return txt

def save_audio(name, outs):
    w = WORK + '/' + name
    return w + '/o_mix/full_solo.wav', w + '/o_syn/full_solo.wav'

# ---------- sp.txt as a parameter vector
def read_sp(path):
    rows = []
    for l in open(path):
        p = l.split()
        if p: rows.append([p[0]] + [float(v) for v in p[1:]])
    return rows
def write_sp(rows, path):
    with open(path, 'w') as f:
        for r in rows: f.write(r[0] + ' ' + ' '.join('%.6g' % v for v in r[1:]) + '\n')

def search(name, base_sp, n, score_bin, space, data_dir=None):
    # seeded random local search: space = list of (track, index, step, lo, hi); one to three coordinates per trial
    rows = read_sp(base_sp); outs, _ = render(name + '_s0', score_bin, base_sp, data_dir); best, res = score(name + '_s0', outs, chart=False)
    report(name + '_s0', best, res, 'search start')
    for it in range(1, n + 1):
        trial = [list(r) for r in rows]; moved = []
        for j in RNG.choice(len(space), size=int(RNG.integers(1, 4)), replace=False):
            tr, ix, st, lo, hi = space[j]
            for r in trial:
                if r[0] == tr:
                    old = r[ix]; r[ix] = float(np.clip(old + st * RNG.standard_normal(), lo, hi)); moved.append('%s[%d] %.4g->%.4g' % (tr, ix, old, r[ix]))
        p = WORK + '/%s_trial.txt' % name; write_sp(trial, p)
        outs, _ = render(name + '_t', score_bin, p, data_dir); tot, res = score(name + '_t', outs, chart=False)
        keep = tot < best - 1e-3
        with open(OUT + '/loop_log.txt', 'a') as f: f.write('  search %s %d: %s -> %.3f (%s)\n' % (name, it, ', '.join(moved), tot, 'KEEP' if keep else 'drop'))
        print(it, moved, '%.3f' % tot, 'KEEP' if keep else '')
        if keep: best = tot; rows = trial; write_sp(rows, WORK + '/%s_best.txt' % name)
    write_sp(rows, WORK + '/%s_best.txt' % name); return best

if __name__ == '__main__':
    cmd, name = sys.argv[1], sys.argv[2]
    if cmd == 'eval':
        sb = sys.argv[3] if len(sys.argv) > 3 else HERE + '/score_loop'; sp = sys.argv[4] if len(sys.argv) > 4 else HERE + '/data/sp.txt'
        dd = sys.argv[5] if len(sys.argv) > 5 else None
        outs, w = render(name, sb, sp, dd); tot, res = score(name, outs); report(name, tot, res, sys.argv[6] if len(sys.argv) > 6 else '')

# ---------- joint level fit on solo stems (power-additive approximation of the mix), then gains go into sp.txt as gain:<track>
PARTS = {'sub': ['sub'], 'kick': ['kick'], 'clap': ['clap'], 'hat': ['hat'], 'quack': ['quack'], 'pad': ['pad'], 'glroot': ['root'], 'columns': ['columns'], 'pew': ['pew'], 'sweep': ['sweep'], 'pew0': ['pew0'], 'oct': ['oct'], 'perc': ['perc']}
def stems(name, score_bin, sp_file, data_dir=None, parts=PARTS):
    w = WORK + '/' + name; render(name, score_bin, sp_file, data_dir)
    st = {}
    for p, trs in parts.items():
        env = dict(os.environ, ENGINE=ENGINE, SOLO=','.join(trs + ['kickduck']))
        subprocess.run(['nice', '-n', '10', os.path.abspath(score_bin), 'full', 'st_' + p], cwd=w, env=env, capture_output=True)
        f = w + '/st_%s/full_solo.wav' % p
        if os.path.exists(f): st[p] = lab.load(f)
    return st

def stem_specs(st):
    return {p: lab.specs(x) for p, x in st.items()}

def combine(SS, gdb, parts):
    out = {}
    for k in next(iter(SS.values())):
        P = sum(10 ** (gdb[p] / 10) * SS[p][k][0] for p in parts); out[k] = (P, SS[parts[0]][k][1])
    return out

def lvl_loss(So, Sr):
    tot = {}
    for k in So: tot[k] = np.sum(So[k][0]); 
    # global level: power match then weighted median shift of the 2048 diff
    g = sum(np.sum(So[k][0]) for k in So) / max(sum(np.sum(Sr[k][0]) for k in Sr), 1e-30)
    Sr = {k: (Sr[k][0] * g, Sr[k][1]) for k in Sr}; D = lab.diffs(So, Sr); d2, _, lo2 = D[2048]; sh = np.median(d2[lo2 > -60])
    Sr = {k: (Sr[k][0] * 10 ** (sh / 10), Sr[k][1]) for k in Sr}; D = lab.diffs(So, Sr); return lab.loss(D)[0]

def fit_levels(SS, rounds=3, step=(3.0, 1.0, 0.5)):
    Sm, Ss, _, _ = orig_specs(); allp = list(SS); synp = [p for p in allp if p not in DRUMS]
    g = {p: 0.0 for p in allp}
    f = lambda g: lvl_loss(Sm, combine(SS, g, allp)) + lvl_loss(Ss, combine(SS, g, synp))
    best = f(g)
    for stp in step:
        for r in range(rounds):
            imp = False
            for p in allp:
                for d in (stp, -stp):
                    g2 = dict(g); g2[p] += d; v = f(g2)
                    if v < best - 1e-3: best, g, imp = v, g2, True; break
            if not imp: break
    return g, best

DEFAULT_GAIN = {'kick': -5, 'clap': -6, 'hat': -8, 'sub': -6, 'perc': -8}
def apply_gains(sp_in, gdb, sp_out):
    rows = read_sp(sp_in)
    for p, d in gdb.items():
        for tr in PARTS[p]:
            r = [r for r in rows if r[0] == 'gain:' + tr]
            if r: r[0][1] += d
            else: rows.append(['gain:' + tr, DEFAULT_GAIN.get(tr, 0) + d])
    write_sp(rows, sp_out)

if __name__ == '__main__' and sys.argv[1] == 'levels':
    name, sb, sp, out = sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5]; dd = sys.argv[6] if len(sys.argv) > 6 and sys.argv[6] else None
    SS = stem_specs(stems(name, sb, sp, dd)); g, b = fit_levels(SS)
    print('level fit (dB deltas):', ' '.join('%s %+.1f' % kv for kv in g.items()), ' loss(power-additive) %.3f' % b)
    apply_gains(sp, g, out)
    with open(OUT + '/loop_log.txt', 'a') as f: f.write('  levels %s: %s -> %.3f\n' % (name, ' '.join('%s %+.1f' % kv for kv in g.items()), b))
