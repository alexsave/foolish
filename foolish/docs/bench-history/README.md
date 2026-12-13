# bench-history

One load client that benchmarks foolish's backend across its history with the same game flow and the same metrics.
The results are in RESULTS.md.

## Quick start

```
export BH_WORK=/path/to/scratch
foolish/docs/bench-history/scripts/run_local.sh M7
BH_WARMUP=5 BH_WINDOW=20 BH_TLS=1 foolish/docs/bench-history/scripts/run_local.sh M7 hum96 sat96
$BH_WORK/b347e977e/bin/bh-summary --table foolish/docs/bench-history/results/local/*/summary.txt
```

## The parts

- `harness/bh_core.c` is the driver core, the same for every era.
  It plays GAMES two-player games at once, one process a seat, as p3load3 did.
  CLOCK_MONOTONIC is one clock for every process of the box, so the mover's send and the opponent's receipt compare.
  The launcher forks the seats, holds them at a go barrier (a pipe), and each seat writes its own event file.
  Its header comment gives the event line format.
- `harness/bh.h` is the line between the core and an adapter.
- `harness/bh_rand.h` holds `BH_SEED` and the think-time draw.
  Every random draw of the client comes from it: the think time, the legal move, the WebSocket mask.
  The think time is `MIN + r % (SPAN + 1)`, so "0 0" is 0 and "2000000 4000000" is 2 to 4 s.
- `harness/test_think.c` is the unit test of the draw.
- `harness/bh_net.c` is the client's transport: HTTP/1.1 and WebSocket, plain or TLS (OpenSSL, with the rules of c_base's https.c), by host name, with the real Host header.
  `bh-client -H HOST` targets another box or a CloudFront name; `-S` turns on HTTPS and WSS (`-C CAFILE` names the bundle); `-O SECRETFILE` sends `X-Cbase-Origin` when a box goes to the origin direct.
  Each connection gives an H record: its TCP and TLS times, apart from the move numbers.
- `harness/bh_ev.h` is the event record: one fixed 56-byte record an event, written by the core and read by the tools.
- `harness/bh_merge.c` (bh-merge) joins the seat files into `ev.bin` and adds the P and L records, with the rule of the campaign's pushlat.py.
- `harness/bh_summary.c` (bh-summary) gives p50, p95, p99 and max, moves/s, lost pushes, refusals, errors, connection times and the server CPU per thread in the window; `--table` makes one Markdown row a run.
  On the 22 local runs it gave the same lines, to the last digit, as the Python tools it replaced.
