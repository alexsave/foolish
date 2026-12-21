#!/bin/bash
# Runs the gates of STORYBOARD section 10 (and G10, no z-fighting) and prints one line a gate: check.sh [SCENE ...]
# SCENE is an id, as S07 or I01, or the path of a scene file. Without a scene: every file in scenes/. Places: BH_TEX, BH_WORK.
# GATES="G3 G4" runs only those. The stage gates need about 10 to 60 s a scene; G1 needs about 10 s.
H=$(cd "$(dirname "$0")" && pwd); B=/Applications/Blender.app/Contents/MacOS/Blender
RAW=/Users/alex/Dev/foolish-bench-history-raw; TEX=${BH_TEX:-$RAW/movie3d/tex}; W=${BH_WORK:-$RAW/movie3d-bots}/check/$(basename "${1:-all}" .py)      # a folder for each scene, so parallel runs stay apart
GATES=${GATES:-G1 G2 G3 G4 G5 G6 G7 G8 G9 G10}; SC=${BH_SCENES:-$H/scenes}; bad=0; mkdir -p "$W"
want() { [[ " $GATES " == *" $1 "* ]]; }
film() { "$B" -b --factory-startup -P "$H/film.py" -- "$TEX" "$@"; }        # OUTDIR SCENE FROM TO options
say() { echo "$*"; case "$2" in FAIL) bad=1;; esac; }

# G6 and G7 read the code; G5, G7 and G8 of the data are in story.py.
if want G6; then
    L=$(grep -nE '\brandom\.|np\.random|\btime\.(time|perf|mono)|urandom|import random|__import__|datetime|uuid' -r "$H/kit" "$SC" --include='*.py' | grep -v '/kit/rng.py:')
    for s in "$@"; do [ -f "$s" ] && L+=$(grep -nE '\brandom\.|np\.random|\btime\.(time|perf|mono)|urandom|import random|__import__|datetime|uuid' "$s" /dev/null); done
    [ -z "$L" ] && say G6 PASS "one random source" || { say G6 FAIL; echo "$L" | sed 's/^/    /'; }
fi
if want G7; then
    L=$(grep -rnI $'\xe2\x80\x94' "$H" --include='*.py' --include='*.sh' --include='*.md')
    [ -z "$L" ] && say G7 PASS "no em dash" || { say G7 FAIL; echo "$L" | cut -c1-160 | sed 's/^/    /'; }
fi
if want G7; then    # no robot, cab or taxi in the string literals of the story, the facts and the scenes (kit/words.py); the stage part is in kit/gates.py
    F=(); for f in "$H/story.py" "$H/facts.py" "$SC"/*.py "$@"; do [ -f "$f" ] && F+=("$f"); done
    L=$(python3 "$H/kit/words.py" "${F[@]}" 2>&1)
    [ -z "$L" ] && say G7 PASS "no banned word in ${#F[@]} files" || { say G7 FAIL words; echo "$L" | head -20 | cut -c1-160 | sed 's/^/    /'; }
fi
if want G5 || want G7 || want G8; then python3 "$H/story.py" > "$W/story.txt" 2>&1 && say G5,G7,G8 PASS "story.py: $(tail -1 "$W/story.txt")" || { say G5,G7,G8 FAIL story.py; grep -v '^ok' "$W/story.txt" | head -20 | sed 's/^/    /'; }; fi

[ $# = 0 ] && for f in "$SC"/[si][0-9]*.py; do n=$(basename "$f"); set -- "$@" "$(echo "${n%%_*}" | tr a-z A-Z)"; done
for s in "$@"; do
    L=; for g in G2 G3 G4 G5 G7 G8 G9 G10; do want $g && L+=",$g"; done
    if [ -n "$L" ]; then
        film "$W" "$s" 0 0 --gates "${L#,}" > "$W/log" 2>&1 || bad=1
        grep -E '^(G[0-9]|    )' "$W/log" | grep -v '^    main\|^    \^' || { say "$s" FAIL; tail -8 "$W/log"; }
    fi
    if want G1; then
        # 60 frames spread over the scene, hashed by kit/state.py in order and in reverse (one run, the scene loaded once), then three of them alone
        # in a run of their own: equal bit for bit. The digest holds all that the renderer reads. Pictures are not compared: EEVEE on Metal changes
        # a few pixels by one level between two runs of the same state, and the digest proves the state.
        film "$W" "$s" 0 0 --digest --both --spread 60 > "$W/log" 2>&1; film "$W" "$s" 0 0 --digest --spread 60 --pick 12,33,51 > "$W/log3" 2>&1
        grep '^digest' "$W/log" | awk '{print $2, $3}' | sort > "$W/d1"; grep '^reverse' "$W/log" | awk '{print $2, $3}' | sort > "$W/d2"
        grep '^digest' "$W/log3" | awk '{print $2, $3}' | sort > "$W/d3"
        D=$(comm -3 "$W/d1" "$W/d2" | awk '{print $1}' | sort -nu | tr '\n' ' '); A=$(comm -13 "$W/d1" "$W/d3" | awk '{print $1}' | tr '\n' ' ')
        if [ "$(wc -l < "$W/d1")" -eq 60 ] && [ "$(wc -l < "$W/d3")" -eq 3 ] && [ -z "$D$A" ]; then say G1 PASS "$s: 60 scenes equal in order, in reverse, alone"
        else say G1 FAIL "$s: scenes that differ: ${D:-none}; alone: ${A:-none}"; fi
    fi
    if want G2 && [ ! -f "$s" ]; then    # the border frames against the neighbours
        python3 "$H/kit/borders.py" "$s" | while read -r p pf q qf kind; do
            ls "$SC"/"$(echo "$p" | tr A-Z a-z)"_*.py "$SC"/"$(echo "$q" | tr A-Z a-z)"_*.py > /dev/null 2>&1 || { echo "G2 SKIP $p to $q: one of the two scenes is not built yet"; continue; }
            film "$W/border" "$p" 0 0 --scale 25 --force --frames "$pf" > "$W/log" 2>&1; film "$W/border" "$q" 0 0 --scale 25 --force --frames "$qf" >> "$W/log" 2>&1
            P=$(ffmpeg -v info -i "$(printf "$W/border/$p/%05d.png" "$pf")" -i "$(printf "$W/border/$q/%05d.png" "$qf")" -lavfi psnr -f null - 2>&1 | sed -n 's/.*average:\([0-9.inf]*\).*/\1/p')
            case "$P" in inf) P=99;; esac
            [ "${P%.*}" -ge 40 ] 2> /dev/null && echo "G2 PASS $p to $q ($kind): $P dB" || { echo "G2 FAIL $p to $q ($kind): ${P:-no picture} dB, 40 is needed"; exit 1; }
        done || bad=1
    fi
done
exit $bad
