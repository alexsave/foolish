#!/bin/bash
# run_al2023.sh LABEL SHAPE - runs one shape against the milestone's Linux
# server (build_server_docker.sh) in an arm64 amazonlinux:2023 container, with
# cpu_linux.sh sampling the server per thread from /proc inside it. The client
# runs on this machine, through the container's published port.
#
#   BH_WORK=<scratch dir> BH_WARMUP=5 BH_WINDOW=20 scripts/run_al2023.sh M7 sat96
#
# It checks the binary's sha256 against milestones.txt first. Writes
# $BH_WORK/runs/<LABEL>-<SHAPE>-al2023/. The numbers are rig-only (Docker's VM
# on a laptop); the run proves the Linux path of the harness.
set -euo pipefail
L=${1:?usage: run_al2023.sh LABEL SHAPE}
S=${2:?usage: run_al2023.sh LABEL SHAPE}
: "${BH_WORK:?set BH_WORK to a scratch directory}"
D=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
WARM=${BH_WARMUP:-10}
WIN=${BH_WINDOW:-60}
PORT=${BH_PORT:-18183}
IMAGE=${BH_AL2023_IMAGE:-amazonlinux:2023}

read -r _ COMMIT _ _ KNOBS <<< "$(awk -v l="$L" '$1 == l' "$D/milestones.txt")"
WANT=$(awk -v l="$L" '$1 == "NANO_SHA256" && $2 == l {print $3}' "$D/milestones.txt")
BIN=$BH_WORK/$COMMIT/bin/cbase-serve-linux-arm64
GOT=$(shasum -a 256 "$BIN" | cut -d' ' -f1)
[ "$GOT" = "$WANT" ] || { echo "run_al2023: $BIN is $GOT, milestones.txt says $WANT"; exit 1; }
case $S in
hum192) read -r GAMES TMIN TMAX <<< "192 2000000 4000000" ;;
sat192) read -r GAMES TMIN TMAX <<< "192 0 0" ;;
hum96) read -r GAMES TMIN TMAX <<< "96 2000000 4000000" ;;
sat96) read -r GAMES TMIN TMAX <<< "96 0 0" ;;
*) echo "run_al2023: unknown shape $S"; exit 2 ;;
esac
RUN=$L-$S-al2023
R=$BH_WORK/runs/$RUN
mkdir -p "$R/out"
# The sampler must watch the server itself: the server is exec'd, so $! inside the container is its PID.
envs=(-e CBASE_PUBLIC_URL=http://bench.local -e CBASE_STORE=sqlite -e CBASE_DB=/var/lib/bh/cbase.sqlite
      -e CBASE_LISTEN=0.0.0.0:$PORT -e CBASE_RATED_MIN_AGE=0 -e CBASE_MAX_CONNS=16384 -e CBASE_LISTEN_BACKLOG=4096
      -e CBASE_LIMIT_CREATE_USER=1000000 -e CBASE_LIMIT_BUMP_USER=1000000 -e CBASE_LIMIT_CHAT_USER=1000000
      -e CBASE_LIMIT_SIGNUP_ALL=1000000 -e CBASE_LIMIT_SIGNUP_IP=1000000
      -e CBASE_JWT_SECRET="$(openssl rand -hex 32)" -e CBASE_ADMIN_TOKEN="$(openssl rand -hex 32)")
{
    echo "milestone $L"; echo "commit $COMMIT"; echo "shape $S games $GAMES think_us $TMIN..$TMAX"
    echo "server $IMAGE arm64 container, binary sha256 $GOT"; echo "host $(uname -sm) rig-only"
} > "$R/env.txt"
for kv in $KNOBS; do
    k=${kv%%=*}; v=${kv#*=}
    if [ "$v" = - ]; then echo "env $k absent" >> "$R/env.txt"; else envs+=(-e "$k=$v"); echo "env $k=$v" >> "$R/env.txt"; fi
done
NAME=bh-al2023-$$
docker run -d --rm --name "$NAME" --platform linux/arm64 --ulimit nofile=65536:65536 -p "$PORT:$PORT" "${envs[@]}" \
    -v "$BIN":/opt/bh/cbase:ro -v "$D/cpu_linux.sh":/opt/bh/cpu_linux.sh:ro -v "$R/out":/out \
    "$IMAGE" bash -c 'mkdir -p /var/lib/bh; (cd /var/lib/bh && exec /opt/bh/cbase serve > /out/server.log 2>&1) & p=$!; echo $p > /out/pid
        bash /opt/bh/cpu_linux.sh $p /out/cpu.log; wait' > /dev/null
n=0
until grep -q "listening on" "$R/out/server.log" 2>/dev/null || [ $n -gt 100 ]; do sleep 0.2; n=$((n+1)); done
grep -q "listening on" "$R/out/server.log" || { echo "run_al2023: the server did not start"; docker stop "$NAME" > /dev/null; exit 1; }
DUR=$(python3 -c "print($WARM + $WIN + 5)")
echo "run_al2023: $RUN: $GAMES games, think $TMIN..$TMAX us, $DUR s"
rc=0
"$BH_WORK/$COMMIT/bin/bh-client" -p "$PORT" -g "$GAMES" -t "$TMIN" -T "$TMAX" -d "$DUR" -n bh -l "$RUN" -o "$R" 2> "$R/client.err" || rc=$?
docker stop "$NAME" > /dev/null
[ $rc = 0 ] || { echo "run_al2023: the client failed ($rc)"; tail -5 "$R/client.err"; exit 1; }
python3 "$D/bh_merge.py" "$R" > "$R/merge.txt"
python3 "$D/bh_summary.py" "$R/ev.txt" --warmup "$WARM" --window "$WIN" --cpu-linux "$R/out/cpu.log" > "$R/summary.txt"
cat "$R/summary.txt"
