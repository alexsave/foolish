#!/bin/bash
# common.sh - sourced by up.sh, run.sh and down.sh: the trip's names, tags,
# regions and guards, the dry-run wrapper and the cost estimate.
#
# ISOLATION. Every resource is named foolish-bench-* and tagged
# Project=foolish-bench. guard_name refuses any other name, so these scripts
# cannot write to or delete foolish.cards, the cbase-* stacks, the production
# VM, the cbase-code bucket, an untagged CloudFront distribution or DNS: those
# have other names and no such tag. Credentials come only from the caller's
# environment (the AWS CLI's own chain); no script prints a secret.
#
# DRY=1: every AWS call is printed (secrets masked) instead of run, and reads
# give placeholder values, so a dry run needs no credentials and changes nothing.

# shellcheck disable=SC2034   # the names are read by the scripts that source this file
PROJECT=foolish-bench
PREFIX=foolish-bench-
TAG_KEY=Project
R1=us-east-1                      # the nano and the in-region load box
R2=us-west-2                      # the out-of-region load box (us-east-2 has a 5-vCPU limit)
SRV_TYPE=t4g.nano
LOAD_TYPE=c7g.2xlarge
SHUTDOWN_MIN=150                  # each box halts itself this long after its last re-arm
COST_CAP_USD=${BH_COST_CAP_USD:-20}
BH=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)        # foolish/docs/bench-history
# BH_STACK=lambda is the Lambda trip (M2, M3; lambda.sh): its names start with
# foolish-bench-lambda-, its tag is BenchStack=lambda, and it has no nano.
# BH_STACK=sb is the Supabase trip (M-5 to M1; sb.sh): names foolish-bench-sb-, tag
# BenchStack=sb, no nano and no CloudFront: both arms go to each row's hosted project.
case ${BH_STACK:-} in lambda) TRIP=${BH_TRIP:-lambda1} ;; sb) TRIP=${BH_TRIP:-sb} ;; *) TRIP=${BH_TRIP:-trip1} ;; esac
# STACKS. The trip runs NSTACKS copies of the same set of boxes at once, one
# round each. BH_STACK=k (1..NSTACKS) picks stack k: its names start with
# foolish-bench-sK-, every resource also has the tag BenchStack=k, and its
# state and log live in results/TRIP/sK/. up.sh and run.sh need BH_STACK;
# down.sh without it deletes every stack.
NSTACKS=${BH_STACKS:-3}
STACK_KEY=BenchStack
STACK=${BH_STACK:-}
if [ "$STACK" = sb ]; then
    SPREFIX=${PREFIX}sb-
    OUT=$BH/results/$TRIP          # the trip's state, log, spend, usage and teardown proof
    [ "${DRY:-0}" != 1 ] || OUT=${BH_DRY_OUT:-${TMPDIR:-/tmp}/foolish-bench-sb-dry}
elif [ "$STACK" = lambda ]; then
    SPREFIX=${PREFIX}lambda-
    OUT=$BH/results/$TRIP          # the trip's state, log, spend and teardown proof (ids, times and sums only)
    # A dry run of the Lambda trip keeps its files out of git.
    [ "${DRY:-0}" != 1 ] || OUT=${BH_DRY_OUT:-${TMPDIR:-/tmp}/foolish-bench-lambda-dry}
elif [ -n "$STACK" ]; then
    case $STACK in [1-9]) ;; *) echo "BH_STACK must be 1..9, lambda or sb" >&2; exit 2 ;; esac
    [ "$STACK" -le "$NSTACKS" ] || { echo "BH_STACK $STACK > BH_STACKS $NSTACKS" >&2; exit 2; }
    SPREFIX=${PREFIX}s$STACK-
    OUT=$BH/results/$TRIP/s$STACK  # the stack's state, log and teardown proof (ids and times only; raw files go to $BH_RAW)
else
    SPREFIX=$PREFIX
    OUT=$BH/results/$TRIP
