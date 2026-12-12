# bench-history

One load client that benchmarks foolish's backend across its history with the same game flow and the same metrics.

## Quick start

```
export BH_WORK=/path/to/scratch
foolish/docs/bench-history/scripts/run_local.sh M7
BH_WARMUP=5 BH_WINDOW=20 foolish/docs/bench-history/scripts/run_local.sh M4 hum96 sat96
python3 foolish/docs/bench-history/scripts/bh_summary.py --table $BH_WORK/runs/*/summary.txt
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
- `harness/bh_net.c` is the client's transport: HTTP/1.1 and the WebSocket opening, by host name, with the real Host header.
  `bh-client -H HOST` targets another box or a CloudFront name; `-O SECRETFILE` sends `X-Cbase-Origin` when a box goes to the origin direct.
- `harness/ad_ws.c` is the adapter of the VM milestones (#391 on): HTTP requests and the `/ws` stream with binary netwire frames.
  It links the kernel client of the milestone's own commit.
  `BH_DELTA` selects the era: from #407/#408 a cast can be a delta, rebuilt on the board the seat kept.
- `scripts/build_client.sh COMMIT` archives the commit, builds its server with the commit's own make, and links the client against the commit's own objects.
  It checks that every kernel source file has the sha256 of `git show COMMIT:path`.
  It stops if a harness file calls a random source other than bh_rand.h.
  If the server does not build, the script stops and shows the error.
- `scripts/build_client_linux.sh COMMIT` builds a static Linux arm64 client for a load box, in the image of the commit's own `build_bootstrap.sh`, from the archive build_client.sh checked.
- `scripts/build_server_docker.sh COMMIT` builds the Linux arm64 server with the commit's own `build_bootstrap.sh serve` and records `apk info -v`.
- `scripts/run_al2023.sh LABEL SHAPE` runs one shape against the milestone's Linux server in an arm64 amazonlinux:2023 container, with `cpu_linux.sh` inside it.
  It checks the binary's sha256 against milestones.txt first.
- `builds/` holds the record of each Docker build: the image, the sha256 and `apk info -v`.
- `scripts/bh_merge.py RUNDIR` joins the seat files into `ev.txt` and adds the P and L lines, with the rule of the campaign's pushlat.py.
- `scripts/milestones.txt` lists the milestones, their adapter, their shapes and their server knobs.
- `scripts/run_local.sh LABEL [SHAPE...]` runs the shapes of one milestone on this machine.
  Each shape gets a fresh server on a fresh database, and a CPU sampler on the server.
- `scripts/cpu_linux.sh` samples each server thread from /proc (adapted from the campaign's cpu.sh).
- `scripts/cpu_mac.py` samples the server's total CPU with ps.
  Its numbers are rig-only.
- `scripts/bh_summary.py` gives p50, p95, p99 and max, moves/s, lost pushes, refusals and errors in the window.

## The shapes

| shape | games | think |
|---|---|---|
| hum192 | 192 | 2 to 4 s |
| sat192 | 192 | 0 |
| hum96 | 96 | 2 to 4 s |
| sat96 | 96 | 0 |

Each milestone in `milestones.txt` names the shapes it runs.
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

## The AWS trip (scripts/aws)

The scripts make no AWS call until the coordinator gives the go.
Every resource is named `foolish-bench-*` and tagged `Project=foolish-bench`, and `guard_name` refuses any other name.
Credentials come only from the caller's environment.
`DRY=1` prints each call and changes nothing.

- `up.sh` checks the binaries against milestones.txt, prints the cost estimate, and stops above 20 USD.
  Then it makes the bucket, the role, the security groups, the boxes and the CloudFront distribution.
- `run.sh check|plan|runs|pull` drives the boxes through SSM and pulls the results to `raw/trip1/`.
- `down.sh` finds its targets by the tag, deletes them, and writes `raw/trip1/teardown.txt`, where every count must be 0.
- `pkg/srv.sh`, `pkg/load.sh` and `pkg/irq.sh` run on the boxes; `test_box.sh LABEL` runs them in an arm64 amazonlinux:2023 container.

The front door is production's vm.yaml at M4..M7, with three differences that the trip log records:
the viewer side is HTTP (the client has no TLS), the origin is the EC2 public DNS name over IPv4 (production used an AAAA name), and port 8080 is open only to CloudFront's IPv4 origin-facing prefix list.

## Limits

- On macOS, run_local.sh runs the server built with the commit's own make and Homebrew openssl and sqlite.
  The nano runs the Alpine static binary from build_server_docker.sh; its sha256 is in milestones.txt.
- Every number from a laptop is rig-only: the server and the client share the CPUs.
