#!/bin/bash
# render.sh OUTDIR: builds the score, renders the full mix and each part solo (at the full mix's master gain), 44.1 kHz copies cut to the clip length
set -e
cd "$(dirname "$0")"; OUT="${1:-out}"; mkdir -p "$OUT"
nice clang -O2 -march=native -Wall -Wno-unused-function -Wno-unused-variable -Wno-unused-but-set-variable -o score score.c
nice -n 10 ./score full "$OUT" 2> "$OUT/render.log"
# guard (v5): every track that has an event file must have notes (an edit once hid the pluck and the pad inside a comment: 0 notes, silent)
for t in kick clap hat bass pluck pad tzzt; do if grep -qE "^  $t +syn +0 notes" "$OUT/render.log"; then echo "render.sh: track $t has 0 notes" >&2; exit 1; fi; done
MG=$(grep -o 'master gain [-0-9.]*' "$OUT/render.log" | awk '{print $3}')
for part in "kick,kclick,clap,snap,tzzt,hat:drums" "kick,kclick:kickall" "clap,snap:clapall" "clap,snap,tzzt:clapfull" "tzzt:tzzt" "bass:bass" "pluck:pluck" "pad:pad" "swell,crash:fx" "kick:kick" "clap:clap" "hat:hat"; do
  tr=${part%%:*}; nm=${part##*:}
  SOLO=$tr MGAIN=$MG nice -n 10 ./score full "$OUT/solo_$nm" 2> "$OUT/solo_$nm.log"
done
for f in "$OUT/full.wav" "$OUT"/solo_*/full_solo.wav; do
  nice -n 10 ffmpeg -v error -y -i "$f" -ar 44100 -t 30.772245 -c:a pcm_f32le "${f%.wav}_44k.wav"
done
echo "master gain $MG"
