#!/bin/bash
# up.sh - trip 1's boxes and front door, adapted from memtest/nano-2026-11/grav/up.sh.
#
#   BH_STACK=k BH_WORK=<scratch dir with the builds> DRY=1 scripts/aws/up.sh   prints every call, changes nothing
#   BH_STACK=k BH_WORK=<scratch dir with the builds> scripts/aws/up.sh         makes stack k (after the go)
#
# Makes one stack, all named foolish-bench-sK-* and tagged Project=foolish-bench
# and BenchStack=K (the trip runs stacks 1..3 at once, one round each):
#   a bucket (us-east-1) with the box scripts, the 4 servers and the 4 Linux clients
#   a role and instance profile (SSM, and that bucket only)
#   us-east-1: the server SG (8080 from CloudFront's origin-facing prefix list and the r1 load SG),
#              a load SG (no ingress), the t4g.nano (CpuCredits=unlimited) and a c7g.2xlarge
#   us-west-2: a load SG (no ingress) and a c7g.2xlarge
#   a CloudFront distribution (*.cloudfront.net): origin the nano's public DNS name,
#              port 8080, HTTP, header X-Cbase-Origin, nothing cached, every viewer
#              header but Host forwarded, viewers HTTPS only (production's vm.yaml at M4..M7)
# Every box halts itself after 150 min (shutdown -h +150, re-armed before each
# run) and terminates on halt. Writes ids to results/trip1/sK/state.env and times to results/trip1/sK/trip.log.
#
# THE LAMBDA TRIP (BH_STACK=lambda, rows M2 and M3; lambda.sh): no nano and no
# server SG. After the preflight it makes the bucket (the box scripts, the
# clients and the two Lambda zips), the secrets (and M3's SSM parameters), one
# CloudFormation stack a milestone from the commit's template with its bench
# patch (both at once), then the role and the two load boxes.
set -euo pipefail
# shellcheck source=common.sh
. "$(dirname "${BASH_SOURCE[0]}")/common.sh"
# shellcheck source=lambda.sh
. "$(dirname "${BASH_SOURCE[0]}")/lambda.sh"
need_stack
A=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
: "${BH_WORK:?set BH_WORK to the scratch directory that holds the builds}"

# BH_RESUME=1 (the Lambda trip): an up.sh that stopped part way runs again on the same names;
# the bucket and the stacks that exist are kept (create-bucket and the stack step take them as they are).
if [ "${DRY:-0}" != 1 ] && [ -s "$STATE" ] && [ "${BH_RESUME:-0} $STACK" != "1 lambda" ]; then echo "up: $STATE exists: run down.sh first"; exit 1; fi
[ "${DRY:-0}" = 1 ] && STATE=$OUT/state.dry.env && rm -f "$STATE"
SUF=""
[ "${BH_RESUME:-0}" != 1 ] || SUF=$(state_get SUF)
[ -n "$SUF" ] || SUF=$(openssl rand -hex 3)
BUCKET=${SPREFIX}$SUF
ROLE=${SPREFIX}role-$SUF
SG_SRV=${SPREFIX}srv-$SUF
SG_LOAD=${SPREFIX}load-$SUF
CF_NAME=${SPREFIX}cf-$SUF
for n in "$BUCKET" "$ROLE" "$SG_SRV" "$SG_LOAD" "$CF_NAME" "${SPREFIX}srv" "${SPREFIX}load-r1" "${SPREFIX}load-r2"; do guard_name "$n"; done
for L in $ROWS; do [ "$(kind_of "$L")" != lambda ] || guard_name "$(lstack "$L")"; done

