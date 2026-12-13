#!/bin/bash
# down.sh - deletes every resource tagged Project=foolish-bench, and only those,
# then proves it: results/trip1/teardown.txt counts what is left, per region and
# for the global services, and every count must be 0. Adapted from
# memtest/nano-2026-11/grav/down.sh.
#
#   DRY=1 scripts/aws/down.sh             prints every call, changes nothing
#   BH_STACK=k scripts/aws/down.sh        deletes stack k only (tag BenchStack=k, names foolish-bench-sK-)
#   scripts/aws/down.sh                   deletes every stack
# The CloudFront step waits for the disable (5 to 15 min), so run the stacks
# at once, in the background. The proof always counts every stack.
#
# It finds targets by the tag, not by state.env, so a lost state file still
# cleans up. Each target's tag AND name prefix are checked again just before
# its delete; a target without both is skipped and printed.
#
# THE LAMBDA TRIP (BH_STACK=lambda): first each foolish-bench-lambda-<M>
# CloudFormation stack (tagged, by name), which deletes everything it made, then
# M3's SSM parameters and any log group left under /aws/lambda/foolish-bench-lambda-,
# then the steps above (boxes, role, bucket). Its proof also counts Lambda,
# DynamoDB, API Gateway, IoT (authorizers, policies, rules), CloudFormation,
# CloudFront (distributions, functions, policies), SSM, Secrets Manager, log
# groups, alarms, SNS and schedules by name prefix, and EC2 in both regions.
# Run it with BH_STACK=lambda only: without BH_STACK it deletes every stack.
set -euo pipefail
# shellcheck source=common.sh
. "$(dirname "${BASH_SOURCE[0]}")/common.sh"
TF=$OUT/teardown.txt
[ "${DRY:-0}" = 1 ] && TF=$OUT/teardown.dry.txt
F_TAG="Name=tag:$TAG_KEY,Values=$PROJECT"
# F_STK narrows a list to the stack (one more filter, or none without BH_STACK).
if [ -n "$STACK" ]; then F_STK=("Name=tag:$STACK_KEY,Values=$STACK"); CF_STK=("Key=$STACK_KEY,Values=$STACK"); else F_STK=(); CF_STK=(); fi
words() { tr '\t' '\n' | grep -v -e '^None$' -e '^$' || true; }
ok_name() { case $1 in "$SPREFIX"*) return 0 ;; *) echo "SKIP $2 $1: the name lacks $SPREFIX"; return 1 ;; esac; }
# A dry run finds nothing to delete. BH_DRY_TARGETS=1 makes each list read give
# one fake target, so the delete paths print; BH_DRY_NAME sets the fake name the
# name check sees (a name without the prefix must be skipped).
fake() { if [ "${BH_DRY_TARGETS:-0}" = 1 ]; then echo "$1"; fi; }
FAKE_NAME=${BH_DRY_NAME:-${SPREFIX}dry}
log "down: start stack=${STACK:-all} dry=${DRY:-0}"

