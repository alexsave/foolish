#!/bin/bash
# test_box.sh LABEL - runs the box-side scripts (pkg/) in an arm64
# amazonlinux:2023 container, the trip's OS, with no AWS:
#   1. irq.sh split on a fake /proc (2 vCPUs, ena-mgmnt and 2 queues) must give
#      Tx-Rx-0 on 1, Tx-Rx-1 on 0, mgmt on 1, and IRQ_OK
#   2. srv.sh refuses a server whose sha256 is not milestones.txt's
#   3. srv.sh start, load.sh run (sat96, 2 s + 5 s), srv.sh stop: the server
#      plays, the outputs exist, and no secret is in any output file
#   4. with an origin secret the server refuses a request without the header (403)
#
#   BH_WORK=<scratch dir with the builds> scripts/aws/test_box.sh M7
set -euo pipefail
L=${1:?usage: test_box.sh LABEL}
: "${BH_WORK:?set BH_WORK}"
A=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
S=$(cd "$A/.." && pwd)
C=$(awk -v l="$L" '$1 == l { print $2 }' "$S/milestones.txt")
T=$(mktemp -d "$BH_WORK/boxtest.XXXX")
mkdir -p "$T/opt/bin"
cp "$A/pkg/"*.sh "$S/milestones.txt" "$T/opt/"
for t in bh-merge bh-summary bh-cpu; do cp "$BH_WORK/$C/bin/$t-linux-arm64" "$T/opt/bin/$t"; done
if [ "$(awk -v l="$L" '$1 == l { print $3 }' "$S/milestones.txt")" = express ]; then
    # M-6: the node server. The box unpacks node and the tree as up.sh's user data does, then
    # one run (sat96, 2 s + 5 s) direct on 3009/3001; the sampler must follow the node process.
    cp "$BH_WORK/$C/m6-src.tar.xz" "$T/opt/bin/m6-src-$C.tar.xz"
    cp "$BH_WORK/node/node-v20.19.3-linux-arm64.tar.xz" "$T/opt/bin/"
    cp "$BH_WORK/$C/express_build.txt" "$T/opt/express_build-$C.txt"
    cp "$BH_WORK/$C/bin/bh-client-linux-arm64" "$T/opt/bin/bh-client-$C"
    (cd "$T/opt/bin" && shasum -a 256 -- * > SHA256SUMS)
    echo test > "$T/opt/arm"
    docker run --rm --platform linux/arm64 --cpus=2 --memory=420m -e L="$L" -e C="$C" -v "$T/opt":/opt/bh amazonlinux:2023 bash -euc '
        dnf -q -y install procps-ng xz openssl findutils tar > /dev/null 2>&1
        fail() { echo "FAIL: $*"; exit 1; }
        (cd /opt/bh/bin && sha256sum -c --quiet SHA256SUMS) || fail "SHA256SUMS"
        mkdir -p /opt/bh/node /opt/bh/m6/$C
        tar xJf /opt/bh/bin/node-v20.19.3-linux-arm64.tar.xz -C /opt/bh/node --strip-components=1
        tar xJf /opt/bh/bin/m6-src-$C.tar.xz -C /opt/bh/m6/$C
        F=/tmp/fake
        mkdir -p $F
        printf "processor\t: 0\nprocessor\t: 1\n" > $F/cpuinfo
        { echo "           CPU0       CPU1"
          echo " 27:        10          0  ITS-MSI 8388608 Edge      ena-mgmnt@pci:0000:00:05.0"
          echo " 28:       500        100  ITS-MSI 8388609 Edge      ens5-Tx-Rx-0"
          echo " 29:       300        200  ITS-MSI 8388610 Edge      ens5-Tx-Rx-1"; } > $F/interrupts
        for i in 27 28 29; do mkdir -p $F/irq/$i; echo 0-1 > $F/irq/$i/smp_affinity_list; done
        export BH_PROC=$F
        bash /opt/bh/srv.sh check | grep -E "node|m6 tree"
        bash /opt/bh/srv.sh start $L t1 || { cat /var/tmp/bh/t1/server.log; fail "start"; }
        BH_VAR=/var/tmp/bhload BH_WARMUP=2 BH_WINDOW=5 bash /opt/bh/load.sh run $L sat96 t1 direct 127.0.0.1 3009 || true
        bash /opt/bh/srv.sh stop t1
        R=/var/tmp/bh/t1
        Q=/var/tmp/bhload/t1
        for f in env.txt server.log cpu.log.xz irq.txt; do [ -s $R/$f ] || fail "no server $f"; done
        for f in env.txt conf.txt ev.bin.xz gids.txt summary.txt merge.txt; do [ -s $Q/$f ] || fail "no load $f"; done
        [ -d /var/tmp/bhload/hist-t1 ] && fail "the history files are left"
        grep -E "^(server |start_s|server_mem)" $R/env.txt
        grep "^ws " $Q/env.txt
        xz -dc $R/cpu.log.xz | grep -m1 "^T " | sed "s/^/first thread sample: /"
        m=$(sed -n "s/^moves_per_s=//p" $Q/summary.txt)
        awk -v m="$m" "BEGIN { exit !(m > 10) }" || fail "moves_per_s $m"
        echo "moves_per_s $m"
        pgrep -f "bin/[t]s-node server.ts" > /dev/null && fail "the server still runs"
        tail -4 $R/env.txt
        grep -q "had ended" $R/env.txt && { echo "SERVER ENDED:"; grep -v "^Received\|^New client\|^Client disc" $R/server.log | tail -15; }
        echo BOX_TEST_OK
    '
    rm -rf "$T"
    exit 0
