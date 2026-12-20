#!/bin/bash
# The main pass of the race cut in a second slot: back.sh WORKDIR [STEP]. It goes from the last scene to the first
# and stops at the first scene that race.sh has started (its log exists). A scene file is moved in place only when whole.
H=$(cd "$(dirname "$0")/.." && pwd); B=/Applications/Blender.app/Contents/MacOS/Blender; TEX=/Users/alex/Dev/foolish-bench-history-raw/movie3d/tex
W=$(cd "$1" && pwd); STEP=${2:-2}
IDS=$(cd "$H" && python3 -c "import story; print(' '.join(s.id for s in reversed(story.SCENES)))")
for s in $IDS; do
    [ -f "$W/seg/$s.log" ] && { echo "$(date +%H:%M:%S) $s started by race.sh, stop"; exit 0; }
    "$B" --factory-startup --window-geometry 500 0 480 300 --no-window-focus -P "$H/fast/race.py" -- "$TEX" "$W/seg/$s.back.mkv" "$s" 0 0 --step "$STEP" --preset "${PRESET:-rough}" > "$W/seg/$s.back.txt" 2>&1
    grep -q "^race: $s done" "$W/seg/$s.back.txt" || { echo "$s failed, see $W/seg/$s.back.txt"; exit 1; }
    [ -s "$W/seg/$s.mkv" ] || mv "$W/seg/$s.back.mkv" "$W/seg/$s.mkv"; echo "$(date +%H:%M:%S) $(grep "^race: $s done" "$W/seg/$s.back.txt")"
done
