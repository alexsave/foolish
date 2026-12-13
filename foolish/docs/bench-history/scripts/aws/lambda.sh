# lambda.sh - sourced by up.sh, run.sh and down.sh for the Lambda trip
# (BH_STACK=lambda, rows M2 and M3): one CloudFormation stack a milestone, made
# from the commit's own template with scripts/patches/<M>-bench-stack.patch.
# The commit's deploy.sh never runs (its defaults are production's).
#
# NAMES. Stack, function and everything the template names after the function:
# foolish-bench-lambda-<M>. The tables: foolish-bench-lambda-<M>-table and
# -table-shipped. M3's SSM prefix: /foolish-bench-lambda-m3/. Every stack
# carries the tags Project=foolish-bench and BenchStack=lambda, which
# CloudFormation passes to the resources that take tags.
#
# SECRETS. $SECRET_DIR/lambda-<M>.env (mode 0600, outside every worktree):
# CBASE_JWT_SECRET, CBASE_ADMIN_TOKEN, and CBASE_ANON_KEY (M2) or
# CBASE_ORIGIN_SECRET (M3). They reach CloudFormation and SSM through 0600
# input files, never the command line, and nothing prints them.
#
# MEASURES. After each run: the function's REPORT lines in the run's time
# (Logs Insights: count, Duration percentiles, billed time, Init Duration), the
# DynamoDB and Lambda throttles, and the spend so far from list prices. The
# Lambda's CPU time cannot be seen: Duration is wall time inside the function.

LAMBDA_MEM_GB=0.25            # MemorySize 256 in both templates
# List prices, us-east-1, 2026-12 (USD).
P_LAMBDA_REQ_M=0.20           # per million requests
P_LAMBDA_GBS=0.0000133334     # per GB-second, arm64
P_DDB_WRU_M=0.625             # on-demand, per million write request units
P_DDB_RRU_M=0.125             # on-demand, per million read request units
P_DDB_WCU_H=0.00065           # provisioned, per WCU-hour
P_DDB_RCU_H=0.00013           # provisioned, per RCU-hour
P_CF_10K_HTTPS=0.0100         # CloudFront HTTPS requests, North America
P_CF_GB_OUT=0.085             # CloudFront data out, North America (also counted for data in: an upper bound)
P_APIGW_MSG_M=1.00            # API Gateway WebSocket, per million messages
P_APIGW_MIN_M=0.25            # API Gateway WebSocket, per million connection minutes
P_IOT_MSG_M=1.00              # IoT Core, per million messages (publish in, publish out, connect, subscribe: an upper bound)
P_IOT_MIN_M=0.08              # IoT Core, per million connection minutes
P_LOGS_GB=0.50                # CloudWatch Logs ingestion
P_INSIGHTS_GB=0.005           # Logs Insights, per GB scanned
LAMBDA_CEILING=${BH_CEILING:-500}   # the sat shapes' client-side ceiling, moves a second
# The cost bound of one run before any is measured (USD), from the plan's numbers:
# sat: 500 moves/s x 75 s, 15 WRU and 10 RRU a move, 2 messages a move, 60 ms a request.
BOUND_SAT=${BH_BOUND_SAT:-0.80}
BOUND_HUM=${BH_BOUND_HUM:-0.20}

lstack() { echo "${SPREFIX}$1"; }                 # the stack (and function) name of milestone $1
lssm() { echo "/$(lstack "$1" | tr 'A-Z' 'a-z')/"; } # M3's SSM prefix: the template allows lower case only
commit_of() { awk -v l="$1" '$1 == l { print $2 }' "$BH/scripts/milestones.txt"; }
base_of() { echo "${1%fix}"; }   # a fixed row (M2fix) runs its base row's zip and bench patch
template_patch_of() { awk -v l="$1" '$1 == l { for (i = 5; i <= NF; i++) if ($i ~ /^template_patch=/) { sub(/^template_patch=/, "", $i); print $i } }' "$BH/scripts/milestones.txt"; }
lsecret() { echo "$SECRET_DIR/lambda-$1.env"; }
lsecret_get() { sed -n "s/^$2=//p" "$(lsecret "$1")"; }   # never echo the value to the log

