#!/bin/bash
# sb_hosted.sh - one hosted Supabase Free project for one Supabase-era milestone
# (the Supabase trip). The hosted twin of sb_stack.sh: the tree that
# build_sb_tree.sh made, its SQL in the row's order, its functions deployed
# unchanged with the CLI.
#
#   BH_WORK=<scratch> scripts/sb_hosted.sh list               the org's foolish-bench-* projects
#   BH_WORK=<scratch> scripts/sb_hosted.sh LABEL up           creates foolish-bench-LABEL and deploys the tree
#   BH_WORK=<scratch> scripts/sb_hosted.sh LABEL down         deletes foolish-bench-LABEL
#   BH_WORK=<scratch> scripts/sb_hosted.sh LABEL deploy       deploys the tree's functions again (a fresh deploy)
#   BH_WORK=<scratch> scripts/sb_hosted.sh LABEL logs T0 T1 OUT
#                                                             the edge function calls of [T0, T1] (epoch s)
#   BH_WORK=<scratch> scripts/sb_hosted.sh LABEL totals T0    function calls and broadcast POSTs from T0 to now
#
# ISOLATION. The script makes, changes and deletes only projects named
# foolish-bench-<LABEL> (LABEL M-5..M-1, M0, M1, M-5fix). It refuses any other name,
# and it never acts on the production ref (PROD below), whatever its name.
# At most two foolish-bench-* projects may be active at once (up refuses a third).
#
# SECRETS. The Management API token is the CLI's own (the macOS keychain), read
# into a header file descriptor and never printed. The database password is new
# for each project (openssl rand), and it and the API keys live in
# $SECRET_DIR/sb-LABEL.env (mode 0600), outside every worktree; down removes it.
# $BH_WORK/sb/LABEL/hosted.env holds the ref and URL only.
#
# THE PROJECT CONFIG (written to $BH_WORK/sb/LABEL/conf.txt as "project config"):
#   - region us-east-1, plan free. Production ran in us-west-1.
#   - auth rate_limit_otp (config.toml's [auth.rate_limit] sign_in_sign_ups)
#     raised to 1000000: the default refuses the bench's sign-ups from one address.
#   - auth mailer_autoconfirm = true: the commit's config.toml has
#     [auth.email] enable_confirmations = false; a hosted project starts with it on.
#   - the SQL: the row's order (sql_order=, as sb_stack.sh), by psql through the
#     project's session pooler; a statement that fails is recorded, not hidden.
#     Only the pg_cron URL changes, from production's to this project's.
#   - the vault secret service_role_key, which seed.sql tells the operator to create.
#   - function secrets: JWT_VERIFY_KEYS where the functions read it (M1), from
#     the project's own JWKS, by auth.ts's recipe ("gotrue" if no asymmetric key).
#   - the functions: `supabase functions deploy --use-api` from the tree (the
#     bundle is made server-side: this task runs no Docker), verify_jwt from config.toml.
set -euo pipefail
D=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
: "${BH_WORK:?set BH_WORK to the scratch directory with the trees}"
ORG=prdvbdpshbgmwcrvnziq
PROD=wngpfwmwkltonwosqflx
REGION=us-east-1
SECRET_DIR=${BH_SECRET_DIR:-$HOME/.config/foolish-bench}
API=https://api.supabase.com

# api METHOD PATH [curl args]: one Management API call.
api() {
    local raw tok m=$1 p=$2
    shift 2
    case $p in *"$PROD"*) echo "sb_hosted: REFUSED: a call on the production ref" >&2; exit 3 ;; esac
    raw=$(security find-generic-password -s "Supabase CLI" -w)
    case $raw in go-keyring-base64:*) tok=$(printf %s "${raw#go-keyring-base64:}" | base64 -d) ;; *) tok=$raw ;; esac
    curl -sS --fail-with-body -X "$m" "$API$p" -H @<(printf 'Authorization: Bearer %s\n' "$tok") "$@"
}
# projects: "ref name status" of every project of the org.
projects() { api GET /v1/projects | jq -r --arg o "$ORG" '.[] | select(.organization_id == $o) | "\(.id) \(.name) \(.status)"'; }

