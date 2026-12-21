#!/bin/bash
# Builds the kernel at commit 9883e25e two times and prints the replayed decision of scene B11 and the twins decision of B08
# (STORYBOARD_BOTS.md 8.1, facts BF75): run.sh [SEED]. The film uses SEED 9000001 (the first seed of the measured cells, FUSION.md 83).
# Run it inside L/tools/gpu.sh: the kernel build and the game count as a render run.
# It builds two programs outside the repository (BUILD, or a folder in TMPDIR), each from `git archive` of the commit:
#   plain/   cnitro_eval from the unchanged files
#   traced/  cnitro_eval from a copy of octogen_strategy.c with the trace calls of fusion_facts.c, linked with it
# The --inspect transcripts of the two must be the same, byte for byte. Then the selector writes out/ and ../../game_b11.py.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
R="$(cd "${FOOLISH:-$HERE/../../../../../../..}" && pwd)"
B="$(cd "$HERE/../.." && pwd)"
COMMIT=9883e25e
SEED="${1:-9000001}"
BUILD="${BUILD:-${TMPDIR:-/tmp}/fusion_facts}"; mkdir -p "$BUILD"

for v in plain traced; do
    if [ "$(cat "$BUILD/$v.from" 2>/dev/null)" != "$COMMIT" ]; then
        rm -rf "$BUILD/$v"; mkdir -p "$BUILD/$v"
        git -C "$R" archive "$COMMIT" foolish/c shared | tar -x -C "$BUILD/$v"
        echo "$COMMIT" > "$BUILD/$v.from"
    fi
done

# The traced copy: one declaration line and three calls (the fold of each world, on both roll-out paths, and the end of the
# noisy race). Each anchor must match the stated number of times.
SRC="$BUILD/plain/foolish/c/src/octogen_strategy.c"; DST="$BUILD/traced/foolish/c/src/octogen_strategy.c"
A1='static void og_shadow_fold(OgShadow *sh, int n, const bool *alive, const double *wfp) {'
A2='if (sh) og_shadow_fold(sh, C->n, alive, wfp);'
A3='    int f = og_best(C, keep_pen, score, nsim, alive);'
[ "$(grep -cxF "$A1" "$SRC")" = 1 ] || { echo "anchor 1 is not unique"; exit 1; }
[ "$(grep -cF "$A2" "$SRC")" = 2 ] || { echo "anchor 2 is not on two lines"; exit 1; }
[ "$(grep -cxF "$A3" "$SRC")" = 1 ] || { echo "anchor 3 is not unique"; exit 1; }
awk -v a1="$A1" -v a2="$A2" -v a3="$A3" '
$0 == a1 { print "void ff_world(int, int, int, int, const bool *, const double *); void ff_race_end(const Game *, int, const LegalMoves *, const int *, int, const double *, int, int, const double *, const double *, const int *, int, int);" }
{ print }
index($0, a2) { ind = substr($0, 1, index($0, a2) - 1); print ind "ff_world(og_fu != NULL, sh != NULL, w, C->n, alive, wfp);" }
$0 == a3 { print "    ff_race_end(g, bot_idx, moves, C->idx, C->n, keep_pen, o, f, sh.d, sh.d2, sh.n, sh.worlds, og_fu->shadow);" }
' "$SRC" > "$DST.new"
[ "$(diff "$SRC" "$DST.new" | grep -c '^>')" = 4 ] || { echo "the trace patch is not 4 lines"; exit 1; }
mv "$DST.new" "$DST"
# make reads file times only, so the traced object is compiled again each time.
rm -f "$BUILD/traced/foolish/c/build/obj/host/src/octogen_strategy.o"
diff "$SRC" "$DST" > "$BUILD/trace.diff" || true

# The flags of `make build/cnitro_eval` (the host variant), for the trace object too.
CF=$(cd "$BUILD/plain/foolish/c" && make -n -B build/obj/host/src/main_eval.o | grep -o ' -O3.*-MD' | sed 's/ -MD$//')
FF_O="$BUILD/fusion_facts.o"
( cd "$BUILD/traced/foolish/c" && clang $CF -c "$HERE/fusion_facts.c" -o "$FF_O" )
clang -O2 -DFF_MAIN "$HERE/fusion_facts.c" -o "$BUILD/fusion_facts_sel" -lm
make -s -C "$BUILD/plain/foolish/c" -j6 build/cnitro_eval
# make does not know the trace object, so the traced program is linked again each time.
rm -f "$BUILD/traced/foolish/c/build/cnitro_eval"
make -s -C "$BUILD/traced/foolish/c" -j6 build/cnitro_eval LDFLAGS="-lm -flto -framework Accelerate $FF_O"

# Step 5 of 8.1: the first seed from SEED that has an overrule with three or four candidates.
OUT="$HERE/out"; mkdir -p "$OUT"
cp "$BUILD/trace.diff" "$OUT/trace.diff"
for ((s = SEED; s < SEED + 50; s++)); do
    ARGS=(--strategy=fusion --opp=octogen --players=4 "--inspect=$s")
    "$BUILD/plain/foolish/c/build/cnitro_eval" "${ARGS[@]}" > "$BUILD/inspect_plain.txt"
    FF_OUT="$BUILD/trace.txt" "$BUILD/traced/foolish/c/build/cnitro_eval" "${ARGS[@]}" > "$BUILD/inspect_traced.txt"
    if cmp -s "$BUILD/inspect_plain.txt" "$BUILD/inspect_traced.txt"; then
        echo "seed $s: the traced copy plays the same game: the two --inspect transcripts are the same, byte for byte"
    else
        echo "seed $s: the trace changed the game"; diff "$BUILD/inspect_plain.txt" "$BUILD/inspect_traced.txt" | head; exit 1
    fi
    cp "$BUILD/inspect_plain.txt" "$OUT/inspect_$s.txt"
    x=0; "$BUILD/fusion_facts_sel" "$s" "$BUILD/inspect_plain.txt" "$BUILD/trace.txt" > "$BUILD/game_b11.py" 2> "$OUT/decisions_$s.txt" || x=$?
    cat "$OUT/decisions_$s.txt"
    [ $x = 0 ] && break
    [ $x = 3 ] || [ $x = 4 ] || exit 1
done
[ $x = 0 ] || { echo "no seed found"; exit 1; }
cp "$BUILD/game_b11.py" "$B/game_b11.py"
echo "wrote $B/game_b11.py (seed $s)"