if [ "$STACK" = lambda ]; then
    # ---- the CloudFormation stacks, by name and tag; each takes its resources with it ----
    lpids=()
    for st in $(ar "$R1" "$(fake "${SPREFIX}M9")" cloudformation describe-stacks --query "Stacks[?starts_with(StackName, '$SPREFIX')].StackName" --output text | words); do
        ok_name "$st" stack || continue
        t=$(ar "$R1" "$PROJECT" cloudformation describe-stacks --stack-name "$st" --query "Stacks[0].Tags[?Key=='$TAG_KEY'].Value" --output text)
        [ "$t" = "$PROJECT" ] || { echo "SKIP stack $st: tag $t"; continue; }
        aw "$R1" cloudformation delete-stack --stack-name "$st"
        log "down: stack $st delete started (CloudFront takes 15 min or more)"
        if [ "${DRY:-0}" != 1 ]; then
            ( aws --region "$R1" cloudformation wait stack-delete-complete --stack-name "$st" && log "down: stack $st deleted" || log "down: stack $st did not delete: see its events" ) &
            lpids+=($!)
        fi
    done
    for p in ${lpids[@]+"${lpids[@]}"}; do wait "$p" || true; done
    # ---- M3's SSM parameters (the template does not make them) ----
    for n in $(ar "$R1" "$(fake "/${SPREFIX}dry/x")" ssm describe-parameters --parameter-filters "Key=Name,Option=BeginsWith,Values=/$(echo "$SPREFIX" | tr 'A-Z' 'a-z')" --query 'Parameters[].Name' --output text | words); do
        case $n in "/$SPREFIX"*|"/$(echo "$SPREFIX" | tr 'A-Z' 'a-z')"*) ;; *) echo "SKIP parameter $n"; continue ;; esac
        aw "$R1" ssm delete-parameter --name "$n" && log "down: parameter $n deleted"
    done
    # ---- log groups a function wrote after its stack's group went ----
    for g in $(ar "$R1" "$(fake "/aws/lambda/${SPREFIX}dry")" logs describe-log-groups --log-group-name-prefix "/aws/lambda/$SPREFIX" --query 'logGroups[].logGroupName' --output text | words); do
        case $g in "/aws/lambda/$SPREFIX"*) ;; *) echo "SKIP log group $g"; continue ;; esac
        aw "$R1" logs delete-log-group --log-group-name "$g" && log "down: log group $g deleted"
    done
fi

# ---- CloudFront (global): the tagged distributions only ----
CF_ARNS=$(ar "$R1" "$(fake arn:aws:cloudfront::0:distribution/EDRY)" resourcegroupstaggingapi get-resources --resource-type-filters cloudfront:distribution --tag-filters "Key=$TAG_KEY,Values=$PROJECT" ${CF_STK[@]+"${CF_STK[@]}"} --query 'ResourceTagMappingList[].ResourceARN' --output text | words)
for arn in $CF_ARNS; do
    id=${arn##*/}
    t=$(ar "$R1" "$PROJECT" cloudfront list-tags-for-resource --resource "$arn" --query "Tags.Items[?Key=='$TAG_KEY'].Value" --output text)
    c=$(ar "$R1" "$FAKE_NAME" cloudfront get-distribution --id "$id" --query Distribution.DistributionConfig.Comment --output text)
    [ "$t" = "$PROJECT" ] || { echo "SKIP distribution $id: tag $t"; continue; }
    ok_name "$c" distribution || continue
    if [ "${DRY:-0}" = 1 ]; then
        echo "DRY aws cloudfront get-distribution-config --id $id; set Enabled=false; update-distribution --if-match ETAG; wait distribution-deployed; delete-distribution --if-match ETAG"
        continue
    fi
    cfg=$(umask 077 && mktemp)
    aws cloudfront get-distribution-config --id "$id" > "$cfg"
    etag=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["ETag"])' "$cfg")
    enabled=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["DistributionConfig"]["Enabled"])' "$cfg")
    if [ "$enabled" = True ]; then
        python3 -c 'import json,sys; d=json.load(open(sys.argv[1]))["DistributionConfig"]; d["Enabled"]=False; json.dump(d, open(sys.argv[1]+".new","w"))' "$cfg"
        etag=$(aws cloudfront update-distribution --id "$id" --if-match "$etag" --distribution-config "file://$cfg.new" --query ETag --output text)
        log "down: distribution $id disabled; waiting for Deployed"
        aws cloudfront wait distribution-deployed --id "$id"
    fi
    rm -f "$cfg" "$cfg.new"
    etag=$(aws cloudfront get-distribution --id "$id" --query ETag --output text)
    aws cloudfront delete-distribution --id "$id" --if-match "$etag" && log "down: distribution $id deleted"
done