# The zip the stack runs: M2 the commit's; M3 the commit's with its deviations.
# Both are checked against builds/<M>-<COMMIT>.txt, whose unpatched sha256 is the oracle.
lambda_zip() {   # lambda_zip L -> the zip's path
    local L=$1 C rec want unp oracle z
    C=$(commit_of "$L")
    rec=$BH/builds/$(base_of "$L")-$C.txt
    [ -f "$rec" ] || { echo "lambda: $rec is missing: run scripts/build_lambda_zip.sh $L" >&2; return 1; }
    oracle=$(awk -v l="$L" '$1 == "LAMBDA_ZIP_SHA256" && $2 == l { print $3 }' "$BH/scripts/milestones.txt")
    unp=$(sed -n 's/^sha256 bootstrap.zip unpatched \([0-9a-f]*\).*/\1/p' "$rec")
    [ -n "$oracle" ] && [ "$unp" = "$oracle" ] || { echo "lambda: $rec's unpatched sha256 is not the oracle" >&2; return 1; }
    if grep -q "^sha256 bootstrap.zip deviated " "$rec"; then
        z=$BH_WORK/$C/bin/cbase-lambda-deviated.zip
        want=$(sed -n 's/^sha256 bootstrap.zip deviated \([0-9a-f]*\).*/\1/p' "$rec")
    else
        z=$BH_WORK/$C/bin/cbase-lambda.zip
        want=$unp
    fi
    [ -f "$z" ] && [ "$(shasum -a 256 "$z" | cut -d' ' -f1)" = "$want" ] || { echo "lambda: $z is missing or not $want" >&2; return 1; }
    echo "$z"
}

# The bench template: the commit's cbase.yaml from git, with the bench patch.
lambda_template() {   # lambda_template L DIR -> writes DIR/cbase.yaml
    local L=$1 dir=$2 C
    C=$(commit_of "$L")
    mkdir -p "$dir/c_base/ops"
    git -C "$BH" show "$C:c_base/ops/cbase.yaml" > "$dir/c_base/ops/cbase.yaml"
    (cd "$dir" && git apply "$BH/scripts/patches/$(base_of "$L")-bench-stack.patch") || { echo "lambda: $(base_of "$L")-bench-stack.patch does not apply" >&2; return 1; }
    local tp
    tp=$(template_patch_of "$L")
    if [ -n "$tp" ]; then
        (cd "$dir" && git apply "$BH/scripts/patches/$tp.patch") || { echo "lambda: $tp.patch does not apply" >&2; return 1; }
    fi
    mv "$dir/c_base/ops/cbase.yaml" "$dir/cbase.yaml"
}

# PREFLIGHT: stops the trip (exit 6) if us-east-1 has any IoT authorizer, IoT
# topic rule, Lambda function, DynamoDB table or API Gateway API that is not
# the trip's, or if the account cannot reserve M3's 30 (it keeps 100 unreserved).
lambda_preflight() {
    local bad=0 kind names n
    if [ "${DRY:-0}" = 1 ]; then echo "DRY-READ lambda_preflight: IoT authorizers and topic rules, Lambda functions, DynamoDB tables, API Gateway APIs in $R1" >&2; return 0; fi
    for kind in iot_authorizers iot_rules lambda dynamodb apigw apigwv2; do
        case $kind in
        iot_authorizers) names=$(aws --region "$R1" iot list-authorizers --query 'authorizers[].authorizerName' --output text) ;;
        iot_rules) names=$(aws --region "$R1" iot list-topic-rules --query 'rules[].ruleName' --output text) ;;
        lambda) names=$(aws --region "$R1" lambda list-functions --query 'Functions[].FunctionName' --output text) ;;
        dynamodb) names=$(aws --region "$R1" dynamodb list-tables --query TableNames --output text) ;;
        apigw) names=$(aws --region "$R1" apigateway get-rest-apis --query 'items[].name' --output text) ;;
        apigwv2) names=$(aws --region "$R1" apigatewayv2 get-apis --query 'Items[].Name' --output text) ;;
        esac
        for n in $(echo "$names" | tr '\t' '\n' | grep -v -e '^None$' -e '^$' || true); do
            case $n in "$SPREFIX"*) ;; *) log "preflight: $kind $n is not the trip's"; bad=1 ;; esac
        done
    done
    n=$(aws --region "$R1" lambda get-account-settings --query AccountLimit.UnreservedConcurrentExecutions --output text)
    [ "$n" -ge 130 ] || { log "preflight: unreserved Lambda concurrency $n is under 130 (M3 reserves 30, AWS keeps 100)"; bad=1; }
    [ $bad = 0 ] || { log "REFUSED: the preflight found resources that are not the trip's (above)"; exit 6; }
    log "preflight: $R1 has no IoT authorizer, topic rule, function, table or API but the trip's; unreserved concurrency $n"
}

