#!/bin/bash
# Compares the short cut's frame 3000 with the same pose through the kit: lift.sh TEXDIR OUTDIR
H=$(cd "$(dirname "$0")" && pwd); B=/Applications/Blender.app/Contents/MacOS/Blender; mkdir -p "$2"
"$B" -b --factory-startup -P "$H/lift_short.py" -- "$1" "$2" 0 0 > "$2/lift.log" 2>&1
"$B" -b --factory-startup -P "$H/../film.py" -- "$1" "$2" "$H/lift_scene.py" 0 1 --force --samples 16 >> "$2/lift.log" 2>&1 || { tail -5 "$2/lift.log"; exit 1; }
P=$(ffmpeg -v info -i "$2/lift_short.png" -i "$2/LIFT/00000.png" -lavfi psnr -f null - 2>&1 | sed -n 's/.*average:\([0-9.inf]*\).*/\1/p')
echo "lift: $P dB against the short cut"; [ "${P%.*}" -ge 34 ]
