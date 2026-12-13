#!/bin/bash
# sb.sh - sourced by run.sh: the Supabase trip (BH_STACK=sb). One row at a time
# (BH_ROWS=LABEL), on the hosted project that scripts/sb_hosted.sh made for it.
#
#   publish  copies the row's target (pkg/sb-LABEL.env: REF and NAME) and its anon
#            key (secret/anon-LABEL) to the bucket, where load.sh reads them
#   cold     per row, right after a fresh deploy: bh-cold's 20 first GETs at once
#            from r1, and the function calls they made (results/sb/cold-LABEL.txt)
#   runs     ROUNDS rounds; in each, every shape, and in each shape r1 then r2
#            (interleaved). Before each run: the spend (sb_spend) and the quota
#            (sb_quota_guard) must leave room for it. After it: the function calls
#            of the window (fn.txt), the Realtime probe (rt.txt) and usage.tsv.
#
# SPEND (list prices, us-east-1 and us-west-2 alike): the two c7g.2xlarge, their
# public IPv4 addresses and 8 GiB gp3 volumes, from TRIP_T0 (before the launch) to
# now: an upper bound, as the boxes start after TRIP_T0. The Supabase projects are
# on the Free plan (no charge). The cap is BH_COST_CAP_USD (10).
#
# QUOTA (the Free plan, per month: 2,000,000 Realtime messages and 500,000 edge
# function calls; the Management API shows no organization usage, so the count is
# ours): usage.tsv has one line a run, one-game check and cold probe, and
# projects.tsv the whole life of each deleted project (the cron heartbeat too).
#   function calls: function_edge_logs of the project (sb_hosted.sh totals).
#   Realtime messages: the broadcast POSTs x the messages a POST carries (the row's
#   rt_sent=kong:N) + every frame the seats received + every frame they sent
#   (joins, heartbeats), from the seats' bh_rt counters.
# A run is refused when the count so far plus the run's bound passes 90% of
# either quota. The bound is 1.5 x the largest run of that shape so far, else a
# fixed first bound (SB_FIRST below).
SB_P_LOAD_H=0.2890
SB_P_IPV4_H=0.005
SB_P_GP3_H=$(awk 'BEGIN { printf "%.6f", 8 * 0.08 / 730 }')
SB_FN_QUOTA=500000
SB_RT_QUOTA=2000000
SB_CEILING=500
USAGE=$OUT/usage.tsv
PROJ=$OUT/projects.tsv
SBH="$BH/scripts/sb_hosted.sh"