# The secrets of milestone L, made once (0600), never printed.
lambda_secrets() {
    local L=$1 f
    f=$(lsecret "$L")
    mkdir -p "$SECRET_DIR" && chmod 700 "$SECRET_DIR"
    [ -s "$f" ] && return 0
    (
        umask 077
        echo "CBASE_JWT_SECRET=$(openssl rand -hex 32)"
        echo "CBASE_ADMIN_TOKEN=$(openssl rand -hex 32)"
        if [ "$(adapter_of "$L")" = phoenix ]; then echo "CBASE_ANON_KEY=$(openssl rand -hex 24)"; else echo "CBASE_ORIGIN_SECRET=$(openssl rand -hex 32)"; fi
    ) > "$f"
    chmod 600 "$f"
}

# lambda_cfn_input L ACTION BUCKET KEY IOT -> a 0600 file: create-stack's
# input, the secrets read from the secrets file inside python (never argv).
lambda_cfn_input() {
    local L=$1 action=$2 bucket=$3 key=$4 iot=$5 tdir in
    tdir=$(umask 077 && mktemp -d "$SECRET_DIR/cfn.XXXXXX")
    lambda_template "$L" "$tdir" || return 1
    in=$tdir/input.json
    python3 - "$L" "$(lstack "$L")" "$tdir/cbase.yaml" "$(lsecret "$L")" "$bucket" "$key" "$iot" "$PROJECT" "$STACK" "$in" "$(adapter_of "$L")" "$(lssm "$L")" << 'PY'
import json, sys
L, stack, tpl, sec, bucket, key, iot, project, bench, out, adapter, ssm = sys.argv[1:13]
s = dict(l.rstrip("\n").split("=", 1) for l in open(sec) if "=" in l)
p = {"CodeBucket": bucket, "CodeKey": key, "DomainName": stack + ".invalid", "FunctionName": stack,
     "TableName": stack + "-table", "AllowedOrigins": "*", "ActiveTable": "ondemand", "ColdNonce": "0"}
if adapter == "phoenix":
    p.update(JwtSecret=s["CBASE_JWT_SECRET"], AnonKey=s["CBASE_ANON_KEY"], AdminToken=s["CBASE_ADMIN_TOKEN"])
else:
    p.update(SecretsPrefix=ssm, OriginSecret=s["CBASE_ORIGIN_SECRET"], OriginEnforced="yes",
             AlarmEmail="", DistributionId="", IotEndpoint=iot)
doc = {"StackName": stack, "TemplateBody": open(tpl).read(), "Capabilities": ["CAPABILITY_IAM"],
       "Parameters": [{"ParameterKey": k, "ParameterValue": v} for k, v in p.items()],
       "Tags": [{"Key": "Project", "Value": project}, {"Key": "BenchStack", "Value": bench}, {"Key": "Name", "Value": stack}],
       "OnFailure": "DELETE"}
json.dump(doc, open(out, "w"))
PY
    echo "$in"
}