# ---- before any write: the inputs, the cost, the secret ----
M=$BH/scripts/milestones.txt
PKG=$(mktemp -d)
ZD=$(mktemp -d)   # the Lambda zips: to the bucket's code/, not to the boxes
trap 'rm -rf "$PKG" "$ZD"' EXIT
mkdir -p "$PKG/bin"
[ "${DRY:-0}" != 1 ] || SECRET_DIR=$ZD/secret_dry   # a dry run makes no real secret
KIND=$(trip_kind) || exit 2
if [ "$KIND" = sb ]; then
    # THE SUPABASE TRIP: no binary from the Mac. pkg/sbsrc.tar.xz holds this tree's c_base,
    # foolish/c (c_base's Makefile reads its source list), shared and harness and each row's checked archive (build_client_sb.sh, build_client.sh);
    # each load box builds every client at boot with pkg/build_sb.sh (run.sh check compares them).
    REPO=$(git -C "$BH" rev-parse --show-toplevel)
    SS=$PKG/sbsrc
    mkdir -p "$SS/repo/foolish/docs/bench-history" "$SS/k"
    tar cf - -C "$REPO" --exclude=c_base/build --exclude=c_base/dist --exclude=foolish/c/build c_base shared foolish/c | tar xf - -C "$SS/repo"
    cp -R "$BH/harness" "$SS/repo/foolish/docs/bench-history/harness"
    : > "$SS/rows.txt"
    for L in $ROWS; do
        C=$(awk -v l="$L" '$1 == l { print $2 }' "$M")
        AD=$(adapter_of "$L")
        [ -n "$C" ] || { echo "up: no milestone $L"; exit 2; }
        grep -q "^source_files_equal_commit\|^commit " "$BH_WORK/$C/build_info.txt" 2> /dev/null || { echo "up: run build_client_sb.sh (or build_client.sh) $C first"; exit 1; }
        echo "$C $AD" >> "$SS/rows.txt"
        if [ -d "$BH_WORK/$C/src" ]; then
            mkdir -p "$SS/k/$C"
            tar cf - -C "$BH_WORK/$C/src" --exclude=build --exclude='*.o' --exclude='*.d' . | tar xf - -C "$SS/k/$C"
        fi
    done
    tar cJf "$PKG/sbsrc.tar.xz" -C "$PKG" sbsrc
    rm -rf "$SS"
    cp "$A/pkg/build_sb.sh" "$PKG/"
    shasum -a 256 "$PKG/sbsrc.tar.xz" | sed 's|  .*/| |' > "$PKG/sbsrc.sha256"
    log "up: sbsrc.tar.xz $(cut -d' ' -f1 "$PKG/sbsrc.sha256") rows $ROWS"
