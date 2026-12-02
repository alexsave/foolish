# export.py WORKDIR OUTDIR : the four 12 s files at -20 LUFS (linear gain from a measured integrated loudness), m4a; numbered in listening order
import sys, subprocess, re
w, out = sys.argv[1], sys.argv[2]
items = [('01_original_mix_0-12s', '/Users/alex/Dev/lyria-cities/3_seoul/se_11_song_club_mix.mp3'), ('02_ours_mix_0-12s', w + '/o_mix/full_solo.wav'),
         ('03_original_synths_only_0-12s', '/Users/alex/Music/foolish_cities_v5/seoul11_own/synth_only/seoul11_synths_only_0-42.m4a'), ('04_ours_synths_no_drums_no_sub_0-12s', w + '/o_syn/full_solo.wav')]
for nm, src in items:
    r = subprocess.run(['ffmpeg', '-v', 'info', '-t', '12', '-i', src, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    I = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', r)[-1]); g = -20 - I
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-t', '12', '-i', src, '-af', 'volume=%.2fdB,afade=t=out:st=11.9:d=0.1' % g, '-ar', '44100', '-c:a', 'aac', '-b:a', '256k', '%s/%s.m4a' % (out, nm)], check=True)
    print('%s: %.1f LUFS -> gain %+.1f dB' % (nm, I, g))