# lambda_ssm L: M3's two SecureStrings under its own prefix (the template reads them).
lambda_ssm() {
    local L=$1 stack name val tmp
    stack=$(lstack "$L")
    [ "$(adapter_of "$L")" = mqtt ] || return 0
    for name in jwt-secret admin-token; do
        guard_name "${stack}"
        if [ "${DRY:-0}" = 1 ]; then echo "DRY aws --region $R1 ssm put-parameter --name $(lssm "$L")$name --type SecureString --tags Project=$PROJECT (value from the secrets file)" >&2; continue; fi
        tmp=$(umask 077 && mktemp "$SECRET_DIR/ssm.XXXXXX")
        case $name in jwt-secret) val=CBASE_JWT_SECRET ;; admin-token) val=CBASE_ADMIN_TOKEN ;; esac
        python3 - "$(lssm "$L")$name" "$(lsecret "$L")" "$val" "$PROJECT" "$STACK" "$tmp" << 'PY'
import json, sys
name, sec, key, project, bench, out = sys.argv[1:7]
s = dict(l.rstrip("\n").split("=", 1) for l in open(sec) if "=" in l)
json.dump({"Name": name, "Value": s[key], "Type": "SecureString", "Overwrite": False,
           "Tags": [{"Key": "Project", "Value": project}, {"Key": "BenchStack", "Value": bench}]}, open(out, "w"))
PY
        aws --region "$R1" ssm put-parameter --cli-input-json "file://$tmp" > /dev/null
        rm -f "$tmp"
        log "lambda: ssm $(lssm "$L")$name written (SecureString)"
    done
}

# lambda_stack_create L BUCKET KEY: creates and waits (CloudFront takes 5 to 15 min).
lambda_stack_create() {
    local L=$1 bucket=$2 key=$3 stack iot in
    stack=$(lstack "$L")
    guard_name "$stack"
    iot=""
    if [ "$(adapter_of "$L")" = mqtt ]; then
        iot=$(ar "$R1" xxxx-ats.iot.us-east-1.amazonaws.com iot describe-endpoint --endpoint-type iot:Data-ATS --query endpointAddress --output text)
    fi
    if [ "${DRY:-0}" != 1 ] && aws --region "$R1" cloudformation describe-stacks --stack-name "$stack" > /dev/null 2>&1; then
        log "lambda: stack $stack exists (a resumed up.sh): waiting for it"
        aws --region "$R1" cloudformation wait stack-create-complete --stack-name "$stack" || { log "lambda: stack $stack did not complete"; return 1; }
        log "lambda: stack $stack created"
        return 0
    fi
    in=$(lambda_cfn_input "$L" create "$bucket" "$key" "$iot") || return 1
    if [ "${DRY:-0}" = 1 ]; then
        echo "DRY aws --region $R1 cloudformation create-stack --cli-input-json file://(0600 input: $stack, the patched template, secrets as NoEcho parameters)" >&2
        python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); print("DRY parameters:", " ".join(p["ParameterKey"] for p in d["Parameters"]), "tags:", d["Tags"])' "$in" >&2
        aws --region "$R1" cloudformation validate-template --template-body "file://$(dirname "$in")/cbase.yaml" --query Capabilities --output text >&2 && echo "DRY validate-template $L: ok" >&2
        rm -rf "$(dirname "$in")"
        return 0
    fi
    aws --region "$R1" cloudformation create-stack --cli-input-json "file://$in" --query StackId --output text > /dev/null
    rm -rf "$(dirname "$in")"
    log "lambda: stack $stack create started"
    aws --region "$R1" cloudformation wait stack-create-complete --stack-name "$stack" || { log "lambda: stack $stack did not complete"; return 1; }
    log "lambda: stack $stack created"
}

lambda_output() {   # lambda_output L KEY
    ar "$R1" "dry-$2" cloudformation describe-stacks --stack-name "$(lstack "$1")" --query "Stacks[0].Outputs[?OutputKey=='$2'].OutputValue" --output text
}

