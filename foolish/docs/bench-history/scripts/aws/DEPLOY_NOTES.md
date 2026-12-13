# Lambda bench stacks: what M2 and M3 must change

These notes cover an isolated bench stack for M2 (bea9d1976, #286) and M3 (63d24ea39, #372).
They come from a read of each commit's `c_base/ops/deploy.sh`, `ops/cbase.yaml`, `ops/package.sh`, `ops/lambda_deploy.sh` and `ops/ops_env.sh` (with `git show`), and from the local runs.
No AWS call was made to write them.

## Quick start

1. Build the zip of the commit with its own `c_base/tools/build_bootstrap.sh`, in the archive that `scripts/build_client.sh COMMIT` checked.
2. Copy the commit's `ops/cbase.yaml` to the bench, and apply the changes below.
3. Create the stack with the bench's own scripts (`up.sh`), never with the commit's `deploy.sh`.
4. Read the stack outputs, and run `bh-client` against the distribution name with `-S`.

The two zips build locally and are reproducible (Docker, the pinned Alpine image):

| milestone | bootstrap.zip sha256 |
|---|---|
| M2 bea9d1976 | 9ec48ef8e2124e5b5813d6a2eec63506e1faf012462de2be6f50e4d73ba42f5c |
| M3 63d24ea39 | 89131d32975fd58dc8728525bf3e4823ca1342a2b8a065c3afdaf8c2a6d5c10c |

## Do not run the commit's deploy.sh

Each `deploy.sh` points at production when a setting is left out.

- The defaults are production's names: stack `cbase`, function `cbase`, table `cbase`, domain `api.foolish.cards`.
- The code bucket defaults to `cbase-code-<account>-<region>`, which is production's bucket.
- M2 reads and writes `c_base/ops/.env`.
  In a fresh archive it makes new secrets there, which is safe, but it is a secret file in a build tree.
- M3 reads its settings from `$CBASE_OPS_ENV`, else `~/.config/cbase/ops.env`, else `ops/.env` (`ops/ops_env.sh`).
  The second file is production's secrets file.
  If the bench stack does not exist, the script appends new secrets to that file.
- M3 writes the JWT secret and the admin token to SSM under `CBASE_SECRETS_PREFIX`, default `/cbase/`, which is production's prefix.
- M3 reads the account's IoT endpoint and gives it to the stack, so the stack joins the account's IoT topic space.
- Both run `cbase-import --seed-bots` against the stack's table, and M3 also runs `--reindex-ratings`.

So the bench makes the stack itself, with the template changes below and the `foolish-bench-sK-*` names that `guard_name` accepts.

## Changes for both milestones

- Set `FunctionName` to `foolish-bench-sK-fn` and `TableName` to `foolish-bench-sK-table`.
  These names also name the log group (`/aws/lambda/<FunctionName>`), the scheduler (`<FunctionName>-bot-scan`) and the CloudFront functions.
- Use the bench's own code bucket (`foolish-bench-sK-*`), never `cbase-code-<account>-<region>`.
- Make new secrets for the bench, and keep them in the bench's state directory only.
  The JWT secret and the admin token must not be production's.
- CloudFront: remove `Aliases` and the ACM certificate, and use the default `*.cloudfront.net` certificate (`CloudFrontDefaultCertificate: true`).
  The template requires `CertificateArn` and a domain, so this is an edit of the template and not a parameter.
  Then DNS and ACM are not touched.
- `CBASE_PUBLIC_URL` is the JWT issuer only (`auth.c`), so any fixed bench value works, for example `https://foolish-bench-sK.invalid`.
- `ScanSchedule` (EventBridge Scheduler) starts the function once a minute for the bot scan.
  Keep it, because it was part of the deployed system; it gives one invocation a minute.
- DynamoDB is `PROVISIONED` at 15 RCU and 15 WCU on the table and 5 on each index.
  This is what production had, and sat96 will be bound by it (a local sat96 at M2 made 8354 moves/s).
  Keep 15 to measure the system as it was, and record the throttles; or raise it and record that as a change.
- Tag every resource `Project=foolish-bench` and `BenchStack=k`, so `down.sh` finds it.
- Seed nothing into the table.
  The bench seats sign up, and bots are not part of a game in the bench flow.

## M2 only (API Gateway WebSocket, Phoenix)

- Realtime is an API Gateway WebSocket API, `<FunctionName>-realtime`, stage `prod`.
  CloudFront sends `/realtime/v1/websocket*` to it, and the CloudFront function `<FunctionName>-ws-path` rewrites the path to `/prod`.
- The stage throttles at a burst of 200 and 100 messages a second.
  Each seat sends a heartbeat every 25 s and one join per game, so 192 seats are far below it.
  The casts go out through the management API (`postToConnection`), which this throttle does not count.
- Each Phoenix message from a client is one Lambda invocation (the `$default` route).
- `CBASE_ANON_KEY` is a stack parameter and an environment variable.
  The client needs the same value as `BH_ANON_KEY`.
- The function has no `ReservedConcurrentExecutions`.
  It can use all of the account's unreserved concurrency, so check the account's Lambda concurrency limit first (a new account can have 10).
- The Function URL has no origin check at M2, so a box can also go to it direct.
- The M2 replay codec race (globals, not `_Thread_local`) crashed `cbase serve` at 4 workers.
  Lambda runs one request a container, so the deployed M2 is not affected.

## M3 only (IoT Core, MQTT)

- IoT topics are per account and per region, and M3's topics are `u/<user>/...` and `s/...` with no stack prefix.
  The role may publish to `topic/u/*` and `topic/s/*` of the whole account and region.
  So a bench stack in production's account and region can publish into production's topic space, and the reverse.
  Put the M3 bench in a region where production has no IoT realtime (or in another account).
- The stack makes an IoT custom authorizer, `<FunctionName>-stream`, with signing off.
  CloudFront adds `x-amz-customauthorizer-name` to `/mqtt` (the function `<FunctionName>-mqtt-authorizer`), so it must name the bench authorizer.
  The authorizer is not the account default, so it does not change production's connections.
- `SecretsPrefix` must be a bench prefix, for example `/foolish-bench-sK/`.
  The role reads `ssm:GetParameters` under that prefix only.
- `OriginSecret` is a new bench value.
  The function refuses a request without `X-Cbase-Origin` (`OriginEnforced=yes`), so the client goes through CloudFront, or uses `-O SECRETFILE` to go to the Function URL direct.
- `DistributionId` is passed back on a second deploy, for the edge cache invalidations.
  It can stay empty for the bench (the bench reads no cached public reads).
- `ReservedConcurrentExecutions` is 30.
  AWS keeps at least 100 unreserved, so the account limit must be at least 130.
  Past 30 concurrent requests the function answers 429; keep 30 to measure the system as it was.
- `AlarmEmail` stays empty.
  The SNS topic `<FunctionName>-alarms` and ten CloudWatch alarms are still made; they cost little and go with the stack.
- The IoT Core account quotas (connects, subscribes and inbound publishes a second) apply to the region.
  Read them in Service Quotas before the run.

## M3 cannot run hum96 or sat96 as it was built

Alex chose option 2 below: `scripts/patches/M3-limits.patch` raises the five blocking bursts to 1000000, and `scripts/build_lambda_zip.sh M3` builds the deviated zip (`builds/M3-63d24ea39.txt` has both sha256s).
Deploy the deviated zip, not the unpatched one.

The rate limits are compiled in (`src/app/limits.c`), with no setting.
They are token buckets in memory, one set per Lambda container:

| limit | burst | per |
|---|---|---|
| signup per address | 5 | 60 min |
| signup per container | 60 | 60 min |
| signin per address | 20 | 5 min |
| create per account | 20 | 10 min |
| subscribe per account | 120 | 1 min |

On Lambda the address is the `CloudFront-Viewer-Address` header (`cb_viewer_key`), so it is the load box's address, and the peer address when the header is missing.
So all the seats of one box share one address, and the 192 sign-ups go past the limit, as they did locally ("5 of 6 seats signed up").
The containers each have their own buckets, so the exact point where AWS refuses depends on how many containers are warm.
In sat96 a creator also goes past 20 creates in about 1 s.
The repo manager must choose one of these, because each one changes what is measured:

1. Record M3 at hum2 only, as the local run does.
2. Build M3 with a bench patch that raises the numbers in `limits.c`, and record the patch with the run.
3. Make the accounts before the go (for example with the commit's `cbase-import`), sign in at a pace below the limits, and use one game a creator; this fits hum96 but not sat96.

## What was not tested

- No adapter ran against API Gateway, Lambda, IoT Core or CloudFront.
  ad_phoenix.c ran against M2's `cbase serve` (`rt_local`), and ad_mqtt.c against M3's `cbase serve` (its local MQTT hub).
- The Phoenix protocol code (`realtime/phoenix.c`) is the same in `rt_local` and `rt_apigw`, but the API Gateway framing, the `/prod` rewrite and the IoT authorizer were not exercised.
- `scripts/build_client_linux.sh` with the `phoenix` and `mqtt` adapters was not run.
