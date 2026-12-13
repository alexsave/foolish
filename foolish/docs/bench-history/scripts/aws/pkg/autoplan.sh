#!/bin/bash
# autoplan.sh BUCKET ARM TAG: the Supabase trip's runs, driven by the load boxes
# themselves, so the runs go on while the Mac is offline.
#
# The plan is s3://BUCKET/auto/TAG/plan.txt, one line a run: "IDX ARM LABEL SHAPE RUN CEIL",
# in the order run.sh plan gives (r1 then r2 for each shape: interleaved).
# Each box runs only its own lines. A line starts when the line before it is done:
# s3://BUCKET/auto/TAG/done-<IDX-1> exists (the first line waits for done-<IDX-1> too,
# which the Mac writes when its own runs end). After a run the box writes
# done-<IDX> with "RUN t0 t1 rc" (epoch s), so the Mac can read the function logs
# of each run window later (sb_hosted.sh logs), and its usage line.
# If the line before is not done after WAIT_S (the other box is gone), the box goes on.
# The run itself is load.sh's (the same client, shapes, warmup, window and ceiling
# as run.sh runs); load.sh uploads its files to s3://BUCKET/res/RUN/load/ and re-arms
# the box's halt (shutdown -h +150) at each run.
set -uo pipefail
B=$1 ARM=$2 TAG=$3
WAIT_S=${WAIT_S:-1500}
E=https://s3.dualstack.us-east-1.amazonaws.com
P=s3://$B/auto/$TAG
W=/opt/bhauto/$TAG
mkdir -p "$W" && cd "$W" || exit 1
log() { echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] $ARM $*" | tee -a "auto-$ARM.log"; aws s3 cp --quiet "auto-$ARM.log" "$P/log-$ARM.txt" --endpoint-url $E || true; }
aws s3 cp --quiet "$P/plan.txt" plan.txt --endpoint-url $E || { log "no plan"; exit 2; }
log "start: $(grep -c " $ARM " plan.txt) runs of $(wc -l < plan.txt)"
while read -r idx arm L S RUN ceil; do
    [ "$arm" = "$ARM" ] || continue
    prev=$((idx - 1)) n=0
    until aws s3 ls "$P/done-$prev" --endpoint-url $E > /dev/null 2>&1; do
        n=$((n + 10))
        if [ $n -gt "$WAIT_S" ]; then log "done-$prev did not come in $WAIT_S s; $RUN goes on"; break; fi
        sleep 10
    done
    log "$RUN start (ceiling $ceil)"
    t0=$(date +%s)
    rc=0
    timeout 900 bash /opt/bh/load.sh run "$L" "$S" "$RUN" direct sb - "$ceil" > "run-$idx.out" 2>&1 || rc=$?
    t1=$(date +%s)
    tail -3 "run-$idx.out" | tee -a "auto-$ARM.log"
    echo "$RUN $t0 $t1 $rc" > "done-$idx"
    aws s3 cp --quiet "done-$idx" "$P/done-$idx" --endpoint-url $E
    log "$RUN end rc $rc"
done < plan.txt
log "all runs of $ARM done"
