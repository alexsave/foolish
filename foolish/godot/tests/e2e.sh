#!/bin/bash
# usage: PORT=8090 SPEED=1 tests/e2e.sh tests/<script>.gd - a live test on a server of its own
ROOT=$(cd "$(dirname "$0")/../../.." && pwd)
S=${TMPDIR:-/tmp}/foolish_e2e; mkdir -p "$S"
rm -f $S/e2e_${PORT:-8090}.sqlite $S/e2e_${PORT:-8090}.sqlite-wal $S/e2e_${PORT:-8090}.sqlite-shm
CBASE_DEV=1 CBASE_LISTEN=127.0.0.1:${PORT:-8090} CBASE_DB=$S/e2e_${PORT:-8090}.sqlite CBASE_BOT_SPEEDUP=${SPEED:-1} CBASE_LIMIT_SIGNUP_IP=100 CBASE_LIMIT_SIGNUP_ALL=100 $ROOT/c_base/build/cbase serve >$S/cbase_${PORT:-8090}.log 2>&1 &
P=$!
sleep 1
H=$(mktemp -d $S/home.XXXXXX); HOME=$H FOOLISH_BACKEND_URL=http://127.0.0.1:${PORT:-8090} godot --headless --path ${PROJ:-$ROOT/foolish/godot} -s "$1" 2>&1 | grep -v '^E2E_ANIM_PLAN' | tail -25
echo "exit ${PIPESTATUS[0]}"
kill $P; rm -rf "$H"