op=${1:?usage: sb_hosted.sh list | LABEL up|down|logs}
if [ "$op" = list ]; then projects | awk '$2 ~ /^foolish-bench-/'; exit 0; fi
L=$op
OP=${2:?usage: sb_hosted.sh LABEL up|down|logs}
case $L in M-[1-5]|M[01]|M-5fix) ;; *) echo "sb_hosted: $L is not a Supabase-era label"; exit 2 ;; esac
NAME=foolish-bench-$L
O=$BH_WORK/sb/$L
T=$O/tree
SECF=$SECRET_DIR/sb-$L.env
HE=$O/hosted.env
ref_of() { projects | awk -v n="$NAME" '$2 == n { print $1 }'; }
guard_ref() {   # guard_ref REF: the ref names our project, by name, and is not production
    local r=$1 n
    [ -n "$r" ] && [ "$r" != "$PROD" ] || { echo "sb_hosted: REFUSED: ref '$r'"; exit 3; }
    n=$(api GET "/v1/projects/$r" | jq -r .name)
    [ "$n" = "$NAME" ] || { echo "sb_hosted: REFUSED: $r is '$n', not $NAME"; exit 3; }
}

case $OP in
down)
    r=$(ref_of)
    [ -n "$r" ] || { echo "sb_hosted: no project $NAME"; rm -f "$SECF" "$HE"; exit 0; }
    guard_ref "$r"
    api DELETE "/v1/projects/$r" > /dev/null
    n=0
    while projects | awk -v n="$NAME" '$2 == n' | grep -q . && [ $n -lt 60 ]; do sleep 5; n=$((n + 1)); done
    rm -f "$SECF" "$HE"
    echo "sb_hosted: $NAME ($r) deleted at $(date -u +%Y-%m-%dT%H:%M:%SZ)"
    exit 0
    ;;
