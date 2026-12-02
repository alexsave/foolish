#!/bin/bash
# render_parts.sh OUTDIR: the non-kick parts summed (for the leak test) at the full mix's master gain, 44.1 kHz
set -e; cd "$(dirname "$0")"; OUT="$1"; MG=$(grep -o 'master gain [-0-9.]*' "$OUT/render.log" | awk '{print $3}')
SOLO=clap,snap,tzzt,hat,bass,pluck,pad,swell,crash MGAIN=$MG nice -n 10 ./score full "$OUT/solo_nokick" 2> "$OUT/solo_nokick.log"
nice -n 10 ffmpeg -v error -y -i "$OUT/solo_nokick/full_solo.wav" -ar 44100 -t 30.772245 -c:a pcm_f32le "$OUT/solo_nokick/full_solo_44k.wav"
