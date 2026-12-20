#!/bin/bash
# Kills a render in the middle, again and again, and lets it continue: kill.sh TEXDIR WORKDIR
# Each frame file must be whole at every moment, no finished frame may be rendered again, and the set must be complete at the end.
H=$(cd "$(dirname "$0")" && pwd); B=/Applications/Blender.app/Contents/MacOS/Blender; W=$2; D=$W/S00; rm -rf "$D"; mkdir -p "$W"; bad=0
# exec: the kill must hit Blender itself, not a shell around it
film() { exec "$B" -b --factory-startup -P "$H/../film.py" -- "$1" "$W" S00 300 340 --scale 50; }
whole() { for f in "$D"/[0-9][0-9][0-9][0-9][0-9].png; do [ -e "$f" ] && { [ "$(tail -c 8 "$f" | head -c 4)" = IEND ] || { echo "half a file: $f"; bad=1; }; }; done; }
for after in 1.9 3.3 4.3; do
    film "$1" > "$W/log" 2>&1 & p=$!; sleep $after; kill -9 $p; wait $p 2> /dev/null; whole
    echo "killed after $after s: $(find "$D" -name '?????.png' | wc -l | tr -d ' ') whole frames, $(find "$D" -name '*.part.png' | wc -l | tr -d ' ') part files"
done
head -c 3000 /dev/urandom > "$D/00330.png"                                         # a broken file under the name of a frame
KEPT=$(cd "$D" && ls 0030?.png 2> /dev/null); L=$(cd "$D" && stat -f '%N %m %i' $KEPT); [ "$(echo $KEPT | wc -w)" -ge 3 ] || { echo "too few frames before the last run: $KEPT"; bad=1; }
(film "$1") > "$W/log" 2>&1; whole; grep " done: " "$W/log"
[ "$L" = "$(cd "$D" && stat -f '%N %m %i' $KEPT)" ] || { echo "a finished frame was rendered again"; bad=1; }
[ "$(find "$D" -name '*.png' | wc -l | tr -d ' ')" = 40 ] || { echo "the set is not 40 files"; bad=1; }
[ $bad = 0 ] && echo "PASS: no half frame, and the render continued"; exit $bad
