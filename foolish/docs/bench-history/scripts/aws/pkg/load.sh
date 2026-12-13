#!/bin/bash
# load.sh STEP ... - on a load box, run by run.sh through SSM.
#   load.sh run LABEL SHAPE RUN PATH HOST PORT   one run of the milestone's client
#       PATH direct: plain HTTP to the origin, with X-Cbase-Origin from
#                    /opt/bh/origin_secret when the box has it (it measures the server)
#       PATH cf:     HTTPS and WSS through the bench CloudFront distribution
#                    (it measures what a user sees)
#   load.sh check                           prints the box (no change)
#   load.sh cold LABEL N                    the Lambda trip: N first requests at once to the
#                                           function URL (bh-cold), one line a request
# THE LAMBDA TRIP: /opt/bh/lambda-LABEL.env (from up.sh) holds the targets, and
# HOST and PORT are "-". PATH direct goes to the Function URL over HTTPS and to
# the stream's own host (API Gateway at M2, IoT Core at M3) with X-Cbase-Origin
# when the box has the milestone's origin secret; PATH cf goes through the
# milestone's CloudFront distribution. M2's anon key comes from
# /opt/bh/secret/anon-LABEL. CEILING (moves a second, 0 none) is bh-client -r;
# TABLE (ondemand or shipped) is the function's table, written to env.txt.
# THE SUPABASE TRIP: HOST is "sb" and PORT "-". The row's project comes from the
# bucket at each run (pkg/sb-LABEL.env: REF; secret/anon-LABEL: its anon key, a
# public key in production too), as each project is made after the boxes. Both
# arms go to https://REF.supabase.co (HTTPS, WSS). The client gets BH_ANON_KEY,
# BH_RT_COUNT=1 (the Realtime probe) and BH_HIST (the JSON eras' history files).
#   load.sh cold LABEL N    N first GETs at once to /functions/v1/create with the anon key
# The client is /opt/bh/bin/bh-client-<COMMIT> (checked against SHA256SUMS
# from the bucket), as are bh-merge and bh-summary. Output: /var/tmp/bh/RUN, then
# s3://BUCKET/res/RUN/load/ with ev.bin compressed and the per-seat files
# dropped (ev.bin holds every record; bh_ev.h gives the layout).
set -euo pipefail
O=${BH_OPT:-/opt/bh}
V=${BH_VAR:-/var/tmp/bh}
SHUTDOWN_MIN=150
WARM=${BH_WARMUP:-10}   # the trip uses 10 and 60; the container test uses less
WIN=${BH_WINDOW:-60}
step=${1:?usage: load.sh run LABEL SHAPE RUN PATH HOST PORT [CEILING TABLE] | cold LABEL N | check}
B=$(cat "$O/bucket" 2>/dev/null || echo none)
ARM=$(cat "$O/arm" 2>/dev/null || echo none)
STACK=$(cat "$O/stack" 2>/dev/null || echo none)
E=https://s3.dualstack.us-east-1.amazonaws.com
case $step in
check)
    uname -r
    nproc
    echo "arm $ARM stack $STACK"
    (cd "$O/bin" && sha256sum -c --quiet SHA256SUMS && echo "clients match SHA256SUMS")
    test -f "$O/READY" && echo READY
    ;;
cold)
    L=${2:?label}
    N=${3:-20}
    if [ -n "$(awk -v l="$L" '$1 == l && $3 ~ /^sb/' "$O/milestones.txt")" ]; then
        aws s3 cp --quiet "s3://$B/pkg/sb-$L.env" "$O/sb-$L.env" --endpoint-url $E
        (umask 077 && mkdir -p "$O/secret" && aws s3 cp --quiet "s3://$B/secret/anon-$L" "$O/secret/anon-$L" --endpoint-url $E)
        SBH=$(sed -n 's/^REF=//p' "$O/sb-$L.env").supabase.co
        echo "cold_target $SBH:443 path /functions/v1/create (GET, anon key) n $N epoch_ms $(date +%s%3N)"
        "$O/bin/bh-cold" -H "$SBH" -p 443 -S -A "$O/secret/anon-$L" -n "$N" -P /functions/v1/create
        exit $?
    fi
    LE=$O/lambda-$L.env
    [ -f "$LE" ] || { echo "load: no $LE"; exit 2; }
    FN_HOST=$(sed -n 's/^FN_HOST=//p' "$LE")
    COLD=(-H "$FN_HOST" -p 443 -S -n "$N" -P /health)
    [ ! -s "$O/secret/origin-$L" ] || COLD+=(-O "$O/secret/origin-$L")
    echo "cold_target $FN_HOST:443 path /health n $N epoch_ms $(date +%s%3N)"
    "$O/bin/bh-cold" "${COLD[@]}"
    ;;