fi
need_stack() { [ -n "$STACK" ] || { echo "set BH_STACK=1..$NSTACKS (or lambda)" >&2; exit 2; }; }
# RUNSUF: the stack's part of a run name (-sK, or -L for the Lambda trip).
case $STACK in lambda) RUNSUF=L ;; sb) RUNSUF=sb ;; *) RUNSUF=s$STACK ;; esac
STATE=$OUT/state.env              # resource ids only
LOG=$OUT/trip.log
SECRET_DIR=${BH_SECRET_DIR:-$HOME/.config/foolish-bench}   # outside every worktree, mode 0700
export AWS_PAGER=""

mkdir -p "$OUT"

log() { echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] $*" | tee -a "$LOG"; }

# The tag, in the forms the CLI calls want.
TAGS_KV="Key=$TAG_KEY,Value=$PROJECT"
tagspec() { echo "ResourceType=$1,Tags=[{Key=$TAG_KEY,Value=$PROJECT},{Key=$STACK_KEY,Value=$STACK},{Key=Name,Value=$2}]"; }

# guard_name NAME: refuses a name without the stack's prefix (exit 3).
guard_name() {
    case $1 in
    "$SPREFIX"*) ;;
    *) echo "REFUSED: '$1' does not start with $SPREFIX" >&2; exit 3 ;;
    esac
}

# mask: hides the value of anything that looks like a secret in a printed call.
mask() { sed -E 's/(X-Cbase-Origin[^,}]*(Value|value)=)[^,}]*/\1****/g; s/(HeaderValue["=:]+)[^",}]*/\1****/g; s/[0-9a-f]{48,}/****/g'; }

# aw REGION ARGS...: an AWS call that changes something. DRY prints it.
aw() {
    local region=$1
    shift
    if [ "${DRY:-0}" = 1 ]; then
        echo "DRY aws --region $region $*" | mask >&2
        return 0
    fi
    aws --region "$region" "$@"
}

# awv REGION DEFAULT ARGS...: an AWS call that changes something and gives a value (an id). DRY prints it and gives DEFAULT.
awv() {
    local region=$1 def=$2
    shift 2
    if [ "${DRY:-0}" = 1 ]; then
        echo "DRY aws --region $region $*" | mask >&2
        echo "$def"
        return 0
    fi
    aws --region "$region" "$@"
}

# ar REGION DEFAULT ARGS...: an AWS call that only reads. DRY prints it and gives DEFAULT.
ar() {
    local region=$1 def=$2
    shift 2
    if [ "${DRY:-0}" = 1 ]; then
        echo "DRY-READ aws --region $region $*" | mask >&2
        echo "$def"
        return 0
    fi
    aws --region "$region" "$@"
}

# state_set KEY VALUE / state_get KEY: the resource ids of the trip.
state_set() {
    touch "$STATE"
    grep -v "^$1=" "$STATE" > "$STATE.tmp" || true
    echo "$1=$2" >> "$STATE.tmp"
    mv "$STATE.tmp" "$STATE"
}
state_get() { [ -f "$STATE" ] && sed -n "s/^$1=//p" "$STATE" | tail -1; }

# ---- the plan and its cost ----
# The rows of the trip (milestones.txt labels) and its shapes, rounds and arms.
if [ "$STACK" = sb ]; then
    ROWS=${BH_ROWS:-"M-2 M-1 M-5 M-4 M-3 M0 M1"}
    SHAPES=${BH_SHAPES:-"hum96 hum40 sat40"}
    ROUNDS=${BH_ROUNDS:-3}
elif [ "$STACK" = lambda ]; then
    ROWS=${BH_ROWS:-"M2 M3"}
    SHAPES=${BH_SHAPES:-"hum192 hum96 sat192 sat96"}
    ROUNDS=${BH_ROUNDS:-3}       # the Lambda trip has one stack a milestone and runs its rounds in turn
else
    ROWS=${BH_ROWS:-"M4 M5 M6 M7"}
    SHAPES=${BH_SHAPES:-"hum192 sat192 hum96 sat96"}
    ROUNDS=${BH_ROUNDS:-1}       # rounds a stack; the trip's rounds are its stacks
fi
ARMS=${BH_ARMS:-"r1 r2"}          # r1: the us-east-1 load box, direct to the nano; r2: the us-west-2 load box, through CloudFront
WARMUP_S=10
WINDOW_S=60

# Seconds one run holds the boxes: sign-up (upper bound), warmup + window + tail + grace, and the setup around it.
RUN_S=$(( ${BH_SIGNUP_S:-45} + WARMUP_S + WINDOW_S + 5 + 3 + ${BH_RUN_OVERHEAD_S:-30} ))

