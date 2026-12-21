#!/bin/bash
# The race cut: race.sh WORKDIR [STEP]. STEP 2 is 30 fps.
# Main pass (bots film): film.py in a headless Blender with the preset rough2 (the cheap key light shadow and bloom), one Blender
# for each scene through the gpu.sh queue, its frames into one H.264 file a scene (WORKDIR/seg). Alex: never a visible Blender window,
# so the window renderer fast/race.py of the long cut is not used here. PRESET=rough skips the shadows.
# Lettering: hud.py at the same step into WORKDIR/h. Join: kit/join.py for the order and the dips, then one ffmpeg with WORKDIR/../score.wav.
# A finished scene file is kept, so a stopped run continues.
# REV=1 race.sh WORKDIR [STEP]: a second main pass, from the last scene to the first, that stops after the main pass; each pass skips
# a scene that the other works on now (WORKDIR/seg/SCENE.pid is alive). Run it beside race.sh to use both gpu.sh slots. GPU_WAIT: no give up in the queue.
H=$(cd "$(dirname "$0")/.." && pwd); B=/Applications/Blender.app/Contents/MacOS/Blender; TEX=${BH_TEX:-/Users/alex/Dev/foolish-bench-history-raw/movie3d/tex}; GPU=$H/../long/tools/gpu.sh
W=$1; STEP=${2:-2}; [ -n "$W" ] || { sed -n 2,5p "$0"; exit 1; }; mkdir -p "$W/seg" "$W/h" "$W/fr"; W=$(cd "$W" && pwd)
IDS=$(cd "$H" && python3 -c "import story; print(' '.join(s.id for s in story.SCENES))"); export GPU_WAIT=86400
MAIN=$IDS; [ -n "$REV" ] && MAIN=$(cd "$H" && python3 -c "import story; print(' '.join(s.id for s in reversed(story.SCENES)))")
TOTAL=$(cd "$H" && python3 -c "import story; print(sum(len(range(0, s.frames, $STEP)) for s in story.SCENES))")
T0=$(date +%s)
PH="$W/phase.txt"
tick() {    # WORKDIR/progress.txt: the main pass pictures so far (from the logs, to 100), the phase, the rate
    local n; n=$(find "$W/fr" -name '*.jpg' 2>/dev/null | wc -l | tr -d ' ')
    local dt=$(( $(date +%s) - T0 )); echo "$(date +%H:%M:%S) main pass $n of $TOTAL pictures at step $STEP in $dt s ($(echo "scale=1; 1000 * $dt / ($n + 1)" | bc) ms a picture with the start); now $(cat "$PH")" > "$W/progress.txt"
}
( while kill -0 $$ 2>/dev/null; do tick; sleep 60; done ) &
for s in $MAIN; do
    [ -s "$W/seg/$s.mkv" ] && continue
    p=$(cat "$W/seg/$s.pid" 2>/dev/null); [ -n "$p" ] && [ "$p" != $$ ] && kill -0 "$p" 2>/dev/null && { [ -n "$REV" ] && break; continue; }
    echo $$ > "$W/seg/$s.pid"
    echo "main pass, scene $s" > "$PH"; tick
    "$GPU" "$B" -b --factory-startup --python-exit-code 1 -P "$H/film.py" -- "$TEX" "$W/fr" "$s" 0 0 --step "$STEP" --preset "${PRESET:-rough2}" > "$W/seg/$s.log" 2>&1 || { echo "$s failed, see $W/seg/$s.log"; echo "race: failed" >> "$W/seg/$s.log"; exit 1; }
    ffmpeg -v error -y -framerate $((60 / STEP)) -pattern_type glob -i "$W/fr/$s/*.jpg" -c:v libx264 -preset ultrafast -crf 12 -pix_fmt yuv444p "$W/seg/$s.part.mkv" || { echo "$s encode failed"; exit 1; }
    mv "$W/seg/$s.part.mkv" "$W/seg/$s.mkv"; echo "$(date +%H:%M:%S) $s: $(ls "$W/fr/$s" | wc -l | tr -d ' ') frames"
done
[ -n "$REV" ] && exit 0
for s in $IDS; do      # wait for the scenes that the REV pass renders now
    while [ ! -s "$W/seg/$s.mkv" ]; do p=$(cat "$W/seg/$s.pid" 2>/dev/null); kill -0 "$p" 2>/dev/null || { echo "$s has no main pass; run race.sh again"; exit 1; }; sleep 10; done
done
for s in $IDS; do
    echo "lettering, scene $s" > "$PH"; tick
    "$GPU" "$B" -b --factory-startup -P "$H/hud.py" -- "$TEX" "$W/h" "$s" 0 0 --step "$STEP" --preset rough >> "$W/h.$s.log" 2>&1 || { echo "lettering $s failed"; exit 1; }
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
