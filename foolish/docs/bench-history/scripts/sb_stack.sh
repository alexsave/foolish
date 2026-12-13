#!/bin/bash
# sb_stack.sh LABEL up|down - one local Supabase stack for one Supabase-era
# milestone, built the way the commit deployed: the tree's seed.sql, then its
# migrations in order, then each SQL deviation of the row (scripts/patches/
# NAME.sql). Only the pg_cron URL changes, to the stack's own. Its edge
# functions are served unchanged from the tree build_sb_tree.sh made.
#
#   BH_WORK=<scratch dir> scripts/sb_stack.sh M1 up     # writes $BH_WORK/sb/M1/stack.env (0600)
#   BH_WORK=<scratch dir> scripts/sb_stack.sh M1 down   # supabase stop --no-backup
#
# Every stack has its own project_id: bhm<N> for M<N>, bhmn<N> for M-<N>. The
# script refuses any other id, so it never starts, stops or touches another
# project or its volumes (this Mac also holds "foolish" and "amgi").
#
# LOCAL CLI CONFIG (not commit code; written to $BH_WORK/sb/<LABEL>/conf.txt,
# which run_local.sh copies into each run's conf.txt):
#   - project_id as above.
#   - [inbucket] renamed [local_smtp]: CLI 3.1.0 refuses the old name.
#   - [auth.rate_limit] sign_in_sign_ups raised: the CLI default (30 per 5 min
#     per address) refuses the bench's sign-ups from one address.
#   - the seed and migrations are applied by psql in the brief's order (seed,
#     then migrations), so the CLI's own runner (migrations, then seed) is off.
#     A row with sql_order=cli takes the CLI's order instead: M0's seed.sql drops
#     and makes the whole schema and says it runs after the migrations.
#   - the vault secret service_role_key, which seed.sql tells the operator to
#     create for the heartbeat cron.
#   - functions/.env: JWT_VERIFY_KEYS (M0 on: auth.ts refuses every request
#     without it), the stack's own keys, as auth.ts says to set it.
#   - [edge_runtime] policy "per_worker" where the commit's file says "oneshot"
#     (M-5 to M-1): oneshot boots a worker for every request, a local dev mode,
#     and refused 8% of M-5's one-game moves with 503 ("connection aborted").
#     The hosted runtime keeps its workers, and M1 and M0 ran per_worker.
#   - Kong's nginx gets worker_connections 16384 (kong reload in place): the
#     CLI's template sets none, so nginx keeps its default of 512, and 96 games
#     (192 seats, an HTTP and a proxied WebSocket each) pass it; nginx then
#     closes kept-alive connections ("512 worker_connections are not enough").
#     The hosted gateway has no such cap.
#
# LOCAL SERVING (M1, M0: not a deviation). CLI 3.1.0 mounts only
# supabase/functions/ in the edge runtime container, and M1 and M0 import @sdk/
# and @api/ from outside it (their deno.json), so their workers do not boot.
# The hosted deploy bundles the import graph, so production had no such limit.
# When a function's import map leaves functions/, the script replaces the CLI's
# edge runtime container with one it starts by hand: the same image (pinned by
# digest), the same name, network alias, labels, env and Deno cache volume, the
# whole tree mounted read-only at its own path, and the CLI's own main router
# (copied from the CLI's container; it checks the JWT per function as
# config.toml's verify_jwt says, as the hosted gateway does). conf.txt records
# the image digest and the router's sha256.
set -euo pipefail
L=${1:?usage: sb_stack.sh LABEL up|down}
OP=${2:?usage: sb_stack.sh LABEL up|down}
: "${BH_WORK:?set BH_WORK to a scratch directory}"
D=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
O=$BH_WORK/sb/$L
T=$O/tree
PID=bh$(echo "$L" | tr 'A-Z' 'a-z' | sed 's/-/n/')
case $PID in bhm[0-9]|bhmn[0-9]) ;; *) echo "sb_stack: label $L gives project id $PID, not bhm<N> or bhmn<N>"; exit 2 ;; esac
[ -d "$T" ] || { echo "sb_stack: no tree for $L: run build_sb_tree.sh first"; exit 2; }
SB=$(find "$T" -type f -name config.toml -path '*supabase/config.toml' -not -path '*/node_modules/*' | while read -r f; do d=$(dirname "$f"); [ -d "$d/functions" ] && echo "$d"; done | head -1)
[ -n "$SB" ] || { echo "sb_stack: no supabase/ with functions in the tree of $L"; exit 1; }
WD=$(dirname "$SB")
export PGPASSWORD=postgres
DB="postgresql://postgres@127.0.0.1:54322/postgres"

