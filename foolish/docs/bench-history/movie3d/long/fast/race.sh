#!/bin/bash
# The race cut: race.sh WORKDIR [STEP]. STEP 2 is 30 fps. PRESET=rough2 adds the cheap key light shadow (140 ms against 85 a picture).
# Main pass: fast/race.py, one Blender with a window for each scene, raw frames into one H.264 file a scene (WORKDIR/seg).
# Lettering: hud.py at the same step into WORKDIR/h. Join: kit/join.py for the order and the dips, then one ffmpeg with WORKDIR/../score.wav.
# A finished scene file is kept, so a stopped run continues.
H=$(cd "$(dirname "$0")/.." && pwd); B=/Applications/Blender.app/Contents/MacOS/Blender; TEX=/Users/alex/Dev/foolish-bench-history-raw/movie3d/tex
W=$1; STEP=${2:-2}; [ -n "$W" ] || { sed -n 2,5p "$0"; exit 1; }; mkdir -p "$W/seg" "$W/h"; W=$(cd "$W" && pwd)
IDS=$(cd "$H" && python3 -c "import story; print(' '.join(s.id for s in story.SCENES))")
TOTAL=$(cd "$H" && python3 -c "import story; print(sum(len(range(0, s.frames, $STEP)) for s in story.SCENES))")
T0=$(date +%s)
PH="$W/phase.txt"
tick() {    # WORKDIR/progress.txt: the main pass pictures so far (from the logs, to 100), the phase, the rate
    local n; n=$(cat "$W"/seg/*.log 2>/dev/null | awk '/^race: frame/ {split($4, a, "/"); k = a[1]} /^race: .* done/ {d += $4; k = 0} END {print d + k}')
    local dt=$(( $(date +%s) - T0 )); echo "$(date +%H:%M:%S) main pass $n of $TOTAL pictures at step $STEP in $dt s ($(echo "scale=1; 1000 * $dt / ($n + 1)" | bc) ms a picture with the start); now $(cat "$PH")" > "$W/progress.txt"
}
( while kill -0 $$ 2>/dev/null; do tick; sleep 60; done ) &
for s in $IDS; do
    [ -s "$W/seg/$s.mkv" ] && continue
    echo "main pass, scene $s" > "$PH"; tick
    "$B" --factory-startup --window-geometry 0 0 480 300 --no-window-focus -P "$H/fast/race.py" -- "$TEX" "$W/seg/$s.part.mkv" "$s" 0 0 --step "$STEP" --preset "${PRESET:-rough}" > "$W/seg/$s.log" 2>&1
    grep -q "^race: $s done" "$W/seg/$s.log" || { echo "$s failed, see $W/seg/$s.log"; exit 1; }
    mv "$W/seg/$s.part.mkv" "$W/seg/$s.mkv"; grep "^race: $s done" "$W/seg/$s.log"
done
for s in $IDS; do
    echo "lettering, scene $s" > "$PH"; tick
    "$B" -b --factory-startup -P "$H/hud.py" -- "$TEX" "$W/h" "$s" 0 0 --step "$STEP" --preset rough >> "$W/h.$s.log" 2>&1 || { echo "lettering $s failed"; exit 1; }
    grep "done" "$W/h.$s.log" | tail -1
done
echo "join" > "$PH"; tick
DIPS=$(cd "$H" && python3 kit/join.py "$W" "$STEP") || exit 1
FPS=$((60 / STEP)); : > "$W/seg/list.txt"; for s in $IDS; do echo "file '$W/seg/$s.mkv'" >> "$W/seg/list.txt"; done
b() { echo "scale=3; $1 * 540 / 1080" | bc; }
G="[1]format=rgba,split=3[t][b1][b2];[b1]colorchannelmixer=rr=0:gg=0:bb=0:aa=.95,gblur=$(b 5):planes=8[s1];[b2]colorchannelmixer=rr=0:gg=0:bb=0:aa=.85,gblur=$(b 26):planes=8[s2];[0]setpts=N/$FPS/TB,vignette=PI/5.2,format=rgba[m];[m][s2]overlay[x];[x][s1]overlay[z];[z][t]overlay[y]"
ffmpeg -v error -y -f concat -safe 0 -i "$W/seg/list.txt" -framerate $FPS -i "$W/seq/h/%06d.png" -i "$W/../score.wav" \
    -filter_complex "$G;[y]format=yuv420p,$DIPS,fps=30[v]" -map "[v]" -map 2:a -c:a aac -b:a 192k -shortest \
    -c:v libx264 -preset veryfast -crf 18 -tune animation -r 30 -color_primaries bt709 -color_trc bt709 -colorspace bt709 -movflags +faststart "$W/film_race.mp4" || exit 1
echo "done: $W/film_race.mp4 at $(date +%H:%M:%S)" > "$PH"; tick
echo "$W/film_race.mp4: $(ffprobe -v error -show_entries format=duration -of csv=p=0 "$W/film_race.mp4") s, $(( $(date +%s) - T0 )) s"
