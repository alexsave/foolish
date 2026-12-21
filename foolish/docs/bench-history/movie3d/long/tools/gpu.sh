#!/bin/bash
# gpu.sh CMD...: waits in a fair queue for a render slot of this Mac, runs CMD, frees the slot.
# Two Blenders at a time (Alex, 20 Dec, after the test in PERF.md: 1.5 times the rate of one). SLOTS is the one place for it: ("") is one slot, ("" 2) is two.
# GPU_ALL=1 gpu.sh CMD...: takes every slot, for a timing that needs a quiet GPU.
SLOTS=("" 2); export WORKERS=1      # WORKERS: render.sh starts one Blender in the slot
S=${GPU_DIR:-$HOME/.cache/movie3d-gpu}; Q=$S/gpu.queue; mkdir -p "$Q"
# a command that gave up keeps its place for 3 minutes: the same command from the same folder takes the old time
key=$(printf '%s\n' "$PWD" "$@" | md5 -q); K=${S}/gpu.keep; mkdir -p "$K"; at=$(perl -MTime::HiRes=time -e 'printf "%.4f",time')
[ -n "$(find "$K/$key" -mmin -3 2>/dev/null)" ] && at=$(cat "$K/$key"); rm -f "$K/$key"
[ -n "$GPU_FIRST" ] && at=0$(perl -e "print time % 1000")      # for short tests of the pipeline itself
me=$at.$$; : > "$Q/$me"; held=()
free() { local s; for s in "${held[@]}"; do rm -f "$Q/slot$s"; rmdir "$S/gpu.lock$s" 2>/dev/null; done; held=(); rm -f "$Q/$me"; }
trap free EXIT; trap 'exit 130' INT TERM HUP
take() { # slot name: "" or 2. A slot whose owner is dead is freed first.
    local p; p=$(cat "$Q/slot$1" 2>/dev/null); [ -n "$p" ] && ! kill -0 "$p" 2>/dev/null && { rm -f "$Q/slot$1"; rmdir "$S/gpu.lock$1" 2>/dev/null; }
    mkdir "$S/gpu.lock$1" 2>/dev/null && { echo $$ > "$Q/slot$1"; held+=("$1"); }
}
first() { # is this the oldest waiter that is alive?
    local f; for f in $(ls "$Q" | grep -v slot | sort -n); do
        [ "$f" = "$me" ] && return 0; kill -0 "${f##*.}" 2>/dev/null && return 1; rm -f "$Q/$f"; done; }
need=1; [ -n "$GPU_ALL" ] && need=${#SLOTS[@]}
end=$((SECONDS + ${GPU_WAIT:-540}))
while [ ${#held[@]} -lt $need ]; do
    if first; then for s in "${SLOTS[@]}"; do [ ${#held[@]} -lt $need ] && [[ " ${held[*]/#/x} " != *" x$s "* ]] && take "$s"; done; fi
    [ ${#held[@]} -ge $need ] && break
    [ $SECONDS -gt $end ] && { echo "$at" > "$K/$key"; echo "gpu.sh: no slot after 9 minutes; run the same command again within 3 minutes, it keeps its place"; exit 9; }
    sleep 1
done
rm -f "$Q/$me"; t0=$SECONDS; "$@"; x=$?
echo "$(date +%H:%M:%S) $((SECONDS - t0)) s: $(basename "$PWD") G=${GATES:-} $(echo "$*" | tail -c 150 | tr "\n" " ")" >> "$S/gpu.log"; exit $x      # what uses the slot, for PERF