fi
for L in $ROWS; do
    [ "$KIND" != sb ] || break
    C=$(awk -v l="$L" '$1 == l { print $2 }' "$M")
    [ -n "$C" ] || { echo "up: no milestone $L"; exit 2; }
    if [ "$KIND" = express ]; then
        # M-6: the commit's tree with its node_modules, and node's own Linux build (build_server_express.sh).
        EB=$BH_WORK/$C/express_build.txt
        T=$BH_WORK/$C/m6-src.tar.xz
        N=$BH_WORK/node/node-v20.19.3-linux-arm64.tar.xz
        K=$BH_WORK/$C/bin/bh-client-linux-arm64
        [ -f "$EB" ] && [ -f "$T" ] && [ -f "$N" ] && [ -f "$K" ] || { echo "up: run build_server_express.sh and build_client_express.sh $C"; exit 1; }
        grep -q "^sha256 m6-src.tar.xz $(shasum -a 256 "$T" | cut -d' ' -f1)\$" "$EB" || { echo "up: $T is not the one express_build.txt records"; exit 1; }
        grep -q "^sha256 node-v20.19.3-linux-arm64.tar.xz $(shasum -a 256 "$N" | cut -d' ' -f1) " "$EB" || { echo "up: $N is not the one express_build.txt records"; exit 1; }
        cp "$T" "$PKG/bin/m6-src-$C.tar.xz"
        cp "$N" "$PKG/bin/node-v20.19.3-linux-arm64.tar.xz"
        cp "$EB" "$PKG/express_build-$C.txt"
        cp "$K" "$PKG/bin/bh-client-$C"
        continue
    fi
    K=$BH_WORK/$C/bin/bh-client-linux-arm64
    if [ "$KIND" = lambda ]; then
        # The Lambda eras: the stack runs the zip (checked against its oracle), the boxes run the client and bh-cold.
        Z=$(lambda_zip "$L") || exit 1
        cp "$Z" "$ZD/zip-$L.zip"
        [ -f "$K" ] && [ -f "$BH_WORK/$C/bin/bh-cold-linux-arm64" ] || { echo "up: $K or bh-cold is missing: run build_client.sh and build_client_linux.sh $C $(adapter_of "$L")"; exit 1; }
        cp "$K" "$PKG/bin/bh-client-$C"
        cp "$BH_WORK/$C/bin/bh-cold-linux-arm64" "$PKG/bin/bh-cold"
        continue
    fi
    S=$BH_WORK/$C/bin/cbase-serve-linux-arm64
    want=$(awk -v l="$L" '$1 == "NANO_SHA256" && $2 == l { print $3 }' "$M")
    [ -f "$S" ] && [ "$(shasum -a 256 "$S" | cut -d' ' -f1)" = "$want" ] || { echo "up: $S is missing or not milestones.txt's $want"; exit 1; }
    [ -f "$K" ] || { echo "up: $K is missing: run build_client.sh and build_client_linux.sh $C"; exit 1; }
    cp "$S" "$PKG/bin/cbase-$C"
    cp "$K" "$PKG/bin/bh-client-$C"
done
# The run tools (bh_merge.c, bh_summary.c, bh_cpu.c: one source for every era), from the newest row's build.
for t in bh-merge bh-summary bh-cpu; do
    [ "$KIND" != sb ] || break
    [ -f "$BH_WORK/$C/bin/$t-linux-arm64" ] || { echo "up: $BH_WORK/$C/bin/$t-linux-arm64 is missing: run build_client_linux.sh $C"; exit 1; }
    cp "$BH_WORK/$C/bin/$t-linux-arm64" "$PKG/bin/$t"
done
if [ "$KIND" = sb ]; then : > "$PKG/bin/SHA256SUMS"; else (cd "$PKG/bin" && shasum -a 256 -- * > SHA256SUMS); fi
cp "$A/pkg/srv.sh" "$A/pkg/load.sh" "$A/pkg/irq.sh" "$M" "$PKG/"
[ "$KIND" != sb ] || cp "$BH/scripts/sb_probe.sh" "$PKG/"
if [ "$KIND" = sb ]; then
    # The cap ($BH_COST_CAP_USD, 10 for this trip) is held before each run (run.sh, sb_spend).
    vcpu_guard
elif [ "$KIND" = lambda ]; then
    # The estimate from the per-run bounds; the cap itself is held before each run (run.sh, lambda_cost_guard).
    lambda_cost_estimate | tee -a "$LOG"
    vcpu_guard
    lambda_preflight
else
    cost_guard
    vcpu_guard
fi

# The origin secret: CloudFront sends it, the nano checks it. It lives outside every worktree.
# (The Supabase trip has no origin: the file is made and never sent anywhere but the bucket.)
if [ "${DRY:-0}" = 1 ]; then OSEC=$PKG/origin_secret_dry; else mkdir -p "$SECRET_DIR" && chmod 700 "$SECRET_DIR"; OSEC=$SECRET_DIR/origin_secret_$SUF; fi
(umask 077 && openssl rand -hex 32 > "$OSEC")

log "up: stack $STACK start suffix=$SUF dry=${DRY:-0}"
state_set SUF "$SUF"
[ -n "$(state_get TRIP_T0)" ] || state_set TRIP_T0 "$(date +%s)"