sb_spend() {   # the spend so far (USD)
    local t0
    t0=$(state_get TRIP_T0)
    [ -n "$t0" ] || { echo 0; return; }
    awk -v s="$(( $(date +%s) - t0 ))" -v l=$SB_P_LOAD_H -v i=$SB_P_IPV4_H -v g="$SB_P_GP3_H" 'BEGIN { printf "%.3f", s / 3600 * 2 * (l + i + g) }'
}
sb_first() {   # sb_first SHAPE: "FN RT" bound of a shape's first run
    case $1 in
    hum96) echo "6000 60000" ;;
    hum40) echo "2500 25000" ;;
    sat40) echo "40000 400000" ;;
    *) echo "40000 400000" ;;
    esac
}
sb_usage_now() {   # "FN RT" so far: the deleted projects, the live one's life so far, the Realtime of usage.tsv
    local L=$1 fn_done rt t0 live
    [ -f "$USAGE" ] || printf '# what\tlabel\tfn_calls\tbroadcast_posts\trt_server_sent\trt_recv\trt_client_sent\trt_total\n' > "$USAGE"
    [ -f "$PROJ" ] || printf '# label\tref\tcreated\tdeleted\tfn_calls\tbroadcast_posts\n' > "$PROJ"
    fn_done=$(awk -F'\t' '!/^#/ { s += $5 } END { print s + 0 }' "$PROJ")
    rt=$(awk -F'\t' '!/^#/ { s += $8 } END { print s + 0 }' "$USAGE")
    t0=$(sed -n 's/^CREATED=//p' "$OUT/project-$L.env" 2> /dev/null)
    live=0
    [ -z "$t0" ] || live=$("$SBH" "$L" totals "$t0" | sed -n 's/^fn_calls //p')
    echo "$((fn_done + ${live:-0})) $rt"
}
sb_quota_guard() {   # sb_quota_guard LABEL SHAPE
    local L=$1 S=$2 now fn rt bfn brt
    now=$(sb_usage_now "$L")
    read -r fn rt <<< "$now"
    bfn=$(awk -F'\t' -v s="-$S-" '!/^#/ && $1 == "run" && index($2, s) { if ($3 > m) m = $3 } END { print int(m * 1.5) }' "$USAGE")
    brt=$(awk -F'\t' -v s="-$S-" '!/^#/ && $1 == "run" && index($2, s) { if ($8 > m) m = $8 } END { print int(m * 1.5) }' "$USAGE")
    if [ "$bfn" = 0 ]; then read -r bfn brt <<< "$(sb_first "$S")"; fi
    log "quota: function calls $fn + bound $bfn of $SB_FN_QUOTA; Realtime messages $rt + bound $brt of $SB_RT_QUOTA"
    # BH_SB_QUOTA_PCT raises the stop for one run that Alex approves by name (95 for M-5fix sat40 r3, 2026-12-13).
    local pct=${BH_SB_QUOTA_PCT:-90}
    if [ $((fn + bfn)) -gt $((SB_FN_QUOTA * pct / 100)) ] || [ $((rt + brt)) -gt $((SB_RT_QUOTA * pct / 100)) ]; then
        log "REFUSED: the run would pass ${pct}% of a Free plan quota"
        return 1
    fi
}
sb_cost_guard() {   # stops before a run that the cap cannot hold (the spend now + one run's hour share)
    local spent
    spent=$(sb_spend)
    log "spend: $spent USD of $COST_CAP_USD USD"
    if awk -v s="$spent" -v c="$COST_CAP_USD" -v l=$SB_P_LOAD_H 'BEGIN { exit !(s + 2 * l * 0.1 > c) }'; then
        log "REFUSED: the spend $spent USD leaves no room for a run under $COST_CAP_USD USD"
        return 1
    fi
}
# sb_rt RAWDIR LABEL POSTS: the Realtime probe of one run or check, to RAWDIR/rt.txt; prints "posts sent recv csent total".
sb_rt() {
    local R=$1 L=$2 posts=$3 per recv csent seats sent applied
    per=$(awk -v l="$L" '$1 == l { for (i = 5; i <= NF; i++) if ($i ~ /^rt_sent=kong:/) { sub(/^rt_sent=kong:/, "", $i); print $i } }' "$BH/scripts/milestones.txt")
    recv=$(awk '/^bh_rt / { for (i = 1; i < NF; i++) if ($i == "recv") s += $(i + 1) } END { print s + 0 }' "$R/client.err" 2> /dev/null || echo 0)
    csent=$(awk '/^bh_rt / { for (i = 1; i < NF; i++) if ($i == "sent") s += $(i + 1) } END { print s + 0 }' "$R/client.err" 2> /dev/null || echo 0)
    seats=$(grep -c '^bh_rt ' "$R/client.err" 2> /dev/null || true)
    sent=$((posts * per))
    applied=$(sed -n 's/^moves_applied_run=//p' "$R/rt.part" 2> /dev/null)
    {
        echo "rt_seats_reported ${seats:-0}"
        echo "rt_recv $recv"
        echo "rt_client_sent $csent (joins, heartbeats, leaves)"
        echo "rt_sent $sent (function_edge broadcast POSTs $posts x $per, edge_logs 2xx)"
        echo "moves_applied_run ${applied:-unknown}"
        awk -v s="$sent" -v r="$recv" -v a="${applied:-0}" 'BEGIN {
            if (a <= 0) { print "rt_per_move none"; exit }
            printf "rt_sent_per_move %.3f\nrt_recv_per_move %.3f\nrt_per_move %.3f\n", s / a, r / a, (s + r) / a }'
    } > "$R/rt.txt"
    echo "$posts $sent $recv $csent $((sent + recv + csent))"
}

