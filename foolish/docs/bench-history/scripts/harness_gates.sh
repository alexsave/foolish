#!/bin/bash
# harness_gates.sh HARNESS_DIR - the two checks every client build runs on the harness files.
#  1. No stray randomness: every draw goes through bh_rand.h (BH_SEED).
#     tc_ws_send draws its mask from cb_random_bytes, so the harness masks its own frames.
#  2. Every error kind the harness reports has a row in bh_ev.h (the client stops on an unknown one).
set -euo pipefail
H=${1:?usage: harness_gates.sh HARNESS_DIR}
banned='\b(rand|random|srand|srandom|drand48|arc4random[a-z_]*|cb_random_bytes|tc_ws_send|getrandom|getentropy)[[:space:]]*\(|time[[:space:]]*\([[:space:]]*(NULL|0)[[:space:]]*\)'
if grep -nE "$banned" "$H"/*.c "$H"/*.h; then
    echo "harness_gates: a stray random draw or time seed in the harness (above): route it through bh_rand.h"
    exit 1
fi
while IFS= read -r k; do
    grep -qE "X\($k\)" "$H/bh_ev.h" || { echo "harness_gates: error kind $k is not in bh_ev.h's BH_ERR_KINDS"; exit 1; }
done < <(grep -ohE 'bh_note_err\([^,]+, *"[a-z_0-9]+"' "$H"/*.c | sed -E 's/.*"([a-z_0-9]+)"/\1/' | sort -u)
