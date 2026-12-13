#!/bin/bash
# sb_deploy_box.sh BUCKET LABEL REF SUBDIR: deploy one row's functions from r1 with the
# Supabase CLI the commit's deploy.yml pinned (2.116.0), as deploy.yml ran it on its
# GitHub runner:
#   (cd SUBDIR && supabase functions deploy --project-ref REF --workdir server/impls)
# SUBDIR is the tree's folder that holds server/ ("." for M0, "foolish" for M1).
#
# THE RUNNER, AS FAR AS THE CLI CAN SEE IT. Two facts of ubuntu-latest decide how
# 2.116.0 bundles (apps/cli/src/shared/functions/deploy.ts at v2.116.0):
#   - Docker runs there, so the CLI bundles locally in its edge-runtime image
#     (--use-docker defaults to true; with no Docker it falls back to the API).
#   - actions/checkout makes a git checkout, and the CLI takes the git root as the
#     source root (findGitRootPath). The static file sdk/ts/wasm/bots.wasm.gz is
#     inside the repo root but outside server/impls, so without a .git the CLI
#     refuses it ("refusing to upload asset outside source root").
# So this script makes the tree a git checkout (git init, one commit of the tree as
# it is) and starts Docker for the deploy only. It stops Docker (the service, its
# socket and containerd) before it ends, so no Docker process runs during a load run.
#
# The CLI is the official release (sha256 checked against checksums.txt), installed in
# /opt/sbcli if it is not there. The access token comes from s3://BUCKET/secret/token-LABEL,
# lives only in a 0600 env file, and is deleted (file and object) before the deploy ends.
# The tree is deleted at the end; the CLI goes at the teardown. Output: s3://BUCKET/res/deploy-LABEL/.
set -uo pipefail
B=$1 L=$2 REF=$3 SUB=$4
V=2.116.0
W=/opt/bhdeploy/$L
rm -rf "$W" && mkdir -p "$W" && cd "$W" || exit 1
umask 077
log() { echo "$*" | tee -a info.txt; }
cleanup() {
    rm -f "$W/tok.env"
    aws s3 rm --only-show-errors "s3://$B/secret/token-$L" 2> /dev/null || true
    aws s3 cp --only-show-errors info.txt "s3://$B/res/deploy-$L/info.txt" 2> /dev/null || true
    aws s3 cp --only-show-errors deploy.log "s3://$B/res/deploy-$L/deploy.log" 2> /dev/null || true
    cd / && rm -rf "$W"
    docker_stop
}
docker_stop() {
    systemctl stop docker.socket docker.service containerd.service 2> /dev/null || true
}
trap cleanup EXIT

# The CLI from the release (results/sb/cli_r1.txt has the first install); its binary
# must have the recorded sha256.
CLI=/opt/sbcli/supabase
CLISHA=d34c1b1c880d15142d4641068d96db342b739b25c37beecf3455a0112457d9ce
if [ "$(sha256sum "$CLI" 2> /dev/null | cut -d' ' -f1)" != "$CLISHA" ]; then
    base=https://github.com/supabase/cli/releases/download/v$V
    tgz=supabase_${V}_linux_arm64.tar.gz
    rm -rf /opt/sbcli && mkdir -p /opt/sbcli
    curl -fsSL -o "/opt/sbcli/$tgz" "$base/$tgz" && curl -fsSL -o /opt/sbcli/checksums.txt "$base/checksums.txt" || { log "cli download failed"; exit 3; }
    want=$(awk -v f="$tgz" '$2 == f { print $1 }' /opt/sbcli/checksums.txt)
    [ -n "$want" ] && [ "$want" = "$(sha256sum "/opt/sbcli/$tgz" | cut -d' ' -f1)" ] || { log "cli tarball sha256 is not the release's"; exit 3; }
    tar xzf "/opt/sbcli/$tgz" -C /opt/sbcli supabase && chmod 755 "$CLI"
    log "cli installed from $base/$tgz (tarball sha256 $want, as checksums.txt)"
fi
[ "$(sha256sum "$CLI" 2> /dev/null | cut -d' ' -f1)" = "$CLISHA" ] || { log "cli $CLI is not the recorded binary; stop"; exit 3; }
log "cli $("$CLI" --version 2> /dev/null | head -1) sha256 $CLISHA"

# Docker and git, from the distribution's packages; Docker runs for the deploy only.
command -v docker > /dev/null && command -v git > /dev/null || dnf install -y -q docker git > dnf.log 2>&1 || { log "dnf install docker git failed"; exit 6; }
systemctl start docker || { log "docker did not start"; exit 6; }
log "docker $(docker version --format '{{.Server.Version}}' 2> /dev/null) started $(date -u +%Y-%m-%dT%H:%M:%SZ); git $(git --version | cut -d' ' -f3)"

aws s3 cp --only-show-errors "s3://$B/pkg/deploy-$L.tar.xz" tree.tar.xz || { log "no tree"; exit 4; }
log "tree sha256 $(sha256sum tree.tar.xz | cut -d' ' -f1)"
mkdir tree && tar --no-same-owner -xJf tree.tar.xz -C tree || exit 4
# The runner's checkout: the tree as one commit of a git repository at the tree root.
git -C tree init -q && git -C tree add -A -f && git -C tree -c user.name=bench -c user.email=bench@invalid commit -q -m "tree of $L" || { log "git init of the tree failed"; exit 4; }
log "tree is a git checkout: $(git -C tree rev-list --count HEAD) commit, $(git -C tree ls-files | wc -l) files, root $(git -C tree rev-parse --show-toplevel)"

aws s3 cp --only-show-errors "s3://$B/secret/token-$L" tok.env || { log "no token"; exit 5; }
aws s3 rm --only-show-errors "s3://$B/secret/token-$L"
chmod 600 tok.env
set -a; . ./tok.env; set +a
rm -f tok.env
rc=0
(cd "tree/$SUB" && HOME=${HOME:-/root} "$CLI" functions deploy --project-ref "$REF" --workdir server/impls) > deploy.log 2>&1 || rc=$?
unset SUPABASE_ACCESS_TOKEN
log "deploy rc $rc"
if grep -q "Docker is not running\|--use-api" deploy.log; then log "the CLI did not bundle with Docker"; [ $rc != 0 ] || rc=7; fi
log "bundled with Docker: $(grep -ci 'bundling' deploy.log) bundling lines; images $(docker images --format '{{.Repository}}:{{.Tag}}' | paste -sd, -)"
docker_stop
log "docker stopped $(date -u +%Y-%m-%dT%H:%M:%SZ); dockerd running: $(pgrep -x dockerd > /dev/null && echo yes || echo no)"
tail -15 deploy.log
exit $rc