sb_publish() {   # sb_publish LABEL
    local L=$1 he sec f
    he=$BH_WORK/sb/$L/hosted.env
    sec=$SECRET_DIR/sb-$L.env
    [ -s "$he" ] && [ -s "$sec" ] || { echo "sb: no project for $L: run sb_hosted.sh $L up"; exit 1; }
    aws --region "$R1" s3 cp --only-show-errors "$he" "s3://$BUCKET/pkg/sb-$L.env"
    f=$(umask 077 && mktemp "$SECRET_DIR/anon.XXXXXX")
    sed -n 's/^ANON_KEY=//p' "$sec" > "$f"
    aws --region "$R1" s3 cp --only-show-errors "$f" "s3://$BUCKET/secret/anon-$L"
    rm -f "$f"
    { cat "$he"; echo "CREATED=$(date +%s)"; } > "$OUT/project-$L.env.new"
    # CREATED is the project's own creation time when sb_hosted.sh recorded it
    local c
    c=$(sed -n 's/^project created \([^ ]*\) .*/\1/p' "$BH_WORK/sb/$L/conf.txt")
    [ -z "$c" ] || sed -i '' "s/^CREATED=.*/CREATED=$(date -j -u -f %Y-%m-%dT%H:%M:%SZ "$c" +%s)/" "$OUT/project-$L.env.new"
    mv "$OUT/project-$L.env.new" "$OUT/project-$L.env"
    cp "$BH_WORK/sb/$L/conf.txt" "$OUT/conf-$L.txt"
    log "sb: $L published ($(sed -n 's/^NAME=//p' "$he"))"
}

sb_cold() {   # sb_cold LABEL: run right after a fresh deploy (sb_hosted.sh LABEL deploy)
    local L=$1 t0 t1 f=$OUT/cold-$L.txt
    t0=$(date +%s)
    { echo "cold $L: 20 first GETs at once to /functions/v1/create with the anon key, from r1 (us-east-1), right after a fresh deploy"; on r1 "bash /opt/bh/load.sh cold $L 20" 180; } > "$f.part" || log "run: cold $L: bh-cold reported a failure"
    t1=$(date +%s)
    sleep "${BH_LOG_SETTLE_S:-30}"
    {
        cat "$f.part"
        echo "# the function side (function_edge_logs of the probe's window): one row a call"
        "$SBH" "$L" logs "$t0" "$((t1 + 5))" /dev/stdout | grep -v '^# Realtime\|"n":0}$'
    } > "$f"
    rm -f "$f.part"
    printf 'cold\t%s\t20\t0\t0\t0\t0\t0\n' "$L" >> "$USAGE"
    log "run: cold $L done; results in $f"
}