# lambda_stack_set L KEY=VALUE...: an update on the previous template, every other parameter kept.
# lambda_stack_set L KEY=VALUE...: changes parameters on the stack's template.
# BH_RETEMPLATE=1 also sends the template that the bench-stack patch makes now
# (after a change to the patch); the parameters not named keep their values.
lambda_stack_set() {
    local L=$1 stack keys k kv tmp tpl=(--use-previous-template) tdir=""
    shift
    stack=$(lstack "$L")
    guard_name "$stack"
    if [ "${DRY:-0}" = 1 ]; then echo "DRY aws --region $R1 cloudformation update-stack --stack-name $stack ${BH_RETEMPLATE:+(the patched template) }--parameters $* (the rest UsePreviousValue); wait stack-update-complete" >&2; return 0; fi
    if [ "${BH_RETEMPLATE:-0}" = 1 ]; then
        tdir=$(mktemp -d)
        lambda_template "$L" "$tdir" || return 1
        tpl=(--template-body "file://$tdir/cbase.yaml")
    fi
    keys=$(aws --region "$R1" cloudformation describe-stacks --stack-name "$stack" --query 'Stacks[0].Parameters[].ParameterKey' --output text)
    tmp=$(umask 077 && mktemp)
    python3 - "$keys" "$tmp" "$@" << 'PY'
import json, sys
keys, out, sets = sys.argv[1].split(), sys.argv[2], dict(a.split("=", 1) for a in sys.argv[3:])
ps = [{"ParameterKey": k, "ParameterValue": sets[k]} if k in sets else {"ParameterKey": k, "UsePreviousValue": True} for k in keys]
json.dump(ps, open(out, "w"))
PY
    aws --region "$R1" cloudformation update-stack --stack-name "$stack" "${tpl[@]}" --capabilities CAPABILITY_IAM --parameters "file://$tmp" > /dev/null
    rm -f "$tmp"
    [ -z "$tdir" ] || rm -rf "$tdir"
    aws --region "$R1" cloudformation wait stack-update-complete --stack-name "$stack" || { log "lambda: update of $stack ($*) did not complete"; return 1; }
    log "lambda: stack $stack set $*"
}

# Logs Insights over the function's log group, in [T0, T1] (epoch s). Prints the result rows as "field value".
lambda_insights() {   # lambda_insights L T0 T1 QUERY
    local L=$1 t0=$2 t1=$3 q=$4 id st n=0
    if [ "${DRY:-0}" = 1 ]; then echo "DRY-READ aws logs start-query /aws/lambda/$(lstack "$L") $t0..$t1: $q" >&2; return 0; fi
    id=$(aws --region "$R1" logs start-query --log-group-name "/aws/lambda/$(lstack "$L")" --start-time "$t0" --end-time "$t1" --query-string "$q" --query queryId --output text)
    while :; do
        sleep 2
        st=$(aws --region "$R1" logs get-query-results --query-id "$id" --query status --output text)
        case $st in Complete|Failed|Cancelled|Timeout) break ;; esac
        n=$((n + 1)); [ $n -lt 90 ] || break
    done
    aws --region "$R1" logs get-query-results --query-id "$id" --query 'results[][].[field,value]' --output text
    aws --region "$R1" logs get-query-results --query-id "$id" --query 'statistics.bytesScanned' --output text | awk '{ print "insights_bytes_scanned", $1 }'
}

# A CloudWatch sum over [T0, T1] (epoch s). SEARCH sums every series that matches.
cw_sum() {   # cw_sum T0 T1 EXPRESSION
    local t0=$1 t1=$2 e=$3 tmp
    if [ "${DRY:-0}" = 1 ]; then echo 0; return 0; fi
    tmp=$(mktemp)
    python3 - "$e" "$tmp" << 'PY'
import json, sys
json.dump([{"Id": "m", "Expression": "SUM(SEARCH('%s', 'Sum', 300))" % sys.argv[1].replace("'", "\\'"), "ReturnData": True}], open(sys.argv[2], "w"))
PY
    aws --region "$R1" cloudwatch get-metric-data --metric-data-queries "file://$tmp" --start-time "$t0" --end-time "$t1" \
        --query 'MetricDataResults[0].Values' --output text | tr '\t' '\n' | awk '$1 != "None" && $1 != "" { s += $1 } END { printf "%.0f\n", s + 0 }'
    rm -f "$tmp"
}

