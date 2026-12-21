#!/bin/bash
# Renders the whole movie into WORKDIR: render.sh WORKDIR AUDIO_GEN_DIR OUT.mp4
# Two workers take chunks of frames in turn. A frame that exists is skipped, so a stopped run continues where it was.
W=$1; GEN=$2; OUT=$3; HERE=$(cd "$(dirname "$0")" && pwd); B=/Applications/Blender.app/Contents/MacOS/Blender; N=$(python3 -c "import sys;sys.path.insert(0,'$HERE');import story;print(story.FRAMES)"); CH=300
mkdir -p "$W"
work() { # script dir start-chunk
    for ((c = $3; c * CH < N; c += 2)); do for try in 1 2 3; do
        "$B" -b --factory-startup -P "$HERE/$1" -- "$W/tex" "$W/$2" $((c * CH)) $((c * CH + CH)) >> "$W/$2.$3.log" 2>&1 && break
    done; done
}
count() { find "$W/$1" -name '[0-9]*.png' ! -name '*part*' | wc -l | tr -d ' '; }
work film.py f 0 & work film.py f 1 & wait; echo "main $(count f) of $N $(date)"
work hud.py h 0 & work hud.py h 1 & wait; echo "overlay $(count h) of $N $(date)"
[ "$(count f)" = "$N" ] && [ "$(count h)" = "$N" ] || { echo "frames are missing"; exit 1; }
python3 "$HERE/score.py" "$W/score.wav" "$GEN" && "$HERE/grade.sh" "$W" "$OUT" && echo "done $OUT"
