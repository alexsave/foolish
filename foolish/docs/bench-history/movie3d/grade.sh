#!/bin/bash
# Joins the two passes and the sound: grade.sh WORKDIR OUT.mp4 [START_FRAME COUNT]
W=$1; OUT=$2; A=${3:-0}; C=${4:-99999}; [ -n "$3" ] && SEEK="-ss $(echo "scale=4; $A/60" | bc)"
G="[1]format=rgba,split=3[t][b1][b2];[b1]colorchannelmixer=rr=0:gg=0:bb=0:aa=.95,gblur=5[s1];[b2]colorchannelmixer=rr=0:gg=0:bb=0:aa=.85,gblur=26[s2];[0]vignette=PI/5.2,format=rgba[m];[m][s2]overlay[x];[x][s1]overlay[y];[y][t]overlay,format=yuv420p"
ffmpeg -v error -y -framerate 60 -start_number $A -i "$W/f/%05d.png" -framerate 60 -start_number $A -i "$W/h/%05d.png" $SEEK -i "$W/score.wav" \
    -filter_complex "$G[v]" -map "[v]" -map 2:a -frames:v $C -c:v libx264 -preset slow -crf 16 -tune animation -color_primaries bt709 -color_trc bt709 -colorspace bt709 -c:a aac -b:a 256k -shortest -movflags +faststart "$OUT"