if [ "$OP" = down ]; then
    grep -q "^project_id = \"$PID\"" "$SB/config.toml" || { echo "sb_stack: $SB/config.toml is not project $PID: not stopping"; exit 1; }
    supabase stop --no-backup --workdir "$WD" > "$O/stop.log" 2>&1 || { cat "$O/stop.log"; exit 1; }
    rm -f "$O/stack.env"
    echo "sb_stack: $L ($PID) stopped"
    exit 0
fi
[ "$OP" = up ] || { echo "sb_stack: $OP is not up or down"; exit 2; }
docker info > /dev/null 2>&1 || { echo "sb_stack: Docker is not running"; exit 1; }
if docker ps --format '{{.Names}}' | grep -q '^supabase_db_'; then
    echo "sb_stack: another Supabase stack is up ($(docker ps --format '{{.Names}}' | grep '^supabase_db_')): one at a time"
    exit 1
fi

# The local config, made once from the commit's file.
[ -f "$SB/config.toml.commit" ] || cp "$SB/config.toml" "$SB/config.toml.commit"
cp "$SB/config.toml.commit" "$SB/config.toml"
sed -i '' -e "s/^project_id = .*/project_id = \"$PID\"/" -e 's/^\[inbucket\]/[local_smtp]/' "$SB/config.toml"
POLICY_SET=0
if sed -n '/^\[edge_runtime\]/,/^\[/p' "$SB/config.toml" | grep -q '^policy = "oneshot"'; then
    sed -i '' '/^\[edge_runtime\]/,/^\[/ s/^policy = "oneshot"/policy = "per_worker"/' "$SB/config.toml"
    POLICY_SET=1
fi
if grep -q '^\[auth.rate_limit\]' "$SB/config.toml"; then
    sed -i '' '/^\[auth.rate_limit\]/,/^\[/ s/^sign_in_sign_ups = .*/sign_in_sign_ups = 1000000/' "$SB/config.toml"
    grep -q '^sign_in_sign_ups = 1000000' "$SB/config.toml" || sed -i '' 's/^\[auth.rate_limit\]/[auth.rate_limit]\nsign_in_sign_ups = 1000000/' "$SB/config.toml"
else
    printf '\n[auth.rate_limit]\nsign_in_sign_ups = 1000000\n' >> "$SB/config.toml"
fi
# The SQL goes in by psql (below): the CLI's runner sees none of it.
mkdir -p "$O/sql/migrations"
[ -f "$SB/seed.sql" ] && mv "$SB/seed.sql" "$O/sql/seed.sql"
if [ -d "$SB/migrations" ]; then
    find "$SB/migrations" -name '*.sql' -exec mv {} "$O/sql/migrations/" \;
fi
[ -f "$O/sql/seed.sql" ] || { echo "sb_stack: $L has no seed.sql"; exit 1; }

supabase start --workdir "$WD" -x studio,logflare,vector,imgproxy,storage-api,mailpit,postgres-meta,supavisor > "$O/start.log" 2>&1 \
    || { grep -vE 'Pulling|Download|Extract|Waiting|Verifying|complete|exists|Digest' "$O/start.log" | tail -8; exit 1; }
umask 077
supabase status --workdir "$WD" -o env 2>/dev/null > "$O/stack.env"
umask 022
set -a
# shellcheck disable=SC1091
. "$O/stack.env"
set +a

