# The Supabase trip: handoff

Branch `bench-history-sbtrip`, worktree `/Users/alex/Dev/foolish-wt-bench-sbtrip`.
BH_WORK is `/private/tmp/claude-501/s/349591713492/scratchpad/sbt/work` (trees in `sb/LABEL/tree`, Mac clients in `COMMIT/bin`).
Raw files are in `/Users/alex/Dev/foolish-bench-history-raw/sb/`.

## How a row runs

1. `scripts/sb_hosted.sh LABEL up`: makes foolish-bench-LABEL (us-east-1, Free), applies the SQL, sets the auth config, deploys the functions with `--use-api`.
2. `BH_STACK=sb BH_ROWS=LABEL scripts/aws/run.sh publish`: the target and the anon key go to the bucket.
3. `sb_hosted.sh LABEL deploy`, then `run.sh cold`: a fresh deploy, then 20 first calls (cold-LABEL.txt).
4. `run.sh onegame`: one game from r1 (sat1, 35 s).
5. `BH_FROM=N BH_ONLY=M run.sh runs`: the 18 runs, 4 a chunk (about 12 min).
6. `run.sh pull retire`: summaries, then the project's life totals to projects.tsv, then the delete.

The scratch driver `row.sh LABEL up|cold|one|runs FROM ONLY|retire` wraps these steps.

## State

- The boxes (state.env) build every client at boot from the checked sources (build_sb.sh); both gave the same sha256 (clients_linux.txt).
- Row order: M-2, M-1, then M0 and M1, then M-5, M-4, M-3.
- Done: M-2 and M-1 (18 runs and the one game each, projects deleted).
- Dropped: M0 and M1. CLI 3.1.0 `--use-api` refuses the `static_files` wasm outside the source root (deploy-M0-failed.txt, deploy-M1-failed.txt); the brief says stop on the row.
- A full row costs about 70,000 edge function calls (projects.tsv), so the three JSON rows fit under the 90% guard.
- M-5 needs a 150 s one-game window (`BH_ONE_TRY=2 BH_ONE_WINDOW=150 row.sh M-5 one`): its moves are slower, so no game ends in 35 s.
- usage.tsv counts each run's function calls and Realtime messages; projects.tsv each deleted project's life.

## Teardown

`BH_STACK=sb scripts/aws/down.sh`, then `sb_hosted.sh LABEL down` for any project left, then the proof (teardown.txt).

## Paused at 2026-12-13T04:00Z: the AWS CLI session expired

The Mac's AWS session expired during M-5-hum96-r2-sb-3 (run 14 of M-5); `aws login` needs Alex.
The run on r2 had started; its files go to the bucket by the box's own role, so `run.sh pull` fetches them later.

- Done: M-2, M-1 (retired); M-5 runs 1 to 13 and both one games (summaries made on the Mac by the pull steps without the S3 sync).
- Dropped: M0, M1 (deploy refusal, see above).
- Still active on Supabase: foolish-bench-M-5 (jcglkeyuzjojmpjpykbl) and foolish-bench-M-4 (uzmtrbjhikmmsqchdhmf, up and published, no runs). No cron jobs, so they use no calls while idle.
- AWS: both load boxes halt and terminate themselves about 06:21Z (150 min after the last re-arm). The SGs, the role, the instance profile and the bucket stay until `down.sh`.
- Spend at 03:50Z: 1.91 USD; to the boxes' halt about 3.4 USD.
- Quota at 03:50Z: 130,764 of 500,000 function calls, 425,137 of 2,000,000 Realtime messages.

To resume, after `aws login`:

1. If the boxes are gone, run `BH_STACK=sb scripts/aws/up.sh` (it builds the clients at boot), then `run.sh publish` for M-5 and M-4.
2. Run `BH_ROWS=M-5 run.sh pull`, then M-5 runs 14 to 18 (`row.sh M-5 runs 14 15`, then `16 17`, then `18 18`); run 14 again only if its files are not in the bucket.
3. Run `row.sh M-5 retire`, then the M-4 row (cold, one, runs in chunks of 2), then M-3 (up, cold, one, runs, retire).
4. Run the teardown: `BH_STACK=sb scripts/aws/down.sh`, the proof, and delete `~/.config/foolish-bench/origin_secret_19c5fd` and any `sb-*.env` left.

To end the trip without the last rows: run `sb_hosted.sh M-5 down` and `sb_hosted.sh M-4 down` (these need only the Supabase token), then step 4.

## Finished 2026-12-13T06:55Z

All rows ran or were dropped: M-2, M-1, M-5, M-4 and M-3 have 18 runs each; M0 and M1 were refused by CLI 3.1.0 and by their own CLI 2.116.0 (no Docker on r1, so API bundling).
The teardown is done (teardown.txt, TEARDOWN_OK); nothing is kept.

## The M0 and M1 retry (2026-12-13, Alex approved; stop at 5 USD)

Cause of the first refusal: CLI 2.116.0 takes the git root as the source root and bundles with Docker when Docker runs.
The commits' runner had both; the first trip's tree had no .git and r1 had no Docker.
pkg/sb_deploy_box.sh now makes the tree a git checkout and runs Docker for the deploy only (stopped after).

- Stack: bucket foolish-bench-sb-f34271, r1 i-0224b35b65d99635c (us-east-1), r2 i-0bccd34c2b3ba4088 (us-west-2). Driver: scratchpad sbt/row2.sh.
- M0: done (cold, one1 failed on the first Realtime join, one2 played, 18 runs), project deleted 13:41Z, 90,599 function calls.
- M1: project foolish-bench-M1 (ewvpfungbzpqxhtkfnbq), Docker deploy OK, cold done, one1 first-join failure, one2 played. Runs 1 to 5 from the Mac.
- Runs 6 to 18 of M1: the boxes drive them (pkg/autoplan.sh, plan s3://foolish-bench-sb-f34271/auto/m1/plan.txt), so they go on while the Mac is offline.
  Each box writes auto/m1/done-IDX ("RUN t0 t1 rc") and auto/m1/log-ARM.txt. The Mac wrote done-5.
  The boxes halt 150 min after their last run start.

To finish M1 after the Mac is back:
1. Read auto/m1/log-r1.txt, log-r2.txt and the done-* markers.
2. For each run 6 to 18: sb_hosted.sh M1 logs T0 T1+5 into the raw run dir (fn.txt), the conf.txt, and the usage.tsv line (as sb.sh one_sb does after a run).
3. row2.sh M1 retire (pull, life totals, delete).
4. Then the fixed rows (patches/M-5fix-start.patch, patches/M2fix-throttle.patch), if the Free quota leaves room, then down.sh and the teardown proof.
