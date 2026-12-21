#!/bin/bash
# Renders the film: render.sh WORKDIR [--preset prelim|fast|full] [--scale 50] [--step 2]
# prelim is 960x540 at 30 frames a second (join it with STEP 2). fast and full are 1920x1080 at 60.
# SCENES="S05 S07" renders only those. WORKERS is the number of Blender processes. BH_TEX is the folder of the textures.
# A whole frame is skipped, so a stopped run continues where it was. The main pass goes to WORKDIR/f, the lettering to WORKDIR/h.
H=$(cd "$(dirname "$0")" && pwd); B=/Applications/Blender.app/Contents/MacOS/Blender; export BH_TEX=${BH_TEX:-/Users/alex/Dev/foolish-bench-history-raw/movie3d/tex}
if [ "$1" = --job ]; then       # one job of the queue below: WORKDIR script dir scene from to options
    W=$2; a=$3; d=$4; s=$5; n0=$6; n1=$7; shift 7
    for try in 1 2 3; do "$B" -b --factory-startup -P "$H/$a" -- "$BH_TEX" "$W/$d" "$s" "$n0" "$n1" "$@" >> "$W/$d.$s.$n0.log" 2>&1 && exit 0; done
    echo "$s $d: the frames from $n0 failed 3 times, see $W/$d.$s.$n0.log"; exit 1
fi
W=$1; shift; [ -n "$W" ] || { sed -n 2,5p "$0"; exit 1; }; mkdir -p "$W"; W=$(cd "$W" && pwd)
K=${WORKERS:-2}     # a third one gains nothing: the GPU is the limit
[[ " $* " == *" --preset prelim "* && " $* " != *" --step "* ]] && set -- "$@" --step 2
cd "$H" || exit 1; J=$(python3 - "$([ -f hud.py ] && echo hud.py:h)" $SCENES <<'PY'
import sys, story
CH = 4800       # a start of Blender costs about 2 s, so a job is long; it stays a multiple of the step
for s in story.SCENES:
    if sys.argv[2:] and s.id not in sys.argv[2:]: continue
    for p in ["film.py:f", sys.argv[1]]:
        for a in range(0, s.frames if p else 0, CH): print(*p.split(":"), s.id, a, min(a + CH, s.frames))
PY
) || exit 1
echo "$(echo "$J" | wc -l | tr -d ' ') jobs, $K workers, $(date +%H:%M)"
export W; echo "$J" | xargs -P "$K" -L 1 bash -c 'a=("$@"); n=$((${#a[@]} - 5)); "$0" --job "$W" "${a[@]:n:5}" "${a[@]:0:n}"' "$H/render.sh" "$@"; r=$?
echo "main $(find "$W/f" -name '?????.*' 2>/dev/null | wc -l | tr -d ' ') frames, lettering $(find "$W/h" -name '?????.png' 2>/dev/null | wc -l | tr -d ' ') frames, $(date +%H:%M)"; exit $r
