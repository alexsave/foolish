#!/bin/bash
# usage: tests/all.sh - every live test, each on a server of its own, four at a time. The logs
# are in ${TMPDIR:-/tmp}/foolish_e2e/all.
cd "$(dirname "$0")/.."
D=${TMPDIR:-/tmp}/foolish_e2e/all; mkdir -p "$D"
make -C gdext all test >"$D/gdext.log" 2>&1 || { echo "FAIL the C tests: $D/gdext.log"; exit 1; }
make -C ../../c_base build/cbase build/test/fake_steam >"$D/cbase.log" 2>&1 || { echo "FAIL the server build: $D/cbase.log"; exit 1; }
GODOT=${GODOT:-$(command -v godot || echo /Applications/Godot.app/Contents/MacOS/Godot)}
H=$(mktemp -d); HOME=$H "$GODOT" --headless --path . --import >"$D/import.log" 2>&1
# The longest first, so that they overlap.
one() {
    t=$1; speed=1; steam=
    [ "$t" = win_screen ] && speed=8    # a whole game, at the pace of bots that do not think
    [ "$t" = steam ] && steam=1
    PORT=$2 SPEED=$speed STEAM=$steam tests/e2e.sh "tests/e2e_$t.gd" >"$D/$t.log" 2>&1 && ! grep -q 'SCRIPT ERROR' "$D/$t.log" \
        && echo "ok   $t" || { echo "FAIL $t: $D/$t.log"; return 1; }
}
export -f one; export D
LIST="win_screen table_play cast_drops achievements deal_table"
for f in tests/e2e_*.gd; do t=${f#tests/e2e_}; t=${t%.gd}; case " $LIST " in *" $t "*) ;; *) LIST="$LIST $t" ;; esac; done
p=${BASE_PORT:-8100}; for t in $LIST; do p=$((p + 1)); echo "$t $p"; done | xargs -P 4 -L 1 bash -c 'one $0 $1'
