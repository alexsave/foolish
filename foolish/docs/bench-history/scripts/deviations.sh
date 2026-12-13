# deviations.sh - sourced by the build scripts. A milestone that cannot run the
# bench as it was built carries a "deviations=NAME[,NAME]" field in its
# milestones.txt row, and each NAME is a patch, scripts/patches/NAME.patch, or an
# SQL file, scripts/patches/NAME.sql (the Supabase eras: sb_stack.sh applies it to
# the database after the tree's seed.sql and migrations; the tree is not changed).
# This is the one place a build changes a commit's tree or its database.
#
#   bh_deviations COMMIT        prints the names of the row with that commit (one line, comma-separated; empty for none)
#   bh_apply_deviations COMMIT DIR
#                               applies them to the archive at DIR, after the checkout and before the build,
#                               checks that each patch touched only its own files, and writes DIR/.deviations

bh_deviations() {   # bh_deviations LABEL|COMMIT: a row label first (two rows can share a commit, as M-5 and M-5fix)
    local d
    d=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
    if awk -v l="$1" '$1 == l { f = 1 } END { exit !f }' "$d/milestones.txt"; then
        awk -v l="$1" '$1 == l { for (i = 5; i <= NF; i++) if ($i ~ /^deviations=/) { sub(/^deviations=/, "", $i); print $i; exit } }' "$d/milestones.txt"
        return 0
    fi
    awk -v c="$1" '$2 == c || (length(c) >= 7 && index($2, c) == 1) || (length($2) >= 7 && index(c, $2) == 1) {
        for (i = 5; i <= NF; i++) if ($i ~ /^deviations=/) { sub(/^deviations=/, "", $i); print $i; exit }
    }' "$d/milestones.txt"
}

bh_apply_deviations() {
    local c=$1 dir=$2 d names n p want got
    d=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
    names=$(bh_deviations "$c")
    : > "$dir/.deviations"
    [ -n "$names" ] || return 0
    for n in ${names//,/ }; do
        if [ -f "$d/patches/$n.sql" ]; then   # applied to the database by sb_stack.sh, recorded here
            echo "$n $(shasum -a 256 < "$d/patches/$n.sql" | cut -d' ' -f1) sql" >> "$dir/.deviations"
            continue
        fi
        p=$d/patches/$n.patch
        [ -f "$p" ] || { echo "deviations: $p is missing"; return 1; }
        (cd "$dir" && git apply --check "$p" && git apply "$p") || { echo "deviations: $n.patch does not apply to $c"; return 1; }
        want=$(grep -E '^\+\+\+ b/' "$p" | sed 's#^+++ b/##' | sort | tr '\n' ' ')
        got=$(cd "$dir" && git apply --numstat -R "$p" | awk '{ print $3 }' | sort | tr '\n' ' ')
        [ "$want" = "$got" ] || { echo "deviations: $n.patch touched [$got], expected [$want]"; return 1; }
        echo "$n $(shasum -a 256 < "$p" | cut -d' ' -f1)" >> "$dir/.deviations"
        echo "deviations: applied $n.patch to $c ($want)"
    done
}
