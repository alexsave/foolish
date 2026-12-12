#!/bin/bash
# run_local.sh LABEL [SHAPE...] - builds one milestone (milestones.txt) and runs
# its shapes on this machine: per shape a fresh server on a fresh database, the
# CPU sampler on it, the bench-history client, then the summary.
#
#   BH_WORK=<scratch dir> scripts/run_local.sh M7
#   BH_WORK=<scratch dir> BH_WARMUP=5 BH_WINDOW=20 scripts/run_local.sh M4 hum96 sat96
#
# THE SHAPES (the games count is part of each name, and so of each run's label):
#   hum192  192 games, think 2 to 4 s        sat192  192 games, think 0
#   hum96    96 games, think 2 to 4 s        sat96    96 games, think 0
# With no SHAPE, the milestone's own list in milestones.txt runs.
# BH_WARMUP (default 10) and BH_WINDOW (default 60) set the window; the client
# plays for warmup + window + 5 s, then listens 3 s more.
#
# Writes $BH_WORK/runs/<LABEL>-<SHAPE>/: env.txt (the server's env, secrets left
# out), server.log, ev.txt, client.err, cpu.log, summary.txt. On macOS the CPU
# numbers are ps totals of the server process: rig-only. On Linux, per thread
# from /proc. Every number from this script on a laptop is rig-only.
set -euo pipefail
L=${1:?usage: run_local.sh LABEL [SHAPE...]}
shift
: "${BH_WORK:?set BH_WORK to a scratch directory}"
D=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
WARM=${BH_WARMUP:-10}
WIN=${BH_WINDOW:-60}
PORT=${BH_PORT:-18181}

line=$(awk -v l="$L" '$1 == l' "$D/milestones.txt")
[ -n "$line" ] || { echo "run_local: no milestone $L in milestones.txt"; exit 2; }
read -r _ COMMIT ADAPTER SHAPELIST KNOBS <<< "$line"
[ "$ADAPTER" = ws ] || { echo "run_local: adapter $ADAPTER is not built yet (phase 1 has ws)"; exit 2; }
if [ $# -gt 0 ]; then SHAPES=("$@"); else IFS=, read -r -a SHAPES <<< "$SHAPELIST"; fi

"$D/build_client.sh" "$COMMIT"
B=$BH_WORK/$COMMIT/bin

shape() {   # shape NAME -> "GAMES THINK_MIN_US THINK_MAX_US"
    case $1 in
    hum192) echo "192 2000000 4000000" ;;
    sat192) echo "192 0 0" ;;
    hum96) echo "96 2000000 4000000" ;;
    sat96) echo "96 0 0" ;;
    *) echo "run_local: unknown shape $1" >&2; exit 2 ;;
    esac
}

ulimit -n 10240
for S in "${SHAPES[@]}"; do
    read -r GAMES TMIN TMAX <<< "$(shape "$S")"
    RUN=$L-$S
    R=$BH_WORK/runs/$RUN
    rm -rf "$R"
    mkdir -p "$R/db"
    chmod 700 "$R/db"
    # The server's env: the campaign's (memtest/harness/grav/pkg/srv.sh) and the milestone's knobs.
    envs=(PATH=/usr/bin:/bin HOME="$R" CBASE_PUBLIC_URL=http://bench.local CBASE_STORE=sqlite CBASE_DB="$R/db/cbase.sqlite"
          CBASE_LISTEN=127.0.0.1:$PORT CBASE_RATED_MIN_AGE=0 CBASE_MAX_CONNS=16384 CBASE_LISTEN_BACKLOG=4096
          CBASE_LIMIT_CREATE_USER=1000000 CBASE_LIMIT_BUMP_USER=1000000 CBASE_LIMIT_CHAT_USER=1000000
          CBASE_LIMIT_SIGNUP_ALL=1000000 CBASE_LIMIT_SIGNUP_IP=1000000)
    {
        echo "milestone $L"
        echo "commit $COMMIT"
        echo "shape $S games $GAMES think_us $TMIN..$TMAX"
        echo "window warmup_s $WARM window_s $WIN"
        echo "host $(uname -sm) rig-only"
        for e in "${envs[@]}"; do case $e in PATH=*|HOME=*) ;; *) echo "env $e" ;; esac; done
    } > "$R/env.txt"
    for kv in $KNOBS; do
        k=${kv%%=*}
        v=${kv#*=}
        if [ "$v" = - ]; then echo "env $k absent (the build has no such knob)" >> "$R/env.txt"
        else envs+=("$k=$v"); echo "env $k=$v$( [ -z "$v" ] && echo ' (empty: auto)')" >> "$R/env.txt"; fi
    done
    secrets=(CBASE_JWT_SECRET="$(openssl rand -hex 32)" CBASE_ADMIN_TOKEN="$(openssl rand -hex 32)")
    (cd "$R/db" && exec env -i "${envs[@]}" "${secrets[@]}" "$B/cbase" serve > "$R/server.log" 2>&1) &
    SRV=$!
    n=0
    until grep -q "listening on" "$R/server.log" 2>/dev/null || [ $n -gt 100 ]; do sleep 0.1; n=$((n+1)); done
    if ! grep -q "listening on" "$R/server.log"; then echo "run_local: $RUN: the server did not start"; tail -5 "$R/server.log"; kill "$SRV" 2>/dev/null || true; exit 1; fi
    # The server's own PID (the subshell execs it, so $SRV is the server).
    if [ "$(uname)" = Darwin ]; then
        python3 "$D/cpu_mac.py" "$SRV" "$R/cpu.log" &
        CPUARG=(--cpu-mac "$R/cpu.log")
    else
        bash "$D/cpu_linux.sh" "$SRV" "$R/cpu.log" &
        CPUARG=(--cpu-linux "$R/cpu.log")
    fi
    SAMP=$!
    DUR=$(python3 -c "print($WARM + $WIN + 5)")
    echo "run_local: $RUN: $GAMES games, think $TMIN..$TMAX us, $DUR s"
    rc=0
    "$B/bh-client" -p "$PORT" -g "$GAMES" -t "$TMIN" -T "$TMAX" -d "$DUR" -n "bh" -l "$RUN" -o "$R" 2> "$R/client.err" || rc=$?
    kill "$SRV" 2>/dev/null || true
    n=0
    while kill -0 "$SRV" 2>/dev/null && [ $n -lt 50 ]; do sleep 0.2; n=$((n+1)); done
    kill -9 "$SRV" 2>/dev/null || true
    wait "$SAMP" 2>/dev/null || true
    rm -rf "$R/db"
    [ $rc = 0 ] || { echo "run_local: $RUN: the client failed ($rc)"; tail -5 "$R/client.err"; exit 1; }
    python3 "$D/bh_merge.py" "$R" > "$R/merge.txt"
    python3 "$D/bh_summary.py" "$R/ev.txt" --warmup "$WARM" --window "$WIN" "${CPUARG[@]}" > "$R/summary.txt"
    grep -E "^(moves_per_s|move_p50_ms|move_p99_ms|push_p50_ms|push_p99_ms|push_lost|refused|errors_in_window|server_cpu_us_per_move)=" "$R/summary.txt" | tr '\n' ' '
    echo
done
