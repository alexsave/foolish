#!/bin/bash
# build_client_express.sh COMMIT - builds the bench-history client for the Express era (M-6):
# bh_core.c + ad_express.c + bh_net.c, and the run tools. The adapter speaks to a server over
# the network only, so it links nothing of the commit; it is built with this tree's c_base
# flags (-Werror included) and OpenSSL.
#
#   BH_WORK=<scratch dir> scripts/build_client_express.sh e4245f12e
#
# Writes $BH_WORK/<COMMIT>/bin/{bh-client,bh-merge,bh-summary,bh-cpu} and build_info.txt.
set -euo pipefail
C=${1:?usage: build_client_express.sh COMMIT}
: "${BH_WORK:?set BH_WORK to a scratch directory}"
D=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
H=$(cd "$D/../harness" && pwd)
REPO=$(git -C "$H" rev-parse --show-toplevel)
FULL=$(git -C "$REPO" rev-parse "$C^{commit}")
O=$BH_WORK/$C
mkdir -p "$O/bin" "$O/obj"
"$D/harness_gates.sh" "$H"

CB=$REPO/c_base
vars=$(make -C "$CB" -s --no-print-directory -f Makefile -f /dev/stdin bh_vars <<'MK'
bh_vars: ; @printf 'CBF=%s\nLD=%s\n' '$(CB_CFLAGS)' '$(LDLIBS)'
MK
)
read -r -a CBF_A <<< "$(printf '%s\n' "$vars" | sed -n 's/^CBF=//p')"
read -r -a LD_A <<< "$(printf '%s\n' "$vars" | sed -n 's/^LD=//p')"
objs=()
for f in bh_core ad_express bh_net; do
    (cd "$CB" && cc "${CBF_A[@]}" -I"$H" -c "$H/$f.c" -o "$O/obj/$f.o")
    objs+=("$O/obj/$f.o")
done
(cd "$CB" && cc "${CBF_A[@]}" "${objs[@]}" -o "$O/bin/bh-client" "${LD_A[@]}")
for t in bh_merge bh_summary bh_cpu; do
    cc -std=c11 -D_DEFAULT_SOURCE -D_DARWIN_C_SOURCE -O2 -Wall -Wextra -Werror -o "$O/bin/${t/_/-}" "$H/$t.c"
done
# The Linux arm64 client and tools for the AWS load boxes: static on musl, in the image this
# tree's build_bootstrap.sh pins, with the same flags (-Werror) and OpenSSL.
IMAGE=$(sed -n 's/^IMAGE="\(.*\)"$/\1/p' "$CB/providers/aws/ops/build_bootstrap.sh")
if docker info > /dev/null 2>&1; then
    docker run --rm --platform linux/arm64 --cpus=2 -v "$H":/bh/foolish/docs/bench-history/harness:ro -v "$REPO/shared/c/rng.h":/bh/shared/c/rng.h:ro -v "$O/bin":/out "$IMAGE" sh -euc '
        apk upgrade --no-cache > /dev/null
        apk add --no-cache build-base openssl-dev openssl-libs-static linux-headers > /dev/null
        HH=/bh/foolish/docs/bench-history/harness
        F="-std=gnu11 -D_GNU_SOURCE -O2 -g -Wall -Wextra -Werror -Wno-unused-parameter -Wshadow -Wvla -pthread"
        for f in bh_core ad_express bh_net; do cc $F -I$HH -c $HH/$f.c -o /tmp/$f.o; done
        cc -static $F /tmp/bh_core.o /tmp/ad_express.o /tmp/bh_net.o -o /out/bh-client-linux-arm64 -lssl -lcrypto -lpthread -lm
        strip /out/bh-client-linux-arm64
        for t in bh_merge bh_summary bh_cpu; do
            cc -static -std=c11 -D_DEFAULT_SOURCE -O2 -Wall -Wextra -Werror -o /out/$(echo $t | tr _ -)-linux-arm64 $HH/$t.c
            strip /out/$(echo $t | tr _ -)-linux-arm64
        done
    '
    {
        echo "image $IMAGE"
        for t in bh-client bh-merge bh-summary bh-cpu; do echo "sha256 $t-linux-arm64 $(shasum -a 256 "$O/bin/$t-linux-arm64" | cut -d' ' -f1)"; done
    } > "$O/client_linux.txt"
    cat "$O/client_linux.txt"
else
    echo "build_client_express: Docker is not running: no Linux client"
fi
{
    echo "commit $FULL"
    echo "harness_commit $(git -C "$REPO" rev-parse HEAD)$(git -C "$REPO" status --porcelain -- "$H" | grep -q . && echo -dirty)"
    echo "era express-http-ws-json"
    echo "seat_model process"
    echo "host $(uname -sm)"
    echo "cc $(cc --version | head -1)"
} > "$O/build_info.txt"
cat "$O/build_info.txt"
