#!/bin/bash
# run.sh STEP... - trip 1's runs, driven from the Mac through SSM, adapted from
# memtest/nano-2026-11/grav/run.sh. BH_STACK=k drives stack k: it reads
# results/trip1/sK/state.env (from up.sh), and each run name ends in -sK.
#   check   both kinds of box: READY, binaries, IRQ state
#   plan    prints the run order (changes nothing)
#   push    copies a changed pkg/load.sh to both load boxes
#   runs    every run of the plan: all r1 runs, then all r2 runs; in each arm,
#           ROUNDS rounds, and in each round every shape of every row, rows round robin
#             r1: the us-east-1 load box, direct to the nano (HTTP on 8080 with
#                 X-Cbase-Origin): it measures the server
#             r2: the us-west-2 load box, through the bench CloudFront distribution
#                 (HTTPS and WSS on 443): it measures what a user sees
#   pull    copies s3://BUCKET/res/ to $BH_RAW/trip1/ (outside git), writes each
#           run's summary there, and keeps summary, env and MANIFEST in results/trip1/
# BH_FROM=N skips the first N-1 runs and BH_ONLY=N stops after run N of the plan:
# the trip runs in chunks under 15 minutes each.
# DRY=1 prints the SSM calls instead of making them. BH_ONLY=N runs only the first N runs (a smoke test).
#
# THE LAMBDA TRIP (BH_STACK=lambda; lambda.sh). No nano: r1 goes to each
# milestone's Function URL and stream host direct, r2 through its CloudFront.
#   cold    per milestone: a new ColdNonce (new containers), then bh-cold's 20
#           first requests at once from r1; the Init Duration and Duration of
#           each from the REPORT lines; results/lambda1/cold-<M>.txt
#   runs    the rounds in turn: round 1 (r1, then r2), the as-shipped arm
#           (r1, hum96, ROUNDS runs a milestone, on the shipped table), then
#           rounds 2 and 3. The sat shapes run at the client-side ceiling
#           (BH_CEILING, 500 moves/s). Before each run, the spend so far from
#           list prices must leave room for the run (lambda_cost_guard); after
#           it, the function's REPORT lines, the throttles and the spend.
set -euo pipefail
# shellcheck source=common.sh
. "$(dirname "${BASH_SOURCE[0]}")/common.sh"
# shellcheck source=lambda.sh
. "$(dirname "${BASH_SOURCE[0]}")/lambda.sh"
need_stack
KIND=$(trip_kind) || exit 2
if [ "${DRY:-0}" = 1 ] && [ ! -s "$STATE" ]; then STATE=$OUT/state.dry.env; fi
[ -s "$STATE" ] || { echo "run: no $STATE: run up.sh first"; exit 1; }
SRV=$(state_get SRV)
LOAD1=$(state_get LOAD1)
LOAD2=$(state_get LOAD2)
BUCKET=$(state_get BUCKET)
CF_DOMAIN=$(state_get CF_DOMAIN)
ORIGIN=$(state_get ORIGIN)
RAWROOT=${BH_RAW:-/Users/alex/Dev/foolish-bench-history-raw}/$TRIP
RESROOT=$BH/results/$TRIP
guard_name "$BUCKET"

# on BOX COMMANDS [TIMEOUT_S]: runs COMMANDS on a box through SSM and prints its output.
on() {
    local box=$1 cmd=$2 to=${3:-300} id region cid st n=0
    case $box in srv) id=$SRV region=$R1 ;; r1) id=$LOAD1 region=$R1 ;; r2) id=$LOAD2 region=$R2 ;; esac
    if [ "${DRY:-0}" = 1 ]; then
        echo "DRY aws --region $region ssm send-command --instance-ids $id --document-name AWS-RunShellScript --parameters commands=[\"$cmd\"] (timeout $to s)"
        return 0
    fi
    cid=$(aws --region "$region" ssm send-command --instance-ids "$id" --document-name AWS-RunShellScript \
        --timeout-seconds 600 --parameters "{\"commands\":[\"$cmd\"],\"executionTimeout\":[\"$to\"]}" \
        --query Command.CommandId --output text)
    while :; do
        sleep 2
        st=$(aws --region "$region" ssm get-command-invocation --command-id "$cid" --instance-id "$id" --query Status --output text 2>/dev/null || echo Pending)
        case $st in Pending|InProgress|Delayed) ;; *) break ;; esac
        n=$((n + 1))
        [ $n -lt $((to / 2 + 30)) ] || { st=LocalTimeout; break; }
    done
    aws --region "$region" ssm get-command-invocation --command-id "$cid" --instance-id "$id" --query '[StandardOutputContent,StandardErrorContent]' --output text | tee -a "$LOG"
    [ "$st" = Success ] || { log "run: $box: $st"; return 1; }
}

