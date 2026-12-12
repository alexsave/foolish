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
{
    echo "teardown $(date -u +%Y-%m-%dT%H:%M:%SZ) tag $TAG_KEY=$PROJECT stack=${STACK:-all} dry=${DRY:-0}"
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
if awk -v s="${STACK:+s$STACK}" 'NR > 1 && ($1 == s || (s == "" && $1 == "all")) && $4 != 0 { bad = 1 } END { exit bad }' "$TF"; then
    echo "TEARDOWN_OK" | tee -a "$TF"
    [ "${DRY:-0}" = 1 ] || rm -f "$STATE"
else
    echo "TEARDOWN_LEFT: run down.sh again" | tee -a "$TF"
    exit 1
fi
log "down: done"