one_sb() {   # one_sb ARM LABEL SHAPE RUN
    local arm=$1 L=$2 S=$3 RUN=$4 ceil=0 t0 t1
    sb_cost_guard || exit 7
    sb_quota_guard "$L" "$S" || exit 8
    [ "$S" != sat40 ] || ceil=$SB_CEILING
    log "run: $RUN start (ceiling $ceil)"
    t0=$(date +%s)
    on "$arm" "bash /opt/bh/load.sh run $L $S $RUN direct sb - $ceil" 600 || log "run: $RUN: the client reported a failure (kept, see its client.err)"
    t1=$(date +%s)
    sleep "${BH_LOG_SETTLE_S:-30}"
    sb_after "$L" "$RUN" "$t0" "$t1"
}
# sb_after LABEL RUN T0 T1: the Mac's part after a run: the function logs of the run
# window (fn.txt), conf.txt, the Realtime probe and the usage.tsv line.
sb_after() {
    local L=$1 RUN=$2 t0=$3 t1=$4 R fnc posts rt
    R=$RAWROOT/$RUN
    mkdir -p "$R/load"
    aws --region "$R1" s3 sync --only-show-errors "s3://$BUCKET/res/$RUN/load/" "$R/load/"
    "$SBH" "$L" logs "$t0" "$((t1 + 5))" "$R/fn.txt"
    { echo "run window $(date -u -r "$t0" +%Y-%m-%dT%H:%M:%SZ) to $(date -u -r "$t1" +%Y-%m-%dT%H:%M:%SZ)"; cat "$OUT/conf-$L.txt"; } > "$R/conf.txt"
    fnc=$(sed -n '/^# all functions/{n;p;}' "$R/fn.txt" | jq -r '.calls // 0' 2> /dev/null || echo 0)
    posts=$(sed -n '/^# the functions/{n;p;}' "$R/fn.txt" | jq -r '.posts // 0' 2> /dev/null || echo 0)
    if [ -f "$R/load/ev.bin.xz" ]; then
        xz -dc "$R/load/ev.bin.xz" > "$R/ev.tmp"
        "$BH_WORK/$(awk -v l="$L" '$1 == l { print $2 }' "$BH/scripts/milestones.txt")/bin/bh-summary" "$R/ev.tmp" --warmup 0 --window 1000000 | sed -n 's/^moves_applied=/moves_applied_run=/p' > "$R/load/rt.part"
        rm -f "$R/ev.tmp"
    fi
    rt=$(sb_rt "$R/load" "$L" "${posts:-0}")
    rm -f "$R/load/rt.part"
    read -r _ s_sent s_recv s_cs s_tot <<< "$rt"
    printf 'run\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$RUN" "${fnc:-0}" "${posts:-0}" "$s_sent" "$s_recv" "$s_cs" "$s_tot" >> "$USAGE"
    log "run: $RUN end; fn calls $fnc, Realtime messages $s_tot; spend $(sb_spend) USD"
}
# sb_autofinish TAG: sb_after for every run the boxes drove (autoplan.sh), from their done markers.
sb_autofinish() {
    local tag=$1 f run t0 t1 rc
    for f in $(aws --region "$R1" s3 ls "s3://$BUCKET/auto/$tag/" | awk '$4 ~ /^done-/ { print $4 }' | sort -t- -k2 -n); do
        read -r run t0 t1 rc <<< "$(aws --region "$R1" s3 cp --only-show-errors "s3://$BUCKET/auto/$tag/$f" -)"
        case $run in handoff) continue ;; esac
        if grep -q "^run	$run	" "$USAGE" 2> /dev/null; then log "autofinish: $run already in usage.tsv"; continue; fi
        log "autofinish: $run (box rc $rc, driven by autoplan.sh)"
        sb_after "$(echo "$run" | sed -E 's/-(hum|sat)[0-9].*//')" "$run" "$t0" "$t1"
    done
    aws --region "$R1" s3 cp --only-show-errors "s3://$BUCKET/auto/$tag/log-r1.txt" "$OUT/autoplan-$tag-r1.txt"
    aws --region "$R1" s3 cp --only-show-errors "s3://$BUCKET/auto/$tag/log-r2.txt" "$OUT/autoplan-$tag-r2.txt"
}

sb_plan() {   # one line a run: ARM ROUND LABEL SHAPE RUN
    local r S arm L
    for L in $ROWS; do
        for r in $(seq 1 "$ROUNDS"); do
            for S in $SHAPES; do
                for arm in $ARMS; do echo "$arm $r $L $S $L-$S-$arm-$RUNSUF-$r"; done
            done
        done
    done
}
