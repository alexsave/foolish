#!/bin/bash
# build_server_express.sh COMMIT - prepares the old Express + ws server of M-6 (e4245f12e).
#
#   BH_WORK=<scratch dir> scripts/build_server_express.sh e4245f12e
#
# The server is the commit's textVersion/network, run as it is. The script:
#  1. archives the whole commit into $BH_WORK/<COMMIT>/src (git archive) and checks that every file
#     has the sha256 of `git show COMMIT:path` (nothing is patched),
#  2. installs the dependencies in node:20.19.3-bookworm-slim with the tree's own lockfiles:
#     `npm ci` in the root (the server takes @types/express from the root node_modules; if npm
#     refuses with ERESOLVE, the same with --legacy-peer-deps, and the flag is recorded), then
#     `npm ci` in textVersion/network,
#  3. packs the tree for a Linux arm64 box: $BH_WORK/<COMMIT>/m6-src.tar.xz (the commit's files and
#     both node_modules; public/ and src/, the web app, stay out) and fetches node's own Linux arm64
#     build of the image's node to $BH_WORK/node/ (checked against the pinned sha256 below; its
#     bin/node equals the image's),
#  4. writes $BH_WORK/<COMMIT>/express_build.txt: node, npm, the flags, the sha256 of both lockfiles
#     and of both tarballs.
# The server starts with `npm run start:server` in textVersion/network (ts-node server.ts); ports
# 3009 (HTTP) and 3001 (ws). run_local.sh runs it in the same image.
set -euo pipefail
C=${1:?usage: build_server_express.sh COMMIT}
: "${BH_WORK:?set BH_WORK to a scratch directory}"
D=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
REPO=$(git -C "$D" rev-parse --show-toplevel)
FULL=$(git -C "$REPO" rev-parse "$C^{commit}")
O=$BH_WORK/$C
IMAGE=node:20.19.3-bookworm-slim
docker info > /dev/null 2>&1 || { echo "build_server_express: Docker is not running"; exit 1; }
sha() { if command -v sha256sum >/dev/null 2>&1; then sha256sum | cut -d' ' -f1; else shasum -a 256 | cut -d' ' -f1; fi; }

if [ ! -f "$O/src/.complete" ]; then
    rm -rf "$O/src"
    mkdir -p "$O/src"
    git -C "$REPO" archive "$FULL" | tar x -C "$O/src"
    touch "$O/src/.complete"
fi
# The source check: every file of the commit is in the tree as it is.
checked=0
while IFS= read -r p; do
    want=$(git -C "$REPO" show "$FULL:$p" | sha)
    got=$(sha < "$O/src/$p")
    [ "$want" = "$got" ] || { echo "build_server_express: $p differs from $C ($got, want $want)"; exit 1; }
    checked=$((checked + 1))
done < <(git -C "$REPO" ls-tree -r --name-only "$FULL" | grep -vE '^(public|src)/')
echo "build_server_express: $checked server-side files equal $C"
# The tree has no files the commit lacks (node_modules aside).
extra=$(cd "$O/src" && find . -type f -not -path '*/node_modules/*' -not -name .complete -not -name .root_ci_flags | sed 's|^\./||' | sort | comm -13 <(git -C "$REPO" ls-tree -r --name-only "$FULL" | sort) -)
[ -z "$extra" ] || { echo "build_server_express: files that $C does not have:"; echo "$extra"; exit 1; }

if [ ! -d "$O/src/node_modules" ] || [ ! -d "$O/src/textVersion/network/node_modules" ]; then
    docker run --rm -v "$O/src":/app -w /app "$IMAGE" sh -c '
        set -e
        flags=""
        if ! npm ci > /tmp/ci.log 2>&1; then
            if grep -q ERESOLVE /tmp/ci.log; then flags="--legacy-peer-deps"; npm ci --legacy-peer-deps > /tmp/ci2.log 2>&1 || { tail -20 /tmp/ci2.log; exit 1; }
            else tail -20 /tmp/ci.log; exit 1; fi
        fi
        echo "$flags" > /app/.root_ci_flags
        cd textVersion/network
        npm ci > /tmp/ci3.log 2>&1 || { tail -20 /tmp/ci3.log; exit 1; }
    '
fi
# The box package: the tree and node.
NODE_TGZ=node-v20.19.3-linux-arm64.tar.xz
NODE_SHA=72a3036618fb47d8aaa3050477d9577747a9e550c39be46b53202a3b3e797e83   # nodejs.org/dist/v20.19.3/SHASUMS256.txt
mkdir -p "$BH_WORK/node"
if [ ! -f "$BH_WORK/node/$NODE_TGZ" ] || [ "$(sha < "$BH_WORK/node/$NODE_TGZ")" != "$NODE_SHA" ]; then
    curl -sSf -o "$BH_WORK/node/$NODE_TGZ.part" "https://nodejs.org/dist/v20.19.3/$NODE_TGZ"
    [ "$(sha < "$BH_WORK/node/$NODE_TGZ.part")" = "$NODE_SHA" ] || { echo "build_server_express: $NODE_TGZ is not sha256 $NODE_SHA"; rm -f "$BH_WORK/node/$NODE_TGZ.part"; exit 1; }
    mv "$BH_WORK/node/$NODE_TGZ.part" "$BH_WORK/node/$NODE_TGZ"
fi
node_bin=$(tar xJOf "$BH_WORK/node/$NODE_TGZ" node-v20.19.3-linux-arm64/bin/node | sha)
image_bin=$(docker run --rm "$IMAGE" sh -c 'sha256sum "$(command -v node)"' | cut -d' ' -f1)
[ "$node_bin" = "$image_bin" ] || { echo "build_server_express: the tarball's node ($node_bin) is not the image's ($image_bin)"; exit 1; }
if [ ! -f "$O/m6-src.tar.xz" ]; then
    # Top-level names only: an --exclude pattern would also drop every node_modules/*/src.
    # No macOS metadata (xattrs, ._ files): the box's GNU tar warns on each.
    top=()
    while IFS= read -r n; do top+=("$n"); done < <(cd "$O/src" && find . -mindepth 1 -maxdepth 1 ! -name public ! -name src ! -name .complete | sort)
    (cd "$O/src" && COPYFILE_DISABLE=1 tar --no-xattrs --no-mac-metadata -cf - "${top[@]}") | xz -T0 -6 > "$O/m6-src.tar.xz.part"
    mv "$O/m6-src.tar.xz.part" "$O/m6-src.tar.xz"
fi
{
    echo "commit $FULL"
    echo "image $IMAGE"
    echo "node $(docker run --rm "$IMAGE" node -v)"
    echo "npm $(docker run --rm "$IMAGE" npm -v)"
    echo "root_npm_ci_flags $(cat "$O/src/.root_ci_flags" 2>/dev/null || echo unknown)"
    echo "network_npm_ci_flags (none)"
    echo "sha256 package-lock.json $(sha < "$O/src/package-lock.json")"
    echo "sha256 textVersion/network/package-lock.json $(sha < "$O/src/textVersion/network/package-lock.json")"
    echo "start cd textVersion/network && npm run start:server"
    echo "sha256 $NODE_TGZ $NODE_SHA (bin/node $node_bin, equal to the image's)"
    echo "sha256 m6-src.tar.xz $(sha < "$O/m6-src.tar.xz")"
    echo "source_files_equal_commit $checked"
} > "$O/express_build.txt"
cat "$O/express_build.txt"
