#!/bin/bash
# load.sh STEP ... - on a load box, run by run.sh through SSM.
#   load.sh run LABEL SHAPE RUN HOST PORT   one run of the milestone's client
#   load.sh check                           prints the box (no change)
# The client is /opt/bh/bin/bh-client-<COMMIT> (checked against SHA256SUMS
# from the bucket). Output: /var/tmp/bh/RUN, then s3://BUCKET/res/<ARM>/RUN/
# with ev.txt compressed and the per-seat files dropped (ev.txt holds them all).
set -euo pipefail
O=${BH_OPT:-/opt/bh}
V=${BH_VAR:-/var/tmp/bh}
SHUTDOWN_MIN=150
WARM=${BH_WARMUP:-10}   # the trip uses 10 and 60; the container test uses less
WIN=${BH_WINDOW:-60}
step=${1:?usage: load.sh run LABEL SHAPE RUN HOST PORT | check}
B=$(cat "$O/bucket" 2>/dev/null || echo none)
ARM=$(cat "$O/arm" 2>/dev/null || echo none)
E=https://s3.dualstack.us-east-1.amazonaws.com
case $step in
check)
    uname -r
    nproc
    echo "arm $ARM"
    (cd "$O/bin" && sha256sum -c --quiet SHA256SUMS && echo "clients match SHA256SUMS")
    test -f "$O/READY" && echo READY
    ;;
run)
    L=${2:?label}
    S=${3:?shape}
    RUN=${4:?run}
    HOST=${5:?host}
    PORT=${6:?port}
    case $S in
    hum192) GAMES=192 TMIN=2000000 TMAX=4000000 ;;
    sat192) GAMES=192 TMIN=0 TMAX=0 ;;
    hum96) GAMES=96 TMIN=2000000 TMAX=4000000 ;;
    sat96) GAMES=96 TMIN=0 TMAX=0 ;;
    *) echo "load: unknown shape $S"; exit 2 ;;
    esac
    COMMIT=$(awk -v l="$L" '$1 == l { print $2 }' "$O/milestones.txt")
    [ -n "$COMMIT" ] || { echo "load: no milestone $L"; exit 2; }
    BIN=$O/bin/bh-client-$COMMIT
    (cd "$O/bin" && grep " bh-client-$COMMIT\$" SHA256SUMS | sha256sum -c --quiet) || { echo "load: REFUSED: $BIN does not match SHA256SUMS"; exit 1; }
    shutdown -c 2>/dev/null || true
    shutdown -h +$SHUTDOWN_MIN > /dev/null 2>&1 || true
    R=$V/$RUN
    rm -rf "$R"
    mkdir -p "$R"
    ulimit -n 65536
    {
        echo "milestone $L"
        echo "commit $COMMIT"
        echo "shape $S games $GAMES think_us $TMIN..$TMAX"
        echo "window warmup_s $WARM window_s $WIN"
        echo "arm $ARM target $HOST:$PORT"
        echo "client $(sha256sum "$BIN")"
        echo "host $(uname -srm) $(nproc) vcpu"
    } > "$R/env.txt"
    rc=0
    "$BIN" -H "$HOST" -p "$PORT" -g "$GAMES" -t "$TMIN" -T "$TMAX" -d "$((WARM + WIN + 5))" -n bh -l "$RUN" -o "$R" 2> "$R/client.err" || rc=$?
    python3 "$O/bh_merge.py" "$R" > "$R/merge.txt" 2>&1 || rc=$((rc + 100))
    python3 "$O/bh_summary.py" "$R/ev.txt" --warmup "$WARM" --window "$WIN" > "$R/summary.txt" 2>&1 || true
    find "$R" -name 'ev.[0-9]*' -delete
    xz -9 "$R/ev.txt"
    if [ "$B" != none ]; then aws s3 cp --quiet --recursive "$R" "s3://$B/res/$ARM/$RUN/" --endpoint-url $E; fi
    echo "load: $RUN rc=$rc $(grep -E '^(moves_per_s|move_p99_ms|push_p99_ms|push_lost|errors_in_window)=' "$R/summary.txt" | tr '\n' ' ')"
    exit $rc
    ;;
*) echo "usage: load.sh run LABEL SHAPE RUN HOST PORT | check"; exit 2 ;;
esac
