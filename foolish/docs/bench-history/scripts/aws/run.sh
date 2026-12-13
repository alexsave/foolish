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
#
# THE SUPABASE TRIP (BH_STACK=sb; sb.sh), one row at a time (BH_ROWS=LABEL):
#   publish  the row's target and anon key to the bucket
#   cold     20 first calls right after a fresh deploy (results/sb/cold-LABEL.txt)
#   onegame  one game (sat1, 35 s) from r1: a row that cannot play is dropped
#   runs     the plan (sb.sh): rounds, shapes, r1 then r2, with the spend and quota guards
#   retire   the project's function calls over its life to projects.tsv, then sb_hosted.sh down
set -euo pipefail
# shellcheck source=common.sh
. "$(dirname "${BASH_SOURCE[0]}")/common.sh"
# shellcheck source=lambda.sh
. "$(dirname "${BASH_SOURCE[0]}")/lambda.sh"
need_stack
# shellcheck source=sb.sh
[ "$STACK" != sb ] || . "$(dirname "${BASH_SOURCE[0]}")/sb.sh"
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
    if [ "$KIND" = sb ]; then sb_plan; return 0; fi
    if [ "$KIND" = lambda ]; then
        for r in $(seq 1 "$ROUNDS"); do
            for arm in $ARMS; do
                for S in $SHAPES; do
                    for L in $ROWS; do echo "$arm $r $L $S $L-$S-$arm-$RUNSUF-$r"; done
                done
            done
            # The as-shipped arm after round 1: every one of its runs, so a cap stop later still leaves it whole.
            if [ "$r" = 1 ] && [ "${BH_NO_SHIPPED:-0}" != 1 ]; then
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
    if [ "$KIND" = sb ]; then one_sb "$@"; return; fi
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
        case $KIND in lambda|sb) ;; *) on srv "bash /opt/bh/srv.sh check" ;; esac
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
        case $KIND in
        lambda) for L in $ROWS; do lambda_cold "$L"; done ;;
        sb) for L in $ROWS; do sb_cold "$L"; done ;;
        *) echo "run: cold is for the Lambda and Supabase trips"; exit 2 ;;
        esac
        ;;
    publish)
        [ "$KIND" = sb ] || { echo "run: publish is for the Supabase trip"; exit 2; }
        for L in $ROWS; do sb_publish "$L"; done
        ;;
    boxdeploy)
        # M0 and M1: the functions go up from r1 with the CLI their deploy.yml pinned,
        # bundled with Docker from a git checkout, as on the commits' runner (pkg/sb_deploy_box.sh). The tree is the one build_sb_tree.sh made (git archive,
        # the built wasm, the row's deviations). The CLI token goes to the bucket as a
        # 0600 env file that the box deletes; it is never printed.
        [ "$KIND" = sb ] || { echo "run: boxdeploy is for the Supabase trip"; exit 2; }
        for L in $ROWS; do
            T=${BH_WORK:?set BH_WORK}/sb/$L/tree
            REF=$(sed -n 's/^REF=//p' "$OUT/project-$L.env")
            [ -n "$REF" ] || { echo "run: boxdeploy: no project for $L"; exit 2; }
            SUB=.; [ -d "$T/foolish/server/impls/supabase" ] && SUB=foolish
            tmp=$(mktemp -d)
            tar -C "$T" -cf - . | xz -T0 -6 > "$tmp/deploy-$L.tar.xz"
            log "run: boxdeploy $L: tree $(shasum -a 256 < "$tmp/deploy-$L.tar.xz" | cut -d' ' -f1) ($(du -h "$tmp/deploy-$L.tar.xz" | cut -f1)), workdir $SUB/server/impls"
            aws --region "$R1" s3 cp --only-show-errors "$tmp/deploy-$L.tar.xz" "s3://$BUCKET/pkg/deploy-$L.tar.xz"
            aws --region "$R1" s3 cp --only-show-errors "$BH/scripts/aws/pkg/sb_deploy_box.sh" "s3://$BUCKET/pkg/sb_deploy_box.sh"
            rm -rf "$tmp"
            raw=$(security find-generic-password -s "Supabase CLI" -w)
            case $raw in go-keyring-base64:*) tok=$(printf %s "${raw#go-keyring-base64:}" | base64 -d) ;; *) tok=$raw ;; esac
            printf 'SUPABASE_ACCESS_TOKEN=%s\n' "$tok" | aws --region "$R1" s3 cp --only-show-errors --sse AES256 - "s3://$BUCKET/secret/token-$L"
            unset raw tok
            rc=0
            on r1 "aws s3 cp --only-show-errors s3://$BUCKET/pkg/sb_deploy_box.sh /opt/sb_deploy_box.sh && bash /opt/sb_deploy_box.sh $BUCKET $L $REF $SUB" 900 || rc=1
            aws --region "$R1" s3 rm --only-show-errors "s3://$BUCKET/secret/token-$L" || true
            mkdir -p "$RAWROOT/deploy-$L"
            aws --region "$R1" s3 sync --only-show-errors "s3://$BUCKET/res/deploy-$L/" "$RAWROOT/deploy-$L/"
            O=$BH_WORK/sb/$L
            sed 's/^/functions deploy (r1) /' "$RAWROOT/deploy-$L/info.txt" >> "$O/conf.txt"
            if [ $rc = 0 ]; then
                echo "functions deployed $(date -u +%Y-%m-%dT%H:%M:%SZ) from r1 with CLI 2.116.0, Docker bundle, tree as a git checkout (as deploy.yml on its runner: functions deploy --project-ref REF --workdir server/impls): $(BH_WORK=$BH_WORK "$BH/scripts/sb_hosted.sh" "$L" fns)" >> "$O/conf.txt"
            else
                echo "functions deploy FAILED on r1 with CLI 2.116.0 (raw deploy-$L/deploy.log)" >> "$O/conf.txt"
            fi
            cp "$O/conf.txt" "$OUT/conf-$L.txt"
            log "run: boxdeploy $L rc $rc"
            [ $rc = 0 ] || exit 5
        done
        ;;
    onegame)
        [ "$KIND" = sb ] || { echo "run: onegame is for the Supabase trip"; exit 2; }
        for L in $ROWS; do
            RUN=$L-sat1-r1-$RUNSUF-one${BH_ONE_TRY:-1}
            t0=$(date +%s)
            # BH_ONE_WINDOW: a slow row needs longer than 35 s to end a game
            on r1 "BH_WARMUP=0 BH_WINDOW=${BH_ONE_WINDOW:-35} bash /opt/bh/load.sh run $L sat1 $RUN direct sb - 0" 300 || log "run: $RUN: the client reported a failure"
            t1=$(date +%s)
            sleep "${BH_LOG_SETTLE_S:-30}"
            R=$RAWROOT/$RUN
            mkdir -p "$R/load"
            aws --region "$R1" s3 sync --only-show-errors "s3://$BUCKET/res/$RUN/load/" "$R/load/"
            "$BH/scripts/sb_hosted.sh" "$L" logs "$t0" "$((t1 + 5))" "$R/fn.txt"
            posts=$(sed -n '/^# the functions/{n;p;}' "$R/fn.txt" | jq -r '.posts // 0')
            fnc=$(sed -n '/^# all functions/{n;p;}' "$R/fn.txt" | jq -r '.calls // 0')
            read -r _ s_sent s_recv s_cs s_tot <<< "$(sb_rt "$R/load" "$L" "${posts:-0}")"
            printf 'onegame\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$RUN" "$fnc" "$posts" "$s_sent" "$s_recv" "$s_cs" "$s_tot" >> "$USAGE"
            log "run: $RUN: $(grep -E '^(games_over|moves_applied|errors_in_window|refused)=' "$R/load/summary.txt" | tr '\n' ' ')"
        done
        ;;
    autofinish)
        [ "$KIND" = sb ] || { echo "run: autofinish is for the Supabase trip"; exit 2; }
        sb_autofinish "${BH_AUTO_TAG:?set BH_AUTO_TAG}"
        ;;
    retire)
        [ "$KIND" = sb ] || { echo "run: retire is for the Supabase trip"; exit 2; }
        for L in $ROWS; do
            sb_usage_now "$L" > /dev/null
            c=$(sed -n 's/^CREATED=//p' "$OUT/project-$L.env")
            tot=$("$BH/scripts/sb_hosted.sh" "$L" totals "$c")
            ref=$(sed -n 's/^REF=//p' "$OUT/project-$L.env")
            printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$L" "$ref" "$(date -u -r "$c" +%Y-%m-%dT%H:%M:%SZ)" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
                "$(echo "$tot" | sed -n 's/^fn_calls //p')" "$(echo "$tot" | sed -n 's/^broadcast_posts //p')" >> "$PROJ"
            "$BH/scripts/sb_hosted.sh" "$L" down | tee -a "$LOG"
            rm -f "$OUT/project-$L.env"
        done
        ;;
    runs)
        case $KIND in lambda|sb) ;; *) cost_guard ;; esac   # the Lambda and Supabase trips hold their cap before each run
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
            case $KIND in lambda|sb) ;; *) [ -f "$d/srv/cpu.log.xz" ] || continue ;; esac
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
    *) echo "usage: run.sh check|plan|cold|runs|pull (sb: publish|onegame|retire too)"; exit 2 ;;
    esac
done