plan() {   # one line a run: ARM ROUND LABEL SHAPE RUN
    local arm r L S
    if [ "$KIND" = lambda ]; then
        for r in $(seq 1 "$ROUNDS"); do
            for arm in $ARMS; do
                for S in $SHAPES; do
                    for L in $ROWS; do echo "$arm $r $L $S $L-$S-$arm-$RUNSUF-$r"; done
                done
            done
            # The as-shipped arm after round 1: every one of its runs, so a cap stop later still leaves it whole.
            if [ "$r" = 1 ]; then
                for k in $(seq 1 "$ROUNDS"); do
                    for L in $ROWS; do echo "r1s $k $L hum96 $L-hum96-r1-shipped-$RUNSUF-$k"; done
                done
            fi
        done
        return 0
    fi
    for arm in $ARMS; do
        for r in $(seq 1 "$ROUNDS"); do
            for S in $SHAPES; do
                for L in $ROWS; do
                    echo "$arm $r $L $S $L-$S-$arm-s$STACK-$r"
                done
            done
        done
    done
}

# The Lambda trip's run: no server to start; the table the arm needs, the cap, the run, the function's side.
one_lambda() {   # one_lambda ARM LABEL SHAPE RUN
    local arm=$1 L=$2 S=$3 RUN=$4 want box spent t0 t1 ceil r0 r1 cost kind games
    case $arm in r1s) want=shipped box=r1 path=direct ;; r1) want=ondemand box=r1 path=direct ;; r2) want=ondemand box=r2 path=cf ;; esac
    if [ "$(state_get "TABLE_$L")" != "$want" ]; then
        lambda_stack_set "$L" "ActiveTable=$want"
        state_set "TABLE_$L" "$want"
    fi
    spent=$(lambda_spend)
    lambda_cost_guard "$spent" "$S" || exit 7
    case $S in sat*) ceil=$LAMBDA_CEILING kind=sat ;; *) ceil=0 kind=hum ;; esac
    games=${S#hum}; games=${games#sat}
    log "run: $RUN start (table $want, ceiling ${ceil:-0})"
    t0=$(date +%s)
    on "$box" "bash /opt/bh/load.sh run $L $S $RUN $path - - $ceil $want" 600 || log "run: $RUN: the client reported a failure (kept, see its client.err)"
    t1=$(date +%s)
    # Seat-minutes, for the stream's connection-minute price.
    [ "${DRY:-0}" = 1 ] || echo "$(( 2 * games * (t1 - t0 + 59) / 60 ))" >> "$OUT/run-seat-minutes"
    sleep "${BH_LOG_SETTLE_S:-20}"   # the REPORT lines reach CloudWatch Logs
    mkdir -p "$RAWROOT/$RUN"
    lambda_report "$L" "$RUN" "$t0" "$((t1 + 5))" "$RAWROOT/$RUN/lambda.txt"
    [ "${DRY:-0}" = 1 ] || sed -n 's/^insights_bytes_scanned //p' "$RAWROOT/$RUN/lambda.txt" >> "$OUT/lambda-scan-bytes"
    r1=$(lambda_spend)
    cost=$(awk -v a="$spent" -v b="$r1" 'BEGIN { printf "%.3f", b - a }')
    [ "${DRY:-0}" = 1 ] || echo "$kind $cost $RUN" >> "$OUT/run-cost"
    log "run: $RUN end; spend $r1 USD (this run about $cost USD, the metrics may still lag)"
}

lambda_cold() {   # lambda_cold LABEL: new containers, then 20 first requests at once
    local L=$1 nonce t0 t1 f
    f=$OUT/cold-$L.txt
    nonce=$(date +%s)
    lambda_stack_set "$L" "ColdNonce=$nonce"
    sleep 5
    t0=$(date +%s)
    { echo "cold $L ColdNonce $nonce (a new environment: Lambda starts new containers)"; on r1 "bash /opt/bh/load.sh cold $L 20" 180; } > "$f.part" || log "run: cold $L: bh-cold reported a failure"
    t1=$(date +%s)
    sleep "${BH_LOG_SETTLE_S:-20}"
    {
        cat "$f.part"
        echo "# the REPORT lines with an Init Duration in the probe's time (ms), one a new container:"
        lambda_insights "$L" "$t0" "$((t1 + 5))" 'filter @type = "REPORT" and ispresent(@initDuration) | fields @timestamp, @initDuration, @duration, @billedDuration | sort @timestamp asc | limit 100'
        echo "# their summary:"
        lambda_insights "$L" "$t0" "$((t1 + 5))" 'filter @type = "REPORT" and ispresent(@initDuration) | stats count(*) as cold_starts, pct(@initDuration, 50) as init_p50_ms, max(@initDuration) as init_max_ms, pct(@duration, 50) as duration_p50_ms, max(@duration) as duration_max_ms'
    } > "$f"
    rm -f "$f.part"
    [ "${DRY:-0}" = 1 ] || grep '^insights_bytes_scanned' "$f" | awk '{ print $2 }' >> "$OUT/lambda-scan-bytes"
    log "run: cold $L done: $(grep -c '^cold [0-9]' "$f") requests; results in $f"
}