run)
    L=${2:?label}
    S=${3:?shape}
    RUN=${4:?run}
    NETPATH=${5:?path}
    HOST=${6:?host}
    PORT=${7:?port}
    CEIL=${8:-0}
    TABLE=${9:-}
    LE=$O/lambda-$L.env
    STACKRUN=""
    unset BH_STREAM_HOST BH_STREAM_PATH BH_ANON_KEY
    STREAM="the HTTP host"
    if [ "$HOST" = sb ]; then
        # The Supabase trip: the row's project (see the header).
        STACKRUN=sb
        aws s3 cp --quiet "s3://$B/pkg/sb-$L.env" "$O/sb-$L.env" --endpoint-url $E
        (umask 077 && mkdir -p "$O/secret" && aws s3 cp --quiet "s3://$B/secret/anon-$L" "$O/secret/anon-$L" --endpoint-url $E)
        HOST=$(sed -n 's/^REF=//p' "$O/sb-$L.env").supabase.co
        PORT=443
        NET=(-H "$HOST" -p 443 -S)
        export BH_ANON_KEY BH_RT_COUNT=1 BH_HIST=$V/hist-$RUN
        BH_ANON_KEY=$(cat "$O/secret/anon-$L")
        rm -rf "$BH_HIST"
        mkdir -p "$BH_HIST"
    elif [ "$HOST" = - ] && [ -f "$LE" ]; then
        # The Lambda trip: the targets from up.sh.
        STACKRUN=lambda
        case $NETPATH in
        direct)
            NET=(-H "$(sed -n 's/^FN_HOST=//p' "$LE")" -p 443 -S)
            [ ! -s "$O/secret/origin-$L" ] || NET+=(-O "$O/secret/origin-$L")
            export BH_STREAM_HOST BH_STREAM_PATH
            BH_STREAM_HOST=$(sed -n 's/^STREAM_HOST=//p' "$LE")
            BH_STREAM_PATH=$(sed -n 's/^STREAM_PATH=//p' "$LE")
            STREAM="$BH_STREAM_HOST$BH_STREAM_PATH (direct)"
            ;;
        cf) NET=(-H "$(sed -n 's/^CF_HOST=//p' "$LE")" -p 443 -S) ;;
        *) echo "load: path is direct or cf, not $NETPATH"; exit 2 ;;
        esac
        HOST=${NET[1]}
        PORT=443
        if [ -s "$O/secret/anon-$L" ]; then export BH_ANON_KEY; BH_ANON_KEY=$(cat "$O/secret/anon-$L"); fi
    else
        case $NETPATH in
        direct) NET=(-H "$HOST" -p "$PORT"); [ -s "$O/origin_secret" ] && NET+=(-O "$O/origin_secret") ;;
        cf) NET=(-H "$HOST" -p "$PORT" -S) ;;
        *) echo "load: path is direct or cf, not $NETPATH"; exit 2 ;;
        esac
    fi
    case $S in
    hum192) GAMES=192 TMIN=2000000 TMAX=4000000 ;;
    sat192) GAMES=192 TMIN=0 TMAX=0 ;;
    hum96) GAMES=96 TMIN=2000000 TMAX=4000000 ;;
    sat96) GAMES=96 TMIN=0 TMAX=0 ;;
    hum40) GAMES=40 TMIN=2000000 TMAX=4000000 ;;
    sat40) GAMES=40 TMIN=0 TMAX=0 ;;
    sat1) GAMES=1 TMIN=0 TMAX=0 ;;   # the one-game check (run.sh onegame sets a short window)
    *) echo "load: unknown shape $S"; exit 2 ;;
    esac
    COMMIT=$(awk -v l="$L" '$1 == l { print $2 }' "$O/milestones.txt")
    [ -n "$COMMIT" ] || { echo "load: no milestone $L"; exit 2; }
    ADAPTER=$(awk -v l="$L" '$1 == l { print $3 }' "$O/milestones.txt")
    BIN=$O/bin/bh-client-$COMMIT
    (cd "$O/bin" && grep " bh-client-$COMMIT\$" SHA256SUMS | sha256sum -c --quiet) || { echo "load: REFUSED: $BIN does not match SHA256SUMS"; exit 1; }
    shutdown -c 2>/dev/null || true
    shutdown -h +$SHUTDOWN_MIN > /dev/null 2>&1 || true
    R=$V/$RUN
    rm -rf "$R"
    mkdir -p "$R"
    ulimit -n 65536
    # The seat names. A Lambda stack keeps its table across runs, so each run
    # signs up its own names: "b" and 7 hex digits of the run label's CRC
    # (cksum), then the seat number. A server that starts fresh keeps "bh".
    NPFX=bh
    [ "$STACKRUN" = "" ] || NPFX=$(printf %s "$RUN" | cksum | awk '{ printf "b%07x", $1 % 268435456 }')
    {
        echo "milestone $L"
        echo "commit $COMMIT"
        echo "shape $S games $GAMES think_us $TMIN..$TMAX"
        echo "window warmup_s $WARM window_s $WIN"
        echo "stack $STACK region $(curl -s -m 2 -H "X-aws-ec2-metadata-token: $(curl -s -m 2 -X PUT http://169.254.169.254/latest/api/token -H 'X-aws-ec2-metadata-token-ttl-seconds: 60')" http://169.254.169.254/latest/meta-data/placement/region 2>/dev/null || echo unknown)"
        if [ "$STACKRUN" = sb ]; then
            echo "arm $ARM path direct target $HOST:443 (HTTPS, WSS; the project's supabase.co URL, no CloudFront)"
            echo "project $(sed -n 's/^NAME=//p' "$O/sb-$L.env") region us-east-1 (production ran in us-west-1)"
            echo "seat_names ${NPFX}NNNNN (each run signs up its own names: the project is kept across runs)"
        elif [ -f "$LE" ]; then
            echo "arm $ARM path $NETPATH target $HOST:$PORT (HTTPS, WSS) stream $STREAM$( [ "$NETPATH" = direct ] && [ -s "$O/secret/origin-$L" ] && echo ' X-Cbase-Origin sent')"
            echo "table ${TABLE:-ondemand}"
            echo "seat_names ${NPFX}NNNNN (each Lambda run signs up its own names: the table is kept across runs)"
        else
            echo "arm $ARM path $NETPATH target $HOST:$PORT$( [ "$NETPATH" = cf ] && echo ' (HTTPS, WSS)' || echo ' (HTTP, WS)')$( [ "$NETPATH" = direct ] && [ -s "$O/origin_secret" ] && echo ' X-Cbase-Origin sent')"
        fi
        echo "ceiling_moves_per_s $( [ "$CEIL" != 0 ] && echo "$CEIL" || echo none) (client side, bh-client -r)"
        echo "client $(sha256sum "$BIN")"
        echo "host $(uname -srm) $(nproc) vcpu"
    } > "$R/env.txt"
    if [ "$ADAPTER" = express ]; then
        # M-6: the adapter keeps a history file a seat (BH_HIST, dropped after the run). The ws
        # server is the API port - 8 direct, and 443 path /ws through CloudFront.
        export BH_HIST=$V/hist-$RUN
        rm -rf "$BH_HIST"
        mkdir -p "$BH_HIST"
        if [ "$NETPATH" = cf ]; then export BH_WS_PORT=443 BH_WS_PATH=/ws; echo "ws $HOST:443 path /ws (WSS)" >> "$R/env.txt"
        else echo "ws $HOST:$((PORT - 8)) path / (WS)" >> "$R/env.txt"; fi
    fi
    rc=0
    [ "$CEIL" = 0 ] || NET+=(-r "$CEIL")   # a client built before the ceiling has no -r
    "$BIN" "${NET[@]}" -g "$GAMES" -t "$TMIN" -T "$TMAX" -d "$((WARM + WIN + 5))" -n "$NPFX" -l "$RUN" -o "$R" 2> "$R/client.err" || rc=$?
    "$O/bin/bh-merge" "$R" > "$R/merge.txt" 2>&1 || rc=$((rc + 100))
    "$O/bin/bh-summary" "$R/ev.bin" --warmup "$WARM" --window "$WIN" > "$R/summary.txt" 2>&1 || true
    find "$R" \( -name 'ev.[0-9]*' -o -name 'gid.[0-9]*' \) -delete
    rm -rf "$V/hist-$RUN"
    xz -6 -T0 "$R/ev.bin"
    if [ "$B" != none ]; then aws s3 cp --quiet --recursive "$R" "s3://$B/res/$RUN/load/" --endpoint-url $E; fi
    echo "load: $RUN rc=$rc $(grep -E '^(moves_per_s|move_p99_ms|push_p99_ms|push_lost|errors_in_window)=' "$R/summary.txt" | tr '\n' ' ')"
    exit $rc
    ;;
*) echo "usage: load.sh run LABEL SHAPE RUN PATH HOST PORT [CEILING TABLE] | cold LABEL N | check"; exit 2 ;;
esac