# ---- the AMIs, resolved once and kept by id ----
AMI1=$(ar "$R1" ami-DRY1 ssm get-parameter --name /aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-arm64 --query Parameter.Value --output text)
AMI2=$(ar "$R2" ami-DRY2 ssm get-parameter --name /aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-arm64 --query Parameter.Value --output text)
state_set AMI1 "$AMI1"
state_set AMI2 "$AMI2"
log "up: AL2023 arm64 AMI $R1=$AMI1 $R2=$AMI2"

# ---- the bucket ----
aw "$R1" s3api create-bucket --bucket "$BUCKET" > /dev/null
state_set BUCKET "$BUCKET"
aw "$R1" s3api put-bucket-tagging --bucket "$BUCKET" --tagging "TagSet=[{Key=$TAG_KEY,Value=$PROJECT},{Key=$STACK_KEY,Value=$STACK}]"
aw "$R1" s3api put-public-access-block --bucket "$BUCKET" --public-access-block-configuration BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
aw "$R1" s3 cp --only-show-errors --recursive "$PKG" "s3://$BUCKET/pkg/"
aw "$R1" s3 cp --only-show-errors "$OSEC" "s3://$BUCKET/secret/origin_secret"

# ---- the Lambda stacks (lambda.sh), before the boxes: the boxes read their targets at boot ----
if [ "$KIND" = lambda ]; then
    pids=()
    for L in $ROWS; do
        lambda_secrets "$L"
        Z=$ZD/zip-$L.zip
        KEY=code/$L-$(shasum -a 256 "$Z" | cut -c1-16).zip
        aw "$R1" s3 cp --only-show-errors "$Z" "s3://$BUCKET/$KEY"
        lambda_ssm "$L"
        lambda_stack_create "$L" "$BUCKET" "$KEY" > "$OUT/stack-$L.log" 2>&1 &
        pids+=($!)
    done
    for p in "${pids[@]}"; do wait "$p" || { cat "$OUT"/stack-*.log; log "up: a stack failed: run down.sh"; exit 1; }; done
    cat "$OUT"/stack-*.log
    for L in $ROWS; do
        FN=$(lambda_output "$L" FunctionUrl)
        FN_HOST=$(echo "$FN" | sed -E 's|^https://([^/]*)/?.*|\1|')
        CFD=$(lambda_output "$L" DistributionDomain)
        state_set "FN_HOST_$L" "$FN_HOST"
        state_set "CF_DOMAIN_$L" "$CFD"
        state_set "CF_ID_$L" "$(ar "$R1" EDRY cloudformation describe-stack-resource --stack-name "$(lstack "$L")" --logical-resource-id Distribution --query StackResourceDetail.PhysicalResourceId --output text)"
        state_set "TABLE_$L" ondemand
        if [ "$(adapter_of "$L")" = phoenix ]; then
            WSU=$(lambda_output "$L" WebSocketUrl)                       # wss://<api>.execute-api.<region>.amazonaws.com/prod
            SH=$(echo "$WSU" | sed -E 's|^wss://([^/]*)/.*|\1|')
            SP=/$(echo "$WSU" | sed -E 's|^wss://[^/]*/||')
            state_set "WS_API_$L" "${SH%%.*}"
            sec=anon CK=CBASE_ANON_KEY
        else
            SH=$(ar "$R1" xxxx-ats.iot.us-east-1.amazonaws.com iot describe-endpoint --endpoint-type iot:Data-ATS --query endpointAddress --output text)
            SP="/mqtt?x-amz-customauthorizer-name=$(lambda_output "$L" IotAuthorizerName)"
            sec=origin CK=CBASE_ORIGIN_SECRET
        fi
        # The targets a load box needs (no secret in it), and the one secret it needs, each its own object.
        printf 'ADAPTER=%s\nFN_HOST=%s\nCF_HOST=%s\nSTREAM_HOST=%s\nSTREAM_PATH=%s\n' "$(adapter_of "$L")" "$FN_HOST" "$CFD" "$SH" "$SP" > "$PKG/lambda-$L.env"
        log "up: $L function $FN_HOST, CloudFront $CFD, stream direct $SH$SP"
        aw "$R1" s3 cp --only-show-errors "$PKG/lambda-$L.env" "s3://$BUCKET/pkg/lambda-$L.env"
        SECF=$(umask 077 && mktemp "$SECRET_DIR/sec.XXXXXX")
        [ "${DRY:-0}" = 1 ] || lsecret_get "$L" "$CK" > "$SECF"
        aw "$R1" s3 cp --only-show-errors "$SECF" "s3://$BUCKET/secret/$sec-$L"
        rm -f "$SECF"
    done
