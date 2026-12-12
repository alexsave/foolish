#!/bin/bash
# cpu_linux.sh PID OUT - samples the server process PID every 0.2 s until it
# ends, appending to OUT (the line format of foolish/docs/memtest/nano-2026-11/
# grav/pkg2/cpu.sh, which this is adapted from):
#   S <epoch> <aggregate /proc/stat cpu jiffies: user nice system idle iowait irq softirq steal>
#   P <epoch> <process utime stime, clock ticks (/proc/PID/stat fields 14 and 15)>
#   T <epoch> <tid> <utime> <stime> <last cpu (field 39)> <comm>   (every /proc/PID/task/TID/stat)
#   K <clock ticks a second>
# bh_summary.py --cpu-linux interpolates every series at the window's ends.
# The run script starts this in the background and stops it by its PID.
p=${1:?usage: cpu_linux.sh PID OUT}
out=${2:?usage: cpu_linux.sh PID OUT}
echo "K $(getconf CLK_TCK)" > "$out"
while kill -0 "$p" 2>/dev/null; do
    t=$EPOCHREALTIME
    read -r _ u n sy id w irq sirq st _ < /proc/stat
    echo "S $t $u $n $sy $id $w $irq $sirq $st" >> "$out"
    if read -r line < "/proc/$p/stat" 2>/dev/null; then
        rest=${line##*) }
        # shellcheck disable=SC2086
        set -- $rest
        echo "P $t ${12} ${13}" >> "$out"
    fi
    for d in /proc/"$p"/task/*; do
        tid=${d##*/}
        read -r line < "$d/stat" 2>/dev/null || continue
        c=${line#*(}
        c=${c%%)*}
        rest=${line##*) }
        # shellcheck disable=SC2086
        set -- $rest
        echo "T $t $tid ${12} ${13} ${37} $c" >> "$out"
    done
    sleep 0.2
done
