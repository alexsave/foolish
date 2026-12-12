#!/bin/bash
# build_lambda_zip.sh LABEL - builds the Lambda zip of a Lambda-era milestone
# (M2, M3) with the commit's own c_base/tools/build_bootstrap.sh (a pinned
# arm64 Alpine image, reproducible bytes), twice:
#   1. the commit as it is, whose sha256 must equal milestones.txt's
#      LAMBDA_ZIP_SHA256 row for LABEL (the oracle), or the script stops;
#   2. the commit with its deviations (deviations.sh) applied after the
#      checkout and before build_bootstrap.sh, when the row names any.
# Writes $BH_WORK/<COMMIT>/bin/cbase-lambda{,-deviated}.zip and
# builds/<LABEL>-<COMMIT>.txt with both sha256s.
#
#   BH_WORK=<scratch dir> scripts/build_lambda_zip.sh M3
set -euo pipefail
L=${1:?usage: build_lambda_zip.sh LABEL}
: "${BH_WORK:?set BH_WORK to a scratch directory}"
D=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
REPO=$(git -C "$D" rev-parse --show-toplevel)
M=$D/milestones.txt
C=$(awk -v l="$L" '$1 == l { print $2 }' "$M")
[ -n "$C" ] || { echo "build_lambda_zip: no milestone $L"; exit 2; }
ORACLE=$(awk -v l="$L" '$1 == "LAMBDA_ZIP_SHA256" && $2 == l { print $3 }' "$M")
[ -n "$ORACLE" ] || { echo "build_lambda_zip: milestones.txt has no LAMBDA_ZIP_SHA256 row for $L"; exit 2; }
FULL=$(git -C "$REPO" rev-parse "$C^{commit}")
O=$BH_WORK/$C
mkdir -p "$O/bin"
docker info > /dev/null 2>&1 || { echo "build_lambda_zip: Docker is not running"; exit 1; }
# shellcheck source=deviations.sh
. "$D/deviations.sh"

build() {   # build DIR DEVIATE -> the zip's sha256
    local dir=$1
    rm -rf "$dir"
    mkdir -p "$dir"
    git -C "$REPO" archive "$FULL" c_base foolish/c shared | tar x -C "$dir"
    if [ "$2" = 1 ]; then bh_apply_deviations "$C" "$dir" >&2; fi
    [ -f "$dir/c_base/tools/build_bootstrap.sh" ] || { echo "build_lambda_zip: $C has no c_base/tools/build_bootstrap.sh" >&2; return 1; }
    bash "$dir/c_base/tools/build_bootstrap.sh" > "$dir.log" 2>&1 || { echo "build_lambda_zip: the build failed, see $dir.log" >&2; return 1; }
    shasum -a 256 "$dir/c_base/dist/bootstrap.zip" | cut -d' ' -f1
}

plain=$(build "$O/lambda_src" 0)
cp "$O/lambda_src/c_base/dist/bootstrap.zip" "$O/bin/cbase-lambda.zip"
[ "$plain" = "$ORACLE" ] || { echo "build_lambda_zip: the unpatched zip is $plain, not the oracle $ORACLE"; exit 1; }
echo "build_lambda_zip: unpatched $plain (equals the oracle)"
DEV=$(bh_deviations "$C")
dev=""
if [ -n "$DEV" ]; then
    dev=$(build "$O/lambda_src_deviated" 1)
    cp "$O/lambda_src_deviated/c_base/dist/bootstrap.zip" "$O/bin/cbase-lambda-deviated.zip"
    [ "$dev" != "$plain" ] || { echo "build_lambda_zip: the deviations changed no byte of the zip"; exit 1; }
    echo "build_lambda_zip: with $DEV $dev"
fi
IMAGE=$(sed -n 's/^IMAGE="\(.*\)"$/\1/p' "$O/lambda_src/c_base/tools/build_bootstrap.sh")
{
    echo "commit $FULL"
    echo "script c_base/tools/build_bootstrap.sh (the commit's own)"
    echo "image $IMAGE"
    echo "sha256 bootstrap.zip unpatched $plain (equals milestones.txt LAMBDA_ZIP_SHA256)"
    if [ -n "$DEV" ]; then
        sed 's/^/deviation /' "$O/lambda_src_deviated/.deviations"
        echo "sha256 bootstrap.zip deviated $dev"
    fi
} > "$D/../builds/$L-$C.txt"
cat "$D/../builds/$L-$C.txt"
