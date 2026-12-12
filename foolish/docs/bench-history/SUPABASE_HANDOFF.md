# Supabase milestones: handoff (2026-12-12, third session)

Branch `bench-history-supabase`, worktree `/Users/alex/Dev/foolish-wt-bench-supabase`.
BH_WORK was `/private/tmp/claude-501/s/349591713492/scratchpad/bh`.
All six Supabase rows (M-5 to M-1, M0, M1) now have an adapter and unit tests (`scripts/test_adapters.sh`).
Alex stopped all local Supabase runs on 2026-12-12: the adapters are checked against hosted Free projects during the Supabase trip.
M-2 and M-1 are NOT played locally; M-3 has no local sat40; M1 and M0 have no local hum40 or sat40.

## Rules for the next agent

- Do not start a local Supabase stack (Alex, 2026-12-12). The next checks run on hosted Free projects.

- A local stack runs only while a test runs (Alex, 2026-12-12).
  `run_local.sh` brings the stack up before each shape and takes it down after.
  For a one-game check, use a script that does up, the game, the log copy and down in one call.
  After each run, check that `docker ps` shows no `bhm*` container.
- Never touch the `foolish` or `amgi` projects or their volumes.

## How a Supabase run works now

- `sb_stack.sh LABEL up|down` makes the stack (own project_id), applies the SQL, and records the local config in `conf.txt`.
  - Kong's nginx gets `worker_connections 16384` (kong reload in place).
    The CLI's template sets none, and nginx's default of 512 closed kept-alive connections at 96 games.
  - LOCAL SERVING (M1, M0): when a function's import map leaves `functions/`, the script replaces the CLI's edge runtime container.
    The new container has the same image (by digest), name, alias, labels, env and Deno cache, and the whole tree mounted read-only at its own path.
    It runs the CLI's own `main.ts` router, copied from the CLI's container (sha256 in conf.txt).
    That router checks the JWT per function as config.toml's verify_jwt says.
  - `sql_order=cli` in a row applies the migrations, then seed.sql.
    M0's seed.sql drops and makes the whole schema, and its comment says it runs after the migrations.
    With the default order (seed, then migrations), M0 had 13 SQL errors and its join failed.
    Alex or the coordinator must confirm this choice.
  - conf.txt records the Realtime tenant limits: 200 users and 100 events/s, the same as the Free plan.
- `run_local.sh LABEL SHAPE` runs a Supabase shape (adapter `sb*`), writes the stack config into env.txt, and runs `sb_probe.sh`.
- `sb_probe.sh` writes `rt.txt`: received frames (the seats' `bh_rt` lines), sent messages, messages per move, and safe games.
  The row's `rt_sent=kong:N` field counts N messages per 2xx broadcast POST in Kong's log.
  Take the safe count from hum16: at hum96 and sat96 Realtime hits its 100 messages/s limit (`MessagePerSecondRateLimitReached`), so those moves/s are throttled.
- `build_client_sb.sh COMMIT ADAPTER` builds a pre-monorepo client (kernel at `c/`) with the commit's own make, CFLAGS and objects.
  It removes c_base's `-I../foolish/c/src` and `-DMAX_*`: with them, the adapter read today's headers and got a wrong game id.

## Results (local, rig-only)

| milestone | adapter | hum96 moves/s | hum96 push p50/p99 ms | sat96 | msgs/move (sent+recv) | safe games |
|---|---|---|---|---|---|---|
| M1 6dca797e6 | sbphoenix | 9.4 (push_lost 135) | 31 / 2368 | stalls: 435 moves in 10 s, then the rate limit stops the pushes | 2.76 + 1.84 = 4.61 | 43 |
| M0 2a2ec5974 | sbm0 | 9.1 (34 games stall, push_lost 123) | 26 / 2245 | 11.4 moves/s, 176 phx_join errors, push p50 1604 ms | 2.79 + 1.86 = 4.65 | 44 |

M1 and M0 send 3 messages a commit: one to each human seat and one to the spectator topic.

## Adapters

- `ad_sbjson.c` (M-5 to M-2), one row each in `SBJ_ROWS`, picked by `-DBH_COMMIT`.
  The matching rule is the history file (`bh_hist.h`, `BH_HIST`) in all four: no answer carries a version.
  M-3 and M-2 also drop a push at or below the `games.version` held (shouldDropStaleSequence).
  A refused start is pressed again after 2 s (Lobby.tsx keeps the button while the seat is idle).
  `test_adapters.sh` checks each row's supabase-js version, `action` function and handsQuery against its commit.
- `ad_sbpack.c` (M-1): the packed envelope and the as2 evwire trailer, read with the commit's cnitro (`state_get`, `calculate_legal_moves`, `wire_from_card`).
  `build_client_sb.sh COMMIT sbpack` builds it (kernel at `cnitro/`, `cnitro/wasm/wire.h` included).
  The matching rule is the version gate: pushes carry `v`, the answer carries the version.
  It joins `pv-<user>` (postgres_changes on player_views) and counts its frames, as the web drops them for the game on screen.
- OPEN: at c3077229a (M-1) the web's Create button reads `data.id` from a Blob and fails.
  Its child 9270d6361 (#52, the same day, that file only) fixes it, and the adapter speaks the fixed create.
  The coordinator must pick the M-1 commit.
- M-1's gu- policy (seed.sql:811) uses `split_part(topic, '-', 3)`, which cuts a user id at its first hyphen, so the row has `deviations=sb-tmp_allow_all` too.

## Local results (rig-only, adapter checks)

| milestone | one game | hum96 moves/s | hum40 moves/s, push p50/p99 ms | sat40 moves/s | msgs/move (hum40) | safe games (hum40) |
|---|---|---|---|---|---|---|
| M-5 956918be2 | yes | 15.5 | 10.9, 38 / 552 (28 stalls) | 8.2 | 6.02 | 60 (overstated: stalls) |
| M-4 30a38591b | yes | 14.4 | 18.1, 46 / 986 | 18.3 | 5.54 | 39 |
| M-3 8ca788b16 | yes | 17.7 | 16.1, 43 / 3367 | stopped | 5.53 | 44 |

- M-5 stalls under load: its functions keep a request's animation events in one module-level manager (utils.ts), so two requests in one worker mix them ("Player ... not found in game state") and a start's deal push is lost.
- M-4's seed.sql ends in a trailing comma (line 612), so its bot rows never insert; human games play.
- The edge runtime runs with `policy = "per_worker"` (sb_stack.sh, recorded in conf.txt): the commits' `oneshot` gave 503s at one game.

## Next

1. The coordinator picks the M-1 commit (c3077229a or 9270d6361).
2. On the hosted trip: one game, then hum96, hum40 and sat40 for M-5 to M-1, M0 and M1; check M-2's kong:3 against rt_recv, and M-1's pv- frames.