n_words() { echo $#; }
# adapter_of LABEL: the row's adapter from milestones.txt (ws: a cbase server on 8080;
# express: M-6's node server, HTTP on 3009 and ws on 3001; phoenix and mqtt: a Lambda era).
adapter_of() { awk -v l="$1" '$1 == l { print $3 }' "$BH/scripts/milestones.txt"; }
# kind_of LABEL: the server kind (ws, express, or lambda for phoenix and mqtt).
kind_of() { case $(adapter_of "$1") in phoenix|mqtt) echo lambda ;; sb*) echo sb ;; *) adapter_of "$1" ;; esac; }
# The trip's server kind: every row must have the same one (one front door a stack).
trip_kind() {
    local k="" a L
    for L in $ROWS; do
        a=$(kind_of "$L")
        [ -n "$a" ] || { echo "no milestone $L" >&2; return 1; }
        [ -z "$k" ] || [ "$k" = "$a" ] || { echo "rows mix adapters $k and $a: run them as two trips" >&2; return 1; }
        k=$a
    done
    echo "$k"
}
plan_runs() {
    # shellcheck disable=SC2086
    echo $(( $(n_words $ROWS) * $(n_words $SHAPES) * ROUNDS * $(n_words $ARMS) ))
}

# The list prices (USD, us-east-1 and us-west-2, on-demand, 2026-12; the same in both). Upper bounds for traffic.
P_NANO_H=0.0042
P_UNLIMITED_VCPU_H=0.04          # t4g surplus credits: upper bound with both vCPUs busy for the whole trip
P_LOAD_H=0.2890
P_IPV4_H=0.005
P_GP3_GB_MONTH=0.08
GP3_GB=8
P_CF_10K_REQ=0.0075               # HTTP requests, North America
P_CF_GB=0.105                     # 0.085 out to the viewer + 0.020 out to the origin, North America
# HTTP requests a sat run makes through CloudFront: moves go on the socket, so it is about 8 requests a game
# (sign-up, create, join, opens, refetch) x 300 games/s (above the 223 a local AL2023 container gave) x 73 s.
CF_REQ_SAT=${BH_CF_REQ_SAT:-175000}
CF_REQ_HUM=${BH_CF_REQ_HUM:-20000}
CF_GB_SAT=${BH_CF_GB_SAT:-0.6}    # 12000 moves/s x 73 s x 600 bytes (frame, ack, push), upper bound
CF_GB_HUM=${BH_CF_GB_HUM:-0.05}
SETUP_H=0.75                      # up, the CloudFront deploy, the builds on the boxes, down

# cost_estimate: prints the estimate of one stack, one item a line, then the
# trip (NSTACKS stacks) last as "total_usd=X".
cost_estimate_stack() {
    local runs hours cf_runs_sat cf_runs_hum
    runs=$(plan_runs)
    hours=$(awk -v r="$runs" -v s="$RUN_S" -v u="$SETUP_H" 'BEGIN { printf "%.2f", r * s / 3600 + u }')
    # shellcheck disable=SC2086
    cf_runs_sat=$(( $(echo $SHAPES | tr ' ' '\n' | grep -c '^sat') * $(n_words $ROWS) * ROUNDS ))
    # shellcheck disable=SC2086
    cf_runs_hum=$(( $(echo $SHAPES | tr ' ' '\n' | grep -c '^hum') * $(n_words $ROWS) * ROUNDS ))
    # Only arm r2 goes through CloudFront.
    case " $ARMS " in *" r2 "*) ;; *) cf_runs_sat=0; cf_runs_hum=0 ;; esac
    awk -v runs="$runs" -v h="$hours" -v pn=$P_NANO_H -v pu=$P_UNLIMITED_VCPU_H -v pl=$P_LOAD_H -v pi=$P_IPV4_H -v pg=$P_GP3_GB_MONTH -v gb=$GP3_GB \
        -v pr=$P_CF_10K_REQ -v pd=$P_CF_GB -v rs="$CF_REQ_SAT" -v rh="$CF_REQ_HUM" -v gs="$CF_GB_SAT" -v gh="$CF_GB_HUM" \
        -v ns="$cf_runs_sat" -v nh="$cf_runs_hum" -v run_s="$RUN_S" 'BEGIN {
        nano = h * pn + 2 * h * pu; load = 2 * h * pl; ipv4 = 3 * h * pi; gp3 = 3 * gb * pg * h / 730
        req = (ns * rs + nh * rh) / 10000 * pr; data = (ns * gs + nh * gh) * pd
        printf "runs=%d run_s=%d box_hours=%.2f (every box up for the whole trip)\n", runs, run_s, h
        printf "t4g.nano + unlimited credits %.3f\n2x c7g.2xlarge %.3f\npublic IPv4 x3 %.3f\ngp3 3x%dGiB  %.3f\n", nano, load, ipv4, gb, gp3
        printf "cloudfront requests %.3f (%d sat runs, %d hum runs through it)\ncloudfront data %.3f\n", req, ns, nh, data
        printf "one stack %.2f\n", nano + load + ipv4 + gp3 + req + data }'
}
cost_estimate() {
    cost_estimate_stack
    cost_estimate_stack | awk -v n="$NSTACKS" '/^one stack / { printf "stacks %d\ntotal_usd=%.2f\n", n, n * $3 }'
}

