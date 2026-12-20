#!/bin/bash
# Builds imsg_facts from the real kernel and prints the numbers of scene I01 (facts F111 to F119 of ../../facts.py): run.sh [SEED0 [PLAYERS]]
# IMSG_BOARDS=1 also prints the board after each move, and IMSG_PARTS=1 the notches of every part of every wheel. The film uses SEED0 1 and 2 players. The kernel must write replay format 12 (commit 291e9f5f4 or later). FOOLISH=/path/to/repo reads another checkout.
# It builds two programs outside the repository (BUILD, or a folder in TMPDIR):
#   imsg_facts        links a copy of replay.c with one added trace call (the choice in the menu of each move)
#   imsg_facts_plain  links the unchanged replay.c; its code must equal the traced one
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
R="$(cd "${FOOLISH:-$HERE/../../../../../../..}" && pwd)"; C="$R/foolish/c"
BUILD="${BUILD:-${TMPDIR:-/tmp}/imsg_facts}"; OBJ="$BUILD/obj"; mkdir -p "$OBJ"
CFLAGS=(-O2 -ffp-contract=off -fno-math-errno -Wno-deprecated-declarations -I"$C/src" -I"$R/shared/c" -DACCELERATE_NEW_LAPACK -DCD_LEAFBOOK)
[ "$(cat "$BUILD/from" 2>/dev/null)" = "$R" ] || { find "$OBJ" -name '*.o' -delete; echo "$R" > "$BUILD/from"; }
SRCS=$(cd "$C" && make -s print-core)
# The traced copy: one declaration and one call, and each anchor must match one time.
A1='static void run_replay_v6(RModel \*m, Coder \*c, Src \*s, uint32_t n_atoms) {'
A2='        int k = coder_code(c, g_weights, n_opts, chosen);'
[ "$(grep -c "^$A1\$" "$C/src/replay.c")" = 1 ] || { echo "anchor 1 is not unique"; exit 1; }
[ "$(grep -cF "$A2" "$C/src/replay.c")" = 1 ] || { echo "anchor 2 is not unique"; exit 1; }
awk -v a2="$A2" '
/^static void run_replay_v6\(RModel \*m, Coder \*c, Src \*s, uint32_t n_atoms\) \{$/ {
    print "extern void imsg_trace(const void *opts, const uint32_t *w, int n, int k, int encode);"
}
{ print }
index($0, a2) == 1 { print "        imsg_trace(g_opts, g_weights, n_opts, k, c->encode);" }
' "$C/src/replay.c" > "$BUILD/replay_traced.c"
[ "$(diff "$C/src/replay.c" "$BUILD/replay_traced.c" | grep -c '^>')" = 2 ] || { echo "the trace patch is not 2 lines"; exit 1; }
pids=()
for s in $SRCS; do
    case "$s" in src/replay.c) continue;; esac
    o="$OBJ/$(echo "$s" | tr '/.' '__').o"
    if [ ! -f "$o" ] || [ "$C/$s" -nt "$o" ]; then
        ( cd "$C" && clang "${CFLAGS[@]}" -c "$s" -o "$o" ) &
        pids+=($!)
        if [ ${#pids[@]} -ge 6 ]; then for p in "${pids[@]}"; do wait "$p"; done; pids=(); fi
    fi
done
for p in ${pids[@]+"${pids[@]}"}; do wait "$p"; done
clang "${CFLAGS[@]}" -c "$C/src/replay.c" -o "$OBJ/replay_plain.o"
clang "${CFLAGS[@]}" -c "$BUILD/replay_traced.c" -o "$OBJ/replay_traced.o"
clang "${CFLAGS[@]}" -DIMSG_TRACED -c "$HERE/imsg_facts.c" -o "$OBJ/imsg_facts_t.o"
clang "${CFLAGS[@]}" -c "$HERE/imsg_facts.c" -o "$OBJ/imsg_facts_p.o"
CORE=$(ls "$OBJ"/*.o | grep -v -e replay_plain -e replay_traced -e imsg_facts_)
clang $CORE "$OBJ/replay_traced.o" "$OBJ/imsg_facts_t.o" -o "$BUILD/imsg_facts" -lm -framework Accelerate
clang $CORE "$OBJ/replay_plain.o" "$OBJ/imsg_facts_p.o" -o "$BUILD/imsg_facts_plain" -lm -framework Accelerate
set -- "${1:-1}" "${2:-2}"
"$BUILD/imsg_facts" "$@" | tee "$BUILD/out.txt"
[ "$(grep '^code hex' "$BUILD/out.txt")" = "$("$BUILD/imsg_facts_plain" "$@" | grep '^code hex')" ] && echo "the unchanged replay.c gives the same code" || { echo "the trace changed the code"; exit 1; }
