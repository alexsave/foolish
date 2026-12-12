#!/bin/bash
# test_adapters.sh - builds and runs the unit tests of the adapters that link a
# milestone's own kernel: test_phoenix.c (ad_phoenix.c, M2) and test_mqtt.c
# (ad_mqtt.c, M3). Each links the objects build_client.sh made for its commit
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
for row in "bea9d1976 phoenix" "63d24ea39 mqtt"; do
    read -r C AD <<< "$row"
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
    (cd "$CB" && cc "${CBF_A[@]}" -I"$H" -DBH_DELTA=0 "$H/test_$AD.c" "$H/bh_net.c" "${lib_objs[@]}" -o "$T" "${LD_A[@]}")
    "$T" || rc=1
done
exit $rc
