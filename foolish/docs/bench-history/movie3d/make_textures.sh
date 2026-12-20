#!/bin/bash
# Draws every texture of film.py into $1 with headless Chrome, 4 at a time.
OUT=$1; HERE=$(cd "$(dirname "$0")" && pwd); ROOT=$HERE/../../..
mkdir -p "$OUT"
cp "$ROOT/cards/fonts/Oswald.ttf" "$ROOT/cards/out/deck/back.png" "$OUT/"
shot() { # name w h query
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --mute-audio --allow-file-access-from-files \
        --user-data-dir="$OUT/.chrome_$1" --hide-scrollbars --force-device-scale-factor=1 --virtual-time-budget=4000 \
        --window-size=$2,$3 --screenshot="$OUT/$1.png" "file://$OUT/textures.html?$4" >/dev/null 2>&1
    rm -rf "$OUT/.chrome_$1"
}
sed 's#<body#<style>@font-face{font-family:Oswald;src:url(Oswald.ttf);font-weight:200 700}</style><body#; s#^const q = #document.fonts.load("700 20px Oswald").then(() => {\nconst q = #; s#^</script>#});\n</script>#' "$HERE/textures.html" > "$OUT/textures.html"
[ -n "$ONLY" ] && { shot $ONLY; exit; }
for i in 0 1 2 3 4 5 6 7 8 9 10 11 12 13; do
    shot doll$i 3072 1536 "kind=doll&n=$i" & shot doll${i}_m 3072 1536 "kind=doll&n=$i&mask=1" &
    [ $((i % 2)) = 1 ] && wait
done
shot floor 2048 2048 "kind=floor" & shot floor_m 2048 2048 "kind=floor&mask=1" &
shot card 822 1122 "kind=card" & shot atlas 2700 1640 "kind=atlas" & wait
