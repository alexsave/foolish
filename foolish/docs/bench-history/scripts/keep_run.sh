#!/bin/bash
# keep_run.sh RAWDIR RESDIR - keeps what git holds of one run.
#
# The raw files (event records, CPU samples, server log) stay in RAWDIR, under
# $BH_RAW (default /Users/alex/Dev/foolish-bench-history-raw), which is outside
# every git worktree. RESDIR (in git, under results/) gets summary.txt,
# env.txt, conf.txt, merge.txt, irq.txt, lambda.txt (the Lambda trip), rt.txt (the Supabase Realtime probe) and fn.txt (the Supabase function calls) as they are (one level down too),
# and MANIFEST: "sha256 size path" for every raw file, so each number traces
# to the raw file it came from.
set -euo pipefail
RAW=${1:?usage: keep_run.sh RAWDIR RESDIR}
RES=${2:?usage: keep_run.sh RAWDIR RESDIR}
if git -C "$RAW" rev-parse --is-inside-work-tree > /dev/null 2>&1; then
    echo "keep_run: REFUSED: $RAW is inside a git worktree; raw files live under \$BH_RAW"
    exit 1
fi
mkdir -p "$RES"
# The small text files, at RAWDIR's top or one level down (a trip run has load/ and srv/).
(cd "$RAW" && find . -maxdepth 2 -type f \( -name summary.txt -o -name env.txt -o -name conf.txt -o -name merge.txt -o -name irq.txt -o -name lambda.txt -o -name rt.txt -o -name fn.txt \) | sed 's|^\./||') |
    while IFS= read -r p; do
        mkdir -p "$RES/$(dirname "$p")"
        cp "$RAW/$p" "$RES/$p"
    done
sum() { if command -v sha256sum > /dev/null 2>&1; then sha256sum "$1" | cut -d' ' -f1; else shasum -a 256 "$1" | cut -d' ' -f1; fi; }
{
    echo "# raw $RAW"
    (cd "$RAW" && find . -type f | sed 's|^\./||' | LC_ALL=C sort) | while IFS= read -r p; do
        printf '%s %s %s\n' "$(sum "$RAW/$p")" "$(wc -c < "$RAW/$p" | tr -d ' ')" "$p"
    done
} > "$RES/MANIFEST"