# lambda_report L RUN T0 T1 OUTFILE: the function's side of one run.
lambda_report() {
    local L=$1 run=$2 t0=$3 t1=$4 f=$5 fn tbl
    fn=$(lstack "$L")
    tbl=$(state_get "TABLE_$L")
    {
        echo "run $run function $fn table ${tbl:-ondemand} window_epoch_s $t0 $t1 (the whole run: sign-up, play and tail)"
        echo "note the function's CPU time cannot be seen; duration is wall time inside the function"
        lambda_insights "$L" "$t0" "$t1" 'filter @type = "REPORT" | stats count(*) as requests, sum(@billedDuration) as billed_ms, sum(@duration) as duration_ms, pct(@duration, 50) as duration_p50_ms, pct(@duration, 95) as duration_p95_ms, pct(@duration, 99) as duration_p99_ms, max(@duration) as duration_max_ms, count(@initDuration) as cold_starts, pct(@initDuration, 50) as init_p50_ms, max(@initDuration) as init_max_ms, max(@maxMemoryUsed) as max_memory_bytes'
        # Each expression goes into a variable first: an expression with braces
        # written inside "$(...)" inside an echo's quotes came out doubled.
        local e
        e="{AWS/Lambda,FunctionName} MetricName=\"Throttles\" FunctionName=\"$fn\""; printf 'lambda_throttles %s\n' "$(cw_sum "$t0" "$t1" "$e")"
        e="{AWS/Lambda,FunctionName} MetricName=\"Errors\" FunctionName=\"$fn\""; printf 'lambda_errors %s\n' "$(cw_sum "$t0" "$t1" "$e")"
        for t in "$fn-table" "$fn-table-shipped"; do
            e="{AWS/DynamoDB,TableName} MetricName=\"WriteThrottleEvents\" TableName=\"$t\""; printf 'ddb %s write_throttle_events %s\n' "$t" "$(cw_sum "$t0" "$t1" "$e")"
            e="{AWS/DynamoDB,TableName} MetricName=\"ReadThrottleEvents\" TableName=\"$t\""; printf 'ddb %s read_throttle_events %s\n' "$t" "$(cw_sum "$t0" "$t1" "$e")"
            e="{AWS/DynamoDB,TableName,GlobalSecondaryIndexName} MetricName=\"WriteThrottleEvents\" TableName=\"$t\""; printf 'ddb %s index_write_throttle_events %s\n' "$t" "$(cw_sum "$t0" "$t1" "$e")"
        done
    } > "$f"
}