- `harness/bh_cpu.c` (bh-cpu) samples the server every 0.2 s: on Linux each thread's stat and schedstat from /proc, on macOS the process total (rig-only).
- `harness/ad_ws.c` is the adapter of the VM milestones (#391 on): HTTP requests and the `/ws` stream with binary netwire frames.
  It links the kernel client of the milestone's own commit.
  `BH_DELTA` selects the era: from #407/#408 a cast can be a delta, rebuilt on the board the seat kept.
- `harness/ad_mqtt.c` is the adapter of M3 (63d24ea39, #372): binary `/v1` requests and MQTT 3.1.1 over the WebSocket `/mqtt`.
  M3's own netclient already speaks MQTT (CONNECT with the token, SUBSCRIBE to `u/<user>/c/<gid>`, PINGREQ, PUBLISH payloads that are netwire frames), so the file is ad_ws.c with the `mqtt` subprotocol.
  The MQTT codec is the commit's own `shared/c/mqtt`, under the sha gate, and not a second copy.
- `harness/ad_phoenix.c` is the adapter of M2 (bea9d1976, #286): c_base behind its Supabase facade.
  It signs up through `/auth/v1/signup`, sends octet bodies to `/functions/v1/{create,meta,action}`, reads `/rest/v1/player_views`, and joins the private Phoenix channel `realtime:gu-<gid>-<uid>` (vsn 2.0.0) for the base64 casts.
  It needs `BH_ANON_KEY`, the server's `CBASE_ANON_KEY`.
  A commit with no events (most often a pickup declaration) sends no cast at M2, so the opponent holds that version only at the next commit: this is the slow tail of M2's push latency.
- `harness/bh_json.h` is the small JSON reader that ad_express.c and ad_phoenix.c share, because those servers speak JSON on the wire.
- `harness/test_phoenix.c` and `harness/test_mqtt.c` are the unit tests of those two adapters, on the kernel of their own commit (`harness/test_table.h` deals a real table and makes the envelopes and casts).
  `scripts/test_adapters.sh` builds and runs them.
- `harness/ad_express.c` is the adapter of M-6 (commit e4245f12e, June 2025): the old Express server with JSON over HTTP (port 3009) and pushes over a `ws` server (port 3001).
  JSON is read and written in this file only, because that server speaks nothing else.
  The server has no move counter, so the file header gives the matching rule: both seats of a game share a history file (`BH_HIST`) of public-view fingerprints, and a move's version is the place of its state in that file.
- `scripts/build_client_express.sh COMMIT` builds `bh-client` for the Express era (no kernel client to link) and the run tools.
- `scripts/build_server_express.sh COMMIT` archives the commit, checks its files against `git show`, runs `npm ci` in node:20.19.3-bookworm-slim (root with `--legacy-peer-deps` if npm gives ERESOLVE, then `textVersion/network`) and records node, npm and the lockfile sha256.
- `scripts/harness_gates.sh` is the random gate and the error-kind gate that both client builds run.
- `scripts/build_client.sh COMMIT [ADAPTER]` (ADAPTER is `ws`, `mqtt` or `phoenix`; `ws` by default) archives the commit, builds its server with the commit's own make, and links the client against the commit's own objects.
  It checks that every kernel source file has the sha256 of `git show COMMIT:path`.
  It stops if a harness file calls a random source other than bh_rand.h.
  If the server does not build, the script stops and shows the error.
- `scripts/build_client_linux.sh COMMIT` builds a static Linux arm64 client for a load box, in the image of the commit's own `build_bootstrap.sh`, from the archive build_client.sh checked.
- `scripts/build_server_docker.sh COMMIT` builds the Linux arm64 server with the commit's own `build_bootstrap.sh serve` and records `apk info -v`.
- `builds/` holds the record of each Docker build: the image, the sha256 and `apk info -v`.
- `scripts/milestones.txt` lists the milestones, their adapter, their shapes and their server knobs.
- `scripts/run_local.sh LABEL [SHAPE...]` runs the shapes of one milestone on this machine.
  Each shape gets a fresh server on a fresh database, and a CPU sampler on the server.
- `scripts/keep_run.sh RAWDIR RESDIR` keeps a run in git: summary, env, conf and a MANIFEST (sha256 and size of each raw file).
  Raw files live under `$BH_RAW` (default `/Users/alex/Dev/foolish-bench-history-raw`), outside every worktree.
- `scripts/test_no_raw.sh` fails if a raw run file (ev records, CPU samples, logs) is staged.

## The shapes

| shape | games | think |
|---|---|---|
| hum192 | 192 | 2 to 4 s |
| sat192 | 192 | 0 |
| hum96 | 96 | 2 to 4 s |
| sat96 | 96 | 0 |
| hum2 | 2 | 2 to 4 s |
| sat2 | 2 | 0 |

Each milestone in `milestones.txt` names the shapes it runs.
hum2 and sat2 are functional checks, for a commit that cannot run more (M3, below).
The run label is `<milestone>-<shape>`, so it carries the games count.

## The metrics

- Move round trip: the mover's send to the answer of its move.
- Push latency: the mover's send to the first time the opponent holds a board of that version or later.
  A cast that the table cannot open is counted as received when the refetched view lands.
- Lost push: an applied move whose version the opponent never held.
- Refused move: an answer that did not apply the move, by its why, table status and code.
- Errors: transport and protocol failures, kept apart from refusals.
  `cast_refetch` (a cast the table could not open, so the seat fetched the game) is counted apart.
- Sign-up time: before the go, so outside every window.
- The window: the moves whose answer lands in `[t_go + warmup, t_go + warmup + window]`; 10 s and 60 s by default.

## The server knobs

`run_local.sh` sets each server default that moved over the history to the value the milestone shipped with, and writes it to `env.txt`.
`CBASE_REQ_WORKERS` is 2 at #391 and #399 (the value a nano got then) and 1 from bde17c012.
`CBASE_LOOP_CPU` and `CBASE_BG_CPU` are set empty (auto) from #425.
`CBASE_CAST_DELTA` is 1 from #408.
A knob the build does not have is recorded as absent.
The Lambda eras (M2, M3) run `cbase serve` with `CBASE_REQ_WORKERS=1`, as Lambda gives one request a container.
At 4 workers M2's serve crashed: its replay codec keeps globals that M3 made `_Thread_local`.
For M2, run_local.sh also sets `CBASE_ANON_KEY` to a fixed bench value and gives it to the client.

M3 cannot run hum96 or sat96 as it was built.
Its rate limits are compiled in (`src/app/limits.c`, no setting): 5 sign-ups an hour per address, 60 per process, and 20 creates per 10 minutes per account.
Alex chose to raise them, so M3 runs with one deviation, `scripts/patches/M3-limits.patch`.
A row's `deviations=` field in milestones.txt names its patches; `scripts/deviations.sh` applies them after the checkout and before the build, and build_info.txt and env.txt record them.
`scripts/build_lambda_zip.sh LABEL` builds the Lambda zip unpatched, checks it against the `LAMBDA_ZIP_SHA256` row, then builds it with the deviations and writes `builds/<LABEL>-<COMMIT>.txt`.
`scripts/aws/DEPLOY_NOTES.md` gives what a Lambda bench stack must change for M2 and M3.

## The AWS trip (scripts/aws)

The scripts make no AWS call until the coordinator gives the go.
The trip runs three stacks at once, one round each.
A stack is a nano and a c7g.2xlarge in us-east-1, a c7g.2xlarge in us-west-2, and its own bucket, role, security groups and CloudFront distribution.
`BH_STACK=k` picks stack k: its resources are named `foolish-bench-sK-*` and tagged `Project=foolish-bench` and `BenchStack=k`, and `guard_name` refuses any other name.
Each run name ends in `-sK-ROUND`, so the summary shows the stack of each run.
`up.sh` refuses a stack that would leave less than 10 vCPU free in us-east-1 (kept for the production VM) or pass the vCPU limit in us-west-2, so stacks 1 and 2 run at once and stack 3 after them.
Credentials come only from the caller's environment.
`DRY=1` prints each call and changes nothing.

- `up.sh` checks the binaries against milestones.txt, prints the cost estimate of one stack and of all three, and stops above 20 USD for all three.
  Then it makes the bucket, the role, the security groups, the boxes and the CloudFront distribution.
- `run.sh check|plan|runs|pull` drives one stack's boxes through SSM, keeps its state and log in `results/trip1/sK/`, and pulls the results to `results/trip1/`.
  `BH_FROM` and `BH_ONLY` cut the plan into chunks of 15 minutes or less.
- `down.sh` finds its targets by the tags, deletes them (one stack with `BH_STACK`, else all), and writes `teardown.txt` with counts per stack and per region, where every count must be 0.
- `pkg/srv.sh`, `pkg/load.sh` and `pkg/irq.sh` run on the boxes; `test_box.sh LABEL` runs them in an arm64 amazonlinux:2023 container.

The two load boxes take different paths.
Arm r1 (us-east-1) goes direct to the nano on 8080 with `X-Cbase-Origin`: it measures the server.
Arm r2 (us-west-2) goes through the bench CloudFront distribution over HTTPS and WSS: it measures what a user sees.
The front door is production's vm.yaml at M4..M7, with two differences that the trip log records:
the origin is the EC2 public DNS name over IPv4 (production used an AAAA name), and port 8080 is open to CloudFront's IPv4 origin-facing prefix list and the r1 load box only.

## The Lambda trip (BH_STACK=lambda)

M2 (bea9d1976) and M3 (63d24ea39) ran on Lambda, so their trip is one stack a milestone in us-east-1 and no nano.
Each stack is the commit's own `c_base/ops/cbase.yaml` from git, with `scripts/patches/<M>-bench-stack.patch` applied.
The patch header lists each change: an on-demand table, a second table as shipped (provisioned 15/15, indexes 5/5), the parameter `ActiveTable` that picks one, the default CloudFront name and certificate, and `ColdNonce`.
At M3 the function reserves its 30 executions only in the as-shipped arm.
The zip is the commit's own build (`scripts/build_lambda_zip.sh`), and M3's zip has the M3-limits patch; `builds/` records both hashes.
The commit's deploy.sh never runs.
Resources are named `foolish-bench-lambda-<M>-*` and tagged `Project=foolish-bench` and `BenchStack=lambda`.
Bench secrets live in `~/.config/foolish-bench/` (mode 0600) and go to CloudFormation as NoEcho parameters from a 0600 file.

- `lambda.sh` holds the stack steps: the preflight (it stops if us-east-1 has an IoT authorizer, topic rule, function, table or API that is not the trip's), the stacks, the Logs Insights queries, the spend from list prices and the cost guard.
- `up.sh` makes the bucket, the SSM parameters, the two stacks and the two load boxes; `BH_RESUME=1` runs a stopped up.sh again on the same names.
- `run.sh cold` gives each milestone a new `ColdNonce` (new containers), sends 20 first requests at once with `bh-cold`, and keeps each request time and the Init Duration of the REPORT lines in `results/lambda1/cold-<M>.txt`.
- `run.sh runs` runs round 1 (r1, then r2), the as-shipped arm (r1, hum96, on the shipped table), then rounds 2 and 3.
  Before each run, the spend so far must leave room for the run under 20 USD.
  After each run, `lambda.txt` keeps the function's REPORT sums (billed and actual duration, cold starts) and the CloudWatch sums of Lambda throttles and errors and of the DynamoDB throttle events.
  The function's CPU time cannot be seen: duration is wall time inside the function.
- `run.sh push` copies a changed `pkg/load.sh` to both load boxes.
- `lambda_table.py results/lambda1` prints the tables.
- `down.sh` deletes the stacks, the SSM parameters, the log groups and the boxes, and writes `teardown.txt` with a count for each kind of resource, by tag and by name.

Arm r1 goes direct to the Function URL and to the stream host (API Gateway WebSocket at M2, the IoT Core endpoint with the bench authorizer at M3).
Arm r2 goes through the stack's CloudFront distribution.
The sat shapes stop at 500 moves/s with the client-side ceiling `bh-client -r` (harness/bh_pace.h), and env.txt records the ceiling.
The tables are kept across runs, so each run signs up its own seat names (env.txt records them).

## Limits

- On macOS, run_local.sh runs the server built with the commit's own make and Homebrew openssl and sqlite.
  The nano runs the Alpine static binary from build_server_docker.sh; its sha256 is in milestones.txt.
- Every number from a laptop is rig-only: the server and the client share the CPUs.
