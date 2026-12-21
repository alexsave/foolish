#!/bin/bash
# Joins the passes and the sound: grade.sh WORKDIR OUT.mp4 [STEP]
# SCENES="S05 S07" joins only those. STEP is the --step of render.sh. The sound is WORKDIR/score.wav, when it is there.
W=$1; OUT=$2; STEP=${3:-1}; H=$(cd "$(dirname "$0")" && pwd); FPS=$((60 / STEP)); [ -n "$OUT" ] || { sed -n 2,3p "$0"; exit 1; }
DIPS=$(python3 "$H/kit/join.py" "$W" "$STEP" $SCENES) || exit 1
F=$(ls "$W/seq/f" | head -1); E=${F##*.}; S=$(ffprobe -v error -show_entries stream=height -of csv=p=0 "$W/seq/f/$F"); b() { echo "scale=3; $1 * $S / 1080" | bc; }   # the blurs follow the picture size
IN=(-framerate $FPS -i "$W/seq/f/%06d.$E"); N=1; G="[0]vignette=PI/5.2,format=rgba[y]"
if [ -d "$W/seq/h" ]; then IN+=(-framerate $FPS -i "$W/seq/h/%06d.png"); N=2
    G="[1]format=rgba,split=3[t][b1][b2];[b1]colorchannelmixer=rr=0:gg=0:bb=0:aa=.95,gblur=$(b 5):planes=8[s1];[b2]colorchannelmixer=rr=0:gg=0:bb=0:aa=.85,gblur=$(b 26):planes=8[s2];[0]vignette=PI/5.2,format=rgba[m];[m][s2]overlay[x];[x][s1]overlay[z];[z][t]overlay[y]"; fi
A=(); [ -f "$W/score.wav" ] && [ -z "$SCENES" ] && { IN+=(-i "$W/score.wav"); A=(-map $N:a -c:a aac -b:a 256k -shortest); }
ffmpeg -v error -y "${IN[@]}" -filter_complex "$G;[y]format=yuv420p,$DIPS[v]" -map "[v]" "${A[@]}" -c:v libx264 -preset $([ $STEP = 1 ] && echo slow || echo veryfast) -crf 16 -tune animation \
    -color_primaries bt709 -color_trc bt709 -colorspace bt709 -movflags +faststart "$OUT" && echo "$OUT: $(ffprobe -v error -show_entries format=duration -of csv=p=0 "$OUT") s"