logs|totals)
    # logs T0 T1 OUT: the edge function calls and the functions' REST broadcasts of [T0, T1].
    # totals T0: "fn_calls N" and "broadcast_posts N" from T0 to now (the quota count).
    # The logs API (ClickHouse SQL, one table "logs", the service in "source") rounds its
    # range to the minute, so each query also filters on the exact times.
    T0=${3:?t0}
    if [ "$OP" = totals ]; then T1=$(date +%s); else T1=${4:?t1}; OUTF=${5:?out}; fi
    r=$(sed -n 's/^REF=//p' "$HE")
    guard_ref "$r"
    s0=$(date -u -r "$T0" +%Y-%m-%dT%H:%M:%SZ); s1=$(date -u -r "$T1" +%Y-%m-%dT%H:%M:%SZ)
    a0=$(date -u -r $((T0 - 60)) +%Y-%m-%dT%H:%M:%SZ); a1=$(date -u -r $((T1 + 60)) +%Y-%m-%dT%H:%M:%SZ)
    W="timestamp >= parseDateTime64BestEffort('$s0', 6) and timestamp <= parseDateTime64BestEffort('$s1', 6)"
    q() {   # q SQL: one logs query; the API allows a few a minute, so a refusal waits and tries again
        local out k
        for k in 1 2 3 4 5 6; do
            out=$(api GET "/v1/projects/$r/analytics/endpoints/logs" -G --data-urlencode "sql=$1" \
                --data-urlencode "iso_timestamp_start=$a0" --data-urlencode "iso_timestamp_end=$a1" 2>&1) && break
            case $out in *Throttler*|*"Too Many"*) sleep $((10 * k)) ;; *) break ;; esac
        done
        echo "$out" | jq -c '.result[]?, (.error // empty)'
        sleep 3
    }
    MS="toFloat64OrZero(log_attributes['execution_time_ms'])"
    FN="source = 'function_edge_logs' and $W"
    BR="source = 'edge_logs' and log_attributes['request.method'] = 'POST' and log_attributes['request.path'] like '/realtime/v1/api/broadcast%' and toInt32OrZero(log_attributes['response.status_code']) between 200 and 299 and $W"
    if [ "$OP" = totals ]; then
        echo "fn_calls $(q "select count() as n from logs where $FN" | jq -r '.n // empty')"
        echo "broadcast_posts $(q "select count() as n from logs where $BR" | jq -r '.n // empty')"
        exit 0
    fi
    {
        echo "# edge function calls between $s0 and $s1 (function_edge_logs: one row a call; execution_time_ms is the function's wall time; the server's CPU cannot be seen on hosted Supabase)"
        echo "# per function"
        q "select log_attributes['request.pathname'] as fn, count() as calls, round(quantile(0.5)($MS), 1) as p50_ms, round(quantile(0.9)($MS), 1) as p90_ms, round(quantile(0.99)($MS), 1) as p99_ms, max($MS) as max_ms, round(avg($MS), 1) as mean_ms from logs where $FN group by fn order by calls desc"
        echo "# all functions"
        q "select count() as calls, round(quantile(0.5)($MS), 1) as p50_ms, round(quantile(0.9)($MS), 1) as p90_ms, round(quantile(0.99)($MS), 1) as p99_ms, max($MS) as max_ms, sum($MS) as sum_ms from logs where $FN"
        echo "# status codes"
        q "select toInt32OrZero(log_attributes['response.status_code']) as status, count() as n from logs where $FN group by status order by status"
        echo "# the functions' REST broadcasts (edge_logs: 2xx POST /realtime/v1/api/broadcast through the API gateway)"
        q "select count() as posts from logs where $BR"
        echo "# worker boots (function_logs \"booted (time: N ms)\"): one a new worker"
        q "select count() as boots, round(quantile(0.5)(toFloat64OrZero(extract(event_message, 'time: ([0-9]+)ms'))), 1) as boot_p50_ms, max(toFloat64OrZero(extract(event_message, 'time: ([0-9]+)ms'))) as boot_max_ms from logs where source = 'function_logs' and event_message like 'booted%' and $W"
        echo "# Realtime rate limits in realtime_logs"
        q "select count() as n from logs where source = 'realtime_logs' and event_message like '%RateLimit%' and $W"
    } > "$OUTF"
    exit 0
    ;;
up|deploy|fns) ;;
*) echo "sb_hosted: $OP is not up, deploy, down, logs or totals"; exit 2 ;;
esac

# deploy_fns: the functions, unchanged, from the tree. CLI 3.1.0 refuses a config.toml
# with [inbucket] (a local-only section), so the deploy reads a copy of the commit's file
# with that one header renamed [local_smtp], as sb_stack.sh does (CLI config, not commit
# code; the hosted project has no inbucket). The commit's file is put back after.
deploy_fns() {
    local t_dep cf=$SB/config.toml rc=0
    [ -f "$cf.commit" ] || cp "$cf" "$cf.commit"
    sed 's/^\[inbucket\]/[local_smtp]/' "$cf.commit" > "$cf"
    t_dep=$(date +%s)
    (cd "$WD" && supabase functions deploy --remote="$REF" --use-api --yes --workdir "$WD") > "$O/deploy.log" 2>&1 || rc=$?
    mv "$cf.commit" "$cf"
    if [ $rc != 0 ]; then
        echo "functions deploy FAILED (deploy.log)" >> "$O/conf.txt"
        tail -20 "$O/deploy.log"
        echo "sb_hosted: $NAME: the deploy failed"
        exit 5
    fi
    echo "functions deploy config.toml copy with [inbucket] renamed [local_smtp] (CLI 3.1.0 refuses the old name; local-only section)" >> "$O/conf.txt"
    echo "functions deployed $(date -u +%Y-%m-%dT%H:%M:%SZ) in $(( $(date +%s) - t_dep )) s: $(api GET "/v1/projects/$REF/functions" | jq -r '[.[] | "\(.slug) v\(.version) verify_jwt=\(.verify_jwt)"] | join(", ")')" >> "$O/conf.txt"
}

