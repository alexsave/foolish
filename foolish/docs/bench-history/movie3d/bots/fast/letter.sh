#!/bin/bash
# The lettering of the race cut in a second slot: letter.sh WORKDIR [STEP]. It goes from the last scene to the first,
# so it meets the lettering loop of race.sh in the middle; hud.py skips finished pictures, so the two never redo much.
H=$(cd "$(dirname "$0")/.." && pwd); B=/Applications/Blender.app/Contents/MacOS/Blender; TEX=${BH_TEX:-/Users/alex/Dev/foolish-bench-history-raw/movie3d/tex}; GPU=$H/../long/tools/gpu.sh
W=$(cd "$1" && pwd); STEP=${2:-2}
IDS=$(cd "$H" && python3 -c "import story; print(' '.join(s.id for s in reversed(story.SCENES)))")
for s in $IDS; do
    "$GPU" "$B" -b --factory-startup -P "$H/hud.py" -- "$TEX" "$W/h" "$s" 0 0 --step "$STEP" --preset rough >> "$W/h.$s.back.log" 2>&1 || { echo "lettering $s failed"; exit 1; }
    echo "$(date +%H:%M:%S) $(grep done "$W/h.$s.back.log" | tail -1)"
done
