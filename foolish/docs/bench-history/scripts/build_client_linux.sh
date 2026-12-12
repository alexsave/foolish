#!/bin/bash
# build_client_linux.sh COMMIT - builds bh-client for a Linux arm64 load box:
# static on musl, in the image the commit's own build_bootstrap.sh pins, from
# the archive build_client.sh made and checked (run that first).
#
#   BH_WORK=<scratch dir> scripts/build_client_linux.sh b347e977e
#
# Writes $BH_WORK/<COMMIT>/bin/bh-client-linux-arm64 and client_linux.txt (its
# sha256 and the image).
set -euo pipefail
C=${1:?usage: build_client_linux.sh COMMIT}
: "${BH_WORK:?set BH_WORK to a scratch directory}"
H=$(cd "$(dirname "${BASH_SOURCE[0]}")/../harness" && pwd)
REPO=$(git -C "$H" rev-parse --show-toplevel)
O=$BH_WORK/$C
grep -q "^source_files_equal_commit [1-9]" "$O/build_info.txt" 2>/dev/null || { echo "build_client_linux: run build_client.sh $C first (no checked archive)"; exit 1; }
docker info > /dev/null 2>&1 || { echo "build_client_linux: Docker is not running"; exit 1; }
IMAGE=$(sed -n 's/^IMAGE="\(.*\)"$/\1/p' "$O/src/c_base/providers/aws/ops/build_bootstrap.sh")
DELTA=0
grep -q "client_delta_attach" "$O/src/foolish/c/src/client_table.h" && DELTA=1
mkdir -p "$O/bin"
docker run --rm --platform linux/arm64 --cpus=2 -e DELTA=$DELTA -v "$O/src":/src:ro -v "$H":/bh/foolish/docs/bench-history/harness:ro -v "$REPO/shared/c/rng.h":/bh/shared/c/rng.h:ro -v "$O/bin":/out "$IMAGE" sh -euc '
    apk upgrade --no-cache >/dev/null
    apk add --no-cache build-base openssl-dev openssl-libs-static sqlite-dev sqlite-static linux-headers >/dev/null
    mkdir -p /w
    cd /src
    tar cf - --exclude=./c_base/build --exclude=./c_base/dist --exclude=./foolish/c/build ./c_base ./foolish/c ./foolish/server ./shared | tar xf - -C /w
    cd /w/c_base
    make -s -j2 STATIC=1 build/cbase > /dev/null
    CBF=$(make -s --no-print-directory -f Makefile -f /dev/stdin bh_vars <<EOF
bh_vars: ; @printf "%s" "\$(CB_CFLAGS)"
EOF
)
    # The harness at its repo path, so bh_rand.h finds the harness copy of rng.h four levels up.
    HH=/bh/foolish/docs/bench-history/harness
    for f in bh_core ad_ws bh_net; do cc $CBF -I$HH -DBH_DELTA=$DELTA -c $HH/$f.c -o /tmp/$f.o; done
    objs=$(find build/obj/cbase build/obj/kernel -name "*.o" ! -name "main_*.o" ! -path "*/test/*" ! -path "*/tools/*" ! -path "*/bench/*" ! -path "*/migrate/*" | sort)
    cc -static $CBF /tmp/bh_core.o /tmp/ad_ws.o /tmp/bh_net.o $objs -o /out/bh-client-linux-arm64 -lsqlite3 -lssl -lcrypto -lpthread -lm
    strip /out/bh-client-linux-arm64
    for t in bh_merge bh_summary bh_cpu; do
        cc -static -std=c11 -D_DEFAULT_SOURCE -O2 -Wall -Wextra -Werror -o /out/$(echo $t | tr _ -)-linux-arm64 $HH/$t.c
        strip /out/$(echo $t | tr _ -)-linux-arm64
    done
'
sum=$(shasum -a 256 "$O/bin/bh-client-linux-arm64" | cut -d' ' -f1)
{
    printf 'commit %s\nimage %s\nBH_DELTA %s\nsha256 bh-client-linux-arm64 %s\n' "$C" "$IMAGE" "$DELTA" "$sum"
    for t in bh-merge bh-summary bh-cpu; do echo "sha256 $t-linux-arm64 $(shasum -a 256 "$O/bin/$t-linux-arm64" | cut -d' ' -f1)"; done
} > "$O/client_linux.txt"
cat "$O/client_linux.txt"
