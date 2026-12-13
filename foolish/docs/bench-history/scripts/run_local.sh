#!/bin/bash
# run_local.sh LABEL [SHAPE...] - builds one milestone (milestones.txt) and runs
# its shapes on this machine: per shape a fresh server on a fresh database, the
# CPU sampler on it (bh-cpu), the bench-history client, bh-merge, bh-summary.
#
#   BH_WORK=<scratch dir> scripts/run_local.sh M7
#   BH_WORK=<scratch dir> BH_WARMUP=5 BH_WINDOW=20 BH_TLS=1 scripts/run_local.sh M7 hum96 sat96
#
# THE SHAPES (the games count is part of each name, and so of each run's label):
#   hum192  192 games, think 2 to 4 s        sat192  192 games, think 0
#   hum96    96 games, think 2 to 4 s        sat96    96 games, think 0
#   hum2      2 games, think 2 to 4 s        sat2      2 games, think 0   (functional checks)
#   sat1      1 game, think 0  (the one-game check of an adapter)
#   hum16    16 games, think 2 to 4 s  (the Supabase eras' Realtime probe: under the 100 messages/s limit)
#   hum40    40 games, think 2 to 4 s        sat40    40 games, think 0, at most 500 moves/s
#            (the Supabase eras: 80 seats under the Free plan's 200 connections; sat40's
#            ceiling is part of the shape, and BH_CEILING does not change it)
# With no SHAPE, the milestone's own list in milestones.txt runs.
# BH_WARMUP (default 10) and BH_WINDOW (default 60) set the window; the client
# plays for warmup + window + 5 s, then listens 3 s more.
# BH_CEILING=N: the client sends at most N moves a second in the sat shapes
# (bh-client -r, bh_pace.h); env.txt records it.
# BH_TLS=1: the client speaks HTTPS and WSS to a TLS front (stunnel in an Alpine
# container, with core/test/lib_tls.c's certificate for "localhost") that
# forwards to the server, as CloudFront fronts production.
#
# The raw files go to $BH_RAW/local/<RUN>/ (default BH_RAW:
# /Users/alex/Dev/foolish-bench-history-raw, outside every worktree); git keeps
# results/local/<RUN>/ (summary.txt, env.txt, conf.txt, MANIFEST) through
# keep_run.sh. On macOS the CPU numbers are the server process total: rig-only.
# Every number from this script on a laptop is rig-only.
set -euo pipefail
L=${1:?usage: run_local.sh LABEL [SHAPE...]}
shift
: "${BH_WORK:?set BH_WORK to a scratch directory}"
D=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
WARM=${BH_WARMUP:-10}
WIN=${BH_WINDOW:-60}
TLS=${BH_TLS:-0}
CEILING=${BH_CEILING:-}
TLS_PORT=${BH_TLS_PORT:-18443}
RAWROOT=${BH_RAW:-/Users/alex/Dev/foolish-bench-history-raw}
RESROOT=$(cd "$D/.." && pwd)/results/local

line=$(awk -v l="$L" '$1 == l' "$D/milestones.txt")
[ -n "$line" ] || { echo "run_local: no milestone $L in milestones.txt"; exit 2; }
read -r _ COMMIT ADAPTER SHAPELIST KNOBS <<< "$line"
case $ADAPTER in ws|mqtt|phoenix|express|sb*) ;; *) echo "run_local: adapter $ADAPTER is not one of ws, mqtt, phoenix, express, sb*"; exit 2 ;; esac
PORT=${BH_PORT:-$( [ "$ADAPTER" = express ] && echo 13009 || echo 18181)}   # express: the ws port is PORT - 8 (ad_express.c)
SBERA=0
case $ADAPTER in sb*) SBERA=1; PORT=54321 ;; esac   # a Supabase stack (sb_stack.sh): Kong's port
if [ $# -gt 0 ]; then SHAPES=("$@"); else IFS=, read -r -a SHAPES <<< "$SHAPELIST"; fi

if [ "$ADAPTER" = express ]; then
    for b in build_client_express build_server_express; do
        "$D/$b.sh" "$COMMIT" > "$BH_WORK/$b.log" 2>&1 || { cat "$BH_WORK/$b.log"; exit 1; }
    done
elif [ $SBERA = 1 ] && [ "$ADAPTER" != sbphoenix ]; then
    "$D/build_client_sb.sh" "$COMMIT" "$ADAPTER" > "$BH_WORK/build_client_sb_$L.log" 2>&1 || { cat "$BH_WORK/build_client_sb_$L.log"; exit 1; }
else
    "$D/build_client.sh" "$COMMIT" "$ADAPTER"
fi
[ $SBERA = 0 ] || "$D/build_sb_tree.sh" "$L" > "$BH_WORK/build_sb_tree_$L.log" 2>&1 || { tail -20 "$BH_WORK/build_sb_tree_$L.log"; exit 1; }
B=$BH_WORK/$COMMIT/bin

shape() {   # shape NAME -> "GAMES THINK_MIN_US THINK_MAX_US [CEILING]"
    case $1 in
    hum192) echo "192 2000000 4000000" ;;
    sat192) echo "192 0 0" ;;
    hum96) echo "96 2000000 4000000" ;;
    sat96) echo "96 0 0" ;;
    hum16) echo "16 2000000 4000000" ;;
    hum40) echo "40 2000000 4000000" ;;
    sat40) echo "40 0 0 500" ;;
    hum2) echo "2 2000000 4000000" ;;
    sat2) echo "2 0 0" ;;
    sat1) echo "1 0 0" ;;
    *) echo "run_local: unknown shape $1" >&2; exit 2 ;;
    esac
}

