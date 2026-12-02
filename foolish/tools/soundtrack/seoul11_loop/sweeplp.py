# sweeplp.py SP_BASE "sweep row" "padnoise1,padnoise2" "gain1,gain2" : grid; per point the ridge cross-section error vs the original (synths-only and mix) and the loss
import sys, os, numpy as np, loop, ridgeprofile as rp
base, row = sys.argv[1], [sys.argv[2].split()[0]] + [float(v) for v in sys.argv[2].split()[1:]]
pns = [float(v) for v in sys.argv[3].split(',')]; gains = [float(v) for v in sys.argv[4].split(',')]
OS = rp.profile(loop.ORIG_SYN)[0]; OM = rp.profile(loop.ORIG_MIX)[0]
def err(A, B): m = ~np.isnan(A) & ~np.isnan(B); return np.sqrt(np.mean((A[m] - B[m]) ** 2))
for pn in pns:
    for g in gains:
        rows = [list(r) for r in loop.read_sp(base) if r[0] not in ('sweep', 'gain:sweep')] + [row, ['gain:sweep', g]]
        for r in rows:
            if r[0] == 'pad': r[15] = pn
        p = loop.WORK + '/slp.txt'; loop.write_sp(rows, p); outs, w = loop.render('slp_%g_%g' % (pn, g), './score_loop2', p, os.environ.get('DD', loop.HERE + '/data_it11'))
        S = rp.profile(w + '/o_syn/full_solo.wav'); M = rp.profile(w + '/o_mix/full_solo.wav'); tot, res = loop.score('slp', outs, chart=False)
        print('pad noise %.2f sweep %+.0f dB: syn ridge %+.1f dB width %.2f, shape err %.1f | mix ridge %+.1f width %.2f, shape err %.1f | loss %.3f (mix %.3f syn %.3f)' % (pn, g, S[1], S[2], err(S[0], OS), M[1], M[2], err(M[0], OM), tot, res['mix'][0], res['syn'][0]), flush=True)
