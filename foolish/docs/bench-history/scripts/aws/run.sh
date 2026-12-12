#!/bin/bash
# run.sh STEP... - trip 1's runs, driven from the Mac through SSM, adapted from
# memtest/nano-2026-11/grav/run.sh. Reads raw/trip1/state.env (from up.sh).
#   check   both kinds of box: READY, binaries, IRQ state
#   plan    prints the run order (changes nothing)
#   runs    every run of the plan: all r1 runs (us-east-1 load box), then all r2
#           runs (us-east-2); in each arm, ROUNDS rounds, and in each round every
#           shape of every row, rows round robin
#   pull    copies s3://BUCKET/res/ to raw/trip1/runs/ and writes each run's summary
# DRY=1 prints the SSM calls instead of making them. BH_ONLY=N runs only the first N runs (a smoke test).
set -euo pipefail
# shellcheck source=common.sh
. "$(dirname "${BASH_SOURCE[0]}")/common.sh"
if [ "${DRY:-0}" = 1 ] && [ ! -s "$STATE" ]; then STATE=$OUT/state.dry.env; fi
[ -s "$STATE" ] || { echo "run: no $STATE: run up.sh first"; exit 1; }
SRV=$(state_get SRV)
LOAD1=$(state_get LOAD1)
LOAD2=$(state_get LOAD2)
BUCKET=$(state_get BUCKET)
CF_DOMAIN=$(state_get CF_DOMAIN)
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
                    echo "$arm $r $L $S $L-$S-$arm-$r"
                done
            done
        done
    done
}

one() {   # one ARM LABEL SHAPE RUN
    local arm=$1 L=$2 S=$3 RUN=$4
    log "run: $RUN start"
    on srv "bash /opt/bh/srv.sh start $L $RUN" 60
    on "$arm" "bash /opt/bh/load.sh run $L $S $RUN $CF_DOMAIN 80" 400 || log "run: $RUN: the client reported a failure (kept, see its client.err)"
    on srv "bash /opt/bh/srv.sh stop $RUN" 120
    log "run: $RUN end"
}

for st in "$@"; do
    case $st in
    check)
        log "run: check"
        on srv "bash /opt/bh/srv.sh check"
        on r1 "bash /opt/bh/load.sh check"
        on r2 "bash /opt/bh/load.sh check"
        ;;
    plan) plan ;;
    runs)
        cost_guard
        k=0
        while read -r arm _ L S RUN; do
            k=$((k + 1))
            [ -z "${BH_ONLY:-}" ] || [ $k -le "$BH_ONLY" ] || break
            one "$arm" "$L" "$S" "$RUN"
        done < <(plan)
        ;;
    pull)
        mkdir -p "$OUT/runs"
        if [ "${DRY:-0}" = 1 ]; then echo "DRY aws --region $R1 s3 sync s3://$BUCKET/res/ $OUT/runs/"; continue; fi
        aws --region "$R1" s3 sync --only-show-errors "s3://$BUCKET/res/" "$OUT/runs/"
        for d in "$OUT"/runs/r[12]/*/; do
            RUN=$(basename "$d")
            [ -f "$d/ev.txt.xz" ] || continue
            xz -dc "$d/ev.txt.xz" > "$d/ev.txt"
            python3 "$BH/scripts/bh_summary.py" "$d/ev.txt" --warmup "$WARMUP_S" --window "$WINDOW_S" \
                --cpu-linux <(xz -dc "$OUT/runs/srv/$RUN/cpu.log.xz") > "$d/summary.txt"
            rm -f "$d/ev.txt"
        done
        log "run: pulled $(find "$OUT/runs" -name summary.txt | wc -l | tr -d ' ') summaries"
        ;;
    *) echo "usage: run.sh check|plan|runs|pull"; exit 2 ;;
    esac
done