ulimit -n 10240
# The TLS front: one stunnel container for every shape, stopped at the end.
FRONT=
if [ "$TLS" = 1 ]; then
    CERTS=$BH_WORK/tls_front
    mkdir -p "$CERTS"
    LT=$(git -C "$D" rev-parse --show-toplevel)/c_base/core/test/lib_tls.c
    # The certificate and key that lib_tls.c embeds (C string lines), for "localhost".
    sed -n '/BEGIN CERTIFICATE/,/END CERTIFICATE/p' "$LT" | sed -E 's/^[^"]*"//; s/\\n"[;]?$//' > "$CERTS/cert.pem"
    sed -n '/BEGIN PRIVATE KEY/,/END PRIVATE KEY/p' "$LT" | sed -E 's/^[^"]*"//; s/\\n"[;]?$//' > "$CERTS/key.pem"
    chmod 600 "$CERTS/key.pem"
    printf 'foreground = yes\npid =\n[bh]\naccept = 0.0.0.0:%s\nconnect = host.docker.internal:%s\ncert = /c/cert.pem\nkey = /c/key.pem\n' "$TLS_PORT" "$PORT" > "$CERTS/stunnel.conf"
    FRONT_PORTS=(-p "$TLS_PORT:$TLS_PORT")
    if [ "$ADAPTER" = express ]; then
        # M-6 has a second port (ws): TLS_PORT + 1 goes to it, as the AWS trip's CloudFront sends /ws to 3001.
        printf '[bhws]\naccept = 0.0.0.0:%s\nconnect = host.docker.internal:%s\ncert = /c/cert.pem\nkey = /c/key.pem\n' "$((TLS_PORT + 1))" "$((PORT - 8))" >> "$CERTS/stunnel.conf"
        FRONT_PORTS+=(-p "$((TLS_PORT + 1)):$((TLS_PORT + 1))")
    fi
    # The image the commit pins; M-6 has no c_base, so it takes this tree's.
    BB=$BH_WORK/$COMMIT/src/c_base/providers/aws/ops/build_bootstrap.sh
    [ -f "$BB" ] || BB=$BH_WORK/$COMMIT/src/c_base/tools/build_bootstrap.sh   # M2, M3
    [ -f "$BB" ] || BB=$(git -C "$D" rev-parse --show-toplevel)/c_base/providers/aws/ops/build_bootstrap.sh
    IMG=$(sed -n 's/^IMAGE="\(.*\)"$/\1/p' "$BB")
    FRONT=bh-tls-front-$$
    docker run -d --rm --name "$FRONT" --platform linux/arm64 "${FRONT_PORTS[@]}" -v "$CERTS":/c:ro "$IMG" \
        sh -c 'apk add --no-cache stunnel > /dev/null && exec stunnel /c/stunnel.conf' > /dev/null
    trap 'docker rm -f "$FRONT" > /dev/null 2>&1 || true' EXIT
    n=0
    until docker logs "$FRONT" 2>&1 | grep -q "Configuration successful" || [ $n -gt 60 ]; do sleep 1; n=$((n+1)); done