# ---- EC2, per region ----
for region in $R1 $R2; do
    ids=$(ar "$region" "$(fake i-DRY)" ec2 describe-instances --filters "$F_TAG" ${F_STK[@]+"${F_STK[@]}"} Name=instance-state-name,Values=pending,running,stopping,stopped --query 'Reservations[].Instances[].InstanceId' --output text | words)
    term=()
    for i in $ids; do
        n=$(ar "$region" "$FAKE_NAME" ec2 describe-instances --instance-ids "$i" --query "Reservations[0].Instances[0].Tags[?Key=='Name'].Value" --output text)
        ok_name "$n" instance || continue
        term+=("$i")
        log "down: $region terminate $i ($n), launched $(ar "$region" dry ec2 describe-instances --instance-ids "$i" --query 'Reservations[0].Instances[0].LaunchTime' --output text)"
    done
    if [ ${#term[@]} -gt 0 ]; then
        aw "$region" ec2 terminate-instances --instance-ids "${term[@]}" --query 'TerminatingInstances[].[InstanceId,CurrentState.Name]' --output text
        [ "${DRY:-0}" = 1 ] || aws --region "$region" ec2 wait instance-terminated --instance-ids "${term[@]}"
        log "down: $region boxes end (terminated) ${term[*]}"
    fi
    for v in $(ar "$region" "$(fake vol-DRY)" ec2 describe-volumes --filters "$F_TAG" ${F_STK[@]+"${F_STK[@]}"} Name=status,Values=available --query 'Volumes[].VolumeId' --output text | words); do
        n=$(ar "$region" "$FAKE_NAME" ec2 describe-volumes --volume-ids "$v" --query "Volumes[0].Tags[?Key=='Name'].Value" --output text)
        ok_name "$n" volume || continue
        aw "$region" ec2 delete-volume --volume-id "$v" && log "down: $region volume $v deleted"
    done
    for e in $(ar "$region" "$(fake eni-DRY)" ec2 describe-network-interfaces --filters "$F_TAG" ${F_STK[@]+"${F_STK[@]}"} Name=status,Values=available --query 'NetworkInterfaces[].NetworkInterfaceId' --output text | words); do
        n=$(ar "$region" "$FAKE_NAME" ec2 describe-network-interfaces --network-interface-ids "$e" --query "NetworkInterfaces[0].TagSet[?Key=='Name'].Value" --output text)
        ok_name "$n" eni || continue
        aw "$region" ec2 delete-network-interface --network-interface-id "$e" && log "down: $region ENI $e deleted"
    done
    # The srv SG's ingress names the r1 load SG, so the load SG can only go after it.
    # Each pass tries every SG left; a pass that deletes the srv SG frees the load SG for the next.
    sgs=()
    for sg in $(ar "$region" "$(fake sg-DRY)" ec2 describe-security-groups --filters "$F_TAG" ${F_STK[@]+"${F_STK[@]}"} --query 'SecurityGroups[].GroupId' --output text | words); do
        n=$(ar "$region" "$FAKE_NAME" ec2 describe-security-groups --group-ids "$sg" --query 'SecurityGroups[0].GroupName' --output text)
        ok_name "$n" security-group || continue
        sgs+=("$sg:$n")
    done
    for _ in 1 2 3 4 5 6 7 8; do
        [ ${#sgs[@]} -gt 0 ] || break
        left=()
        for e in "${sgs[@]}"; do
            if aw "$region" ec2 delete-security-group --group-id "${e%%:*}"; then log "down: $region SG ${e%%:*} (${e#*:}) deleted"; else left+=("$e"); fi
        done
        sgs=(${left[@]+"${left[@]}"})
        [ ${#sgs[@]} -eq 0 ] || sleep 5
    done
done

# ---- IAM (global): roles and profiles with the prefix AND the tag ----
for p in $(ar "$R1" "$(fake "$FAKE_NAME")" iam list-instance-profiles --query "InstanceProfiles[?starts_with(InstanceProfileName, '$SPREFIX')].InstanceProfileName" --output text | words); do
    t=$(ar "$R1" "$PROJECT" iam list-instance-profile-tags --instance-profile-name "$p" --query "Tags[?Key=='$TAG_KEY'].Value" --output text)
    [ "$t" = "$PROJECT" ] || { echo "SKIP profile $p: tag $t"; continue; }
    ok_name "$p" profile || continue
    for r in $(ar "$R1" "$(fake "$FAKE_NAME")" iam get-instance-profile --instance-profile-name "$p" --query 'InstanceProfile.Roles[].RoleName' --output text | words); do
        aw "$R1" iam remove-role-from-instance-profile --instance-profile-name "$p" --role-name "$r"
    done
    aw "$R1" iam delete-instance-profile --instance-profile-name "$p" && log "down: profile $p deleted"
done
for r in $(ar "$R1" "$(fake "$FAKE_NAME")" iam list-roles --query "Roles[?starts_with(RoleName, '$SPREFIX')].RoleName" --output text | words); do
    t=$(ar "$R1" "$PROJECT" iam list-role-tags --role-name "$r" --query "Tags[?Key=='$TAG_KEY'].Value" --output text)
    [ "$t" = "$PROJECT" ] || { echo "SKIP role $r: tag $t"; continue; }
    ok_name "$r" role || continue
    for a in $(ar "$R1" "$(fake arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore)" iam list-attached-role-policies --role-name "$r" --query 'AttachedPolicies[].PolicyArn' --output text | words); do
        aw "$R1" iam detach-role-policy --role-name "$r" --policy-arn "$a"
    done
    for pn in $(ar "$R1" "$(fake "${PREFIX}s3")" iam list-role-policies --role-name "$r" --query 'PolicyNames[]' --output text | words); do
        aw "$R1" iam delete-role-policy --role-name "$r" --policy-name "$pn"
    done
    aw "$R1" iam delete-role --role-name "$r" && log "down: role $r deleted"
done

# ---- S3 (global): buckets with the prefix AND the tag ----
for b in $(ar "$R1" "$(fake "$FAKE_NAME")" s3api list-buckets --query "Buckets[?starts_with(Name, '$SPREFIX')].Name" --output text | words); do
    t=$(ar "$R1" "$PROJECT" s3api get-bucket-tagging --bucket "$b" --query "TagSet[?Key=='$TAG_KEY'].Value" --output text 2>/dev/null || true)
    [ "$t" = "$PROJECT" ] || { echo "SKIP bucket $b: tag $t"; continue; }
    ok_name "$b" bucket || continue
    aw "$R1" s3 rm --only-show-errors --recursive "s3://$b/"
    aw "$R1" s3api delete-bucket --bucket "$b" && log "down: bucket $b deleted"
done

# ---- the proof: every stack, per stack and per region ----
cnt() { words | wc -l | tr -d ' '; }
proof() {   # proof SCOPE FILTERS... (EC2 filters) with NAMEPFX and CFTAGS set by the caller
    local scope=$1 region
    shift
    for region in $R1 $R2; do
        echo "$scope $region instances $(ar "$region" "" ec2 describe-instances --filters "$F_TAG" "$@" Name=instance-state-name,Values=pending,running,stopping,stopped,shutting-down --query 'Reservations[].Instances[].InstanceId' --output text | cnt)"
        echo "$scope $region volumes $(ar "$region" "" ec2 describe-volumes --filters "$F_TAG" "$@" --query 'Volumes[].VolumeId' --output text | cnt)"
        echo "$scope $region security_groups $(ar "$region" "" ec2 describe-security-groups --filters "$F_TAG" "$@" --query 'SecurityGroups[].GroupId' --output text | cnt)"
        echo "$scope $region enis $(ar "$region" "" ec2 describe-network-interfaces --filters "$F_TAG" "$@" --query 'NetworkInterfaces[].NetworkInterfaceId' --output text | cnt)"
    done
    echo "$scope global iam_roles $(ar "$R1" "" iam list-roles --query "Roles[?starts_with(RoleName, '$NAMEPFX')].RoleName" --output text | cnt)"
    echo "$scope global iam_instance_profiles $(ar "$R1" "" iam list-instance-profiles --query "InstanceProfiles[?starts_with(InstanceProfileName, '$NAMEPFX')].InstanceProfileName" --output text | cnt)"
    echo "$scope global s3_buckets $(ar "$R1" "" s3api list-buckets --query "Buckets[?starts_with(Name, '$NAMEPFX')].Name" --output text | cnt)"
    echo "$scope global cloudfront_distributions $(ar "$R1" "" resourcegroupstaggingapi get-resources --resource-type-filters cloudfront:distribution --tag-filters "Key=$TAG_KEY,Values=$PROJECT" ${CFTAGS[@]+"${CFTAGS[@]}"} --query 'ResourceTagMappingList[].ResourceARN' --output text | cnt)"
}
# The Lambda trip's proof: every service the trip touched, by the name prefix (and EC2 by the tag).
lproof() {
    local P=$SPREFIX region
    for region in $R1 $R2; do
        echo "lambda $region instances $(ar "$region" "" ec2 describe-instances --filters "$F_TAG" "Name=tag:$STACK_KEY,Values=lambda" Name=instance-state-name,Values=pending,running,stopping,stopped,shutting-down --query 'Reservations[].Instances[].InstanceId' --output text | cnt)"
        echo "lambda $region volumes $(ar "$region" "" ec2 describe-volumes --filters "$F_TAG" "Name=tag:$STACK_KEY,Values=lambda" --query 'Volumes[].VolumeId' --output text | cnt)"
        echo "lambda $region security_groups $(ar "$region" "" ec2 describe-security-groups --filters "$F_TAG" "Name=tag:$STACK_KEY,Values=lambda" --query 'SecurityGroups[].GroupId' --output text | cnt)"
        echo "lambda $region security_groups_by_name $(ar "$region" "" ec2 describe-security-groups --query "SecurityGroups[?starts_with(GroupName, '$P')].GroupId" --output text | cnt)"
        echo "lambda $region instances_by_name $(ar "$region" "" ec2 describe-instances --filters "Name=tag:Name,Values=$P*" Name=instance-state-name,Values=pending,running,stopping,stopped,shutting-down --query 'Reservations[].Instances[].InstanceId' --output text | cnt)"
    done
    echo "lambda $R1 lambda_functions $(ar "$R1" "" lambda list-functions --query "Functions[?starts_with(FunctionName, '$P')].FunctionName" --output text | cnt)"
    echo "lambda $R1 dynamodb_tables $(ar "$R1" "" dynamodb list-tables --query "TableNames[?starts_with(@, '$P')]" --output text | cnt)"
    echo "lambda $R1 apigateway_rest $(ar "$R1" "" apigateway get-rest-apis --query "items[?starts_with(name, '$P')].id" --output text | cnt)"
    echo "lambda $R1 apigateway_v2 $(ar "$R1" "" apigatewayv2 get-apis --query "Items[?starts_with(Name, '$P')].ApiId" --output text | cnt)"
    echo "lambda $R1 iot_authorizers $(ar "$R1" "" iot list-authorizers --query "authorizers[?starts_with(authorizerName, '$P')].authorizerName" --output text | cnt)"
    echo "lambda $R1 iot_policies $(ar "$R1" "" iot list-policies --query "policies[?starts_with(policyName, '$P')].policyName" --output text | cnt)"
    echo "lambda $R1 iot_rules $(ar "$R1" "" iot list-topic-rules --query "rules[?starts_with(ruleName, 'foolish_bench')].ruleName" --output text | cnt)"
    echo "lambda $R1 cloudformation_stacks $(ar "$R1" "" cloudformation list-stacks --query "StackSummaries[?starts_with(StackName, '$P') && StackStatus != 'DELETE_COMPLETE'].StackName" --output text | cnt)"
    echo "lambda global cloudfront_distributions_tagged $(ar "$R1" "" resourcegroupstaggingapi get-resources --resource-type-filters cloudfront:distribution --tag-filters "Key=$TAG_KEY,Values=$PROJECT" "Key=$STACK_KEY,Values=lambda" --query 'ResourceTagMappingList[].ResourceARN' --output text | cnt)"
    echo "lambda global cloudfront_distributions_by_comment $(ar "$R1" "" cloudfront list-distributions --query "DistributionList.Items[?contains(Comment, '$P')].Id" --output text | cnt)"
    echo "lambda global cloudfront_functions $(ar "$R1" "" cloudfront list-functions --query "FunctionList.Items[?starts_with(Name, '$P')].Name" --output text | cnt)"
    echo "lambda global cloudfront_cache_policies $(ar "$R1" "" cloudfront list-cache-policies --type custom --query "CachePolicyList.Items[?starts_with(CachePolicy.CachePolicyConfig.Name, '$P')].CachePolicy.Id" --output text | cnt)"
    echo "lambda global cloudfront_response_policies $(ar "$R1" "" cloudfront list-response-headers-policies --type custom --query "ResponseHeadersPolicyList.Items[?starts_with(ResponseHeadersPolicy.ResponseHeadersPolicyConfig.Name, '$P')].ResponseHeadersPolicy.Id" --output text | cnt)"
    echo "lambda global s3_buckets $(ar "$R1" "" s3api list-buckets --query "Buckets[?starts_with(Name, '$P')].Name" --output text | cnt)"
    echo "lambda global iam_roles $(ar "$R1" "" iam list-roles --query "Roles[?starts_with(RoleName, '$P')].RoleName" --output text | cnt)"
    echo "lambda global iam_instance_profiles $(ar "$R1" "" iam list-instance-profiles --query "InstanceProfiles[?starts_with(InstanceProfileName, '$P')].InstanceProfileName" --output text | cnt)"
    echo "lambda $R1 ssm_parameters $(ar "$R1" "" ssm describe-parameters --parameter-filters "Key=Name,Option=BeginsWith,Values=/$P" --query 'Parameters[].Name' --output text | cnt)"
    echo "lambda $R1 ssm_parameters_lower $(ar "$R1" "" ssm describe-parameters --parameter-filters "Key=Name,Option=BeginsWith,Values=/$(echo "$P" | tr 'A-Z' 'a-z')" --query 'Parameters[].Name' --output text | cnt)"
    echo "lambda $R1 secretsmanager_secrets $(ar "$R1" "" secretsmanager list-secrets --query "SecretList[?starts_with(Name, '$P')].Name" --output text | cnt)"
    echo "lambda $R1 log_groups $(ar "$R1" "" logs describe-log-groups --log-group-name-prefix "/aws/lambda/$P" --query 'logGroups[].logGroupName' --output text | cnt)"
    echo "lambda $R1 cloudwatch_alarms $(ar "$R1" "" cloudwatch describe-alarms --alarm-name-prefix "$P" --query 'MetricAlarms[].AlarmName' --output text | cnt)"
    echo "lambda $R1 sns_topics $(ar "$R1" "" sns list-topics --query "Topics[?contains(TopicArn, ':$P')].TopicArn" --output text | cnt)"
    # Every distribution of the account, the trip's or not: production's count before the trip was 5.
    echo "info global cloudfront_distributions_all $(ar "$R1" "" cloudfront list-distributions --query 'DistributionList.Items[].Id' --output text | cnt)"
    echo "lambda $R1 scheduler_schedules $(ar "$R1" "" scheduler list-schedules --name-prefix "$P" --query 'Schedules[].Name' --output text | cnt)"
}
# The Supabase trip's proof (BH_STACK=sb): EC2 in both regions by the tag and by the name,
# IAM and S3 by the name, the foolish-bench-* Supabase projects by name, and two
# info lines: every CloudFront distribution of the account (production has 5) and
# the vCPU running in us-east-1 (production's 2 and any other trip's).
sbproof() {
    local P=$SPREFIX region
    for region in $R1 $R2; do
        echo "sb $region instances $(ar "$region" "" ec2 describe-instances --filters "$F_TAG" "Name=tag:$STACK_KEY,Values=sb" Name=instance-state-name,Values=pending,running,stopping,stopped,shutting-down --query 'Reservations[].Instances[].InstanceId' --output text | cnt)"
        echo "sb $region instances_by_name $(ar "$region" "" ec2 describe-instances --filters "Name=tag:Name,Values=$P*" Name=instance-state-name,Values=pending,running,stopping,stopped,shutting-down --query 'Reservations[].Instances[].InstanceId' --output text | cnt)"
        echo "sb $region volumes $(ar "$region" "" ec2 describe-volumes --filters "$F_TAG" "Name=tag:$STACK_KEY,Values=sb" --query 'Volumes[].VolumeId' --output text | cnt)"
        echo "sb $region security_groups $(ar "$region" "" ec2 describe-security-groups --query "SecurityGroups[?starts_with(GroupName, '$P')].GroupId" --output text | cnt)"
        echo "sb $region enis $(ar "$region" "" ec2 describe-network-interfaces --filters "$F_TAG" "Name=tag:$STACK_KEY,Values=sb" --query 'NetworkInterfaces[].NetworkInterfaceId' --output text | cnt)"
        echo "sb $region addresses $(ar "$region" "" ec2 describe-addresses --filters "$F_TAG" "Name=tag:$STACK_KEY,Values=sb" --query 'Addresses[].AllocationId' --output text | cnt)"
    done
    echo "sb global iam_roles $(ar "$R1" "" iam list-roles --query "Roles[?starts_with(RoleName, '$P')].RoleName" --output text | cnt)"
    echo "sb global iam_instance_profiles $(ar "$R1" "" iam list-instance-profiles --query "InstanceProfiles[?starts_with(InstanceProfileName, '$P')].InstanceProfileName" --output text | cnt)"
    echo "sb global s3_buckets $(ar "$R1" "" s3api list-buckets --query "Buckets[?starts_with(Name, '$P')].Name" --output text | cnt)"
    if [ "${DRY:-0}" = 1 ]; then echo "sb supabase supabase_projects 0"; else
        echo "sb supabase supabase_projects $(BH_WORK=${BH_WORK:-/nonexistent} "$BH/scripts/sb_hosted.sh" list | cnt)"; fi
    echo "info global cloudfront_distributions_all $(ar "$R1" "" cloudfront list-distributions --query 'DistributionList.Items[].Id' --output text | cnt)"
    echo "info $R1 vcpu_running $(vcpus_running "$R1")"
}
{
    echo "teardown $(date -u +%Y-%m-%dT%H:%M:%SZ) tag $TAG_KEY=$PROJECT stack=${STACK:-all} dry=${DRY:-0}"
    [ "$STACK" != lambda ] || lproof
    [ "$STACK" != sb ] || sbproof
    for k in $(seq 1 "$NSTACKS"); do
        NAMEPFX=${PREFIX}s$k-
        CFTAGS=("Key=$STACK_KEY,Values=$k")
        proof "s$k" "Name=tag:$STACK_KEY,Values=$k"
    done
    NAMEPFX=$PREFIX
    CFTAGS=()
    proof all
} > "$TF"
cat "$TF"
# With BH_STACK the proof must be 0 for that stack (the others may still run); without it, for all.
SCOPE=${STACK:+s$STACK}
[ "$STACK" != lambda ] || SCOPE=lambda
[ "$STACK" != sb ] || SCOPE=sb
if awk -v s="$SCOPE" 'NR > 1 && ($1 == s || (s == "" && $1 == "all")) && $4 != 0 { bad = 1 } END { exit bad }' "$TF"; then
    echo "TEARDOWN_OK" | tee -a "$TF"
    [ "${DRY:-0}" = 1 ] || rm -f "$STATE"
else
    echo "TEARDOWN_LEFT: run down.sh again" | tee -a "$TF"
    exit 1
fi
log "down: done"