fi

# ---- the role ----
POL=$(mktemp)
echo '{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Principal":{"Service":"ec2.amazonaws.com"},"Action":"sts:AssumeRole"}]}' > "$POL"
aw "$R1" iam create-role --role-name "$ROLE" --tags "Key=$TAG_KEY,Value=$PROJECT" "Key=$STACK_KEY,Value=$STACK" --assume-role-policy-document "file://$POL" > /dev/null
state_set ROLE "$ROLE"
aw "$R1" iam attach-role-policy --role-name "$ROLE" --policy-arn arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore
echo "{\"Version\":\"2012-10-17\",\"Statement\":[{\"Effect\":\"Allow\",\"Action\":[\"s3:GetObject\",\"s3:PutObject\",\"s3:ListBucket\"],\"Resource\":[\"arn:aws:s3:::$BUCKET\",\"arn:aws:s3:::$BUCKET/*\"]}]}" > "$POL"
aw "$R1" iam put-role-policy --role-name "$ROLE" --policy-name "${PREFIX}s3" --policy-document "file://$POL"
rm -f "$POL"
aw "$R1" iam create-instance-profile --instance-profile-name "$ROLE" --tags "Key=$TAG_KEY,Value=$PROJECT" "Key=$STACK_KEY,Value=$STACK" > /dev/null
aw "$R1" iam add-role-to-instance-profile --instance-profile-name "$ROLE" --role-name "$ROLE"
[ "${DRY:-0}" = 1 ] || sleep 10   # the profile reaches EC2

# ---- the security groups (default VPCs) ----
VPC1=$(ar "$R1" vpc-DRY1 ec2 describe-vpcs --filters Name=is-default,Values=true --query 'Vpcs[0].VpcId' --output text)
VPC2=$(ar "$R2" vpc-DRY2 ec2 describe-vpcs --filters Name=is-default,Values=true --query 'Vpcs[0].VpcId' --output text)
SUB1=$(ar "$R1" subnet-DRY1 ec2 describe-subnets --filters Name=vpc-id,Values="$VPC1" Name=default-for-az,Values=true Name=availability-zone,Values=us-east-1a --query 'Subnets[0].SubnetId' --output text)
SUB2=$(ar "$R2" subnet-DRY2 ec2 describe-subnets --filters Name=vpc-id,Values="$VPC2" Name=default-for-az,Values=true Name=availability-zone,Values=us-west-2a --query 'Subnets[0].SubnetId' --output text)
PL=$(ar "$R1" pl-DRYCF ec2 describe-managed-prefix-lists --filters Name=prefix-list-name,Values=com.amazonaws.global.cloudfront.origin-facing --query 'PrefixLists[0].PrefixListId' --output text)
SGL1=$(awv "$R1" sg-DRYL1 ec2 create-security-group --group-name "$SG_LOAD" --description "foolish-bench load: no ingress" --vpc-id "$VPC1" --tag-specifications "$(tagspec security-group "$SG_LOAD")" --query GroupId --output text)
state_set SG_LOAD1 "$SGL1"
SGL2=$(awv "$R2" sg-DRYL2 ec2 create-security-group --group-name "$SG_LOAD" --description "foolish-bench load: no ingress" --vpc-id "$VPC2" --tag-specifications "$(tagspec security-group "$SG_LOAD")" --query GroupId --output text)
state_set SG_LOAD2 "$SGL2"

