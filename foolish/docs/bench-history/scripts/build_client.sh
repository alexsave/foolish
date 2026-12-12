#!/bin/bash
# build_client.sh COMMIT - builds one milestone's server for this machine and
# the bench-history client linked against that milestone's own kernel client.
#
#   BH_WORK=<scratch dir> scripts/build_client.sh cef6bcb3b
#
# Writes $BH_WORK/<COMMIT>/:
#   src/              the commit's c_base, foolish/c, foolish/server and shared (git archive)
#   bin/cbase         the server for this machine (c_base's own make build/cbase)
#   bin/bh-client     bh_core.c + ad_ws.c + bh_net.c + the commit's own objects
#   build_info.txt    the commit, the era, the compiler, the libraries, the source check
#
# The server and the kernel client are the commit's files as they are: the
# script checks the sha256 of every kernel file against
# `git show COMMIT:path` and stops on a difference. If the server does not
# build, the script stops and prints the error: it never patches the server.
# The Linux binary the nano runs comes from build_server_docker.sh.
set -euo pipefail
C=${1:?usage: build_client.sh COMMIT}
: "${BH_WORK:?set BH_WORK to a scratch directory}"
H=$(cd "$(dirname "${BASH_SOURCE[0]}")/../harness" && pwd)
REPO=$(git -C "$H" rev-parse --show-toplevel)
FULL=$(git -C "$REPO" rev-parse "$C^{commit}")
O=$BH_WORK/$C
mkdir -p "$O/bin" "$O/obj"

# No stray randomness in the harness: every draw goes through bh_rand.h (BH_SEED).
# tc_ws_send draws its mask from cb_random_bytes, so the harness masks its own frames.
banned='\b(rand|random|srand|srandom|drand48|arc4random[a-z_]*|cb_random_bytes|tc_ws_send|getrandom|getentropy)[[:space:]]*\(|time[[:space:]]*\([[:space:]]*(NULL|0)[[:space:]]*\)'
if grep -nE "$banned" "$H"/*.c "$H"/*.h; then
    echo "build_client: a stray random draw or time seed in the harness (above): route it through bh_rand.h"
    exit 1
fi

# Every error kind the harness reports has a row in bh_ev.h (the client stops on an unknown one).
while IFS= read -r k; do
    grep -qE "X\($k\)" "$H/bh_ev.h" || { echo "build_client: error kind $k is not in bh_ev.h's BH_ERR_KINDS"; exit 1; }
done < <(grep -ohE 'bh_note_err\([^,]+, *"[a-z_0-9]+"' "$H"/*.c | sed -E 's/.*"([a-z_0-9]+)"/\1/' | sort -u)

if [ ! -f "$O/src/.complete" ]; then
    rm -rf "$O/src"
    mkdir -p "$O/src"
    git -C "$REPO" archive "$FULL" c_base foolish/c foolish/server shared | tar x -C "$O/src"
    touch "$O/src/.complete"
fi
CB=$O/src/c_base
JOBS=${BH_JOBS:-6}

# The source check: every kernel file is the commit's, byte for byte.
sha() { if command -v sha256sum >/dev/null 2>&1; then sha256sum | cut -d' ' -f1; else shasum -a 256 | cut -d' ' -f1; fi; }
checked=0
while IFS= read -r p; do
    want=$(git -C "$REPO" show "$FULL:$p" | sha)
    got=$(sha < "$O/src/$p")
    [ "$want" = "$got" ] || { echo "build_client: $p differs from $C ($got, want $want)"; exit 1; }
    checked=$((checked + 1))
done < <(git -C "$REPO" ls-tree -r --name-only "$FULL" -- foolish/c/src shared/c | grep -E '\.(c|h)$')
echo "build_client: $checked source files equal $C"

echo "build_client: server $C"
if ! make -C "$CB" -s -j"$JOBS" build/cbase > "$O/server_build.log" 2>&1; then
    echo "build_client: the server of $C does not build. The first errors:"
    grep -m 20 -E "error|Error" "$O/server_build.log" || tail -20 "$O/server_build.log"
    exit 1
fi
cp "$CB/build/cbase" "$O/bin/cbase"

# The flags of the commit's own make, so the client compiles as its server does.
vars=$(make -C "$CB" -s --no-print-directory -f Makefile -f /dev/stdin bh_vars <<'EOF'
bh_vars: ; @printf 'CBF=%s\nLD=%s\n' '$(CB_CFLAGS)' '$(LDLIBS)'
EOF
)
CBF=$(printf '%s\n' "$vars" | sed -n 's/^CBF=//p')
LD=$(printf '%s\n' "$vars" | sed -n 's/^LD=//p')
read -r -a CBF_A <<< "$CBF"
read -r -a LD_A <<< "$LD"

DELTA=0
grep -q "client_delta_attach" "$O/src/foolish/c/src/client_table.h" && DELTA=1
echo "build_client: client $C (BH_DELTA=$DELTA)"

# The harness's own files: c_base's flags, -Werror included.
objs=()
(cd "$CB" && cc "${CBF_A[@]}" -I"$H" -DBH_DELTA=$DELTA -c "$H/bh_core.c" -o "$O/obj/bh_core.o")
(cd "$CB" && cc "${CBF_A[@]}" -I"$H" -DBH_DELTA=$DELTA -c "$H/ad_ws.c" -o "$O/obj/ad_ws.o")
(cd "$CB" && cc "${CBF_A[@]}" -I"$H" -c "$H/bh_net.c" -o "$O/obj/bh_net.o")
objs+=("$O/obj/bh_core.o" "$O/obj/ad_ws.o" "$O/obj/bh_net.o")

# The commit's own objects, as its make built them for its server.
lib_objs=()
while IFS= read -r x; do lib_objs+=("$x"); done < <(cd "$CB" && find build/obj/cbase build/obj/kernel -name "*.o" ! -name "main_*.o" ! -path "*/test/*" ! -path "*/tools/*" ! -path "*/bench/*" ! -path "*/migrate/*" | sort)
(cd "$CB" && cc "${CBF_A[@]}" "${objs[@]}" "${lib_objs[@]}" -o "$O/bin/bh-client" "${LD_A[@]}")

# The run tools (the same source for every era): merge, summary, CPU sampler.
for t in bh_merge bh_summary bh_cpu; do
    cc -std=c11 -D_DEFAULT_SOURCE -D_DARWIN_C_SOURCE -O2 -Wall -Wextra -Werror -o "$O/bin/${t/_/-}" "$H/$t.c"
done

{
    echo "commit $FULL"
    echo "harness_commit $(git -C "$REPO" rev-parse HEAD)$(git -C "$REPO" status --porcelain -- "$H" | grep -q . && echo -dirty)"
    echo "era $( [ $DELTA = 1 ] && echo ws-netwire-delta || echo ws-netwire) BH_DELTA=$DELTA"
    echo "seat_model process"
    echo "source_files_equal_commit $checked"
    echo "host $(uname -sm)"
    echo "cc $(cc --version | head -1)"
    if [ "$(uname)" = Darwin ]; then
        echo "openssl $(brew list --versions openssl@3 2>/dev/null)"
        echo "sqlite $(brew list --versions sqlite 2>/dev/null)"
    fi
    echo "sha256 bin/cbase $(sha < "$O/bin/cbase")"
} > "$O/build_info.txt"
cat "$O/build_info.txt"
