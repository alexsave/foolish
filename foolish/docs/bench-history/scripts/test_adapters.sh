#!/bin/bash
# test_adapters.sh - builds and runs the unit tests of the adapters that link a
# milestone's own kernel: test_phoenix.c (ad_phoenix.c, M2) and test_mqtt.c
# (ad_mqtt.c, M3), test_sbm0.c (ad_sbm0.c, M0) and test_sbpack.c (ad_sbpack.c, M-1). test_sbjson.c (ad_sbjson.c,
# M-5 to M-2) links no kernel; its SBJ_ROWS are checked against each commit's files. Each links the objects build_client.sh made for its commit
# (run here first, so the sha gate holds for them too). It also runs
# test_pace.c, the move ceiling (bh_pace.h), which needs no kernel.
#   BH_WORK=<scratch dir> scripts/test_adapters.sh
set -euo pipefail
: "${BH_WORK:?set BH_WORK to a scratch directory}"
D=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
H=$(cd "$D/../harness" && pwd)
rc=0
# The move ceiling (bh_pace.h) needs no kernel.
cc -std=c11 -D_DEFAULT_SOURCE -D_DARWIN_C_SOURCE -O2 -Wall -Wextra -Werror -o "$BH_WORK/test_pace" "$H/test_pace.c"
"$BH_WORK/test_pace" || rc=1
# sbphoenix (M1) is test_phoenix.c built with -DBH_SB_HOSTED, as build_client.sh builds its adapter.
for row in "bea9d1976 phoenix" "63d24ea39 mqtt" "6dca797e6 sbphoenix"; do
    read -r C AD <<< "$row"
    SRC=$AD
    TDEF=()
    if [ "$AD" = sbphoenix ]; then SRC=phoenix; TDEF=(-DBH_SB_HOSTED=1); fi
    "$D/build_client.sh" "$C" "$AD" > "$BH_WORK/test_adapters_build_$C.log" 2>&1 || { cat "$BH_WORK/test_adapters_build_$C.log"; exit 1; }
    CB=$BH_WORK/$C/src/c_base
    vars=$(make -C "$CB" -s --no-print-directory -f Makefile -f /dev/stdin bh_vars <<'MK'
bh_vars: ; @printf 'CBF=%s\nLD=%s\n' '$(CB_CFLAGS)' '$(LDLIBS)'
MK
)
    read -r -a CBF_A <<< "$(printf '%s\n' "$vars" | sed -n 's/^CBF=//p')"
    read -r -a LD_A <<< "$(printf '%s\n' "$vars" | sed -n 's/^LD=//p')"
    lib_objs=()
    while IFS= read -r x; do lib_objs+=("$x"); done < <(cd "$CB" && find build/obj/cbase build/obj/kernel -name "*.o" ! -name "main_*.o" ! -path "*/test/*" ! -path "*/tools/*" ! -path "*/bench/*" ! -path "*/migrate/*" | sort)
    T=$BH_WORK/$C/bin/test_$AD
    (cd "$CB" && cc "${CBF_A[@]}" ${TDEF[@]+"${TDEF[@]}"} -I"$H" -DBH_DELTA=0 "$H/test_$SRC.c" "$H/bh_net.c" "${lib_objs[@]}" -o "$T" "${LD_A[@]}")
    "$T" || rc=1
