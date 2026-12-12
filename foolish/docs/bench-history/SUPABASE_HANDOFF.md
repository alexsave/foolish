# Supabase milestones: handoff (2026-12-12)

Branch `bench-history-supabase`, worktree `/Users/alex/Dev/foolish-wt-bench-supabase`.
No milestone has run yet: there are no hum96, sat96 or probe numbers.

## Blocker: M1 and M0 need a decision

Supabase CLI 3.1.0 serves edge functions with only `supabase/functions/` mounted in the edge runtime container.
M1 and M0 import `@sdk/` and `@api/` through `deno.json` import maps that point outside that folder, and `config.toml` ships `../../../sdk/ts/wasm/bots.wasm.gz` as a static file.
The worker fails to boot: `Module not found ".../foolish/sdk/ts/gen/game_layout.bots.ts"`, and `create` answers 503 BOOT_ERROR.
The file is in the tree; the container cannot see it.
`supabase functions serve` has the same mounts and no flag to add one.
The hosted deploy bundles the import graph, so production did not have this problem.

There are two ways forward, and Alex chooses one:

1. Run M1's own pinned CLI, 2.116.0 (`deploy.yml`).
   The permission system refused the download of that binary from GitHub releases, so Alex must allow it.
   It is not verified that 2.116.0 mounts import-map targets.
2. Start the CLI's own runtime image (`public.ecr.aws/supabase/edge-runtime:v1.78.1`) by hand, with the whole tree mounted at the same path and a small main router, on the stack's network under the name Kong routes to.
   This is local scaffolding, not commit code, but it replaces the CLI's router, including its `verify_jwt` check.

M-5 to M-1 import only inside their functions folders, so CLI 3.1.0 can serve them as they are.

## Done

- `harness/bh_json.h`: an adapter can define a larger `TOK_MAX`.
- `harness/bh_sb.h`: the shared Supabase transport for the JSON eras (supabase-js headers, browser preflight, GoTrue sign-up, Phoenix vsn 1.0.0 and 2.0.0, receive counter). No adapter uses it yet.
- `harness/ad_phoenix.c` with `-DBH_SB_HOSTED` (adapter `sbphoenix`, M1): X-Client-Info `supabase-js-web/2.106.2`, Origin, and the browser preflight (BH_BROWSER, default 1; 7200 s on `/functions/v1`, 5 s elsewhere).
  It counts broadcast frames (BH_RT_COUNT=1).
  `build_client.sh 6dca797e6 sbphoenix` builds: 139 kernel files equal the commit, -Werror.
  The plain `phoenix` build still compiles.
  It has no unit test yet.
- `scripts/build_sb_tree.sh`: the deployable tree.
  For M1 it runs `ci_llvm.sh`, `gen.sh` and `wasm_build.sh bots` in `ubuntu@sha256:168a88cc…c391` (arm64).
  Result: clang 22.1.8, wasm-opt 130, `bots.wasm.gz` sha256 `f8c9ebac99655e27d047e3f4e94913cbdff8456dc5d5bbb375b0a4e8e5dc834c`.
  Production's served bytes are not known locally.
- `scripts/sb_stack.sh LABEL up|down`: own project_id (`bhm<N>`, `bhmn<N>` for M-N), refuses any other.
  It writes local CLI config to `conf.txt`: the `[inbucket]` rename, the sign-up rate limit, psql applying seed then migrations then SQL deviations, the pg_cron URL, the vault secret, and `JWT_VERIFY_KEYS` from the stack's JWKS (ES256).
  M1 migrated with 0 SQL errors.
- `scripts/patches/sb-tmp_allow_all.sql` and `deviations.sh` support for `.sql` deviations, as Alex ruled.
  The `deviations=sb-tmp_allow_all` field is not yet on the five rows.
- `milestones.txt`: a provisional `M1 6dca797e6 sbphoenix hum96,sat96` row.

## Facts checked

- The private `gu-` join on M-5's own seed is refused ("Unauthorized"); `game-<id>` joins.
  `scratchpad/tools/join_probe.mjs` repeats the test.
- postgrest-js 2.106.2 `maybeSingle()` sends no object Accept header: M1's refetch is ad_phoenix's GET.
- Phoenix version: realtime-js 2.11.15 (M-5) and 2.89.0 (M-4) default to vsn 1.0.0; 2.106.2 (M0, M1) defaults to 2.0.0.
  Check M-3, M-2 and M-1 in their package-lock.json.
- The M-5 seed's line 388 (`ALTER TABLE realtime.messages ENABLE ROW LEVEL SECURITY`) fails as postgres; RLS is already on.

## Next, in order

1. Get Alex's choice above, then M1: one game, hum96, sat96, the probe.
2. M0: a new adapter.
   Its action request is TS-encoded (`[fmt][gid_len][gid][u32 intent LE][awire]`, `sdk/ts/wire/awire.ts`).
   Meta and create take JSON, refusals are 400 `{error}`, and the push is `{t:'as3',s,v,b}`, opened with `client_push_open(..., as3, identity, len, version)`.
   Its C tree has no `ask.c` and no `client_cast_open`.
3. The JSON eras, with `bh_sb.h`:
   - M-5 and M-4: no version, so use ad_express.c's history-file rule.
     M-4 uppercases the user name, needs every attacker in `good_players`, and pushes after the answer.
   - M-3 and M-2: a top-level `version`.
     They share one adapter; the difference is server-side only (M-2 batches the broadcast).
   - M-1: a packed TS format (`as2` evwire), its own decoder.
4. The probe: count received frames with BH_RT_COUNT, and sent messages from Kong's `/realtime/v1/api/broadcast` log lines times the messages per POST.
   Safe games = min(99, floor(100 / (moves per s per game × messages per move))), with moves per s per game from hum96.
