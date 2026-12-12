#!/bin/bash
# build_sb_tree.sh LABEL - makes the deployable Supabase tree of one Supabase-era
# milestone (milestones.txt), as that commit's deploy made it, in
# $BH_WORK/sb/<LABEL>/tree. The local stack (sb_stack.sh) serves this tree.
#
#   BH_WORK=<scratch dir> scripts/build_sb_tree.sh M1
#
# The tree is `git archive` of the commit. M1 (6dca797e6) commits no wasm and no
# generated modules: its deploy.yml ran `. ../shared/scripts/ci_llvm.sh`,
# `bash tools/structgen/gen.sh` and `bash scripts/wasm_build.sh bots` on
# ubuntu-latest. This script runs those same three steps in Ubuntu 24.04 pinned
# by digest (IMAGE below), so ci_llvm.sh installs clang 22 from apt.llvm.org
# and binaryen 130 as CI did. Never the Mac's own clang.
# The other milestones commit their wasm: the archive is the tree.
#
# Writes $BH_WORK/sb/<LABEL>/tree and $BH_WORK/sb/<LABEL>/tree_info.txt (the
# commit, the image, clang and wasm-opt versions, the sha256 of each built
# artifact). Production's served bytes are not known locally: the record is
# the hash of this build.
set -euo pipefail
L=${1:?usage: build_sb_tree.sh LABEL}
: "${BH_WORK:?set BH_WORK to a scratch directory}"
D=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
REPO=$(git -C "$D" rev-parse --show-toplevel)
IMAGE="ubuntu@sha256:168a88cc61bdd95c8f871e3903d4e0a525e340c2b28a70dadd6d1503ecc7c391"   # ubuntu:24.04, linux/arm64

line=$(awk -v l="$L" '$1 == l' "$D/milestones.txt")
[ -n "$line" ] || { echo "build_sb_tree: no milestone $L in milestones.txt"; exit 2; }
read -r _ COMMIT _ <<< "$line"
FULL=$(git -C "$REPO" rev-parse "$COMMIT^{commit}")
O=$BH_WORK/sb/$L
T=$O/tree
if [ -f "$O/.complete" ] && [ "$(cat "$O/.complete")" = "$FULL" ]; then echo "build_sb_tree: $L is built ($T)"; exit 0; fi
rm -rf "$T"
mkdir -p "$T"
git -C "$REPO" archive "$FULL" | tar x -C "$T"
{
    echo "milestone $L"
    echo "commit $FULL"
} > "$O/tree_info.txt"

if [ -d "$T/foolish/server/impls/supabase" ] && [ ! -f "$T/foolish/sdk/ts/wasm/bots.wasm.gz" ]; then
    # M1: the deploy's build steps, in the pinned image.
    echo "build_sb_tree: $L: ci_llvm.sh, gen.sh and wasm_build.sh bots in $IMAGE"
    docker run --rm --platform linux/arm64 --cpus=4 -v "$T":/src "$IMAGE" bash -euc '
        export DEBIAN_FRONTEND=noninteractive
        apt-get update -qq > /dev/null
        apt-get install -y -qq --no-install-recommends ca-certificates curl wget gnupg lsb-release software-properties-common make gzip > /dev/null
        cd /src/foolish
        . ../shared/scripts/ci_llvm.sh > /tmp/ci_llvm.log 2>&1 || { tail -30 /tmp/ci_llvm.log; exit 1; }
        bash tools/structgen/gen.sh > /tmp/gen.log 2>&1 || { tail -30 /tmp/gen.log; exit 1; }
        bash scripts/wasm_build.sh bots > /tmp/wasm.log 2>&1 || { tail -30 /tmp/wasm.log; exit 1; }
        echo "clang $("${WASM_CC:-clang}" --version | head -1)"
        echo "wasm-opt $(wasm-opt --version)"
    ' | tee -a "$O/tree_info.txt"
    echo "image $IMAGE" >> "$O/tree_info.txt"
    for f in foolish/sdk/ts/wasm/bots.wasm.gz foolish/sdk/ts/wasm/web.wasm.gz; do
        [ -f "$T/$f" ] && echo "sha256 $f $(shasum -a 256 < "$T/$f" | cut -d' ' -f1)" >> "$O/tree_info.txt"
    done
    echo "production_served unknown (no hosted access): this build's hashes are the record" >> "$O/tree_info.txt"
fi
echo "$FULL" > "$O/.complete"
cat "$O/tree_info.txt"
