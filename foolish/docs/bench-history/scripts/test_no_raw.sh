#!/bin/bash
# test_no_raw.sh - fails if a raw run file is staged in git: event records
# (ev.*, *.bin), CPU samples (cpu.log*), server logs, client errors, game id
# lists. Raw files live under $BH_RAW, outside every worktree (keep_run.sh).
# Run it before each commit of results; build_client.sh runs it too.
set -euo pipefail
top=$(git rev-parse --show-toplevel)
bad=$(git -C "$top" diff --cached --name-only --diff-filter=ACMR |
      grep -E '(^|/)(ev\.[^/]*|[^/]*\.bin|cpu\.log[^/]*|server\.log[^/]*|client\.err|gids?\.[^/]*|gid\.[0-9]+)$' || true)
if [ -n "$bad" ]; then
    echo "test_no_raw: FAIL: raw run files are staged (they belong under \$BH_RAW):"
    echo "$bad"
    exit 1
fi
echo "test_no_raw: ok (no raw run file staged)"
