#!/bin/bash
# srv.sh STEP ... - on the nano, run by run.sh through SSM. Files are in
# /opt/bh (user data put them there from the trip bucket); run output is in
# /var/tmp/bh/RUN and goes to s3://BUCKET/res/RUN/srv/.
#   srv.sh start LABEL RUN   re-arms the halt, pins the IRQs, checks the
#                            binary, starts a fresh server and the CPU sampler
#   srv.sh stop RUN          stops both, records /proc/interrupts, uploads
#   srv.sh check             prints the box (no change)
# The server's env is run_local.sh's, with the milestone's knobs from
# milestones.txt. Secrets: JWT and admin token are made here for each run; the
# origin secret is /opt/bh/origin_secret (mode 0600, from the bucket). None is
# printed: env.txt says "(set)".
set -euo pipefail
O=${BH_OPT:-/opt/bh}
V=${BH_VAR:-/var/tmp/bh}
PORT=8080
SHUTDOWN_MIN=150
step=${1:?usage: srv.sh start LABEL RUN | stop RUN | check}
B=$(cat "$O/bucket" 2>/dev/null || echo none)
E=https://s3.dualstack.us-east-1.amazonaws.com
# bg UNIT CMD: a detached job that outlives the SSM command: a systemd unit on
# the box (the campaign's srv.sh does the same), nohup in the container test.
bg() {
    local u=$1
    shift
    if [ -d /run/systemd/system ]; then systemd-run --quiet --collect --unit="$u" -p LimitNOFILE=65536 bash -c "$*"
    else nohup bash -c "$*" > /dev/null 2>&1 &
    fi
}
rearm() { shutdown -c 2>/dev/null || true; shutdown -h +$SHUTDOWN_MIN > /dev/null 2>&1 || true; }
case $step in
check)
    uname -r
    nproc
    grep -E 'MemTotal|MemAvailable' /proc/meminfo
    sha256sum "$O"/bin/cbase-* "$O"/bin/m6-src-* 2>/dev/null || true
    [ -x "$O/node/bin/node" ] && echo "node $("$O/node/bin/node" -v)"
    find "$O/m6" -mindepth 1 -maxdepth 1 -printf 'm6 tree %f\n' 2>/dev/null || true
    bash "$O/irq.sh" show || true
    test -f "$O/READY" && echo READY
    ;;
