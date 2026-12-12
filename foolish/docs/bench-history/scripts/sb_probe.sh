#!/bin/bash
# sb_probe.sh LABEL RAWDIR BINDIR - the Realtime probe of one Supabase-era run.
# run_local.sh writes its output to RAWDIR/rt.txt, and keep_run.sh keeps it.
#
#   received  the broadcast frames every seat heard (the "bh_rt ... recv N"
#             lines that BH_RT_COUNT=1 makes each seat print at its end).
#   sent      the messages the server sent into Realtime. The milestone's
#             rt_sent= field in milestones.txt says how to count them:
#               kong:N  N messages in each 2xx POST /realtime/v1/api/broadcast
#                       in Kong's access log (the functions' REST broadcast)
#   per move  sent and received over the run, divided by the moves the server
#             applied over the run (bh-summary with the whole run as its window).
#   safe games (the hum shapes only): the most games that stay under 100
#             Realtime messages/s and under 200 connections (2 a game):
#             min(99, floor(100 / (applied moves/s a game x (sent + received) a move))),
#             with the moves/s of the run's window (summary.txt).
set -euo pipefail
L=${1:?usage: sb_probe.sh LABEL RAWDIR BINDIR}
R=${2:?usage: sb_probe.sh LABEL RAWDIR BINDIR}
B=${3:?usage: sb_probe.sh LABEL RAWDIR BINDIR}
D=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
RULE=$(awk -v l="$L" '$1 == l { for (i = 5; i <= NF; i++) if ($i ~ /^rt_sent=/) { sub(/^rt_sent=/, "", $i); print $i } }' "$D/milestones.txt")
[ -n "$RULE" ] || { echo "sb_probe: $L has no rt_sent= field in milestones.txt" >&2; exit 2; }
recv=$(awk '/^bh_rt / { for (i = 1; i < NF; i++) if ($i == "recv") s += $(i + 1) } END { print s + 0 }' "$R/client.err")
seats=$(grep -c '^bh_rt ' "$R/client.err" || true)
case $RULE in
kong:*)
    per=${RULE#kong:}
    # supabase-js from jsr (unpinned, the M-5 to M-2 functions) adds ?apikey=...&vsn=... to the path.
    posts=$(grep -cE '"POST /realtime/v1/api/broadcast(\?[^ "]*)? HTTP/1\.1" 2[0-9][0-9] ' "$R/kong.log" || true)
    sent=$((posts * per))
    how="kong broadcast POSTs $posts x $per"
    ;;
*) echo "sb_probe: rt_sent=$RULE is not a known rule" >&2; exit 2 ;;
esac
applied=$("$B/bh-summary" "$R/ev.bin" --warmup 0 --window 1000000 | sed -n 's/^moves_applied=//p')
games=$(sed -n 's/^shape [^ ]* games \([0-9]*\) .*/\1/p' "$R/env.txt")
think=$(sed -n 's/^shape [^ ]* games [0-9]* think_us \([0-9]*\)\.\..*/\1/p' "$R/env.txt")
mps=$(sed -n 's/^moves_per_s=//p' "$R/summary.txt")
echo "rt_seats_reported $seats"
echo "rt_recv $recv"
echo "rt_sent $sent ($how)"
echo "moves_applied_run $applied"
awk -v s="$sent" -v r="$recv" -v a="$applied" -v m="$mps" -v g="$games" -v t="$think" 'BEGIN {
    if (a <= 0) { print "rt_per_move none (no move applied)"; exit }
    ps = s / a; pr = r / a
    printf "rt_sent_per_move %.3f\nrt_recv_per_move %.3f\nrt_per_move %.3f\n", ps, pr, ps + pr
    rate = m / g
    printf "moves_per_s_per_game %.4f\n", rate
    if (t > 0 && rate > 0) {
        safe = int(100 / (rate * (ps + pr)))
        if (safe > 99) safe = 99
        printf "rt_msgs_per_s_at_safe %.1f\nsafe_games %d (min 99 for 200 connections, 100 messages/s)\n", safe * rate * (ps + pr), safe
    }
}'
