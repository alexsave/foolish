#!/bin/bash
# Draws the paint of the city bots film into $1 with headless Chrome, 4 at a time (the long cut's ../make_textures.sh stays as it is).
# Default place: /Users/alex/Dev/foolish-bench-history-raw/movie3d-bots/tex, where kit/mats.py (BOTS_TEX) finds it. ONLY=city_3 draws one pair.
OUT=${1:-/Users/alex/Dev/foolish-bench-history-raw/movie3d-bots/tex}; HERE=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$OUT"; cp "$HERE/textures.html" "$OUT/textures.html"
shot() { # name w h query
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --mute-audio --allow-file-access-from-files \
        --user-data-dir="$OUT/.chrome_$1" --hide-scrollbars --force-device-scale-factor=1 --virtual-time-budget=4000 \
        --window-size=$2,$3 --screenshot="$OUT/$1.png" "file://$OUT/textures.html?$4" >/dev/null 2>&1
    rm -rf "$OUT/.chrome_$1"
}
job() { # name query: the colour and the gold mask
    [ -n "$ONLY" ] && [ "$ONLY" != "$1" ] && return
    shot "$1" 2048 1024 "$2" & shot "$1_m" 2048 1024 "$2&mask=1" &
}
for i in 0 1 2 3 4 5 6 7; do job city_$i "kind=city&n=$i"; [ $((i % 2)) = 1 ] && wait; done
for p in reader teacher greyblue cream wine; do job plain_$p "kind=plain&n=$p"; done; wait
if [ -z "$ONLY" ] || [ "$ONLY" = micro ]; then shot micro 810 496 "kind=micro"; fi
wait