fi
for S in "${SHAPES[@]}"; do
    read -r GAMES TMIN TMAX SCEIL <<< "$(shape "$S")"
    CEIL=""
    if [ -n "$CEILING" ] && [ "$TMAX" = 0 ]; then CEIL=$CEILING; fi   # the ceiling holds the sat shapes only
    [ -z "$SCEIL" ] || CEIL=$SCEIL                                     # a shape with its own ceiling keeps it
    RUN=$L-$S
    [ "$TLS" = 1 ] && RUN=$RUN-tls
    R=$RAWROOT/local/$RUN
    DB=$BH_WORK/db/$RUN
    rm -rf "$R" "$DB"
    mkdir -p "$R" "$DB"
    chmod 700 "$DB"
    if [ $SBERA = 1 ]; then
        # The Supabase eras: a fresh local stack per shape (sb_stack.sh), the client
        # through Kong, the Realtime probe from the seats' counts and Kong's log.
        "$D/sb_stack.sh" "$L" up
        SBO=$BH_WORK/sb/$L
        BH_ANON_KEY=$(sed -n 's/^ANON_KEY="\{0,1\}\([^"]*\)"\{0,1\}$/\1/p' "$SBO/stack.env")
        export BH_ANON_KEY BH_RT_COUNT=1
        # The eras with no move counter on the wire share a history file a game (bh_hist.h).
        export BH_HIST=$BH_WORK/hist/$RUN
        rm -rf "$BH_HIST"
        mkdir -p "$BH_HIST"
        PID=bh$(echo "$L" | tr 'A-Z' 'a-z' | sed 's/-/n/')
        trap '"$D/sb_stack.sh" "$L" down > /dev/null 2>&1 || true; [ -z "$FRONT" ] || docker rm -f "$FRONT" > /dev/null 2>&1 || true' EXIT
        {
            echo "milestone $L"
            echo "commit $COMMIT"
            echo "shape $S games $GAMES think_us $TMIN..$TMAX"
            echo "window warmup_s $WARM window_s $WIN"
            echo "host $(uname -sm) rig-only"
            echo "path direct http :$PORT (the stack's Kong)"
            echo "ceiling_moves_per_s ${CEIL:-none} (client side, bh-client -r)"
            sed 's/^/stack /' "$SBO/conf.txt"
            [ -f "$SBO/tree_info.txt" ] && sed 's/^/tree /' "$SBO/tree_info.txt"
            echo "server_cpu not sampled (the stack runs in the Docker VM)"
        } > "$R/env.txt"
        DUR=$(python3 -c "print($WARM + $WIN + 5)")
        echo "run_local: $RUN: $GAMES games, think $TMIN..$TMAX us, $DUR s"
        rc=0
        "$B/bh-client" -p "$PORT" ${CEIL:+-r "$CEIL"} -g "$GAMES" -t "$TMIN" -T "$TMAX" -d "$DUR" -n "bh" -l "$RUN" -o "$R" 2> "$R/client.err" || rc=$?
        docker logs "supabase_kong_$PID" > "$R/kong.log" 2>&1 || true
        docker logs "supabase_edge_runtime_$PID" > "$R/edge.log" 2>&1 || true
        docker logs "supabase_realtime_$PID" > "$R/realtime.log" 2>&1 || true
        "$D/sb_stack.sh" "$L" down
        trap '[ -z "$FRONT" ] || docker rm -f "$FRONT" > /dev/null 2>&1 || true' EXIT
        CPUARG=()
        [ $rc = 0 ] || { echo "run_local: $RUN: the client failed ($rc)"; tail -5 "$R/client.err"; exit 1; }
    elif [ "$ADAPTER" = express ]; then
        # M-6: the old Express + ws server, as the commit has it, in node:20.19.3-bookworm-slim (no CBASE env).
        CN=m6-bench-$$-$S
        {
            echo "milestone $L"
            echo "commit $COMMIT"
            echo "shape $S games $GAMES think_us $TMIN..$TMAX"
            echo "window warmup_s $WARM window_s $WIN"
            echo "host $(uname -sm) rig-only"
            if [ "$TLS" = 1 ]; then echo "path tls front (stunnel) https :$TLS_PORT -> :$PORT, wss :$((TLS_PORT + 1)) path /ws -> :$((PORT - 8)) (container $CN)"
            else echo "path direct http :$PORT, ws :$((PORT - 8)) (container $CN, ports 3009 and 3001 inside)"; fi
            sed 's/^/server /' "$BH_WORK/$COMMIT/express_build.txt"
            echo "server_cpu not sampled (the server runs in the Docker VM)"
        } > "$R/env.txt"
        mkdir -p "$BH_WORK/hist"
        export BH_HIST=$BH_WORK/hist/$RUN
        rm -rf "$BH_HIST"
        mkdir -p "$BH_HIST"
        docker rm -f "$CN" > /dev/null 2>&1 || true
        docker run -d --name "$CN" -p "127.0.0.1:$PORT:3009" -p "127.0.0.1:$((PORT - 8)):3001" -v "$BH_WORK/$COMMIT/src":/app \
            -w /app/textVersion/network node:20.19.3-bookworm-slim npm run start:server > /dev/null
        trap 'docker rm -f "$CN" > /dev/null 2>&1 || true; [ -z "$FRONT" ] || docker rm -f "$FRONT" > /dev/null 2>&1 || true' EXIT
        n=0
        until docker logs "$CN" 2>&1 | grep -q "Server is listening" || [ $n -gt 300 ]; do sleep 0.2; n=$((n+1)); done
        docker logs "$CN" 2>&1 | grep -q "Server is listening" || { echo "run_local: $RUN: the server did not start"; docker logs "$CN" 2>&1 | tail -8; exit 1; }
        DUR=$(python3 -c "print($WARM + $WIN + 5)")
        echo "run_local: $RUN: $GAMES games, think $TMIN..$TMAX us, $DUR s"
        rc=0
        if [ "$TLS" = 1 ]; then
            NET=(-H localhost -p "$TLS_PORT" -S -C "$CERTS/cert.pem")
            export BH_WS_PORT=$((TLS_PORT + 1)) BH_WS_PATH=/ws
        else
            NET=(-p "$PORT")
            unset BH_WS_PORT BH_WS_PATH
        fi
        "$B/bh-client" "${NET[@]}" ${CEIL:+-r "$CEIL"} -g "$GAMES" -t "$TMIN" -T "$TMAX" -d "$DUR" -n "bh" -l "$RUN" -o "$R" 2> "$R/client.err" || rc=$?
        docker logs "$CN" > "$R/server.log" 2>&1 || true
        docker inspect -f '{{.State.Running}} {{.State.ExitCode}}' "$CN" > "$R/server.state" 2>&1 || true
        docker rm -f "$CN" > /dev/null 2>&1 || true
        CPUARG=()
        [ $rc = 0 ] || { echo "run_local: $RUN: the client failed ($rc)"; tail -5 "$R/client.err"; exit 1; }
    else
        # The server's env: the campaign's (memtest/harness/grav/pkg/srv.sh) and the milestone's knobs.
        # A setting the build does not read (its name in no C file of its server) is not set, and env.txt says so.
        reads() { grep -rqs --include='*.c' --include='*.h' --exclude-dir=test --exclude-dir=fuzz --exclude-dir=bench "\"$1\"" "$BH_WORK/$COMMIT/src/c_base"; }
        base=(CBASE_PUBLIC_URL=http://bench.local CBASE_STORE=sqlite CBASE_DB="$DB/cbase.sqlite"
              "CBASE_LISTEN=127.0.0.1:$PORT" CBASE_RATED_MIN_AGE=0 CBASE_MAX_CONNS=16384 CBASE_LISTEN_BACKLOG=4096
              CBASE_LIMIT_CREATE_USER=1000000 CBASE_LIMIT_BUMP_USER=1000000 CBASE_LIMIT_CHAT_USER=1000000
              CBASE_LIMIT_SIGNUP_ALL=1000000 CBASE_LIMIT_SIGNUP_IP=1000000)
        # The Supabase facade (M2) checks an anon key on every route; it is public in production too.
        reads CBASE_ANON_KEY && base+=(CBASE_ANON_KEY=bench-anon-key-0123456789)
        envs=(PATH=/usr/bin:/bin HOME="$DB")
        absent=()
        for e in "${base[@]}"; do
            if reads "${e%%=*}"; then envs+=("$e"); else absent+=("${e%%=*}"); fi
        done
        {
            echo "milestone $L"
            echo "commit $COMMIT"
            echo "shape $S games $GAMES think_us $TMIN..$TMAX"
            echo "window warmup_s $WARM window_s $WIN"
            echo "host $(uname -sm) rig-only"
            echo "path $( [ "$TLS" = 1 ] && echo "tls front (stunnel) :$TLS_PORT -> :$PORT" || echo "direct :$PORT")"
            echo "ceiling_moves_per_s ${CEIL:-none} (client side, bh-client -r)"
            for e in "${envs[@]}"; do case $e in PATH=*|HOME=*) ;; *) echo "env $e" ;; esac; done
            for k in ${absent[@]+"${absent[@]}"}; do echo "env $k absent (the build has no such setting)"; done
            if [ -s "$BH_WORK/$COMMIT/src/.deviations" ]; then sed 's/^/deviation /' "$BH_WORK/$COMMIT/src/.deviations"; else echo "deviation none"; fi
        } > "$R/env.txt"
        for kv in $KNOBS; do
            case $kv in deviations=*) continue ;; esac   # a build fact (deviations.sh), not a server setting
            k=${kv%%=*}
            v=${kv#*=}
            if [ "$v" = - ]; then echo "env $k absent (the build has no such knob)" >> "$R/env.txt"
            else envs+=("$k=$v"); echo "env $k=$v$( [ -z "$v" ] && echo ' (empty: auto)')" >> "$R/env.txt"; fi
        done
        secrets=(CBASE_JWT_SECRET="$(openssl rand -hex 32)" CBASE_ADMIN_TOKEN="$(openssl rand -hex 32)")
        (cd "$DB" && exec env -i "${envs[@]}" "${secrets[@]}" "$B/cbase" serve > "$R/server.log" 2>&1) &
        SRV=$!
        n=0
        until grep -q "listening on" "$R/server.log" 2>/dev/null || [ $n -gt 100 ]; do sleep 0.1; n=$((n+1)); done
        if ! grep -q "listening on" "$R/server.log"; then echo "run_local: $RUN: the server did not start"; tail -5 "$R/server.log"; kill "$SRV" 2>/dev/null || true; exit 1; fi
        # The server's own PID (the subshell execs it, so $SRV is the server).
        "$B/bh-cpu" "$SRV" "$R/cpu.log" &
        if [ "$(uname)" = Darwin ]; then CPUARG=(--cpu-mac "$R/cpu.log"); else CPUARG=(--cpu-linux "$R/cpu.log"); fi
        SAMP=$!
        DUR=$(python3 -c "print($WARM + $WIN + 5)")
        echo "run_local: $RUN: $GAMES games, think $TMIN..$TMAX us, $DUR s"
        rc=0
        if [ "$TLS" = 1 ]; then NET=(-H localhost -p "$TLS_PORT" -S -C "$CERTS/cert.pem"); else NET=(-p "$PORT"); fi
        for e in "${envs[@]}"; do case $e in CBASE_ANON_KEY=*) export BH_ANON_KEY=${e#*=} ;; esac; done
        "$B/bh-client" "${NET[@]}" ${CEIL:+-r "$CEIL"} -g "$GAMES" -t "$TMIN" -T "$TMAX" -d "$DUR" -n "bh" -l "$RUN" -o "$R" 2> "$R/client.err" || rc=$?
        kill "$SRV" 2>/dev/null || true
        n=0
        while kill -0 "$SRV" 2>/dev/null && [ $n -lt 50 ]; do sleep 0.2; n=$((n+1)); done
        kill -9 "$SRV" 2>/dev/null || true
        wait "$SAMP" 2>/dev/null || true
        rm -rf "$DB"
        [ $rc = 0 ] || { echo "run_local: $RUN: the client failed ($rc)"; tail -5 "$R/client.err"; exit 1; }
    fi
    "$B/bh-merge" "$R" > "$R/merge.txt"
    "$B/bh-summary" "$R/ev.bin" --warmup "$WARM" --window "$WIN" ${CPUARG[@]+"${CPUARG[@]}"} > "$R/summary.txt"
    [ $SBERA = 0 ] || "$D/sb_probe.sh" "$L" "$R" "$B" > "$R/rt.txt"
    "$D/keep_run.sh" "$R" "$RESROOT/$RUN"
    grep -E "^(moves_per_s|move_p50_ms|move_p99_ms|push_p50_ms|push_p99_ms|push_lost|refused|errors_in_window|server_cpu_us_per_move)=" "$R/summary.txt" | tr '\n' ' '
    echo
done