# ---- up ----
[ -d "$T" ] || { echo "sb_hosted: no tree for $L: run build_sb_tree.sh first"; exit 2; }
SB=$(find "$T" -type f -name config.toml -path '*supabase/config.toml' -not -path '*/node_modules/*' | while read -r f; do d=$(dirname "$f"); [ -d "$d/functions" ] && echo "$d"; done | head -1)
[ -n "$SB" ] || { echo "sb_hosted: no supabase/ with functions in the tree of $L"; exit 1; }
WD=$(dirname "$SB")
if [ "$OP" = fns ]; then   # the deployed functions, one line
    REF=$(sed -n 's/^REF=//p' "$HE")
    api GET "/v1/projects/$REF/functions" | jq -r '[.[] | "\(.slug) v\(.version) verify_jwt=\(.verify_jwt)"] | join(", ")'
    exit 0
fi
if [ "$OP" = deploy ] && [ "${BH_SB_DEPLOY:-local}" = box ]; then
    echo "sb_hosted: $NAME: BH_SB_DEPLOY=box, so run.sh boxdeploy deploys from r1"; exit 0
fi
if [ "$OP" = deploy ]; then
    REF=$(sed -n 's/^REF=//p' "$HE")
    guard_ref "$REF"
    sed -i '' '/^functions deploy FAILED/d' "$O/conf.txt"
    deploy_fns
    exit 0
fi
[ -z "$(ref_of)" ] || { echo "sb_hosted: $NAME exists: run down first"; exit 1; }
active=$(projects | awk '$2 ~ /^foolish-bench-/ && $3 != "INACTIVE" && $3 != "REMOVED"' | wc -l | tr -d ' ')
[ "$active" -lt 2 ] || { echo "sb_hosted: REFUSED: $active foolish-bench-* projects are active (at most 2)"; exit 4; }

mkdir -p "$SECRET_DIR" && chmod 700 "$SECRET_DIR"
umask 077
PW=$(openssl rand -hex 24)
printf 'DB_PASSWORD=%s\n' "$PW" > "$SECF"
BODY=$(mktemp)
jq -n --arg n "$NAME" --arg o "$ORG" --arg r "$REGION" --arg p "$PW" '{name: $n, organization_slug: $o, region: $r, db_pass: $p, plan: "free"}' > "$BODY"
umask 022
t_create=$(date +%s)
REF=$(api POST /v1/projects -H 'Content-Type: application/json' --data-binary "@$BODY" | jq -r .id)
rm -f "$BODY"
[ -n "$REF" ] && [ "$REF" != null ] && [ "$REF" != "$PROD" ] || { echo "sb_hosted: the create failed"; exit 1; }
URL=https://$REF.supabase.co
printf 'REF=%s\nURL=%s\nNAME=%s\n' "$REF" "$URL" "$NAME" > "$HE"
echo "sb_hosted: $NAME created: $REF (waits for ACTIVE_HEALTHY)"
n=0
until [ "$(api GET "/v1/projects/$REF" | jq -r .status)" = ACTIVE_HEALTHY ] || [ $n -gt 120 ]; do sleep 5; n=$((n + 1)); done
[ "$(api GET "/v1/projects/$REF" | jq -r .status)" = ACTIVE_HEALTHY ] || { echo "sb_hosted: $NAME is not healthy after 10 min"; exit 1; }
t_healthy=$(date +%s)

