#!/bin/bash
# Renders the film, scene after scene: render.sh WORKDIR [--scale 50] [--step 2]
# SCENES="S05 S07" renders only those. WORKERS=2 is the number of Blender processes. BH_TEX is the folder of the textures.
# A whole frame is skipped, so a stopped run continues where it was. The main pass goes to WORKDIR/f, the lettering to WORKDIR/h.
W=$1; shift; H=$(cd "$(dirname "$0")" && pwd); B=/Applications/Blender.app/Contents/MacOS/Blender; CH=300; K=${WORKERS:-2}
TEX=${BH_TEX:-/Users/alex/Dev/foolish-bench-history-raw/movie3d/tex}; [ -n "$W" ] || { sed -n 2,4p "$0"; exit 1; }; mkdir -p "$W"
SCENES=${SCENES:-$(cd "$H" && python3 -c "import story; print(*[s.id for s in story.SCENES])")}
work() { # script dir scene frames worker options: takes each K-th chunk
    local a=$1 d=$2 s=$3 n=$4 k=$5 c try ok; shift 5
    for ((c = k; c * CH < n; c += K)); do ok=; for try in 1 2 3; do
        "$B" -b --factory-startup -P "$H/$a" -- "$TEX" "$W/$d" "$s" $((c * CH)) $((c * CH + CH < n ? c * CH + CH : n)) "$@" >> "$W/$d.$k.log" 2>&1 && { ok=1; break; }
    done; [ -n "$ok" ] || echo "$s $d: chunk at frame $((c * CH)) failed 3 times, see $W/$d.$k.log"; done
}
bad=0
for s in $SCENES; do
    n=$(cd "$H" && python3 -c "import story; print(story.scene('$s').frames)") || exit 1
    for p in film.py:f hud.py:h; do a=${p%:*}; d=${p#*:}; [ -f "$H/$a" ] || { echo "$s: $a is not there, its pass is left out"; continue; }
        L=$(for ((k = 0; k < K; k++)); do work "$a" "$d" "$s" "$n" "$k" "$@" & done; wait); [ -z "$L" ] && echo "$s $d done $(date +%H:%M)" || { echo "$L"; bad=1; }
    done
done
exit $bad
