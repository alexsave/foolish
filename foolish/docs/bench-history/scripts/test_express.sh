#!/bin/bash
# test_express.sh - builds and runs harness/test_express.c (the matching rule of ad_express.c).
set -euo pipefail
D=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
H=$D/../harness
REPO=$(git -C "$H" rev-parse --show-toplevel)
CB=$REPO/c_base
vars=$(make -C "$CB" -s --no-print-directory -f Makefile -f /dev/stdin bh_vars <<'MK'
bh_vars: ; @printf 'CBF=%s\nLD=%s\n' '$(CB_CFLAGS)' '$(LDLIBS)'
MK
)
read -r -a CBF_A <<< "$(printf '%s\n' "$vars" | sed -n 's/^CBF=//p')"
read -r -a LD_A <<< "$(printf '%s\n' "$vars" | sed -n 's/^LD=//p')"
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
(cd "$CB" && cc "${CBF_A[@]}" -I"$H" "$H/test_express.c" "$H/bh_net.c" -o "$T/test_express" "${LD_A[@]}")
"$T/test_express"
