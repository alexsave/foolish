#!/bin/bash
# build_sb.sh SRC OUT - on a load box of the Supabase trip (Amazon Linux 2023
# arm64): builds the bench clients of every Supabase row from SRC (the tarball
# that up.sh packs) into OUT, natively with the box's gcc. Both load boxes run
# it at boot from the same sources on the same AMI; run.sh check compares the
# two sets of sha256 (the arms must run the same bytes).
#
# SRC/rows.txt     one line a row: COMMIT ADAPTER
# SRC/repo/        this worktree's c_base, shared and the harness, at their repo paths
# SRC/k/COMMIT/    the commit's archive that build_client_sb.sh or build_client.sh
#                  made and checked on the Mac (c/ for M0, cnitro/ for M-1, and
#                  c_base, foolish/c, foolish/server, shared for M1)
#
# The steps are those of build_client_sb.sh (sbjson, sbpack, sbm0: the harness with
# this tree's c_base flags, the commit's kernel objects with its own make) and of
# build_client.sh (sbphoenix: the commit's c_base make build/cbase, its objects).
# OUT gets bh-client-COMMIT, bh-cold, bh-merge, bh-summary, bh-cpu and build.txt.
set -euo pipefail
S=${1:?usage: build_sb.sh SRC OUT}
OUT=${2:?usage: build_sb.sh SRC OUT}
mkdir -p "$OUT"
H=$S/repo/foolish/docs/bench-history/harness
CB0=$S/repo/c_base
mkvars() {   # mkvars DIR VARS...: the values of make variables of DIR's Makefile, one a line
    local d=$1
    shift
    local rule="bh_vars: ; @printf '%s\\n'"
    for v in "$@"; do rule="$rule '\$($v)'"; done
    make -C "$d" -s --no-print-directory -f Makefile -f /dev/stdin bh_vars <<< "$rule"
}
{
    echo "host $(uname -srm) $(. /etc/os-release && echo "$PRETTY_NAME")"
    echo "cc $(cc --version | head -1)"
    echo "openssl $(openssl version)"
} > "$OUT/build.txt"

while read -r C AD; do
    [ -n "$C" ] || continue
    O=$S/obj/$C
    mkdir -p "$O"
    if [ "$AD" = sbphoenix ]; then
        CB=$S/k/$C/c_base
        make -C "$CB" -s -j"$(nproc)" build/cbase > "$O/server_build.log" 2>&1 || { tail -20 "$O/server_build.log"; exit 1; }
        mapfile -t V < <(mkvars "$CB" CB_CFLAGS LDLIBS)
        read -r -a CBF <<< "${V[0]}"
        read -r -a LD <<< "${V[1]}"
        DELTA=0
        grep -q "client_delta_attach" "$S/k/$C/foolish/c/src/client_table.h" && DELTA=1
        (cd "$CB" && cc "${CBF[@]}" -I"$H" -DBH_DELTA=$DELTA -c "$H/bh_core.c" -o "$O/bh_core.o")
        (cd "$CB" && cc "${CBF[@]}" -I"$H" -DBH_DELTA=$DELTA -DBH_SB_HOSTED=1 -c "$H/ad_phoenix.c" -o "$O/ad.o")
        (cd "$CB" && cc "${CBF[@]}" -I"$H" -c "$H/bh_net.c" -o "$O/bh_net.o")
        mapfile -t LIB < <(cd "$CB" && find build/obj/cbase build/obj/kernel -name "*.o" ! -name "main_*.o" ! -path "*/test/*" ! -path "*/tools/*" ! -path "*/bench/*" ! -path "*/migrate/*" | sort)
        (cd "$CB" && cc "${CBF[@]}" "$O/bh_core.o" "$O/ad.o" "$O/bh_net.o" "${LIB[@]}" -o "$OUT/bh-client-$C" "${LD[@]}")
        echo "client $C sbphoenix: the commit's c_base make build/cbase objects, its CB_CFLAGS, BH_DELTA=$DELTA" >> "$OUT/build.txt"
        continue
    fi
    mapfile -t V < <(mkvars "$CB0" CB_CFLAGS LDLIBS)
    CBF=()
    for x in ${V[0]}; do case $x in -I../foolish/c/src|-I../shared/c|-DMAX_*) ;; *) CBF+=("$x") ;; esac; done
    read -r -a LD <<< "${V[1]}"
    KSUB= ADEF=()
    case $AD in
    sbm0) KSUB=c ;;
    sbjson) ADEF=(-DBH_COMMIT="\"$C\"") ;;
    sbpack) KSUB=cnitro ;;
    *) echo "build_sb: adapter $AD"; exit 2 ;;
    esac
    KO=() KLD=() KI=()
    if [ -n "$KSUB" ]; then
        K=$S/k/$C/$KSUB
        mapfile -t KV < <(mkvars "$K" CORE_OBJ LDFLAGS)
        read -r -a KOBJ <<< "${KV[0]}"
        read -r -a KLD <<< "${KV[1]:-}"
        make -C "$K" -s -j"$(nproc)" "${KOBJ[@]}" > "$O/kernel_build.log" 2>&1 || { grep -m 20 error "$O/kernel_build.log"; exit 1; }
        for x in "${KOBJ[@]}"; do KO+=("$K/$x"); done
        KI=(-I"$K/src")
    fi
    for f in bh_core "ad_$AD" bh_net; do
        (cd "$CB0" && cc "${CBF[@]}" ${ADEF[@]+"${ADEF[@]}"} -I"$H" ${KI[@]+"${KI[@]}"} -c "$H/$f.c" -o "$O/$f.o")
    done
    cc "$O/bh_core.o" "$O/ad_$AD.o" "$O/bh_net.o" ${KO[@]+"${KO[@]}"} -o "$OUT/bh-client-$C" "${LD[@]}" ${KLD[@]+"${KLD[@]}"}
    KNOTE=""
    [ -z "$KSUB" ] || KNOTE=", the kernel objects of the commit's $KSUB/Makefile (CORE_OBJ)"
    echo "client $C $AD: the c_base CB_CFLAGS of this tree$KNOTE" >> "$OUT/build.txt"
done < "$S/rows.txt"

# bh-cold and the run tools (one source for every era).
mapfile -t V < <(mkvars "$CB0" CB_CFLAGS LDLIBS)
read -r -a CBF <<< "${V[0]}"
read -r -a LD <<< "${V[1]}"
(cd "$CB0" && cc "${CBF[@]}" -I"$H" "$H/bh_cold.c" "$H/bh_net.c" -o "$OUT/bh-cold" "${LD[@]}")
for t in bh_merge bh_summary bh_cpu; do
    cc -std=c11 -D_DEFAULT_SOURCE -O2 -Wall -Wextra -Werror -o "$OUT/${t/_/-}" "$H/$t.c"
done
(cd "$OUT" && sha256sum bh-* > SHA256SUMS)
cat "$OUT/SHA256SUMS" >> "$OUT/build.txt"
