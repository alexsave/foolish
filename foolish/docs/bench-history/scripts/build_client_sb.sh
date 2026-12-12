#!/bin/bash
# build_client_sb.sh COMMIT ADAPTER - builds the bench-history client of a
# Supabase-era milestone before M1, whose tree has no c_base. ADAPTER picks the
# harness file ad_<ADAPTER>.c and the kernel the client links:
#   sbm0    the kernel at c/ (M0: the foolish repository before the monorepo)
#   sbjson  no kernel (M-5 to M-2: the rules ran in TypeScript; the web held JSON).
#           The adapter is built with -DBH_COMMIT=<COMMIT> (its SBJ_ROWS row).
#   sbpack  the kernel at cnitro/ (M-1: the packed wire; rules.wasm and guards.wasm
#           were built from it). cnitro/wasm/wire.h comes too (awire.c reads it).
#
#   BH_WORK=<scratch dir> scripts/build_client_sb.sh 2a2ec5974 sbm0
#   BH_WORK=<scratch dir> scripts/build_client_sb.sh 956918be2 sbjson
#
# The kernel is the commit's own: `git archive COMMIT <kernel dir>`, the sha256 of
# every .c and .h file under it checked against `git show COMMIT:path`, and the commit's own make
# builds its CORE_OBJ (the engine, legal moves, views, wires and client table)
# with its own CFLAGS. The harness files are built with this tree's c_base
# flags (-Werror included) and linked with those objects and the commit's
# LDFLAGS. The server is the Supabase stack (sb_stack.sh), not built here.
#
# Writes $BH_WORK/<COMMIT>/bin/{bh-client,bh-merge,bh-summary,bh-cpu} and build_info.txt.
set -euo pipefail
C=${1:?usage: build_client_sb.sh COMMIT ADAPTER}
AD=${2:?usage: build_client_sb.sh COMMIT ADAPTER}
: "${BH_WORK:?set BH_WORK to a scratch directory}"
D=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
H=$(cd "$D/../harness" && pwd)
[ -f "$H/ad_$AD.c" ] || { echo "build_client_sb: no harness/ad_$AD.c"; exit 2; }
REPO=$(git -C "$H" rev-parse --show-toplevel)
FULL=$(git -C "$REPO" rev-parse "$C^{commit}")
O=$BH_WORK/$C
mkdir -p "$O/bin" "$O/obj"
"$D/harness_gates.sh" "$H"
KSUB=c
ADEF=()
case $AD in
sbm0) ;;
sbjson) KSUB=; ADEF=(-DBH_COMMIT="\"$C\"") ;;
sbpack) KSUB=cnitro ;;
*) echo "build_client_sb: adapter $AD is not one of sbm0, sbjson, sbpack"; exit 2 ;;
esac

if [ -n "$KSUB" ]; then
    if [ ! -f "$O/src/.complete" ]; then
        rm -rf "$O/src"
        mkdir -p "$O/src"
        git -C "$REPO" archive "$FULL" "$KSUB" | tar x -C "$O/src"
        touch "$O/src/.complete"
    fi
    sha() { shasum -a 256 | cut -d' ' -f1; }
    checked=0
    while IFS= read -r p; do
        [ "$(git -C "$REPO" show "$FULL:$p" | sha)" = "$(sha < "$O/src/$p")" ] || { echo "build_client_sb: $p differs from $C"; exit 1; }
        checked=$((checked + 1))
    done < <(git -C "$REPO" ls-tree -r --name-only "$FULL" -- "$KSUB/src" "$KSUB/wasm" | grep -E '\.(c|h)$')
    echo "build_client_sb: $checked source files equal $C"

    K=$O/src/$KSUB
    kv=$(make -C "$K" -s --no-print-directory -f Makefile -f /dev/stdin bh_vars <<'MK'
bh_vars: ; @printf 'KOBJ=%s\nKCF=%s\nKLD=%s\n' '$(CORE_OBJ)' '$(CFLAGS)' '$(LDFLAGS)'
MK
    )
    read -r -a KOBJ <<< "$(printf '%s\n' "$kv" | sed -n 's/^KOBJ=//p')"
    read -r -a KLD <<< "$(printf '%s\n' "$kv" | sed -n 's/^KLD=//p')"
    make -C "$K" -s -j"${BH_JOBS:-6}" "${KOBJ[@]}" > "$O/kernel_build.log" 2>&1 || { echo "build_client_sb: the kernel of $C does not build:"; grep -m 20 -E 'error' "$O/kernel_build.log"; exit 1; }
else
    # No kernel: the rules ran in TypeScript, and the adapter reads the web's JSON.
    checked=0
    K=
    KOBJ=()
    KLD=()
fi

CB=$REPO/c_base
vars=$(make -C "$CB" -s --no-print-directory -f Makefile -f /dev/stdin bh_vars <<'MK'
bh_vars: ; @printf 'CBF=%s\nLD=%s\n' '$(CB_CFLAGS)' '$(LDLIBS)'
MK
)
read -r -a CBF_A <<< "$(printf '%s\n' "$vars" | sed -n 's/^CBF=//p')"
# The commit's kernel headers only: drop this tree's kernel include and the kernel
# sizes c_base sets (-DMAX_*); the commit's make built its objects without them.
f=()
for x in "${CBF_A[@]}"; do case $x in -I../foolish/c/src|-I../shared/c|-DMAX_*) ;; *) f+=("$x") ;; esac; done
CBF_A=("${f[@]}")
read -r -a LD_A <<< "$(printf '%s\n' "$vars" | sed -n 's/^LD=//p')"
objs=()
for f in bh_core "ad_$AD" bh_net; do
    (cd "$CB" && cc "${CBF_A[@]}" ${ADEF[@]+"${ADEF[@]}"} -I"$H" ${K:+-I"$K/src"} -c "$H/$f.c" -o "$O/obj/$f.o")
    objs+=("$O/obj/$f.o")
done
kobjs=()
for x in ${KOBJ[@]+"${KOBJ[@]}"}; do kobjs+=("$K/$x"); done
cc "${objs[@]}" ${kobjs[@]+"${kobjs[@]}"} -o "$O/bin/bh-client" "${LD_A[@]}" ${KLD[@]+"${KLD[@]}"}
for t in bh_merge bh_summary bh_cpu; do
    cc -std=c11 -D_DEFAULT_SOURCE -D_DARWIN_C_SOURCE -O2 -Wall -Wextra -Werror -o "$O/bin/${t/_/-}" "$H/$t.c"
done
{
    echo "commit $FULL"
    echo "harness_commit $(git -C "$REPO" rev-parse HEAD)$(git -C "$REPO" status --porcelain -- "$H" | grep -q . && echo -dirty)"
    echo "era supabase $AD"
    echo "seat_model process"
    echo "source_files_equal_commit $checked"
    if [ -n "$KSUB" ]; then echo "kernel the commit's $KSUB/Makefile CORE_OBJ, its CFLAGS and LDFLAGS"
    else echo "kernel none (the commit's rules ran in TypeScript; ad_$AD.c reads its JSON, built with ${ADEF[*]})"; fi
    echo "host $(uname -sm)"
    echo "cc $(cc --version | head -1)"
} > "$O/build_info.txt"
cat "$O/build_info.txt"
