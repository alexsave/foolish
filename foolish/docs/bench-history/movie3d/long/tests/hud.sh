#!/bin/bash
# Proves the lettering pass in Blender: a run makes a picture for each distinct plan, a repeat run makes none, and
# frames of one still stretch share one picture. hud.sh [WORKDIR]
H=$(cd "$(dirname "$0")" && pwd); L=$H/..; W=${1:-/tmp/bh_hud}; rm -rf "$W"; mkdir -p "$W"; bad=0
B=/Applications/Blender.app/Contents/MacOS/Blender; TEX=${BH_TEX:-/Users/alex/Dev/foolish-bench-history-raw/movie3d/tex}
run() { "$B" -b --factory-startup --python-exit-code 1 -P "$L/hud.py" -- "$TEX" "$W" S07 "$@" --scale 25 2>&1 | grep -E "^S07 done|rror"; }
a=$(run 3000 3120); echo "first run:  $a"; b=$(run 3000 3120); echo "second run: $b"
echo "$b" | grep -q "done: 0 new pictures for 120" && echo "ok   a repeat run makes no picture" || { echo "FAIL a repeat run made pictures"; bad=1; }
n=$(ls "$W/S07/pics" | wc -l | tr -d ' '); f=$(ls "$W/S07" | grep -c png); echo "$n pictures for $f frames"
[ "$n" -lt "$f" ] && [ "$f" = 120 ] && echo "ok   frames share pictures" || { echo "FAIL pictures are not shared"; bad=1; }
t=$(readlink "$W/S07/03119.png"); [ -f "$W/S07/$t" ] && echo "ok   a frame is a link to a picture" || { echo "FAIL the link is broken"; bad=1; }
exit $bad