start)
    L=${2:?label}
    RUN=${3:?run}
    R=$V/$RUN
    line=$(awk -v l="$L" '$1 == l' "$O/milestones.txt")
    [ -n "$line" ] || { echo "srv: no milestone $L"; exit 2; }
    read -r _ COMMIT ADAPTER _ KNOBS <<< "$line"
    if [ "$ADAPTER" = express ]; then
        # M-6: the commit's tree as it is (unpacked from the checked tarball at boot), run with its
        # own start script under node 20.19.3. The CPU sampler follows the node process of
        # ts-node (the server); npm, its parent, only waits.
        W=$O/m6/$COMMIT/textVersion/network
        [ -f "$W/server.ts" ] && [ -x "$O/node/bin/node" ] || { echo "srv: REFUSED: no M-6 tree or node on the box"; exit 1; }
        pgrep -f "bin/[t]s-node server.ts" > /dev/null && { echo "srv: REFUSED: a server is already running"; exit 1; }
        rearm
        rm -rf "$R" "$V/db" "$V/server.pid" "$V/server_cpu.pid"
        mkdir -p "$R" "$V/db"
        chmod 700 "$V/db"
        bash "$O/irq.sh" split "$R/irq_mode.txt" > "$R/irq.txt" || { cat "$R/irq.txt"; exit 1; }
        {
            echo "milestone $L"
            echo "stack $(cat "$O/stack" 2>/dev/null || echo none) region us-east-1"
            echo "commit $COMMIT"
            echo "server textVersion/network: npm run start:server (ts-node server.ts), node $("$O/node/bin/node" -v), ports 3009 (HTTP) and 3001 (ws)"
            sed 's/^/build /' "$O/express_build-$COMMIT.txt"
            echo "host $(uname -srm) $(nproc) vcpu $(curl -s -m 2 -H "X-aws-ec2-metadata-token: $(curl -s -m 2 -X PUT http://169.254.169.254/latest/api/token -H 'X-aws-ec2-metadata-token-ttl-seconds: 60')" http://169.254.169.254/latest/meta-data/instance-type 2>/dev/null || echo unknown)"
            grep -E 'MemTotal|MemAvailable' /proc/meminfo | sed 's/^/mem /'
        } > "$R/env.txt"
        {
            echo "ulimit -n 65536"
            echo "cd $(printf %q "$W")"
            echo "echo \$\$ > $(printf %q "$V/server.pid")"
            printf 'exec env -i PATH=%q HOME=%q npm_config_update_notifier=false npm run start:server > %q 2>&1\n' "$O/node/bin:/usr/bin:/bin" "$V/db" "$R/server.log"
        } > "$V/launch.sh"
        cat /proc/interrupts > "$R/interrupts_before.txt"
        bg "bh-srv-$RUN" "bash $V/launch.sh"
        n=0
        until grep -q "Server is listening" "$R/server.log" 2>/dev/null || [ $n -gt 600 ]; do sleep 0.1; n=$((n+1)); done
        SRV=$(pgrep -f "bin/[t]s-node server.ts" | head -1 || true)
        grep -q "Server is listening" "$R/server.log" && [ -n "$SRV" ] || { echo "srv: the server did not start"; tail -5 "$R/server.log"; kill "$(cat "$V/server.pid")" 2>/dev/null; exit 1; }
        echo "$SRV" > "$V/server_cpu.pid"
        echo "start_s $(awk -v n=$n 'BEGIN { print n / 10 }')" >> "$R/env.txt"
        bg "bh-cpu-$RUN" "$O/bin/bh-cpu $SRV $R/cpu.log"
        echo "srv: $RUN: $L node pid $SRV listening on 3009 and 3001"
        cat "$R/irq.txt"
        exit 0
    fi
    BIN=$O/bin/cbase-$COMMIT
    want=$(awk -v l="$L" '$1 == "NANO_SHA256" && $2 == l { print $3 }' "$O/milestones.txt")
    have=$(sha256sum "$BIN" | cut -d' ' -f1)
    [ -n "$want" ] && [ "$have" = "$want" ] || { echo "srv: REFUSED: $BIN sha256 $have is not milestones.txt's $want"; exit 1; }
    pgrep -x cbase > /dev/null && { echo "srv: REFUSED: a server is already running"; exit 1; }
    rearm
    rm -rf "$R" "$V/db"
    mkdir -p "$R" "$V/db"
    chmod 700 "$V/db"
    bash "$O/irq.sh" split "$R/irq_mode.txt" > "$R/irq.txt" || { cat "$R/irq.txt"; exit 1; }
    envs=(PATH=/usr/bin:/bin HOME="$V/db" CBASE_PUBLIC_URL=http://bench.invalid CBASE_STORE=sqlite CBASE_DB="$V/db/cbase.sqlite"
          "CBASE_LISTEN=0.0.0.0:$PORT" CBASE_RATED_MIN_AGE=0 CBASE_MAX_CONNS=16384 CBASE_LISTEN_BACKLOG=4096
          CBASE_LIMIT_CREATE_USER=1000000 CBASE_LIMIT_BUMP_USER=1000000 CBASE_LIMIT_CHAT_USER=1000000
          CBASE_LIMIT_SIGNUP_ALL=1000000 CBASE_LIMIT_SIGNUP_IP=1000000)
    {
        echo "milestone $L"
        echo "stack $(cat "$O/stack" 2>/dev/null || echo none) region us-east-1"
        echo "commit $COMMIT"
        echo "binary $BIN sha256 $have (equals milestones.txt)"
        echo "host $(uname -srm) $(nproc) vcpu $(curl -s -m 2 -H "X-aws-ec2-metadata-token: $(curl -s -m 2 -X PUT http://169.254.169.254/latest/api/token -H 'X-aws-ec2-metadata-token-ttl-seconds: 60')" http://169.254.169.254/latest/meta-data/instance-type 2>/dev/null || echo unknown)"
        for e in "${envs[@]}"; do case $e in PATH=*|HOME=*) ;; *) echo "env $e" ;; esac; done
    } > "$R/env.txt"
    for kv in $KNOBS; do
        case $kv in deviations=*) continue ;; esac   # a build fact (deviations.sh), not a server setting
        k=${kv%%=*}
        v=${kv#*=}
        if [ "$v" = - ]; then echo "env $k absent (the build has no such knob)" >> "$R/env.txt"
        else envs+=("$k=$v"); echo "env $k=$v$( [ -z "$v" ] && echo ' (empty: auto)')" >> "$R/env.txt"; fi
    done
    secrets=(CBASE_JWT_SECRET="$(openssl rand -hex 32)" CBASE_ADMIN_TOKEN="$(openssl rand -hex 32)")
    if [ -s "$O/origin_secret" ]; then
        secrets+=(CBASE_ORIGIN_SECRET="$(cat "$O/origin_secret")")
        echo "env CBASE_ORIGIN_SECRET (set)" >> "$R/env.txt"
    fi
    # The launcher holds the secrets: mode 0600, removed by itself before the
    # server starts, so no unit file, journal or process list shows them.
    rm -f "$V/server.pid"
    (
        umask 077
        {
            # shellcheck disable=SC2016  # $0 is the launcher's own path, expanded when it runs
            echo 'rm -f "$0"'
            echo "ulimit -n 65536"
            echo "cd $(printf %q "$V/db")"
            echo "echo \$\$ > $(printf %q "$V/server.pid")"
            printf 'exec env -i'
            printf ' %q' "${envs[@]}" "${secrets[@]}" "$BIN" serve
            printf ' > %q 2>&1\n' "$R/server.log"
        } > "$V/launch.sh"
    )
    cat /proc/interrupts > "$R/interrupts_before.txt"
    bg "bh-srv-$RUN" "bash $V/launch.sh"
    n=0
    until [ -s "$V/server.pid" ] || [ $n -gt 50 ]; do sleep 0.1; n=$((n+1)); done
    SRV=$(cat "$V/server.pid")
    n=0
    until grep -q "listening on" "$R/server.log" 2>/dev/null || [ $n -gt 100 ]; do sleep 0.1; n=$((n+1)); done
    grep -q "listening on" "$R/server.log" || { echo "srv: the server did not start"; tail -5 "$R/server.log"; kill "$SRV"; exit 1; }
    bg "bh-cpu-$RUN" "$O/bin/bh-cpu $SRV $R/cpu.log"
    echo "srv: $RUN: $L pid $SRV listening on $PORT"
    cat "$R/irq.txt"
    ;;
stop)
    RUN=${2:?run}
    R=$V/$RUN
    SRV=$(cat "$V/server.pid")
    # M-6: the sampled process is the node server under npm; stop it first, then npm.
    CPUPID=$SRV
    if [ -s "$V/server_cpu.pid" ]; then
        CPUPID=$(cat "$V/server_cpu.pid")
        mem=$(awk '/^(VmHWM|VmRSS):/ { printf "%s %s kB ", $1, $2 }' "/proc/$CPUPID/status" 2>/dev/null || true)
        echo "server_mem ${mem:-unknown (the server had ended)}" >> "$R/env.txt"
        kill "$CPUPID" 2>/dev/null || true
    fi
    kill "$SRV" 2>/dev/null || true
    n=0
    while { kill -0 "$SRV" 2>/dev/null || kill -0 "$CPUPID" 2>/dev/null; } && [ $n -lt 50 ]; do sleep 0.2; n=$((n+1)); done
    kill -9 "$SRV" "$CPUPID" 2>/dev/null || true
    cat /proc/interrupts > "$R/interrupts_after.txt"
    n=0
    while pgrep -f "bh-cpu $CPUPID " > /dev/null && [ $n -lt 20 ]; do sleep 0.2; n=$((n+1)); done   # the sampler ends with the server
    rm -rf "$V/db" "$V/server.pid" "$V/server_cpu.pid"
    xz -9 "$R/cpu.log"
    if [ "$B" != none ]; then aws s3 cp --quiet --recursive "$R" "s3://$B/res/$RUN/srv/" --endpoint-url $E; fi
    echo "srv: $RUN: stopped; $(du -sh "$R" | cut -f1) uploaded"
    ;;
*) echo "usage: srv.sh start LABEL RUN | stop RUN | check"; exit 2 ;;
esac
