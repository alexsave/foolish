#!/bin/bash
# run.sh STEP... - trip 1's runs, driven from the Mac through SSM, adapted from
# memtest/nano-2026-11/grav/run.sh. BH_STACK=k drives stack k: it reads
# results/trip1/sK/state.env (from up.sh), and each run name ends in -sK.
#   check   both kinds of box: READY, binaries, IRQ state
#   plan    prints the run order (changes nothing)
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
set -euo pipefail
# shellcheck source=common.sh
. "$(dirname "${BASH_SOURCE[0]}")/common.sh"
need_stack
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

one() {   # one ARM LABEL SHAPE RUN
    local arm=$1 L=$2 S=$3 RUN=$4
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
        on srv "bash /opt/bh/srv.sh check"
        on r1 "bash /opt/bh/load.sh check"
        on r2 "bash /opt/bh/load.sh check"
        ;;
    plan)
        plan
        # The raw size: about 190 bytes of records a move (M, R, P), measured on the local sat96 runs.
        echo "raw size: sat runs about $(( 12000 * (WARMUP_S + WINDOW_S + 5) * 190 / 1000000 )) MB of records each before xz (at 12000 moves/s), hum runs about $(( 200 * (WARMUP_S + WINDOW_S + 5) * 190 / 1000000 + 1 )) MB; they go to $RAWROOT, not git"
        ;;
    runs)
        cost_guard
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
            [ -f "$d/load/ev.bin.xz" ] && [ -f "$d/srv/cpu.log.xz" ] || continue
            [ -f "$d/summary.txt" ] && continue
            tmp=$(mktemp -d)
            xz -dc "$d/load/ev.bin.xz" > "$tmp/ev.bin"
            xz -dc "$d/srv/cpu.log.xz" > "$tmp/cpu.log"
            "$SUMT" "$tmp/ev.bin" --conf "$d/load/conf.txt" --warmup "$WARMUP_S" --window "$WINDOW_S" --cpu-linux "$tmp/cpu.log" > "$d/summary.txt.part"
            mv "$d/summary.txt.part" "$d/summary.txt"
            rm -rf "$tmp"
            "$BH/scripts/keep_run.sh" "$d" "$RESROOT/$RUN"
        done
        log "run: stack $STACK pulled; $(find "$RESROOT" -name summary.txt | wc -l | tr -d ' ') summaries in $RESROOT"
        ;;
    *) echo "usage: run.sh check|plan|runs|pull"; exit 2 ;;
    esac
done