# lambda_spend: the spend from the trip's start to now, from list prices and the
# trip's own metrics. Writes one line to spend.txt and prints the total.
lambda_spend() {
    local t0 t1 L fn h lreq lms wru rru cfr cfb amsg imsg logb scan box_h shipped_h total line run_min
    t0=$(state_get TRIP_T0)
    t1=$(date +%s)
    [ -n "$t0" ] || t0=$t1
    if [ "${DRY:-0}" = 1 ]; then echo "0.00"; return 0; fi
    box_h=$(awk -v a="$t0" -v b="$t1" 'BEGIN { printf "%.4f", (b - a) / 3600 }')
    lreq=0 lms=0 wru=0 rru=0 cfr=0 cfb=0 amsg=0 imsg=0 logb=0
    for L in $ROWS; do
        fn=$(lstack "$L")
        lreq=$((lreq + $(cw_sum "$t0" "$t1" "{AWS/Lambda,FunctionName} MetricName=\"Invocations\" FunctionName=\"$fn\"")))
        lms=$((lms + $(cw_sum "$t0" "$t1" "{AWS/Lambda,FunctionName} MetricName=\"Duration\" FunctionName=\"$fn\"")))
        # On-demand only: the shipped table is billed by the hour below. Index units are their own series.
        wru=$((wru + $(cw_sum "$t0" "$t1" "{AWS/DynamoDB,TableName} MetricName=\"ConsumedWriteCapacityUnits\" TableName=\"$fn-table\"")))
        wru=$((wru + $(cw_sum "$t0" "$t1" "{AWS/DynamoDB,TableName,GlobalSecondaryIndexName} MetricName=\"ConsumedWriteCapacityUnits\" TableName=\"$fn-table\"")))
        rru=$((rru + $(cw_sum "$t0" "$t1" "{AWS/DynamoDB,TableName} MetricName=\"ConsumedReadCapacityUnits\" TableName=\"$fn-table\"")))
        rru=$((rru + $(cw_sum "$t0" "$t1" "{AWS/DynamoDB,TableName,GlobalSecondaryIndexName} MetricName=\"ConsumedReadCapacityUnits\" TableName=\"$fn-table\"")))
        h=$(state_get "CF_ID_$L")
        if [ -n "$h" ]; then
            cfr=$((cfr + $(cw_sum "$t0" "$t1" "{AWS/CloudFront,DistributionId,Region} MetricName=\"Requests\" DistributionId=\"$h\"")))
            cfb=$((cfb + $(cw_sum "$t0" "$t1" "{AWS/CloudFront,DistributionId,Region} MetricName=\"BytesDownloaded\" DistributionId=\"$h\"")))
            cfb=$((cfb + $(cw_sum "$t0" "$t1" "{AWS/CloudFront,DistributionId,Region} MetricName=\"BytesUploaded\" DistributionId=\"$h\"")))
        fi
        h=$(state_get "WS_API_$L")
        [ -z "$h" ] || amsg=$((amsg + $(cw_sum "$t0" "$t1" "{AWS/ApiGateway,ApiId,Stage} MetricName=\"MessageCount\" ApiId=\"$h\"") + $(cw_sum "$t0" "$t1" "{AWS/ApiGateway,ApiId,Stage} MetricName=\"ConnectCount\" ApiId=\"$h\"")))
        logb=$((logb + $(cw_sum "$t0" "$t1" "{AWS/Logs,LogGroupName} MetricName=\"IncomingBytes\" LogGroupName=\"/aws/lambda/$fn\"")))
    done
    # IoT Core: the account's messages in this region (only the trip uses IoT here: the preflight checked).
    for m in PublishIn.Success PublishOut.Success Connect.Success Subscribe.Success; do
        imsg=$((imsg + $(cw_sum "$t0" "$t1" "{AWS/IoT,Protocol} MetricName=\"$m\"")))
    done
    scan=$(cat "$OUT"/lambda-scan-bytes 2>/dev/null | awk '{ s += $1 } END { print s + 0 }')
    run_min=$(awk '{ s += $1 } END { print s + 0 }' "$OUT/run-seat-minutes" 2>/dev/null || echo 0)
    shipped_h=$box_h   # the shipped tables exist from the stacks' creation to now: about the trip's hours
    line=$(awk -v bh="$box_h" -v lreq="$lreq" -v lms="$lms" -v wru="$wru" -v rru="$rru" -v cfr="$cfr" -v cfb="$cfb" \
        -v amsg="$amsg" -v imsg="$imsg" -v logb="$logb" -v scan="$scan" -v sh="$shipped_h" -v rm="$run_min" -v nrows="$(n_words $ROWS)" \
        -v pl="$P_LOAD_H" -v pi="$P_IPV4_H" -v pg="$P_GP3_GB_MONTH" -v gb="$GP3_GB" -v mem="$LAMBDA_MEM_GB" \
        -v prq="$P_LAMBDA_REQ_M" -v pgs="$P_LAMBDA_GBS" -v pw="$P_DDB_WRU_M" -v pr="$P_DDB_RRU_M" -v pwc="$P_DDB_WCU_H" -v prc="$P_DDB_RCU_H" \
        -v pcf="$P_CF_10K_HTTPS" -v pcb="$P_CF_GB_OUT" -v pam="$P_APIGW_MSG_M" -v pan="$P_APIGW_MIN_M" -v pim="$P_IOT_MSG_M" -v pin="$P_IOT_MIN_M" \
        -v plg="$P_LOGS_GB" -v psc="$P_INSIGHTS_GB" 'BEGIN {
        box = bh * (2 * pl + 2 * pi) + 2 * gb * pg * bh / 730
        lam = lreq / 1e6 * prq + (lms / 1000 + lreq * 0.001) * mem * pgs
        ddb = wru / 1e6 * pw + rru / 1e6 * pr + nrows * sh * (25 * pwc + 25 * prc)
        cf = cfr / 1e4 * pcf + cfb / 1e9 * pcb
        ws = amsg / 1e6 * pam + rm / 1e6 * pan + imsg / 1e6 * pim + rm / 1e6 * pin
        lg = logb / 1e9 * plg + scan / 1e9 * psc
        printf "total %.2f boxes %.3f lambda %.3f (req %d, ms %d) dynamodb %.3f (wru %d, rru %d) cloudfront %.3f (req %d) stream %.3f (apigw msg %d, iot msg %d) logs %.3f\n",
            box + lam + ddb + cf + ws + lg, box, lam, lreq, lms, ddb, wru, rru, cf, cfr, ws, amsg, imsg, lg }')
    echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) $line" >> "$OUT/spend.txt"
    echo "$line" | awk '{ print $2 }'
}

