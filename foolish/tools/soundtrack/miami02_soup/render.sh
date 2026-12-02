#!/bin/bash
# render.sh OUTDIR: builds the score, renders the full mix and each part solo (at the full mix's master gain), 44.1 kHz copies cut to the clip length
set -e
cd "$(dirname "$0")"; OUT="${1:-out}"; mkdir -p "$OUT"
nice clang -O2 -march=native -Wall -Wno-unused-function -Wno-unused-variable -Wno-unused-but-set-variable -o score score.c
nice -n 10 ./score full "$OUT" 2> "$OUT/render.log"
MG=$(grep -o 'master gain [-0-9.]*' "$OUT/render.log" | awk '{print $3}')
for part in "kick,clap,hat,tom:drums" "tom:tom" "kick:kick" "clap:clap" "hat:hat" "bass:bass" "lead:lead" "pad:pad" "swell,crash:fx" "lead,pad:tonal"; do
  tr=${part%%:*}; nm=${part##*:}
  SOLO=$tr MGAIN=$MG nice -n 10 ./score full "$OUT/solo_$nm" 2> "$OUT/solo_$nm.log"
done
for f in "$OUT/full.wav" "$OUT"/solo_*/full_solo.wav; do
  nice -n 10 ffmpeg -v error -y -i "$f" -ar 44100 -t 30.772 -c:a pcm_f32le "${f%.wav}_44k.wav"
done
echo "master gain $MG"
