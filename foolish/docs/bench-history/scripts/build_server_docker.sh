#!/bin/bash
# build_server_docker.sh COMMIT - builds the Linux arm64 server the nano runs,
# with the commit's own c_base/providers/aws/ops/build_bootstrap.sh serve
# (alpine pinned by digest, packages unpinned, -Werror, static on musl).
#
#   BH_WORK=<scratch dir> scripts/build_server_docker.sh cef6bcb3b
#
# Writes $BH_WORK/<COMMIT>/bin/cbase-serve-linux-arm64 and
# $BH_WORK/<COMMIT>/docker_build.txt: the commit, the image, the binary's
# sha256 and `apk info -v`. The commit's script does not print its package
# set, and its tree is not changed, so a second container of the same image
# runs the same apk upgrade and apk add right after the build and records it.
# If the build fails, this script stops and prints the error.
set -euo pipefail
C=${1:?usage: build_server_docker.sh COMMIT}
: "${BH_WORK:?set BH_WORK to a scratch directory}"
D=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
REPO=$(git -C "$D" rev-parse --show-toplevel)
FULL=$(git -C "$REPO" rev-parse "$C^{commit}")
O=$BH_WORK/$C
B=$O/docker_src
mkdir -p "$O/bin"
docker info > /dev/null 2>&1 || { echo "build_server_docker: Docker is not running"; exit 1; }
# A fresh archive: the script copies the tree minus build directories, and the host build's objects stay out.
rm -rf "$B"
mkdir -p "$B"
git -C "$REPO" archive "$FULL" c_base foolish/c foolish/server shared | tar x -C "$B"
S=$B/c_base/providers/aws/ops/build_bootstrap.sh
IMAGE=$(sed -n 's/^IMAGE="\(.*\)"$/\1/p' "$S")
echo "build_server_docker: $C in $IMAGE"
if ! bash "$S" serve > "$O/docker_build.log" 2>&1; then
    echo "build_server_docker: the server of $C does not build in Docker. The first errors:"
    grep -m 20 -E "error|Error" "$O/docker_build.log" || tail -20 "$O/docker_build.log"
    exit 1
fi
cp "$B/c_base/dist/cbase-serve-linux-arm64" "$O/bin/cbase-serve-linux-arm64"
sum=$(shasum -a 256 "$O/bin/cbase-serve-linux-arm64" | cut -d' ' -f1)
apk=$(docker run --rm --platform linux/arm64 "$IMAGE" sh -euc '
    apk upgrade --no-cache >/dev/null
    apk add --no-cache build-base openssl-dev openssl-libs-static sqlite-dev sqlite-static linux-headers zip >/dev/null
    apk info -v | sort')
{
    echo "commit $FULL"
    echo "script c_base/providers/aws/ops/build_bootstrap.sh serve (the commit's own)"
    echo "image $IMAGE"
    echo "built $(date -u +%Y-%m-%dT%H:%M:%SZ)"
    echo "sha256 cbase-serve-linux-arm64 $sum"
    echo "apk_recorded_by second container, same image and apk commands, right after the build"
    printf '%s\n' "$apk" | sed 's/^/apk /'
} > "$O/docker_build.txt"
grep -v "^apk " "$O/docker_build.txt"
echo "apk packages: $(grep -c '^apk ' "$O/docker_build.txt")"
