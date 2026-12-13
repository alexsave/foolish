#!/bin/bash
# sb_deploy_box.sh BUCKET LABEL REF SUBDIR: deploy one row's functions from r1 with the
# Supabase CLI the commit's deploy.yml pinned (2.116.0), as deploy.yml ran it:
#   (cd SUBDIR && supabase functions deploy --project-ref REF --workdir server/impls)
# SUBDIR is the tree's folder that holds server/ ("." for M0, "foolish" for M1).
# The CLI is the one installed in /opt/sbcli from the official release (sha256 checked). The access token comes from s3://BUCKET/secret/token-LABEL, lives
# only in a 0600 env file, and is deleted (file and object) before the deploy ends.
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
}
trap cleanup EXIT

# The CLI was installed on r1 from the release before the deploys (results/sb/cli_r1.txt);
# its binary must still have the recorded sha256.
CLI=/opt/sbcli/supabase
CLISHA=d34c1b1c880d15142d4641068d96db342b739b25c37beecf3455a0112457d9ce
[ "$(sha256sum "$CLI" 2> /dev/null | cut -d' ' -f1)" = "$CLISHA" ] || { log "cli $CLI missing or changed; stop"; exit 3; }
log "cli $("$CLI" --version 2> /dev/null | head -1) sha256 $CLISHA"

aws s3 cp --only-show-errors "s3://$B/pkg/deploy-$L.tar.xz" tree.tar.xz || { log "no tree"; exit 4; }
log "tree sha256 $(sha256sum tree.tar.xz | cut -d' ' -f1)"
mkdir tree && tar xJf tree.tar.xz -C tree || exit 4

aws s3 cp --only-show-errors "s3://$B/secret/token-$L" tok.env || { log "no token"; exit 5; }
aws s3 rm --only-show-errors "s3://$B/secret/token-$L"
chmod 600 tok.env
set -a; . ./tok.env; set +a
rm -f tok.env
rc=0
(cd "tree/$SUB" && "$CLI" functions deploy --project-ref "$REF" --workdir server/impls) > deploy.log 2>&1 || rc=$?
unset SUPABASE_ACCESS_TOKEN
log "deploy rc $rc"
tail -15 deploy.log
exit $rc
