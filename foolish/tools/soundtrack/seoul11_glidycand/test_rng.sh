#!/bin/bash
# test_rng.sh [source.c]: the renderer draws every random value from the one seeded generator G (SEED), and renders deterministically.
# 1) no stray random sources in the source; 2) exactly one SEED constant and one Rng instance; 3) two renders of the same candidate are identical.
set -u
SRC="${1:-glidycand.c}"; fail=0
if grep -nE '\b(rand|random|srand|srandom|drand48|arc4random[a-z_]*|time|clock|gettimeofday)\s*\(' "$SRC" | grep -v '^\s*//' ; then echo "FAIL: stray random/time source in $SRC"; fail=1; fi
[ "$(grep -cE '^#define SEED ' "$SRC")" = 1 ] || { echo "FAIL: SEED must be defined exactly once"; fail=1; }
[ "$(grep -oE '\bRng [A-Za-z_]+ *=' "$SRC" | wc -l | tr -d " ")" = 1 ] || { echo "FAIL: exactly one Rng instance expected"; fail=1; }
HERE="$(cd "$(dirname "$0")" && pwd)"; T=$(mktemp -d); cp "$SRC" "$T/g.c"; cp "$HERE"/*.txt "$HERE"/*.h "$T/"
(cd "$T" && sed -i '' 's#"\.\./engine/dsp\.h"#"'"$HERE"'/../engine/dsp.h"#' g.c && clang -O2 -w -o g g.c && ./g render 1 a.f32 && ./g render 1 b.f32 && cmp -s a.f32 b.f32) || { echo "FAIL: renders differ or build failed"; fail=1; }
rm -rf "$T"; [ $fail = 0 ] && echo PASS; exit $fail
