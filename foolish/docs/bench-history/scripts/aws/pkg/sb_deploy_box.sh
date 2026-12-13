#!/bin/bash
# sb_deploy_box.sh BUCKET LABEL REF SUBDIR: deploy one row's functions from r1 with the
# Supabase CLI the commit's deploy.yml pinned (2.116.0), as deploy.yml ran it:
#   (cd SUBDIR && supabase functions deploy --project-ref REF --workdir server/impls)
# SUBDIR is the tree's folder that holds server/ ("." for M0, "foolish" for M1).
# The CLI comes from the official GitHub release and must match the release's
# checksums file. The access token comes from s3://BUCKET/secret/token-LABEL, lives
# only in a 0600 env file, and is deleted (file and object) before the deploy ends.
# The CLI and the tree are deleted at the end too. Output: s3://BUCKET/res/deploy-LABEL/.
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
}
trap cleanup EXIT

base=https://github.com/supabase/cli/releases/download/v$V
curl -fsSL -o supabase_linux_arm64.tar.gz "$base/supabase_linux_arm64.tar.gz" || { log "cli download failed"; exit 2; }
curl -fsSL -o checksums.txt "$base/supabase_${V}_checksums.txt" || { log "checksums download failed"; exit 2; }
want=$(awk '$2 == "supabase_linux_arm64.tar.gz" { print $1 }' checksums.txt)
got=$(sha256sum supabase_linux_arm64.tar.gz | cut -d' ' -f1)
log "cli $V supabase_linux_arm64.tar.gz sha256 $got (release checksums file: ${want:-missing})"
[ -n "$want" ] && [ "$want" = "$got" ] || { log "cli sha256 does not match the release; stop"; exit 3; }
tar xzf supabase_linux_arm64.tar.gz supabase && log "cli $(./supabase --version)"

aws s3 cp --only-show-errors "s3://$B/pkg/deploy-$L.tar.xz" tree.tar.xz || { log "no tree"; exit 4; }
log "tree sha256 $(sha256sum tree.tar.xz | cut -d' ' -f1)"
mkdir tree && tar xJf tree.tar.xz -C tree || exit 4

aws s3 cp --only-show-errors "s3://$B/secret/token-$L" tok.env || { log "no token"; exit 5; }
aws s3 rm --only-show-errors "s3://$B/secret/token-$L"
chmod 600 tok.env
set -a; . ./tok.env; set +a
rm -f tok.env
rc=0
(cd "tree/$SUB" && "$W/supabase" functions deploy --project-ref "$REF" --workdir server/impls) > deploy.log 2>&1 || rc=$?
unset SUPABASE_ACCESS_TOKEN
log "deploy rc $rc"
tail -15 deploy.log
exit $rc