# vcpu_guard: before a launch, reads the standard On-Demand vCPU limit (L-1216C47A) and the
# vCPUs running in both regions. It refuses (exit 5) if the stack would leave less than
# BH_R1_FREE_MIN (10) free in R1, kept for the production VM, or pass the limit in R2.
case $STACK in lambda|sb) VCPU_SRV=0 ;; *) VCPU_SRV=2 ;; esac   # the Lambda and Supabase trips have no nano
VCPU_LOAD=8
R1_FREE_MIN=${BH_R1_FREE_MIN:-10}
vcpus_running() {   # vcpus_running REGION
    aws --region "$1" ec2 describe-instances --filters Name=instance-state-name,Values=pending,running,stopping \
        --query 'Reservations[].Instances[].[CpuOptions.CoreCount,CpuOptions.ThreadsPerCore]' --output text | awk 'NF == 2 { v += $1 * $2 } END { print v + 0 }'
}
vcpu_guard() {
    local q1 q2 u1 u2 free1 after2
    if [ "${DRY:-0}" = 1 ]; then echo "DRY-READ vcpu_guard: L-1216C47A and the running vCPUs in $R1 and $R2" >&2; return 0; fi
    q1=$(aws --region "$R1" service-quotas get-service-quota --service-code ec2 --quota-code L-1216C47A --query Quota.Value --output text)
    q2=$(aws --region "$R2" service-quotas get-service-quota --service-code ec2 --quota-code L-1216C47A --query Quota.Value --output text)
    u1=$(vcpus_running "$R1")
    u2=$(vcpus_running "$R2")
    free1=$(awk -v q="$q1" -v u="$u1" -v n=$((VCPU_SRV + VCPU_LOAD)) 'BEGIN { printf "%d", q - u - n }')
    after2=$(( u2 + VCPU_LOAD ))
    log "vcpu guard: $R1 limit $q1 running $u1, free after the launch $free1 (needs >= $R1_FREE_MIN); $R2 limit $q2 running $u2, after the launch $after2"
    if [ "$free1" -lt "$R1_FREE_MIN" ]; then log "REFUSED: $R1 would have $free1 vCPU free, under $R1_FREE_MIN"; exit 5; fi
    if awk -v a="$after2" -v q="$q2" 'BEGIN { exit !(a > q) }'; then log "REFUSED: $R2 would run $after2 vCPU, over the limit $q2"; exit 5; fi
}

# cost_guard: prints the estimate and stops the trip if it passes the cap.
cost_guard() {
    local est total
    est=$(cost_estimate)
    echo "$est" | tee -a "$LOG"
    total=$(echo "$est" | sed -n 's/^total_usd=//p')
    if awk -v t="$total" -v c="$COST_CAP_USD" 'BEGIN { exit !(t > c) }'; then
        log "REFUSED: the estimate $total USD passes the cap $COST_CAP_USD USD"
        exit 4
    fi
    log "cost guard: $total USD <= $COST_CAP_USD USD"
}