fi
cp "$BH_WORK/$C/bin/cbase-serve-linux-arm64" "$T/opt/bin/cbase-$C"
cp "$BH_WORK/$C/bin/bh-client-linux-arm64" "$T/opt/bin/bh-client-$C"
(cd "$T/opt/bin" && shasum -a 256 -- * > SHA256SUMS)
echo test > "$T/opt/arm"
docker run --rm --platform linux/arm64 --cpus=2 -e L="$L" -e C="$C" -v "$T/opt":/opt/bh amazonlinux:2023 bash -euc '
    dnf -q -y install procps-ng xz python3 openssl findutils > /dev/null 2>&1
    fail() { echo "FAIL: $*"; exit 1; }
    echo "== 1 irq.sh on a fake /proc"
    F=/tmp/fake
    mkdir -p $F
    printf "processor\t: 0\nprocessor\t: 1\n" > $F/cpuinfo
    { echo "           CPU0       CPU1"
      echo " 27:        10          0  ITS-MSI 8388608 Edge      ena-mgmnt@pci:0000:00:05.0"
      echo " 28:       500        100  ITS-MSI 8388609 Edge      ens5-Tx-Rx-0"
      echo " 29:       300        200  ITS-MSI 8388610 Edge      ens5-Tx-Rx-1"; } > $F/interrupts
    for i in 27 28 29; do mkdir -p $F/irq/$i; echo 0-1 > $F/irq/$i/smp_affinity_list; done
    out=$(BH_PROC=$F bash /opt/bh/irq.sh split /tmp/irq_line.txt) || fail "irq.sh split: $out"
    echo "$out"
    [ "$(cat $F/irq/28/smp_affinity_list)" = 1 ] || fail "Tx-Rx-0 is not on vCPU 1"
    [ "$(cat $F/irq/29/smp_affinity_list)" = 0 ] || fail "Tx-Rx-1 is not on vCPU 0"
    [ "$(cat $F/irq/27/smp_affinity_list)" = 1 ] || fail "ena-mgmnt is not on vCPU 1"
    echo 0 > $F/irq/28/effective_affinity_list
    out=$(BH_PROC=$F bash /opt/bh/irq.sh split) && fail "split passed with an effective affinity that differs" || echo "split refuses a differing effective affinity: ok"
    rm $F/irq/28/effective_affinity_list
    export BH_PROC=$F

    echo "== 2 sha256 refusal"
    cp /opt/bh/bin/cbase-$C /tmp/keep
    printf x >> /opt/bh/bin/cbase-$C
    out=$(bash /opt/bh/srv.sh start $L t0 2>&1) && fail "srv.sh started a changed binary" || true
    echo "$out" | grep -q REFUSED || fail "no REFUSED line: $out"
    cp /tmp/keep /opt/bh/bin/cbase-$C
    echo "refused a changed binary: ok"

    echo "== 3 one run"
    bash /opt/bh/srv.sh start $L t1
    # The load side keeps its own directory, as on its own box.
    BH_VAR=/var/tmp/bhload BH_WARMUP=2 BH_WINDOW=5 bash /opt/bh/load.sh run $L sat96 t1 direct 127.0.0.1 8080
    bash /opt/bh/srv.sh stop t1
    R=/var/tmp/bh/t1
    Q=/var/tmp/bhload/t1
    echo "server side: $(ls $R | tr "\n" " ")"
    echo "load side: $(ls $Q | tr "\n" " ")"
    for f in env.txt server.log cpu.log.xz irq.txt; do [ -s $R/$f ] || fail "no server $f"; done
    # Docker Desktop shows an empty /proc/interrupts: the files must exist; on the nano irq.sh split refuses an empty one.
    for f in interrupts_before.txt interrupts_after.txt; do [ -e $R/$f ] || fail "no server $f"; done
    for f in env.txt conf.txt ev.bin.xz gids.txt summary.txt merge.txt; do [ -s $Q/$f ] || fail "no load $f"; done
    if ls $Q | grep -qE "^(ev|gid)\.[0-9]"; then fail "per-seat files left"; fi
    xz -dc $R/cpu.log.xz | grep -c "^T " | sed "s/^/cpu.log thread samples: /"
    xz -dc $Q/ev.bin.xz > /tmp/ev.bin
    xz -dc $R/cpu.log.xz > /tmp/cpu.log
    grep -c "^W " /tmp/cpu.log | sed "s/^/schedstat samples: /"
    /opt/bh/bin/bh-summary /tmp/ev.bin --conf $Q/conf.txt --warmup 2 --window 5 --cpu-linux /tmp/cpu.log | grep -E "^(moves_per_s|server_cpu_us_per_move|thread_.*_runq_wait_ms)=" | head -4
    m=$(sed -n "s/^moves_per_s=//p" $Q/summary.txt)
    awk -v m="$m" "BEGIN { exit !(m > 100) }" || fail "moves_per_s $m"
    echo "moves_per_s $m"
    if grep -q "CBASE_JWT_SECRET\|CBASE_ADMIN_TOKEN" $R/env.txt; then fail "a secret name in env.txt"; fi
    [ -e /var/tmp/bh/launch.sh ] && fail "the launcher with the secrets is still on disk"
    if pgrep -f "serve$" > /dev/null; then fail "the server still runs"; fi

    echo "== 4 origin secret"
    (umask 077 && openssl rand -hex 32 > /opt/bh/origin_secret)
    bash /opt/bh/srv.sh start $L t2 > /dev/null
    code=$(python3 -c "import urllib.request,urllib.error
try: print(urllib.request.urlopen(\"http://127.0.0.1:8080/v1/bots\").status)
except urllib.error.HTTPError as e: print(e.code)")
    bash /opt/bh/srv.sh stop t2 > /dev/null
    [ "$code" = 403 ] || fail "a request without the header got $code, not 403"
    grep -q "CBASE_ORIGIN_SECRET (set)" /var/tmp/bh/t2/env.txt || fail "env.txt does not say the origin secret is set"
    if grep -rqF "$(cat /opt/bh/origin_secret)" /var/tmp/bh; then fail "the origin secret is in an output file"; fi
    rm -f /opt/bh/origin_secret
    echo "without the header: 403, and the secret is in no output file: ok"
    echo BOX_TEST_OK
'
rm -rf "$T"
