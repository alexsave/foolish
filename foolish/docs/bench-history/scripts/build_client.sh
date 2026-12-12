#!/bin/bash
# build_client.sh COMMIT - builds one milestone's server and the bench-history
# client linked against that milestone's own kernel client, for this machine.
#
#   BH_WORK=<scratch dir> scripts/build_client.sh cef6bcb3b
#
# Writes $BH_WORK/<COMMIT>/:
#   src/              the commit's c_base, foolish/c, foolish/server and shared (git archive)
#   bin/cbase         the server (c_base's own make build/cbase)
#   bin/bh-client     bh_core.c + ad_ws.c + the commit's kernel client and core/test/lib_client.c
#   build_info.txt    the commit, the era, the compiler, the libraries, the files made _Thread_local
#
# The server is built from the commit's tree as it is. If it does not build,
# this script stops and prints the error: it never patches the server.
# The client is the harness's code (this commit's foolish/docs/bench-history/harness)
# over the milestone's kernel client. The kernel files a client reaches that keep
# mutable statics (TLS_FILES) are compiled from copies where tls_statics.py made
# each such static _Thread_local (one seat a thread); every other kernel object
# is the milestone's own. BH_TSAN=1 also builds bin/bh-client-tsan: every kernel
# file, lib_client and the harness under ThreadSanitizer, to prove no seat
# shares state with another.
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
if [ ! -f "$O/src/.complete" ]; then
    rm -rf "$O/src"
    mkdir -p "$O/src"
    git -C "$REPO" archive "$FULL" c_base foolish/c foolish/server shared | tar x -C "$O/src"
    touch "$O/src/.complete"
fi
CB=$O/src/c_base
JOBS=${BH_JOBS:-6}

echo "build_client: server $C"
if ! make -C "$CB" -s -j"$JOBS" build/cbase > "$O/server_build.log" 2>&1; then
    echo "build_client: the server of $C does not build. The first errors:"
    grep -m 20 -E "error|Error" "$O/server_build.log" || tail -20 "$O/server_build.log"
    exit 1
fi
cp "$CB/build/cbase" "$O/bin/cbase"

# The flags of the commit's own make, so the client compiles as its server does.
vars=$(make -C "$CB" -s --no-print-directory -f Makefile -f /dev/stdin bh_vars <<'EOF'
bh_vars: ; @printf 'KC=%s\nCBF=%s\nLD=%s\n' '$(KERNEL_CFLAGS)' '$(CB_CFLAGS)' '$(LDLIBS)'
EOF
)
KC=$(printf '%s\n' "$vars" | sed -n 's/^KC=//p')
CBF=$(printf '%s\n' "$vars" | sed -n 's/^CBF=//p')
LD=$(printf '%s\n' "$vars" | sed -n 's/^LD=//p')
read -r -a KC_A <<< "$KC"
read -r -a CBF_A <<< "$CBF"
read -r -a LD_A <<< "$LD"

DELTA=0
grep -q "client_delta_attach" "$O/src/foolish/c/src/client_table.h" && DELTA=1
echo "build_client: client $C (BH_DELTA=$DELTA)"

TLS_FILES="netclient client_table msg_wire legal anim_plan replay_steps"
: > "$O/tls.log"
mkdir -p "$O/tls"
objs=()
for f in $TLS_FILES; do
    python3 "$H/tls_statics.py" "$O/src/foolish/c/src/$f.c" "$O/tls/$f.c" >> "$O/tls.log"
    (cd "$CB" && cc "${KC_A[@]}" -c "$O/tls/$f.c" -o "$O/obj/tls_$f.o")
    objs+=("$O/obj/tls_$f.o")
done
if grep -q "^UNSURE" "$O/tls.log"; then echo "build_client: tls_statics is unsure of a line (see $O/tls.log)"; exit 1; fi

# The harness's own files: c_base's flags, -Werror included, the harness directory first.
(cd "$CB" && cc "${CBF_A[@]}" -I"$H" -DBH_DELTA=$DELTA -c "$H/bh_core.c" -o "$O/obj/bh_core.o")
(cd "$CB" && cc "${CBF_A[@]}" -I"$H" -DBH_DELTA=$DELTA -c "$H/ad_ws.c" -o "$O/obj/ad_ws.o")
(cd "$CB" && cc "${CBF_A[@]}" -c core/test/lib_client.c -o "$O/obj/lib_client.o")
objs+=("$O/obj/bh_core.o" "$O/obj/ad_ws.o" "$O/obj/lib_client.o")

skip=""
for f in $TLS_FILES; do skip="$skip ! -name $f.o"; done
cb_objs=()
while IFS= read -r x; do cb_objs+=("$x"); done < <(cd "$CB" && find build/obj/cbase -name "*.o" ! -name "main_*.o" ! -path "*/test/*" ! -path "*/tools/*" ! -path "*/bench/*" ! -path "*/migrate/*" | sort)
k_objs=()
# shellcheck disable=SC2086
while IFS= read -r x; do k_objs+=("$x"); done < <(cd "$CB" && find build/obj/kernel -name "*.o" $skip | sort)
(cd "$CB" && cc "${CBF_A[@]}" "${objs[@]}" "${cb_objs[@]}" "${k_objs[@]}" -o "$O/bin/bh-client" "${LD_A[@]}")

if [ "${BH_TSAN:-0}" = 1 ]; then
    echo "build_client: client $C under ThreadSanitizer"
    T=$O/obj/tsan
    mkdir -p "$T"
    tobjs=()
    for f in $(make -C "$O/src/foolish/c" -s --no-print-directory print-kernel); do
        b=$(basename "$f" .c)
        src=$O/src/foolish/c/$f
        case " $TLS_FILES " in *" $b "*) src=$O/tls/$b.c ;; esac
        (cd "$CB" && cc "${KC_A[@]}" -fsanitize=thread -O1 -c "$src" -o "$T/k_$b.o")
        tobjs+=("$T/k_$b.o")
    done
    for f in "$H/bh_core.c" "$H/ad_ws.c"; do
        b=$(basename "$f" .c)
        (cd "$CB" && cc "${CBF_A[@]}" -fsanitize=thread -O1 -I"$H" -DBH_DELTA=$DELTA -c "$f" -o "$T/$b.o")
        tobjs+=("$T/$b.o")
    done
    (cd "$CB" && cc "${CBF_A[@]}" -fsanitize=thread -O1 -c core/test/lib_client.c -o "$T/lib_client.o")
    tobjs+=("$T/lib_client.o")
    (cd "$CB" && cc "${CBF_A[@]}" -fsanitize=thread "${tobjs[@]}" "${cb_objs[@]}" -o "$O/bin/bh-client-tsan" "${LD_A[@]}")
fi

{
    echo "commit $FULL"
    echo "harness_commit $(git -C "$REPO" rev-parse HEAD)$(git -C "$REPO" diff --quiet -- "$H" || echo -dirty)"
    echo "era $( [ $DELTA = 1 ] && echo ws-netwire-delta || echo ws-netwire) BH_DELTA=$DELTA"
    echo "host $(uname -sm)"
    echo "cc $(cc --version | head -1)"
    if [ "$(uname)" = Darwin ]; then
        echo "openssl $(brew list --versions openssl@3 2>/dev/null)"
        echo "sqlite $(brew list --versions sqlite 2>/dev/null)"
    else
        apk info -v 2>/dev/null | sort | sed 's/^/apk /' || true
    fi
    echo "tls_files $TLS_FILES"
    grep "^tls_statics" "$O/tls.log"
} > "$O/build_info.txt"
cat "$O/build_info.txt"
ls -l "$O/bin"