# The SQL, in the brief's order. A statement that fails is recorded, not hidden.
KONG="http://supabase_kong_$PID:8000"
# sql_order=cli in the row: migrations, then seed.sql, as `supabase start` applied them
# (a seed that drops and makes the whole schema, written to run after the migrations).
ORDER=$(awk -v l="$L" '$1 == l { for (i = 5; i <= NF; i++) if ($i ~ /^sql_order=/) { sub(/^sql_order=/, "", $i); print $i } }' "$D/milestones.txt")
apply() {   # apply FILE NAME
    sed "s#https://wngpfwmwkltonwosqflx.supabase.co#$KONG#g" "$1" | psql "$DB" -q -v ON_ERROR_STOP=0 -f - > "$O/sql_$2.log" 2>&1
    local n
    n=$(grep -c 'ERROR' "$O/sql_$2.log" || true)
    echo "sql $2 errors $n" >> "$O/conf.txt"
    grep 'ERROR' "$O/sql_$2.log" | sed "s/^/sql $2 /" >> "$O/conf.txt" || true
}
{
    echo "local_cli $(supabase --version 2>/dev/null | head -1)"
    echo "project_id $PID"
    echo "config [inbucket] renamed [local_smtp] (CLI 3.1.0)"
    echo "config [auth.rate_limit] sign_in_sign_ups = 1000000"
    [ $POLICY_SET = 0 ] || echo "config [edge_runtime] policy oneshot -> per_worker (oneshot boots a worker a request: a local dev mode)"
    echo "config services excluded: studio logflare vector imgproxy storage-api mailpit postgres-meta supavisor"
    if [ "$ORDER" = cli ]; then echo "sql order migrations in name order, seed.sql, deviations (the CLI's order: the row's sql_order=cli); pg_cron URL -> $KONG"
    else echo "sql order seed.sql, migrations in name order, deviations; pg_cron URL -> $KONG"; fi
} > "$O/conf.txt"
migrations() { for f in $(find "$O/sql/migrations" -name '*.sql' | sort); do apply "$f" "$(basename "$f" .sql)"; done; }
if [ "$ORDER" = cli ]; then migrations; apply "$O/sql/seed.sql" seed
else apply "$O/sql/seed.sql" seed; migrations; fi
# shellcheck source=deviations.sh
. "$D/deviations.sh"
COMMIT=$(awk -v l="$L" '$1 == l { print $2 }' "$D/milestones.txt")
for n in $(bh_deviations "$COMMIT" | tr ',' ' '); do
    p=$D/patches/$n.sql
    [ -f "$p" ] || continue
    apply "$p" "deviation_$n"
    echo "deviation $n $(shasum -a 256 < "$p" | cut -d' ' -f1)" >> "$O/conf.txt"
done
# The vault secret seed.sql's cron reads, when the stack has vault.
if psql "$DB" -Atc "select 1 from pg_extension where extname = 'supabase_vault'" | grep -q 1; then
    psql "$DB" -q -c "select vault.create_secret('$SERVICE_ROLE_KEY', 'service_role_key')" > /dev/null 2>&1 \
        && echo "vault service_role_key created" >> "$O/conf.txt"
fi

