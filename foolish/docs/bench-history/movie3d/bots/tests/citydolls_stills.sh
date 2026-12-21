#!/bin/bash
# Renders the stills of the eight city dolls in one Blender run (through the GPU queue) and copies them to stills/M1..M8 and for_alex.
#     tests/citydolls_stills.sh [extra film.py options]
set -e
B=/Applications/Blender.app/Contents/MacOS/Blender
H=$(cd "$(dirname "$0")/.." && pwd)
TEX=/Users/alex/Dev/foolish-bench-history-raw/movie3d/tex
RAW=/Users/alex/Dev/foolish-bench-history-raw/movie3d-bots
CITY=(miami new_york seoul madrid vienna warsaw st_petersburg moscow)
cd "$H"
"$H/../long/tools/gpu.sh" "$B" -b --factory-startup --python-exit-code 1 -P film.py -- "$TEX" "$RAW/stills" tests/citydolls_scene.py 0 0 \
    --frames 0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16 --force --scale 50 --samples 8 "$@"
mkdir -p "$RAW/for_alex"
for i in 0 1 2 3 4 5 6 7; do
    mkdir -p "$RAW/stills/M$((i + 1))"
    for v in 0 1; do
        n=$(printf "%05d" $((1 + 2 * i + v)))
        cp "$RAW/stills/M0/$n.png" "$RAW/stills/M$((i + 1))/0000$v.png"
        [ $v = 0 ] && name=front || name=threequarter
        cp "$RAW/stills/M0/$n.png" "$RAW/for_alex/dolls_v2_${CITY[$i]}_$name.png"
        [ "$n" = 00000 ] || rm "$RAW/stills/M0/$n.png"
    done
done
cp "$RAW/stills/M0/00000.png" "$RAW/for_alex/dolls_v2_lineup.png"
ls -la "$RAW/stills"/M*/0000*.png | awk '{print $5, $9}'
