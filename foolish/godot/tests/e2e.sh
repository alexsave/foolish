#!/bin/bash
# usage: PORT=8090 SPEED=1 [STEAM=1] tests/e2e.sh tests/<script>.gd - a live test on a server of its own
ROOT=$(cd "$(dirname "$0")/../../.." && pwd)
GODOT=${GODOT:-$(command -v godot 2>/dev/null || echo /Applications/Godot.app/Contents/MacOS/Godot)}
S=${TMPDIR:-/tmp}/foolish_e2e; mkdir -p "$S"
rm -f $S/e2e_${PORT:-8090}.sqlite $S/e2e_${PORT:-8090}.sqlite-wal $S/e2e_${PORT:-8090}.sqlite-shm
# STEAM=1: a fake Steam, in the client (gdext/fake_steam.c) and behind the server
# (c_base/core/test/fake_steam.c).
if [ -n "${STEAM:-}" ]; then
    : > "$S/steam_${PORT:-8090}.env"
    $ROOT/c_base/build/test/fake_steam "$S/steam_${PORT:-8090}.env" >/dev/null & FAKE=$!
    n=0; until [ -s "$S/steam_${PORT:-8090}.env" ] || [ $n -gt 50 ]; do sleep 0.1; n=$((n+1)); done
    set -a; . "$S/steam_${PORT:-8090}.env"; set +a
    export FOOLISH_STEAM_LIB=$(ls $ROOT/foolish/godot/gdext/build/fake_steam/libsteam_api.*)
fi
CBASE_DEV=1 CBASE_RATED_MIN_AGE=${RATED_MIN_AGE:-0} CBASE_LISTEN=127.0.0.1:${PORT:-8090} CBASE_DB=$S/e2e_${PORT:-8090}.sqlite CBASE_BOT_SPEEDUP=${SPEED:-1} CBASE_LIMIT_SIGNUP_IP=100 CBASE_LIMIT_SIGNUP_ALL=100 $ROOT/c_base/build/cbase serve >$S/cbase_${PORT:-8090}.log 2>&1 &
P=$!
sleep 1
H=$(mktemp -d $S/home.XXXXXX)
if [ -n "${SHOT:-}" ]; then
    HOME=$H FOOLISH_BACKEND_URL=http://127.0.0.1:${PORT:-8090} "$GODOT" --path ${PROJ:-$ROOT/foolish/godot} --resolution 1280x720 -s "$1" 2>&1 | grep -v '^E2E_ANIM_PLAN' | tail -25
else
    HOME=$H FOOLISH_BACKEND_URL=http://127.0.0.1:${PORT:-8090} "$GODOT" --headless --path ${PROJ:-$ROOT/foolish/godot} -s "$1" 2>&1 | grep -v '^E2E_ANIM_PLAN' | tail -25
fi
EC=${PIPESTATUS[0]}
echo "exit $EC"
kill $P $FAKE 2>/dev/null || true; rm -rf "$H"
exit $EC
