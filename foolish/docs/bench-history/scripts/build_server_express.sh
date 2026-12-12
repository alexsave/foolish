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
#  3. writes $BH_WORK/<COMMIT>/express_build.txt: node, npm, the flags, the sha256 of both lockfiles.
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
    echo "source_files_equal_commit $checked"
} > "$O/express_build.txt"
cat "$O/express_build.txt"
