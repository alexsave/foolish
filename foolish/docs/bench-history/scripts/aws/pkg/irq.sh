#!/bin/bash
# irq.sh MODE [OUT] - on the nano: the NIC interrupt layout of #509 (cbase
# ef8552fc, CBASE_VM_IRQ = split), adapted from memtest/nano-2026-11/campaign/
# trip2/pkg/irq.sh.
#   split  stops irqbalance, pins queue ens5-Tx-Rx-k to vCPU (k + 1) mod N and
#          ena-mgmnt to vCPU 1 mod N (on a t4g.nano: Tx-Rx-0 on 1, Tx-Rx-1 on 0,
#          mgmt on 1), then checks the effective affinity
#   show   prints the state, changes nothing
# With OUT, writes the state line there. Prints IRQ_OK, or IRQ_FAIL and exits 1.
# BH_PROC (default /proc) is for the container test's fake /proc.
P=${BH_PROC:-/proc}
mode=${1:?usage: irq.sh split|show [OUT]}
out=${2:-}
n=$(grep -c '^processor' "$P/cpuinfo")
irqs=$(awk '$NF ~ /^(ens5-Tx-Rx-[0-9]+|ena-mgmnt)/ { i = $1; sub(":", "", i); k = $NF; sub(/@.*/, "", k); print i, k }' "$P/interrupts")
if [ -z "$irqs" ] || ! echo "$irqs" | grep -q ena-mgmnt; then echo "IRQ_FAIL no ena interrupts in $P/interrupts"; exit 1; fi
want() {   # want NAME -> the vCPU split puts it on
    case $1 in
    ena-mgmnt) echo $((1 % n)) ;;
    ens5-Tx-Rx-*) echo $(( (${1#ens5-Tx-Rx-} + 1) % n )) ;;
    esac
}
case $mode in
split)
    systemctl stop irqbalance 2>/dev/null
    k=0
    while pgrep -x irqbalance > /dev/null && [ $k -lt 25 ]; do sleep 0.2; k=$((k+1)); done
    while read -r i name; do
        want "$name" > "$P/irq/$i/smp_affinity_list" || echo "IRQ_FAIL write $name"
    done <<< "$irqs"
    ;;
show) ;;
*) echo "usage: irq.sh split|show [OUT]"; exit 2 ;;
esac
bad=
line="irq mode=$mode vcpus=$n irqbalance=$(systemctl is-active irqbalance 2>/dev/null || true) procs=$(pgrep -x irqbalance | wc -l)"
pgrep -x irqbalance > /dev/null && bad="irqbalance running"
while read -r i name; do
    a=$(cat "$P/irq/$i/smp_affinity_list")
    e=$(cat "$P/irq/$i/effective_affinity_list" 2>/dev/null || echo "$a")
    line="$line $name(irq $i) aff=$a eff=$e"
    if [ "$mode" = split ] && [ "$e" != "$(want "$name")" ]; then bad="$bad $name on $e, not $(want "$name")"; fi
done <<< "$irqs"
echo "$line"
[ -n "$out" ] && echo "$line" > "$out"
[ -z "$bad" ] || { echo "IRQ_FAIL$bad"; exit 1; }
echo IRQ_OK