if [ "$KIND" != lambda ] && [ "$KIND" != sb ]; then
SGS=$(awv "$R1" sg-DRYSRV ec2 create-security-group --group-name "$SG_SRV" --description "foolish-bench server: 8080 from CloudFront and the r1 load box" --vpc-id "$VPC1" --tag-specifications "$(tagspec security-group "$SG_SRV")" --query GroupId --output text)
state_set SG_SRV "$SGS"
# The server's ports (8080 for cbase; 3009 and 3001 for M-6) from CloudFront (arm r2's path)
# and from the us-east-1 load box (arm r1 goes direct, as the origin sees CloudFront).
# The CloudFront prefix list counts as about 55 rules against the SG's 60, so it can appear once:
# M-6 gets one range, 3001-3009, which holds both of its ports (nothing listens on 3002-3008).
if [ "$KIND" = express ]; then SPORTS="3009 3001"; P0=3001 P1=3009; else SPORTS=8080; P0=8080 P1=8080; fi
aw "$R1" ec2 authorize-security-group-ingress --group-id "$SGS" --ip-permissions "IpProtocol=tcp,FromPort=$P0,ToPort=$P1,PrefixListIds=[{PrefixListId=$PL}]" "IpProtocol=tcp,FromPort=$P0,ToPort=$P1,UserIdGroupPairs=[{GroupId=$SGL1}]" > /dev/null
fi
# ---- the boxes ----
launch() {   # launch REGION ROLE ARM AMI SUBNET SG TYPE NAME
    local region=$1 role=$2 arm=$3 ami=$4 sub=$5 sg=$6 type=$7 name=$8 ud extra id
    guard_name "$name"
    ud=$(mktemp)
    cat > "$ud" << UDE
#!/bin/bash
shutdown -h +$SHUTDOWN_MIN
mkdir -p /opt/bh/bin
echo $BUCKET > /opt/bh/bucket
echo $arm > /opt/bh/arm
echo $STACK > /opt/bh/stack
E=https://s3.dualstack.us-east-1.amazonaws.com
aws s3 cp --quiet --recursive s3://$BUCKET/pkg/ /opt/bh/ --endpoint-url \$E
if [ $KIND != lambda ] && [ $KIND != sb ] && { [ $role = srv ] || [ $arm = r1 ]; }; then (umask 077 && aws s3 cp --quiet s3://$BUCKET/secret/origin_secret /opt/bh/origin_secret --endpoint-url \$E); fi
# The Lambda trip: both boxes take M2's anon key; r1, which goes to the origins direct, also takes M3's origin secret.
if [ $KIND = lambda ]; then
    (umask 077 && mkdir -p /opt/bh/secret && aws s3 cp --quiet --recursive s3://$BUCKET/secret/ /opt/bh/secret/ --exclude '*' --include 'anon-*' --endpoint-url \$E)
    if [ $arm = r1 ]; then (umask 077 && aws s3 cp --quiet --recursive s3://$BUCKET/secret/ /opt/bh/secret/ --exclude '*' --include 'origin-*' --endpoint-url \$E); fi
fi
chmod +x /opt/bh/*.sh /opt/bh/bin/* 2> /dev/null || true
[ ! -s /opt/bh/bin/SHA256SUMS ] || (cd /opt/bh/bin && sha256sum -c --quiet SHA256SUMS) || exit 1
# The Supabase trip: the clients are built here, from the checked sources (build_sb.sh).
if [ -f /opt/bh/sbsrc.tar.xz ]; then
    [ "\$(sha256sum /opt/bh/sbsrc.tar.xz | cut -d' ' -f1)" = "\$(cut -d' ' -f1 /opt/bh/sbsrc.sha256)" ] || exit 1
    dnf install -y -q gcc make openssl-devel sqlite-devel xz tar > /opt/bh/dnf.log 2>&1
    mkdir -p /opt/bh/build && tar xJf /opt/bh/sbsrc.tar.xz -C /opt/bh/build
    bash /opt/bh/build_sb.sh /opt/bh/build/sbsrc /opt/bh/bin > /opt/bh/build.log 2>&1 || exit 1
fi
# M-6 rows: node and the commit's tree, unpacked on the nano only (after the sha256 check).
if [ $role = srv ]; then
    for t in /opt/bh/bin/node-*-linux-arm64.tar.xz; do [ -f "\$t" ] || continue; mkdir -p /opt/bh/node; tar xJf "\$t" -C /opt/bh/node --strip-components=1; done
    for t in /opt/bh/bin/m6-src-*.tar.xz; do [ -f "\$t" ] || continue; c=\${t##*/m6-src-}; c=\${c%.tar.xz}; mkdir -p /opt/bh/m6/\$c; tar xJf "\$t" -C /opt/bh/m6/\$c; done
fi
touch /opt/bh/READY
UDE
    if [ "$role" = srv ]; then extra=(--credit-specification CpuCredits=unlimited); else extra=(--monitoring Enabled=false); fi
    id=$(awv "$region" "i-DRY$arm" ec2 run-instances --image-id "$ami" --instance-type "$type" --subnet-id "$sub" --security-group-ids "$sg" \
        --iam-instance-profile "Name=$ROLE" --instance-initiated-shutdown-behavior terminate "${extra[@]}" \
        --associate-public-ip-address \
        --block-device-mappings 'DeviceName=/dev/xvda,Ebs={VolumeSize=8,VolumeType=gp3,DeleteOnTermination=true}' \
        --metadata-options HttpTokens=required,HttpEndpoint=enabled,HttpPutResponseHopLimit=1 \
        --tag-specifications "$(tagspec instance "$name")" "$(tagspec volume "$name")" "$(tagspec network-interface "$name")" \
        --user-data "file://$ud" --query 'Instances[0].InstanceId' --output text)
    rm -f "$ud"
    echo "$id"
}
if [ "$KIND" != lambda ] && [ "$KIND" != sb ]; then
SRV=$(launch $R1 srv srv "$AMI1" "$SUB1" "$SGS" $SRV_TYPE "${SPREFIX}srv")
state_set SRV "$SRV"
fi
LOAD1=$(launch $R1 load r1 "$AMI1" "$SUB1" "$SGL1" $LOAD_TYPE "${SPREFIX}load-r1")
state_set LOAD1 "$LOAD1"
LOAD2=$(launch $R2 load r2 "$AMI2" "$SUB2" "$SGL2" $LOAD_TYPE "${SPREFIX}load-r2")
state_set LOAD2 "$LOAD2"
log "up: stack $STACK boxes start srv=${SRV:-none} ($SRV_TYPE $R1) load1=$LOAD1 ($LOAD_TYPE $R1) load2=$LOAD2 ($LOAD_TYPE $R2)"
[ "${DRY:-0}" = 1 ] || aws --region "$R1" ec2 wait instance-running --instance-ids ${SRV:-} "$LOAD1"
[ "${DRY:-0}" = 1 ] || aws --region "$R2" ec2 wait instance-running --instance-ids "$LOAD2"
if [ "$KIND" = sb ]; then
    log "up: done (the Supabase trip has no nano and no distribution; the boxes build the clients at boot); state in $STATE"
    cat "$STATE"
    exit 0
fi
if [ "$KIND" = lambda ]; then
    log "up: done (the Lambda trip has no nano and no bench distribution of its own); state in $STATE"
    cat "$STATE"
    exit 0
fi
ORIGIN=$(ar "$R1" ec2-DRY.compute-1.amazonaws.com ec2 describe-instances --instance-ids "$SRV" --query 'Reservations[0].Instances[0].PublicDnsName' --output text)
state_set ORIGIN "$ORIGIN"

# ---- the front door ----
CFG=$(umask 077 && mktemp)
# origin ID PORT: one origin of the nano. behavior: the fields every cache behavior shares
# (nothing cached, every viewer header but Host forwarded, viewers HTTPS only).
origin() { echo "{\"Id\":\"$1\",\"DomainName\":\"$ORIGIN\",\"CustomHeaders\":{\"Quantity\":1,\"Items\":[{\"HeaderName\":\"X-Cbase-Origin\",\"HeaderValue\":\"$(cat "$OSEC")\"}]},\"CustomOriginConfig\":{\"HTTPPort\":$2,\"HTTPSPort\":443,\"OriginProtocolPolicy\":\"http-only\",\"OriginReadTimeout\":60,\"OriginKeepaliveTimeout\":60}}"; }
BEHAVIOR='"ViewerProtocolPolicy":"https-only","Compress":true,"AllowedMethods":{"Quantity":7,"Items":["GET","HEAD","OPTIONS","PUT","PATCH","POST","DELETE"],"CachedMethods":{"Quantity":2,"Items":["GET","HEAD"]}},"CachePolicyId":"4135ea2d-6df8-44a3-9df3-4b5a84be39ad","OriginRequestPolicyId":"b689b0a8-53d0-40ab-baf2-68738e2966ac"'
if [ "$KIND" = express ]; then
    # M-6 has two ports: the API (3009) takes every path but /ws*, which goes to the ws server (3001, any path).
    ORIGINS="{\"Quantity\":2,\"Items\":[$(origin api 3009),$(origin ws 3001)]}"
    DEFAULT="{\"TargetOriginId\":\"api\",$BEHAVIOR}"
    EXTRA=",\"CacheBehaviors\":{\"Quantity\":1,\"Items\":[{\"PathPattern\":\"/ws*\",\"TargetOriginId\":\"ws\",$BEHAVIOR}]}"
else
    ORIGINS="{\"Quantity\":1,\"Items\":[$(origin nano 8080)]}"
    DEFAULT="{\"TargetOriginId\":\"nano\",$BEHAVIOR}"
    EXTRA=
fi
cat > "$CFG" << CFE
{"DistributionConfig":{"CallerReference":"$CF_NAME","Comment":"$CF_NAME","Enabled":true,"HttpVersion":"http2","IsIPV6Enabled":true,"PriceClass":"PriceClass_100",
 "Origins":$ORIGINS,
 "DefaultCacheBehavior":$DEFAULT$EXTRA},
 "Tags":{"Items":[{"Key":"$TAG_KEY","Value":"$PROJECT"},{"Key":"$STACK_KEY","Value":"$STACK"},{"Key":"Name","Value":"$CF_NAME"}]}}
CFE
[ "${DRY:-0}" = 1 ] && python3 -c 'import json, sys; json.load(open(sys.argv[1])); print("DRY the distribution config parses")' "$CFG" >&2
CF=$(awv "$R1" EDRYCF cloudfront create-distribution-with-tags --distribution-config-with-tags "file://$CFG" --query 'Distribution.[Id,DomainName]' --output text)
rm -f "$CFG"
read -r CF_ID CF_DOMAIN <<< "$CF"
CF_DOMAIN=${CF_DOMAIN:-dDRY.cloudfront.net}
state_set CF_ID "$CF_ID"
state_set CF_DOMAIN "$CF_DOMAIN"
log "up: CloudFront $CF_ID $CF_DOMAIN -> http://$ORIGIN ports $SPORTS (waits for Deployed)"
[ "${DRY:-0}" = 1 ] || aws cloudfront wait distribution-deployed --id "$CF_ID"
log "up: done; state in $STATE"
cat "$STATE"