# The keys (the legacy JWT anon and service_role keys: the commits' functions and web use them).
KJ=$(api GET "/v1/projects/$REF/api-keys?reveal=true")
ANON=$(echo "$KJ" | jq -r '.[] | select(.name == "anon") | .api_key')
SRK=$(echo "$KJ" | jq -r '.[] | select(.name == "service_role") | .api_key')
[ -n "$ANON" ] && [ -n "$SRK" ] && [ "$ANON" != null ] || { echo "sb_hosted: no legacy anon/service_role key"; exit 1; }
umask 077
printf 'ANON_KEY=%s\nSERVICE_ROLE_KEY=%s\n' "$ANON" "$SRK" >> "$SECF"
umask 022

ORDER=$(awk -v l="$L" '$1 == l { for (i = 5; i <= NF; i++) if ($i ~ /^sql_order=/) { sub(/^sql_order=/, "", $i); print $i } }' "$D/milestones.txt")
{
    echo "hosted_cli $(supabase --version 2>/dev/null | head -1)"
    echo "project $NAME ref $REF region $REGION plan free (production ran in us-west-1)"
    echo "project created $(date -u -r "$t_create" +%Y-%m-%dT%H:%M:%SZ) healthy after $((t_healthy - t_create)) s"
    echo "project config auth rate_limit_otp 1000000 (config.toml [auth.rate_limit] sign_in_sign_ups; default refuses the bench's sign-ups from one address)"
    echo "project config auth mailer_autoconfirm true (the commit's config.toml [auth.email] enable_confirmations = false)"
    echo "project config edge runtime: hosted (the commit's [edge_runtime] policy is a local setting)"
    if [ "$ORDER" = cli ]; then echo "sql order migrations in name order, seed.sql, deviations (the row's sql_order=cli); pg_cron URL -> $URL"
    else echo "sql order seed.sql, migrations in name order, deviations; pg_cron URL -> $URL"; fi
} > "$O/conf.txt"

# Auth: the sign-up limit and the commit's confirmations setting.
api PATCH "/v1/projects/$REF/config/auth" -H 'Content-Type: application/json' --data '{"rate_limit_otp":1000000,"mailer_autoconfirm":true}' > /dev/null
got=$(api GET "/v1/projects/$REF/config/auth" | jq -r '"rate_limit_otp \(.rate_limit_otp) mailer_autoconfirm \(.mailer_autoconfirm) jwt_exp \(.jwt_exp)"')
echo "project config auth read back: $got" >> "$O/conf.txt"

