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
#
# BH_SB_PREBUILT=<an earlier $BH_WORK/sb/<LABEL>> (M1): takes the built files of
# an earlier run of this script for the same commit instead of the Docker build.
# Its tree is copied, then `git archive` of the commit is written over it, so
# every tracked file is the commit's again (an earlier sb_stack.sh edited
# config.toml and moved the SQL out); the two files sb_stack.sh added
# (config.toml.commit, functions/.env) are removed. The wasm must match the
# sha256 the earlier tree_info.txt records.
#
# DEVIATIONS: each .patch the row names (deviations.sh) is applied to the tree,
# and recorded in tree_info.txt and the tree's .deviations.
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
PRE=${BH_SB_PREBUILT:-}
if [ -n "$PRE" ]; then
    grep -q "^commit $FULL\$" "$PRE/tree_info.txt" || { echo "build_sb_tree: $PRE is not a build of $FULL"; exit 1; }
    cp -R "$PRE/tree/." "$T/"
    find "$T" \( -name config.toml.commit -o -path '*/supabase/functions/.env' \) -type f -delete
fi
git -C "$REPO" archive "$FULL" | tar x -C "$T"
{
    echo "milestone $L"
    echo "commit $FULL"
} > "$O/tree_info.txt"

if [ -n "$PRE" ]; then
    # The earlier build's record, checked against the files taken.
    grep -E '^(clang|wasm-opt|image) ' "$PRE/tree_info.txt" >> "$O/tree_info.txt"
    while read -r _ f want; do
        [ "$(shasum -a 256 < "$T/$f" | cut -d' ' -f1)" = "$want" ] || { echo "build_sb_tree: $f does not match $PRE/tree_info.txt"; exit 1; }
        echo "sha256 $f $want" >> "$O/tree_info.txt"
    done < <(grep '^sha256 ' "$PRE/tree_info.txt")
    echo "prebuilt the built files of an earlier run of this script (same commit, same image), checked by sha256" >> "$O/tree_info.txt"
elif [ -d "$T/foolish/server/impls/supabase" ] && [ ! -f "$T/foolish/sdk/ts/wasm/bots.wasm.gz" ]; then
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
# shellcheck source=deviations.sh
. "$D/deviations.sh"
bh_apply_deviations "$COMMIT" "$T"
if [ -s "$T/.deviations" ]; then sed 's/^/deviation /' "$T/.deviations" >> "$O/tree_info.txt"; else echo "deviation none" >> "$O/tree_info.txt"; fi
echo "$FULL" > "$O/.complete"
cat "$O/tree_info.txt"
