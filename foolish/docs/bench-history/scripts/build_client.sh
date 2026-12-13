#!/bin/bash
# build_client.sh COMMIT [ADAPTER] - builds one milestone's server for this
# machine and the bench-history client linked against that milestone's own
# kernel client. ADAPTER (milestones.txt's column, default ws) picks the
# harness file: ws ad_ws.c (#391 on), mqtt ad_mqtt.c (M3), phoenix
# ad_phoenix.c (M2), sbphoenix ad_phoenix.c -DBH_SB_HOSTED (M1).
#
#   BH_WORK=<scratch dir> scripts/build_client.sh cef6bcb3b
#   BH_WORK=<scratch dir> scripts/build_client.sh 63d24ea39 mqtt
#
# Writes $BH_WORK/<COMMIT>/:
#   src/              the commit's c_base, foolish/c, foolish/server and shared (git archive)
#   bin/cbase         the server for this machine (c_base's own make build/cbase)
#   bin/bh-client     bh_core.c + the adapter + bh_net.c + the commit's own objects
#   build_info.txt    the commit, the era, the compiler, the libraries, the source check
#
# The server and the kernel client are the commit's files as they are: the
# script checks the sha256 of every kernel file against
# `git show COMMIT:path` and stops on a difference. If the server does not
# build, the script stops and prints the error. The one change to a tree is a
# deviation that milestones.txt names for the commit (deviations.sh): its
# patch is applied after the archive and recorded in build_info.txt.
# The Linux binary the nano runs comes from build_server_docker.sh.
set -euo pipefail
C=${1:?usage: build_client.sh COMMIT [ADAPTER]}
AD=${2:-ws}
case $AD in ws|mqtt|phoenix|sbphoenix) ;; *) echo "build_client: adapter $AD is not one of ws, mqtt, phoenix, sbphoenix"; exit 2 ;; esac
# sbphoenix: ad_phoenix.c built with -DBH_SB_HOSTED (M1 on a Supabase stack: the browser's preflight and headers).
SRC=$AD
ADEF=()
if [ "$AD" = sbphoenix ]; then SRC=phoenix; ADEF=(-DBH_SB_HOSTED=1); fi
: "${BH_WORK:?set BH_WORK to a scratch directory}"
H=$(cd "$(dirname "${BASH_SOURCE[0]}")/../harness" && pwd)
REPO=$(git -C "$H" rev-parse --show-toplevel)
FULL=$(git -C "$REPO" rev-parse "$C^{commit}")
O=$BH_WORK/$C
mkdir -p "$O/bin" "$O/obj"

# The harness gates: no stray randomness (bh_rand.h only), every error kind has a row in bh_ev.h.
"$(dirname "${BASH_SOURCE[0]}")/harness_gates.sh" "$H"

# shellcheck source=deviations.sh
. "$(dirname "${BASH_SOURCE[0]}")/deviations.sh"
DEV=$(bh_deviations "$C")
# A tree made with other deviations (or none) is made again.
if [ ! -f "$O/src/.complete" ] || [ "$(awk '{ print $1 }' "$O/src/.deviations" 2>/dev/null | paste -sd, -)" != "$DEV" ]; then
    rm -rf "$O/src"
    mkdir -p "$O/src"
    git -C "$REPO" archive "$FULL" c_base foolish/c foolish/server shared | tar x -C "$O/src"
    bh_apply_deviations "$C" "$O/src"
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
case $AD in
ws) ERA=$( [ $DELTA = 1 ] && echo ws-netwire-delta || echo ws-netwire) ;;
mqtt) ERA=mqtt-netwire ;;
phoenix) ERA=phoenix-supabase ;;
sbphoenix) ERA=phoenix-supabase-hosted ;;
esac
echo "build_client: client $C (adapter $AD, BH_DELTA=$DELTA)"

# The harness's own files: c_base's flags, -Werror included.
objs=()
(cd "$CB" && cc "${CBF_A[@]}" -I"$H" -DBH_DELTA=$DELTA -c "$H/bh_core.c" -o "$O/obj/bh_core.o")
(cd "$CB" && cc "${CBF_A[@]}" -I"$H" -DBH_DELTA=$DELTA ${ADEF[@]+"${ADEF[@]}"} -c "$H/ad_$SRC.c" -o "$O/obj/ad_$AD.o")
(cd "$CB" && cc "${CBF_A[@]}" -I"$H" -c "$H/bh_net.c" -o "$O/obj/bh_net.o")
objs+=("$O/obj/bh_core.o" "$O/obj/ad_$AD.o" "$O/obj/bh_net.o")

# The commit's own objects, as its make built them for its server.
lib_objs=()
while IFS= read -r x; do lib_objs+=("$x"); done < <(cd "$CB" && find build/obj/cbase build/obj/kernel -name "*.o" ! -name "main_*.o" ! -path "*/test/*" ! -path "*/tools/*" ! -path "*/bench/*" ! -path "*/migrate/*" | sort)
(cd "$CB" && cc "${CBF_A[@]}" "${objs[@]}" "${lib_objs[@]}" -o "$O/bin/bh-client" "${LD_A[@]}")
# bh-cold: N first requests at once (the Lambda eras' cold starts); bh_net.c and OpenSSL only.
(cd "$CB" && cc "${CBF_A[@]}" -I"$H" "$H/bh_cold.c" "$H/bh_net.c" -o "$O/bin/bh-cold" "${LD_A[@]}")

# The run tools (the same source for every era): merge, summary, CPU sampler.
for t in bh_merge bh_summary bh_cpu; do
    cc -std=c11 -D_DEFAULT_SOURCE -D_DARWIN_C_SOURCE -O2 -Wall -Wextra -Werror -o "$O/bin/${t/_/-}" "$H/$t.c"
done

{
    echo "commit $FULL"
    echo "harness_commit $(git -C "$REPO" rev-parse HEAD)$(git -C "$REPO" status --porcelain -- "$H" | grep -q . && echo -dirty)"
    echo "era $ERA BH_DELTA=$DELTA"
    echo "seat_model process"
    echo "source_files_equal_commit $checked"
    if [ -s "$O/src/.deviations" ]; then sed 's/^/deviation /' "$O/src/.deviations"; else echo "deviation none"; fi
    echo "host $(uname -sm)"
    echo "cc $(cc --version | head -1)"
    if [ "$(uname)" = Darwin ]; then
        echo "openssl $(brew list --versions openssl@3 2>/dev/null)"
        echo "sqlite $(brew list --versions sqlite 2>/dev/null)"
    fi
    echo "sha256 bin/cbase $(sha < "$O/bin/cbase")"
} > "$O/build_info.txt"
cat "$O/build_info.txt"