# lambda_cost_guard SPENT SHAPE: stops before a run that could cross the cap. The
# bound is the larger of the prior bound and 1.5 x the largest measured run of its
# kind; it is counted twice, since the metrics of the last run may still lag.
lambda_cost_guard() {
    local spent=$1 shape=$2 kind bound meas
    case $shape in sat*) kind=sat bound=$BOUND_SAT ;; *) kind=hum bound=$BOUND_HUM ;; esac
    meas=$(awk -v k="$kind" '$1 == k && $2 > m { m = $2 } END { print m + 0 }' "$OUT/run-cost" 2>/dev/null || echo 0)
    bound=$(awk -v b="$bound" -v m="$meas" 'BEGIN { x = 1.5 * m; if (x < b) x = b; printf "%.3f", x }')
    if awk -v s="$spent" -v b="$bound" -v c="$COST_CAP_USD" 'BEGIN { exit !(s + 2 * b > c) }'; then
        log "REFUSED: spent $spent USD + 2 x the next run's bound $bound USD passes the cap $COST_CAP_USD USD: the trip stops here"
        return 1
    fi
    log "cost: spent $spent USD; next $shape run bound $bound USD; cap $COST_CAP_USD USD"
}

# lambda_cost_estimate: the plan's cost before the launch, from the bounds.
lambda_cost_estimate() {
    local nsat nhum nshipped hours
    # shellcheck disable=SC2086
    nsat=$(( $(echo $SHAPES | tr ' ' '\n' | grep -c '^sat') * $(n_words $ROWS) * ROUNDS * $(n_words $ARMS) ))
    # shellcheck disable=SC2086
    nhum=$(( $(echo $SHAPES | tr ' ' '\n' | grep -c '^hum') * $(n_words $ROWS) * ROUNDS * $(n_words $ARMS) ))
    nshipped=$(( $(n_words $ROWS) * ROUNDS ))
    hours=$(awk -v r=$((nsat + nhum + nshipped)) -v s="$RUN_S" 'BEGIN { printf "%.2f", r * s / 3600 + 1.25 }')
    awk -v ns="$nsat" -v nh="$nhum" -v nx="$nshipped" -v bs="$BOUND_SAT" -v bh="$BOUND_HUM" -v h="$hours" -v pl="$P_LOAD_H" -v pi="$P_IPV4_H" -v nrows="$(n_words $ROWS)" \
        -v pwc="$P_DDB_WCU_H" -v prc="$P_DDB_RCU_H" 'BEGIN {
        box = h * (2 * pl + 2 * pi); ship = nrows * h * (25 * pwc + 25 * prc)
        printf "runs sat %d hum %d shipped %d, %.2f box hours (2 load boxes, no nano)\n", ns, nh, nx, h
        printf "sat runs %.2f (bound %.2f each)\nhum runs %.2f (bound %.2f each)\nshipped runs %.2f\nboxes %.2f\nshipped tables %.2f\n", ns * bs, bs, nh * bh, bh, nx * bh, box, ship
        printf "total_usd=%.2f\n", ns * bs + (nh + nx) * bh + box + ship }'
}
