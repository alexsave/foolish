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
  A full row costs about 80,000 edge function calls, so the 90% guard (450,000) stops the trip in the sixth row.
  The C-era rows go first so the guard stops JSON rows, which have local results.
- usage.tsv counts each run's function calls and Realtime messages; projects.tsv each deleted project's life.

## Teardown

`BH_STACK=sb scripts/aws/down.sh`, then `sb_hosted.sh LABEL down` for any project left, then the proof (teardown.txt).
