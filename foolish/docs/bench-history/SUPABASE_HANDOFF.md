# Supabase milestones: handoff (2026-12-12, second session)

Branch `bench-history-supabase`, worktree `/Users/alex/Dev/foolish-wt-bench-supabase`.
BH_WORK was `/private/tmp/claude-501/s/349591713492/scratchpad/bh`.
M1 and M0 have local hum96, sat96 and hum16 runs in `results/local/`.
The JSON eras (M-5 to M-1) have not started.

## Rules for the next agent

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

## Next

1. The JSON eras need their commits.
   No file in this branch names the commits of M-5, M-4, M-3, M-2 and M-1.
   Get them from the coordinator, then add the rows with `deviations=sb-tmp_allow_all`, `rt_sent=` and the adapter.
2. Adapters: M-5 and M-4 (no version, Phoenix vsn 1.0.0, ad_express.c's history-file rule), M-3 and M-2 (a top-level `version`), M-1 (packed as2 evwire).
   Use `bh_sb.h` (it now has `fn_max_age_s` and `sb_b64_decode`).
   Check how each era broadcasts.
   Kong's log shows a REST broadcast, but not a database broadcast, so sb_probe.sh needs a new rule for the database case.
3. Facts from the first session still hold.
   The M-5 seed refuses the private gu- join without the deviation.
   realtime-js 2.11.15 (M-5) and 2.89.0 (M-4) default to vsn 1.0.0; check M-3, M-2 and M-1 in package-lock.json.