done
# M0 (build_client_sb.sh's kernel objects), and its ported TS encoders against
# sdk/ts/wire/awire.ts of the commit, run by node on the same inputs.
M0=2a2ec5974
"$D/build_client_sb.sh" "$M0" sbm0 > "$BH_WORK/test_adapters_build_$M0.log" 2>&1 || { cat "$BH_WORK/test_adapters_build_$M0.log"; exit 1; }
K=$BH_WORK/$M0/src/c
kv=$(make -C "$K" -s --no-print-directory -f Makefile -f /dev/stdin bh_vars <<'MK'
bh_vars: ; @printf 'KOBJ=%s\nKLD=%s\n' '$(CORE_OBJ)' '$(LDFLAGS)'
MK
)
read -r -a KOBJ <<< "$(printf '%s\n' "$kv" | sed -n 's/^KOBJ=//p')"
read -r -a KLD <<< "$(printf '%s\n' "$kv" | sed -n 's/^KLD=//p')"
kobjs=()
for x in "${KOBJ[@]}"; do kobjs+=("$K/$x"); done
CB=$(git -C "$H" rev-parse --show-toplevel)/c_base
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
T=$BH_WORK/$M0/bin/test_sbm0
(cd "$CB" && cc "${CBF_A[@]}" -I"$H" -I"$K/src" "$H/test_sbm0.c" "$H/bh_net.c" "${kobjs[@]}" -o "$T" "${LD_A[@]}" "${KLD[@]}" 2> /dev/null)
"$T" || rc=1
TS=$BH_WORK/$M0/ts
mkdir -p "$TS"
git -C "$H" show "$M0:sdk/ts/wire/awire.ts" > "$TS/awire.ts"
cat > "$TS/wire.mts" <<'JS'
import { encodeActionRequest, decodeActionResponse } from './awire.ts';
const hex = (b) => Array.from(b, (x) => x.toString(16).padStart(2, '0')).join(' ');
const req = [['5f3a9c', [0, 1, 12], 0], ['abcdef', [1, 1, 20, 7], 1], ['0123456789abcdef', [3, 0], 0x01020304], ['z', [2, 2, 5, 18], 0xffffffff]];
for (const [g, w, v] of req) console.log('req ' + hex(encodeActionRequest(g, new Uint8Array(w), v)));
const resp = [[1, 0, 0, 7, 0, 0, 0], [1, 1, 100, 0x10, 0x27, 0, 0], [1, 2, 0, 0xff, 0xff, 0xff, 0xff]];
for (const r of resp) { const d = decodeActionResponse(new Uint8Array(r)); console.log(d ? `resp ${d.status} ${d.rejectCode} ${d.version}` : 'resp null'); }
JS
node "$TS/wire.mts" > "$TS/ts.txt"; [ -s "$TS/ts.txt" ] || { echo "FAIL test_sbm0: node gave no output"; rc=1; }
if diff <("$T" --wire) "$TS/ts.txt"; then echo "test_sbm0: the ported encoders equal the TS output"; else echo "FAIL test_sbm0: the ported encoders differ from the TS output"; rc=1; fi
# M-5 to M-2: ad_sbjson.c (no kernel), and each row of SBJ_ROWS against its commit:
# @supabase/supabase-js in package-lock.json, the action function (the versioned
# wire), and ServerContext.tsx's handsQuery with its whitespace removed.
T=$BH_WORK/test_sbjson
(cd "$CB" && cc "${CBF_A[@]}" -I"$H" "$H/test_sbjson.c" "$H/bh_net.c" -o "$T" "${LD_A[@]}")
"$T" || rc=1
while read -r C JS VER HANDS; do
    # Each file is read whole first: an awk that exits early on a pipe gets the writer a SIGPIPE, and pipefail ends the script.
    lock=$(git -C "$H" show "$C:package-lock.json")
    ctx=$(git -C "$H" show "$C:src/contexts/ServerContext.tsx")
    want_js=$(awk '/"node_modules\/@supabase\/supabase-js"/ { f = 1 } f && /"version"/ { gsub(/[",]/, "", $2); print $2; exit }' <<< "$lock")
    want_ver=0
    git -C "$H" cat-file -e "$C:supabase/functions/action/index.ts" 2> /dev/null && want_ver=1
    want_hands=$(awk '/^const handsQuery/ { f = 1 } f { printf "%s", $0 } f && /`;/ { exit }' <<< "$ctx" | tr -d ' \t' | sed 's/^consthandsQuery=`//; s/`;.*$//')
    if [ "$JS" = "$want_js" ] && [ "$VER" = "$want_ver" ] && [ "$HANDS" = "$want_hands" ]; then echo "test_sbjson: row $C equals its commit"
    else echo "FAIL test_sbjson: row $C: js $JS (commit $want_js), versioned $VER (commit $want_ver), hands $HANDS (commit $want_hands)"; rc=1; fi
done < <("$T" --rows)
# M-1 (ad_sbpack.c) against the kernel objects of its commit (cnitro/).
MP=9270d6361   # M-1 (milestones.txt); its cnitro/ equals c3077229a's
"$D/build_client_sb.sh" "$MP" sbpack > "$BH_WORK/test_adapters_build_$MP.log" 2>&1 || { cat "$BH_WORK/test_adapters_build_$MP.log"; exit 1; }
K=$BH_WORK/$MP/src/cnitro
kv=$(make -C "$K" -s --no-print-directory -f Makefile -f /dev/stdin bh_vars <<'MK'
bh_vars: ; @printf 'KOBJ=%s\nKLD=%s\n' '$(CORE_OBJ)' '$(LDFLAGS)'
MK
)
read -r -a KOBJ <<< "$(printf '%s\n' "$kv" | sed -n 's/^KOBJ=//p')"
read -r -a KLD <<< "$(printf '%s\n' "$kv" | sed -n 's/^KLD=//p')"
kobjs=()
for x in "${KOBJ[@]}"; do kobjs+=("$K/$x"); done
T=$BH_WORK/$MP/bin/test_sbpack
(cd "$CB" && cc "${CBF_A[@]}" -I"$H" -I"$K/src" "$H/test_sbpack.c" "$H/bh_net.c" "${kobjs[@]}" -o "$T" "${LD_A[@]}" "${KLD[@]}" 2> /dev/null)
"$T" || rc=1
exit $rc