# The SQL through the session pooler (the direct host is IPv6 only).
PJ=$(api GET "/v1/projects/$REF/config/database/pooler")
PHOST=$(echo "$PJ" | jq -r '[.[] | select(.database_type == "PRIMARY")][0].db_host')
PUSER=$(echo "$PJ" | jq -r '[.[] | select(.database_type == "PRIMARY")][0].db_user')
[ -n "$PHOST" ] && [ "$PHOST" != null ] || { echo "sb_hosted: no pooler host"; exit 1; }
PGPASSFILE=$(umask 077 && mktemp)
export PGPASSFILE
trap 'rm -f "$PGPASSFILE"' EXIT
printf '%s:5432:postgres:%s:%s\n' "$PHOST" "$PUSER" "$PW" > "$PGPASSFILE"
DB="host=$PHOST port=5432 dbname=postgres user=$PUSER sslmode=require"
n=0
until psql "$DB" -Atc 'select 1' > /dev/null 2>&1 || [ $n -gt 36 ]; do sleep 5; n=$((n + 1)); done
psql "$DB" -Atc 'select 1' > /dev/null || { echo "sb_hosted: psql cannot reach $PHOST"; exit 1; }
echo "sql via session pooler $PHOST:5432" >> "$O/conf.txt"
mkdir -p "$O/sqllog"
apply() {   # apply FILE NAME
    sed "s#https://$PROD.supabase.co#$URL#g" "$1" | psql "$DB" -q -v ON_ERROR_STOP=0 -f - > "$O/sqllog/$2.log" 2>&1 || true
    local k
    k=$(grep -c 'ERROR' "$O/sqllog/$2.log" || true)
    echo "sql $2 errors $k" >> "$O/conf.txt"
    grep 'ERROR' "$O/sqllog/$2.log" | sed "s/^/sql $2 /" >> "$O/conf.txt" || true
}
migrations() { for f in $(find "$SB/migrations" -name '*.sql' 2> /dev/null | sort); do apply "$f" "$(basename "$f" .sql)"; done; }
[ -f "$SB/seed.sql" ] || { echo "sb_hosted: $L has no seed.sql"; exit 1; }
if [ "$ORDER" = cli ]; then migrations; apply "$SB/seed.sql" seed
else apply "$SB/seed.sql" seed; migrations; fi
# shellcheck source=deviations.sh
. "$D/deviations.sh"
COMMIT=$(awk -v l="$L" '$1 == l { print $2 }' "$D/milestones.txt")
for dv in $(bh_deviations "$L" | tr ',' ' '); do
    p=$D/patches/$dv.sql
    if [ -f "$p" ]; then
        apply "$p" "deviation_$dv"
        echo "deviation $dv $(shasum -a 256 < "$p" | cut -d' ' -f1) sql" >> "$O/conf.txt"
    else
        echo "deviation $dv $(shasum -a 256 < "$D/patches/$dv.patch" | cut -d' ' -f1) patch (the tree)" >> "$O/conf.txt"
    fi
done
if psql "$DB" -Atc "select 1 from pg_extension where extname = 'supabase_vault'" | grep -q 1; then
    if printf "select vault.create_secret('%s', 'service_role_key');\n" "$SRK" | psql "$DB" -q -f - > /dev/null 2>&1; then
        echo "vault service_role_key created" >> "$O/conf.txt"
    else
        echo "vault service_role_key not created (an error)" >> "$O/conf.txt"
    fi
fi
echo "cron jobs $(psql "$DB" -Atc "select string_agg(jobname || ' ' || schedule, '; ') from cron.job" 2> /dev/null || echo none)" >> "$O/conf.txt"

# JWT_VERIFY_KEYS where the functions read it (auth.ts's recipe, as sb_stack.sh).
if grep -rqs "JWT_VERIFY_KEYS" "$SB/functions/_shared"; then
    KEYS=$(curl -sS "$URL/auth/v1/.well-known/jwks.json" | node -e '
        const c = require("crypto");
        let s = ""; process.stdin.on("data", d => s += d).on("end", () => {
            const ks = (JSON.parse(s).keys || []).filter(k => k.alg === "ES256" || k.alg === "RS256");
            if (!ks.length) { console.log("gotrue"); return; }
            console.log(ks.map(k => k.kid + ":" + k.alg + ":" +
                c.createPublicKey({ key: k, format: "jwk" }).export({ type: "spki", format: "der" }).toString("base64")).join(","));
        });')
    jq -n --arg v "$KEYS" '[{name: "JWT_VERIFY_KEYS", value: $v}]' | api POST "/v1/projects/$REF/secrets" -H 'Content-Type: application/json' --data-binary @- > /dev/null
    echo "functions_secret JWT_VERIFY_KEYS $( [ "$KEYS" = gotrue ] && echo gotrue || echo "the project's JWKS ($(echo "$KEYS" | tr ',' '\n' | cut -d: -f2 | paste -sd, -))")" >> "$O/conf.txt"
fi

if [ "${BH_SB_DEPLOY:-local}" = box ]; then
    echo "functions deploy: from r1 with the commit's CLI (run.sh boxdeploy)" >> "$O/conf.txt"
else
    deploy_fns
fi
echo "sb_hosted: $NAME up at $URL"