# JWT_VERIFY_KEYS for the functions that read it, from the stack's own JWKS (auth.ts's recipe).
if grep -rqs "JWT_VERIFY_KEYS" "$SB/functions/_shared"; then
    KEYS=$(curl -s "$API_URL/auth/v1/.well-known/jwks.json" | node -e '
        const c = require("crypto");
        let s = ""; process.stdin.on("data", d => s += d).on("end", () => {
            const ks = (JSON.parse(s).keys || []).filter(k => k.alg === "ES256" || k.alg === "RS256");
            if (!ks.length) { console.log("gotrue"); return; }
            console.log(ks.map(k => k.kid + ":" + k.alg + ":" +
                c.createPublicKey({ key: k, format: "jwk" }).export({ type: "spki", format: "der" }).toString("base64")).join(","));
        });')
    umask 077
    echo "JWT_VERIFY_KEYS=$KEYS" > "$SB/functions/.env"
    umask 022
    echo "functions_env JWT_VERIFY_KEYS $( [ "$KEYS" = gotrue ] && echo gotrue || echo "the stack's JWKS ($(echo "$KEYS" | tr ',' '\n' | cut -d: -f2 | paste -sd, -))")" >> "$O/conf.txt"
    # The edge runtime reads functions/.env when it starts: restart it with the file in place.
    supabase stop --workdir "$WD" > /dev/null 2>&1
    supabase start --workdir "$WD" -x studio,logflare,vector,imgproxy,storage-api,mailpit,postgres-meta,supavisor >> "$O/start.log" 2>&1 \
        || { echo "sb_stack: the restart failed"; exit 1; }
fi
# The Realtime tenant's limits (the local stack's defaults), for the record.
lim=$(psql "$DB" -Atc "select 'max_concurrent_users ' || max_concurrent_users || ' max_events_per_second ' || max_events_per_second || ' max_joins_per_second ' || max_joins_per_second || ' max_channels_per_client ' || max_channels_per_client from _realtime.tenants limit 1" 2>/dev/null || true)
echo "realtime_tenant ${lim:-unknown}" >> "$O/conf.txt"
# Kong's worker_connections (see the header).
docker exec "supabase_kong_$PID" sh -c "sed -i 's/^    multi_accept on;\$/    multi_accept on;\\n    worker_connections 16384;/' /home/kong/custom_nginx.template && kong reload --nginx-conf /home/kong/custom_nginx.template" > /dev/null
sleep 2
docker exec "supabase_kong_$PID" grep -q 'worker_connections 16384;' /usr/local/kong/nginx.conf || { echo "sb_stack: Kong did not take worker_connections"; exit 1; }
echo "config kong nginx worker_connections 16384 (the CLI's template sets none: nginx's default is 512)" >> "$O/conf.txt"

# LOCAL SERVING (see the header), when an import map leaves functions/.
leaves=0
for m in "$SB"/functions/*/deno.json; do
    [ -f "$m" ] || continue
    grep -qE '"\.\./\.\./' "$m" && leaves=1
done
if [ $leaves = 1 ]; then
    EC=supabase_edge_runtime_$PID
    RT=$O/rt
    rm -rf "$RT"
    mkdir -p "$RT/main"
    docker cp "$EC:/root/index.ts" "$RT/main/index.ts" > /dev/null
    umask 077
    docker inspect "$EC" --format '{{range .Config.Env}}{{println .}}{{end}}' | grep -v '^$' > "$RT/env"
    umask 022
    IMG=$(docker inspect "$EC" --format '{{.Image}}')
    REF=$(docker image inspect "$IMG" --format '{{index .RepoDigests 0}}')
    WDIR=$(docker inspect "$EC" --format '{{.Config.WorkingDir}}')
    labels=()
    while IFS= read -r kv; do [ -n "$kv" ] && labels+=(--label "$kv"); done \
        < <(docker inspect "$EC" --format '{{range $k, $v := .Config.Labels}}{{println $k "=" $v}}{{end}}' | sed 's/ = /=/')
    docker rm -f "$EC" > /dev/null
    docker run -d --name "$EC" --network "supabase_network_$PID" --network-alias edge_runtime "${labels[@]}" \
        --env-file "$RT/env" -w "$WDIR" -v "$T:$T:ro" -v "$EC:/root/.cache/deno" -v "$RT/main:/bh-main:ro" \
        --entrypoint sh "$REF" -c 'exec edge-runtime start --main-service=/bh-main --port=8081 --policy=per_worker' > /dev/null
    n=0
    until docker logs "$EC" 2>&1 | grep -q 'Using supabase-edge-runtime' || [ $n -gt 60 ]; do sleep 1; n=$((n+1)); done
    docker logs "$EC" 2>&1 | grep -q 'Using supabase-edge-runtime' || { echo "sb_stack: the hand-started edge runtime did not start"; docker logs "$EC" 2>&1 | tail -5; exit 1; }
    {
        echo "local_serving edge runtime by hand (an import map leaves functions/): image $REF"
        echo "local_serving mount $T read-only at its own path; workdir $WDIR"
        echo "local_serving router the CLI's main.ts, sha256 $(shasum -a 256 < "$RT/main/index.ts" | cut -d' ' -f1); verify_jwt per config.toml"
    } >> "$O/conf.txt"
fi
echo "sb_stack: $L ($PID) up at $API_URL"