one() {   # one ARM LABEL SHAPE RUN
    local arm=$1 L=$2 S=$3 RUN=$4
    if [ "$KIND" = lambda ]; then one_lambda "$@"; return; fi
    log "run: $RUN start"
    on srv "bash /opt/bh/srv.sh start $L $RUN" 120
    case $arm in
    r1) if [ "$(adapter_of "$L")" = express ]; then target="direct $ORIGIN 3009"; else target="direct $ORIGIN 8080"; fi ;;
    r2) target="cf $CF_DOMAIN 443" ;;
    esac
    on "$arm" "bash /opt/bh/load.sh run $L $S $RUN $target" 400 || log "run: $RUN: the client reported a failure (kept, see its client.err)"
    on srv "bash /opt/bh/srv.sh stop $RUN" 120
    log "run: $RUN end"
}

for st in "$@"; do
    case $st in
    check)
        log "run: stack $STACK check"
        [ "$KIND" = lambda ] || on srv "bash /opt/bh/srv.sh check"
        on r1 "bash /opt/bh/load.sh check"
        on r2 "bash /opt/bh/load.sh check"
        ;;
    push)
        # A changed load.sh reaches both load boxes (they copied pkg/ at boot).
        log "run: push load.sh"
        if [ "${DRY:-0}" = 1 ]; then echo "DRY aws s3 cp $BH/scripts/aws/pkg/load.sh s3://$BUCKET/pkg/load.sh"; else
            aws --region "$R1" s3 cp --only-show-errors "$BH/scripts/aws/pkg/load.sh" "s3://$BUCKET/pkg/load.sh"; fi
        for b in r1 r2; do on "$b" "aws s3 cp --quiet s3://$BUCKET/pkg/load.sh /opt/bh/load.sh --endpoint-url https://s3.dualstack.us-east-1.amazonaws.com && sha256sum /opt/bh/load.sh"; done
        ;;
    plan)
        plan
        # The raw size: about 190 bytes of records a move (M, R, P), measured on the local sat96 runs.
        echo "raw size: sat runs about $(( 12000 * (WARMUP_S + WINDOW_S + 5) * 190 / 1000000 )) MB of records each before xz (at 12000 moves/s), hum runs about $(( 200 * (WARMUP_S + WINDOW_S + 5) * 190 / 1000000 + 1 )) MB; they go to $RAWROOT, not git"
        ;;
    cold)
        [ "$KIND" = lambda ] || { echo "run: cold is for the Lambda trip"; exit 2; }
        for L in $ROWS; do lambda_cold "$L"; done
        ;;
    runs)
        [ "$KIND" = lambda ] || cost_guard
        k=0
        while read -r arm _ L S RUN; do
            k=$((k + 1))
            [ -z "${BH_ONLY:-}" ] || [ $k -le "$BH_ONLY" ] || break
            [ -z "${BH_FROM:-}" ] || [ $k -ge "$BH_FROM" ] || continue
            one "$arm" "$L" "$S" "$RUN"
        done < <(plan)
        ;;
    pull)
        mkdir -p "$RAWROOT" "$RESROOT"
        if [ "${DRY:-0}" = 1 ]; then echo "DRY aws --region $R1 s3 sync s3://$BUCKET/res/ $RAWROOT/"; continue; fi
        aws --region "$R1" s3 sync --only-show-errors "s3://$BUCKET/res/" "$RAWROOT/"
        # The Mac's bh-summary from the first row's build (bh_summary.c is one source for every era).
        first=${ROWS%% *}
        SUMT=${BH_WORK:?set BH_WORK}/$(awk -v l="$first" '$1 == l { print $2 }' "$BH/scripts/milestones.txt")/bin/bh-summary
        [ -x "$SUMT" ] || { echo "run: pull: no $SUMT"; exit 1; }
        for d in "$RAWROOT"/*/; do
            RUN=$(basename "$d")
            [ -f "$d/load/ev.bin.xz" ] || continue
            [ "$KIND" = lambda ] || [ -f "$d/srv/cpu.log.xz" ] || continue
            [ -f "$d/summary.txt" ] && continue
            tmp=$(mktemp -d)
            xz -dc "$d/load/ev.bin.xz" > "$tmp/ev.bin"
            CPUARG=()
            if [ -f "$d/srv/cpu.log.xz" ]; then xz -dc "$d/srv/cpu.log.xz" > "$tmp/cpu.log"; CPUARG=(--cpu-linux "$tmp/cpu.log"); fi   # the Lambda trip has no server CPU to see
            "$SUMT" "$tmp/ev.bin" --conf "$d/load/conf.txt" --warmup "$WARMUP_S" --window "$WINDOW_S" ${CPUARG[@]+"${CPUARG[@]}"} > "$d/summary.txt.part"
            mv "$d/summary.txt.part" "$d/summary.txt"
            rm -rf "$tmp"
            "$BH/scripts/keep_run.sh" "$d" "$RESROOT/$RUN"
        done
        log "run: stack $STACK pulled; $(find "$RESROOT" -name summary.txt | wc -l | tr -d ' ') summaries in $RESROOT"
        ;;
    *) echo "usage: run.sh check|plan|cold|runs|pull"; exit 2 ;;
    esac
done
