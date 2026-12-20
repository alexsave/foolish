#!/usr/bin/env bash
# Regenerate every structgen output with the libclang tool, one run per build.
# Layout flags come from c/Makefile itself, so a -D cap change there is picked up.
#
#   sdk/ts/gen/             the modules production TS imports: accessors, and
#                           layout_hash.<build>.ts, the LAYOUT_HASH each wasm
#                           module is checked against (its own module, so the
#                           browser can check it without importing a reader of
#                           the unmasked Game - e2e/security_client_boundary)
#   sdk/kotlin/gen/         the module a JVM client compiles: the same value
#                           snapshots again, over the bytes JNI hands across
#                           rather than over an address the JVM cannot hold.
#                           Generated for an Android triple and the headers'
#                           DEFAULT caps (specs/android_layout.args says why),
#                           and it carries its own sgCheckLayout.
#   sdk/swift/gen/          the module FoolishKit compiles: value snapshots of
#                           the structs iOS reads out of the kernel it LINKS,
#                           generated for the iOS caps and the iOS triple. Its
#                           SG_LAYOUT_HASH is the one c/Makefile bakes into the
#                           library (`make ios-lib`), so a stale xcframework or
#                           a stale module is a startup refusal, never a wrong
#                           offset (sdk/swift/KernelLayout.swift).
#   tools/structgen/gen/    the generator's own genericity fixtures
#
#   gen.sh                 write all four. THIS RUNS AS PART OF EVERY BUILD -
#                          `npm run build`, `typecheck` and every test lane go
#                          through it (package.json, the `gen` script and its
#                          pre-hooks), so the modules a lane compiles are the
#                          ones this tree's headers describe.
#   gen.sh --verify-wasm   …and link test/verify.c into build/verify.wasm, which
#                          test/verify.test.ts reads. Separate because that link
#                          needs wasm-ld, and a lane that only needs the modules
#                          should only need libclang.
#   gen.sh --check         generate TWICE, as two separate processes into two
#                          temp trees, and refuse a difference. The generator
#                          has to be a function of this tree and of nothing else.
#   gen.sh --check-exports hold each generated exports interface (sdk/ts/gen/
#                          exports.<link>.ts) against the wasm module that link
#                          BUILT, and refuse any difference: a name on one side
#                          only, or a function whose wasm signature is not its C
#                          definition's. Writes nothing and needs the modules
#                          (`make -C c wasm-msg wasm-web wasm-oracle
#                          wasm-oracle-mt`), which is why it is not
#                          part of plain gen.sh: generation comes BEFORE the
#                          build it describes. e2e/wasm_exports.test.ts runs it.
#   gen.sh --print-dirs    the output directories, repo-relative. Needs no
#                          toolchain: it is how the gate below asks what is
#                          generated instead of keeping its own list.
#
# NOTHING HERE IS COMMITTED, and the argument is one this repo has already paid
# for. `verify.wasm` sat committed under gen/ with `diff -x verify.wasm` excusing
# it from the freshness check, because its bytes really are the toolchain's; the
# exclusion is what let it rot, still holding the layouts anim_plan.h had before
# AnimPlan grew while `gen.sh --check` reported everything fresh (f6338351). An
# artifact nothing compares is an artifact nothing keeps fresh, and the cheapest
# way to have nothing to compare is to have nothing committed. So these are
# ignored build outputs, written by every lane that consumes them, and
# e2e/validation/generated_outputs_validation.test.ts refuses a tracked one.
#
# What --check USED to do was diff the committed copies against a fresh run.
# With nothing committed there is no stale copy to find, so it proves the other
# half instead: that two runs agree. A generator that ordered a hash table by
# address, or wrote a timestamp, would hand two lanes of the same commit two
# different layouts, and only the LAYOUT_HASH handshake would ever notice. It is
# the check gen.sh already makes of verify.wasm, applied to the modules.
#
# That is safe only because the generated TEXT does not depend on which libclang
# writes it. Measured on this tree, byte-identical including both layout hashes:
# Homebrew clang 22.1.8 (macOS arm64), apt.llvm.org clang 22.1.8 (Linux x86_64
# and aarch64) and Ubuntu clang 18.1.3. test/hash.sh independently pins the hash
# itself to layout facts only, which is the second line of defence.
#
# game_layout.<build>.ts and layout_hash.<build>.ts are ALSO written by the wasm make targets (c/Makefile,
# "Layout hash"), from the same specs/game_layout.args and the same flags, so
# `make -C c wasm-web` after a header edit leaves the module and the wasm in
# agreement. This script is the full regeneration and the CI check.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$(cd "$here/../.." && pwd)"
# The repo root, one above the product: shared/ lives there, beside foolish/.
mono="$(cd "$root/.." && pwd)"

# THE GENERATOR IS SHARED, ITS CONFIGURATION IS NOT. structgen and datagen build
# for both products in this monorepo and live in shared/tools; what they are
# POINTED AT - specs/*.args, this script, and the product test fixtures - is
# foolish's and stays beside it. So two roots below: "$sg" is the tool, "$here"
# is this product's configuration of it.
sg="$mono/shared/tools/structgen"

# The output directories, repo-relative, as ONE fact. `gen.sh --print-dirs`
# answers with them and needs no toolchain, so the gate that refuses a tracked
# structgen output (e2e/validation/generated_outputs_validation.test.ts) asks
# the generator what it writes instead of keeping its own list. Printed before
# anything is built, for the same reason.
OUT_DIRS="sdk/ts/gen
sdk/swift/gen
sdk/kotlin/gen
tools/structgen/gen"
if [ "${1:-}" = "--print-dirs" ]; then printf '%s\n' "$OUT_DIRS"; exit 0; fi

CLANG="${WASM_CC:-/opt/homebrew/opt/llvm/bin/clang}"
make -s -C "$sg" build/structgen
SG="$sg/build/structgen"
# --no-print-directory: `-s` does not silence "Entering directory", and this
# output is CAPTURED into compiler flags. Harmless from a shell, five lines of
# English in $CFLAGS the day anything calls this from a make recipe.
flags() { make -s --no-print-directory -C "$root/c" -f Makefile -f "$sg/print.mk" "sg-print-$1"; }
spec() { grep -v '^[[:space:]]*#' "$here/specs/$1.args"; }
BOTS="$(flags WASM_BOT_CFLAGS)"
# …and the same four as absolute paths, read back from the one list above so
# the two cannot drift.
prod="$root/$(printf '%s\n' "$OUT_DIRS" | sed -n 1p)"
swift="$root/$(printf '%s\n' "$OUT_DIRS" | sed -n 2p)"
kotlin="$root/$(printf '%s\n' "$OUT_DIRS" | sed -n 3p)"
fixtures="$root/$(printf '%s\n' "$OUT_DIRS" | sed -n 4p)"
# Where the two --check runs are told to write. Not for general use: the whole
# point of this script is that a build writes the real thing.
if [ -n "${SG_OUT_ROOT:-}" ]; then
  prod="$SG_OUT_ROOT/ts"; swift="$SG_OUT_ROOT/swift"; kotlin="$SG_OUT_ROOT/kotlin"; fixtures="$SG_OUT_ROOT/fixtures"
fi

# EVERYTHING IS GENERATED INTO A STAGING TREE and then published file by file,
# and a file is only written when its CONTENT differs (publish, below). A file
# whose bytes did not change keeps its modification time.
#
# That is what lets this script run on every build. It used to write each
# module in place, so every run made every module look new: harmless to `npm
# run build`, but Xcode recompiles whatever imports a Swift file that moved, so
# the iOS build could not call it and did not. An edit to a string table in C
# then reached the app only when somebody remembered to run this, with the C's
# tests and the Swift tests both green in between - the same gap the kernel
# library had until the build started building it. Now the build runs this
# first, every time (ios/project.yml, the FoolishKernel target), and it costs
# about two seconds and recompiles nothing unless a module really changed.
#
# It is also why a run that FAILS leaves the published modules as they were,
# instead of half of them from the new headers.
publishing=0
if [ -z "${SG_OUT_ROOT:-}" ]; then
  stage="$(mktemp -d)"
  trap 'rm -rf "$stage"' EXIT
  publishing=1
  pub_prod="$prod"; pub_swift="$swift"; pub_kotlin="$kotlin"; pub_fixtures="$fixtures"
  prod="$stage/ts"; swift="$stage/swift"; kotlin="$stage/kotlin"; fixtures="$stage/fixtures"
fi
# publish <staged dir> <real dir>: every staged file, to the same path under
# the real directory, written only if it is not already those bytes. Nothing is
# ever deleted from the real directory: the wasm make targets write some of the
# same files there (c/Makefile, "Layout hash"), and what a removed language
# leaves behind is an ignored build output, not this script's to sweep.
publish() {
  ( cd "$1" && find . -type f | sort ) | while IFS= read -r f; do
    f="${f#./}"
    if ! cmp -s "$1/$f" "$2/$f"; then
      mkdir -p "$(dirname "$2/$f")"
      cp "$1/$f" "$2/$f"
    fi
  done
}
check=0
check_exports=0
case "${1:-}" in
  ""|--check|--verify-wasm|--check-exports) ;;
  *) echo "gen.sh: unknown argument '$1' (want nothing, --check, --check-exports, --verify-wasm or --print-dirs)" >&2; exit 2 ;;
esac
[ "${1:-}" = "--check" ] && check=1
[ "${1:-}" = "--check-exports" ] && check_exports=1
mkdir -p "$prod" "$fixtures" "$swift" "$kotlin"

# ---- what each link of the kernel exports (structgen --link) --------------------
#
# `instance.exports` is untyped, so every host cast it to an interface somebody
# typed by hand - a couple of hundred lines across sdk/ts and src/oracle, each a
# copy of a C signature that could change underneath it and still compile. These
# are those interfaces, written from the two places the facts already are: WHICH
# functions from the link line, WHAT they take from the C that defines them.
#
# THE LINK LINE IS READ OUT OF c/Makefile, not restated here. Each `ex_link`
# below names the make VARIABLES its recipe passes the linker, and structgen
# reads the `-Wl,--export=NAME` tokens out of their values, so adding an export
# to a WASM_*_EXPORTS list is the whole change: the next gen types it, for
# exactly the links whose lists carry it. That is also why there is one
# interface PER LINK and no optional member: the web.wasm a browser downloads
# and the test build are two links of the same objects that export two
# different sets, and each module's set is known here.
#
# What this cannot see is a recipe that stops using the variables named below.
# `gen.sh --check-exports` closes that: it reads the BUILT module's own export
# and type sections and refuses any difference from the interface.
#
# -DSG_LAYOUT_HASH=0: wasm_api.c refuses to compile without the hash c/Makefile
# bakes in, and a prototype does not depend on its value.
#
# FOUR PARSES, SIDE BY SIDE, AND ONE MAKE. This runs before every type-check and
# every test lane, so it is assembled first and run once: `ex_link` and `ex_run`
# only record what they are asked, and `ex_go` reads every variable they named
# out of c/Makefile in a single make, then starts the runs together and waits
# for each. Done one at a time, with a make per variable, it cost more than the
# whole of the rest of this script.
EX_LINKS=()   # "run|INTERFACE|OUT.ts|MODULE.wasm|MAKE_VARIABLE..."
EX_RUNS=()    # "BUILD|CFLAGS_VARIABLE|SRC_VARIABLE"
ex_link() { # INTERFACE OUT.ts MODULE.wasm MAKE_VARIABLE...: one link of the run that the next ex_run closes
  # MODULE '-' is a link that is no wasm module (the native table host): it has
  # an interface to write and no module for --check-exports to hold it against.
  [ "$check_exports" = 1 ] && [ "$3" = - ] && return 0
  local head="${#EX_RUNS[@]}|$1|$2|$3"; shift 3
  EX_LINKS+=("$head|$*")
}
ex_run() { # BUILD CFLAGS_VARIABLE SRC_VARIABLE: one parse of the sources, for every link since the last
  EX_RUNS+=("$1|$2|$3")
}
ex_go() {
  local names="" n v line i=0 r l
  for r in "${EX_RUNS[@]}"; do IFS='|' read -r _ n v <<< "$r"; names="$names $n $v"; done
  for l in "${EX_LINKS[@]}"; do names="$names ${l##*|}"; done
  # Each variable once (make builds a goal named twice only once), one line each.
  names="$(printf '%s\n' $names | awk '!seen[$0]++')"
  # shellcheck disable=SC2086
  while IFS= read -r line; do
    i=$((i + 1)); n="$(printf '%s\n' $names | sed -n "${i}p")"
    printf -v "EXV_$n" '%s' "$line"
  done < <(make -s --no-print-directory -C "$root/c" -f Makefile -f "$sg/print.mk" $(printf 'sg-print-%s ' $names))
  [ "$i" = "$(printf '%s\n' $names | wc -l | tr -d ' ')" ] || { echo "gen: c/Makefile answered $i of the variables the exports runs asked for" >&2; exit 1; }
  local pids=() ri=0 build cflags src cmd srcs s iface file module vars link ref all=()
  # EVERY SOURCE A RUN READS, MADE FIRST. A link's sources are not all
  # committed: some are written by c/Makefile (build/gen/cue_takes.c, the take
  # table soundgen ctable writes for web.wasm and the iOS kernel), and this runs
  # before any build, so in a fresh checkout they do not exist yet. One make of
  # every source brings the generated ones up to date by c/Makefile's own rules
  # and does nothing for a committed file; a source make cannot find or make
  # stops here, named, before structgen reads anything. (A source named twice
  # is made once: make builds a goal once.)
  for r in "${EX_RUNS[@]}"; do
    IFS='|' read -r _ _ src <<< "$r"; ref="EXV_$src"
    set -f
    for s in ${!ref}; do all+=("$s"); done
    set +f
  done
  make -s --no-print-directory -C "$root/c" "${all[@]}" \
    || { echo "gen: c/Makefile could not make the sources the exports runs read" >&2; exit 1; }
  for r in "${EX_RUNS[@]}"; do
    IFS='|' read -r build cflags src <<< "$r"
    srcs=(); ref="EXV_$src"
    set -f
    for s in ${!ref}; do srcs+=(--source "$s"); done
    set +f
    ref="EXV_$cflags"
    cmd=("$SG" --cwd "$root/c" --build "$build=${!ref} -DSG_LAYOUT_HASH=0" "${srcs[@]}")
    for l in "${EX_LINKS[@]}"; do
      IFS='|' read -r n iface file module vars <<< "$l"
      [ "$n" = "$ri" ] || continue
      # The leading space is load-bearing: one of these values begins with
      # `--target`, and structgen takes an argument that begins with `--` for
      # the next flag.
      link=""
      for v in $vars; do ref="EXV_$v"; link="$link ${!ref}"; done
      cmd+=(--link "$link" --exports-name "$iface")
      if [ "$check_exports" = 1 ]; then cmd+=(--check-wasm "$root/c/build/$module"); else cmd+=(--exports-ts "$prod/$file"); fi
    done
    "${cmd[@]}" &
    pids+=($!)
    ri=$((ri + 1))
  done
  # Every run is waited for, so a refusal in one is not hidden by another's exit.
  local failed=0 p
  for p in "${pids[@]}"; do wait "$p" || failed=1; done
  [ "$failed" = 0 ] || exit 1
}
gen_exports() {
  # Two links of one set of objects, so one run: the browser's module, and the
  # native table host (c/tests/table_host.c), whose entries - the wasm entry
  # files' own functions, called natively - are typed from the same definitions
  # under the same flags.
  ex_link WebExports       exports.web.ts        web.wasm WASM_BOT_LDFLAGS WASM_WEB_EXPORTS
  ex_link PromoExports     exports.promo.ts      promo.wasm WASM_BOT_LDFLAGS WASM_PROMO_EXPORTS
  ex_link TableHostExports exports.table_host.ts -        TABLE_HOST_EXPORTS
  ex_run bots WASM_BOT_CFLAGS WASM_BOT_SRC
  # The iMessage extension's module: its own sources, flags and export lists.
  ex_link MsgExports      exports.msg.ts       msg.wasm       WASM_MSG_LDFLAGS WASM_MSG_API_EXPORTS WASM_MSG_EXPORTS
  ex_run msg WASM_MSG_CFLAGS WASM_MSG_SRC
  # The Infinite Oracle's two: the same sources under the Oracle's flags, and
  # the threaded build, which adds wasm_oracle_mt.c and imports its memory.
  ex_link OracleExports   exports.oracle.ts    oracle.wasm    WASM_ORACLE_LDFLAGS WASM_ORACLE_EXPORTS
  ex_run oracle WASM_ORACLE_CFLAGS WASM_ORACLE_SRC
  ex_link OracleMtExports exports.oracle_mt.ts oracle-mt.wasm WASM_ORACLE_MT_LDFLAGS WASM_ORACLE_MT_EXPORTS
  ex_run oracle_mt WASM_ORACLE_MT_CFLAGS WASM_ORACLE_MT_SRC
  ex_go
}
if [ "$check_exports" = 1 ]; then
  gen_exports
  echo "gen: every exports interface is the module its link built, name for name and type for type"
  exit 0
fi
gen_exports

# The resident Game prefix the TS marshal reads and writes, per wasm build.
set -f   # the spec is split on whitespace, never globbed
# shellcheck disable=SC2207
GAME=(--cwd "$root/c" $(spec game_layout))
set +f
"$SG" "${GAME[@]}" --build "bots=$BOTS" --ts "$prod/game_layout.bots.ts" --hash-ts "$prod/layout_hash.bots.ts"
"$SG" --cwd "$root/c" --header anim_plan.h --header legal.h --build "bots=$BOTS" \
  --root AnimPlan --root AnimFrame --root AnimBeats --root AnimEvent --root LegalMoves \
  --const ANIM_TIME_MS --const ANIM_GAP_MS --const ANIM_BOUT_END_HOLD_MS --const ANIM_DECK_DOWN_MS \
  --const ANIM_STEP_NONE --const ANIM_NEVER --const ANIM_MAX_STEPS \
  --const ANIM_EVT_ --const ANIM_LOC_ --const ANIM_CONFLICT_ --const ANIM_SEAT_NONE \
  --const ANIM_NO_MASK --const ANIM_CLAIM_ \
  --const ANIM_CUE_ --const ANIM_N_CUES --const ANIM_SOUND_ \
  --ts "$prod/anim.bots.ts"

# The web client's reader of its slot (c/src/client_table.h): snapshot readers
# only, no accessor over the struct (specs/view_layout.args).
set -f
# shellcheck disable=SC2207
VIEW=(--cwd "$root/c" $(spec view_layout))
set +f
"$SG" "${VIEW[@]}" --build "bots=$BOTS" --ts "$prod/view_layout.bots.ts"

# The backend's client (c/src/netclient.h): what the web sends c_base and how it
# reads the answers and the push stream (specs/net_layout.args).
set -f
# shellcheck disable=SC2207
NET=(--cwd "$root/c" $(spec net_layout))
set +f
"$SG" "${NET[@]}" --build "bots=$BOTS" --ts "$prod/net_layout.bots.ts"

# The share link's extras (c/src/replay_extras.h ReplayExtras): a snapshot
# reader, a writer and the codec's constants (specs/msg_layout.args).
set -f
# shellcheck disable=SC2207
MSG=(--cwd "$root/c" $(spec msg_layout))
set +f
"$SG" "${MSG[@]}" --build "bots=$BOTS" --ts "$prod/msg_layout.bots.ts"

# The kernel's numbers a host needs with no struct beside them: refusal codes,
# sentinels, strides, and the value -> name tables (specs/kernel_consts.args).
set -f
# shellcheck disable=SC2207
KCONSTS=(--cwd "$root/c" $(spec kernel_consts))
set +f
"$SG" "${KCONSTS[@]}" --build "bots=$BOTS" --ts "$prod/kernel_consts.bots.ts"

# The Oracle's Mode B candidate table (c/src/oracle_mt.h), read back from
# oracle-mt.wasm (specs/oracle_layout.args).
set -f
# shellcheck disable=SC2207
ORACLE=(--cwd "$root/c" $(spec oracle_layout))
set +f
"$SG" "${ORACLE[@]}" --build "oracle_mt=$(flags WASM_ORACLE_MT_CFLAGS)" --ts "$prod/oracle_layout.oracle_mt.ts"

# The Oracle's Mode A answer and knobs (c/src/oracle_answer.h), read back from
# and written into oracle.wasm (specs/oracle_answer.args).
set -f
# shellcheck disable=SC2207
ANSWER=(--cwd "$root/c" $(spec oracle_answer))
set +f
"$SG" "${ANSWER[@]}" --build "oracle=$(flags WASM_ORACLE_CFLAGS)" --ts "$prod/oracle_answer.oracle.ts"

# The structs iOS reads out of the kernel it LINKS (specs/ios_layout.args), as
# Swift value snapshots. Its own caps and its own triple: neither is the wasm
# build's, and the layouts really do differ - a pointer alone is 4 bytes there
# and 8 here.
set -f
# shellcheck disable=SC2207
IOS=(--cwd "$root/c" $(spec ios_layout))
set +f
"$SG" "${IOS[@]}" --build "ios=$(flags IOS_CFLAGS)" --target "$(flags IOS_LAYOUT_TRIPLE)" \
  --swift "$swift/kernel.ios.swift"

# The same structs again for a JVM client (specs/android_layout.args), as Kotlin
# value snapshots over a ByteBuffer. Its own triple, and the headers' DEFAULT
# caps rather than a borrowed set: c/Makefile has no Android flags to read, and
# IOS_CAPS is shrunk for an iMessage extension's memory ceiling, which an app
# does not have. A cap mismatch between this module and an NDK build of the
# kernel is what the generated sgCheckLayout refuses at startup.
#
# ONE ABI, and aarch64 is it, because that is what ships. The other Android ABIs
# lay these structs out identically - there is no pointer in them, which is why
# Kotlin can read them at all - but plain `char` is unsigned on ARM and signed
# on x86, and the layout hash carries a scalar's kind. So an x86_64 run writes
# the same readers under a different hash; test/kotlin.sh pins exactly that, and
# an emulator build has to be stamped from its own run.
ANDROID_TRIPLE="aarch64-linux-android21"
set -f
# shellcheck disable=SC2207
ANDROID=(--cwd "$root/c" $(spec android_layout))
set +f
"$SG" "${ANDROID[@]}" --build "android=-O2 -Isrc" --target "$ANDROID_TRIPLE" \
  --kotlin "$kotlin/Kernel.kt" --kotlin-package cards.foolish.kernel

# ---- the translated strings (shared/tools/datagen) --------------------------
#
# A SIBLING TOOL, not a structgen flag. structgen asks clang for shape - every
# offset, size and stride - and never reads a value; datagen asks for contents
# and never reads a layout. They share this driver, tools/llvm.mk and the
# libclang it finds, and nothing else. See shared/tools/datagen/datagen.c.
#
# The source is c/i18n: one keys.h, one registry, and one strings_<code>.c per
# language. NONE OF IT IS COMPILED INTO ANYTHING SHIPPED - c/i18n is outside
# c/src and appears in no *_SRC list, because twenty-five languages is around
# 150 KB of string data and web.wasm.gz is downloaded by every visitor.
# The gate is e2e/validation/i18n_source_of_truth.test.ts, whose first test
# ('no translated string reaches the shipped wasm') gunzips the shipped module
# and searches it rather than trusting this comment.
#
# ONE MODULE PER LANGUAGE, and that is a bundle decision, not tidiness: a
# dynamic import keeps every export of its target alive in the web bundle
# whatever the importer uses (src/wasm/msgKernel.ts learned this the expensive
# way), so the module the site imports for a language has to BE one language.
make -s -C "$mono/shared/tools/datagen" build/datagen
DG="$mono/shared/tools/datagen/build/datagen"
i18n_ts="$prod/i18n"; i18n_swift="$swift/i18n"; i18n_kotlin="$kotlin/i18n"
mkdir -p "$i18n_ts" "$i18n_swift" "$i18n_kotlin"
dg() { "$DG" --cwd "$root/c/i18n" "$@"; }
# The registry is shared/c/i18n/languages.h: uttt/ compiles the same language
# set into its kernel, so the list of languages is one file for both products.
dgl() { "$DG" --cwd "$mono/shared/c/i18n" "$@"; }

# The registry first: what languages there are, what each calls itself, and
# which way it is written. A table of structs, so datagen reads its columns by
# field name - the case that proves this tool is not string-table-shaped.
dgl --header languages.h --table FS_LANGUAGES --require-complete --name FoolishLanguages \
   --ts "$i18n_ts/languages.ts" --swift "$i18n_swift/FoolishLanguages.swift" \
   --kotlin "$i18n_kotlin/FoolishLanguages.kt" --kotlin-package cards.foolish.i18n
# Every key that exists, in one list. --ts-const so TypeScript keeps them as
# LITERAL types: the website's `StringId` union is derived from this array
# (src/common/strings.ts), so the set of keys a call site may ask for is
# the set the C declares, checked by tsc, and not a second list to fall behind.
dg --header keys.h --table FS_KEY_NAME --require-complete --name FoolishStringKeys --ts-const \
   --ts "$i18n_ts/keys.ts" --swift "$i18n_swift/FoolishStringKeys.swift" \
   --kotlin "$i18n_kotlin/FoolishStringKeys.kt" --kotlin-package cards.foolish.i18n

# …and one module per language. THE LIST COMES FROM THE REGISTRY, read back out
# of the C, so adding a language is adding its file and its row and nothing
# else. A row whose strings_<code>.c is missing fails here, by name.
dgl --header languages.h --table FS_LANGUAGES --json "$i18n_ts/.languages.json"
codes="$(sed -n 's/.*"code": "\([a-z][a-z]*\)".*/\1/p' "$i18n_ts/.languages.json")"
rm -f "$i18n_ts/.languages.json"
[ -n "$codes" ] || { echo "gen: the language registry (shared/c/i18n/languages.h) read back empty" >&2; exit 1; }
for code in $codes; do
  up="$(printf '%s' "$code" | tr '[:lower:]' '[:upper:]')"
  cap="$(printf '%s%s' "$(printf '%s' "${code%"${code#?}"}" | tr '[:lower:]' '[:upper:]')" "${code#?}")"
  # --require-complete is the load-bearing flag. One 25-row table made a missing
  # key a compile error; twenty-five independent tables would make it a silent
  # empty string on a board in a language nobody here reads. This is what took
  # that job over, and it names every key it cannot find.
  #
  # Every language carries every key, so the strict form is what runs here.
  # datagen also has --require-complete-if TABLE.COLUMN, which requires only the
  # slots a companion column marks - the shape for a table that is allowed to be
  # partly translated. Nothing needs it today (shared/tools/datagen/test/cli.sh
  # covers it), and the day a key lands that cannot be translated in one commit, it is
  # the flag to reach for instead of letting a hole through unnoticed.
  dg --header "strings_$code.c" --table "FS_STRINGS_$up" --labels "FS_STRINGS_$up.0=FS_KEY_NAME" \
     --require-complete --name "FoolishStrings$cap" \
     --ts "$i18n_ts/strings.$code.ts" --swift "$i18n_swift/FoolishStrings$cap.swift" \
     --kotlin "$i18n_kotlin/FoolishStrings$cap.kt" --kotlin-package cards.foolish.i18n
done

# ---- what the refusal codes say (c/errtext, through datagen) --------------------
#
# The English a host logs or throws for a code the kernel returned: one table of
# { code, text } rows per family, each row written against the constant itself
# (c/errtext/error_text.h says why it is C). Read under the bots build's flags
# because the headers it includes are sized by them. Like c/i18n it is linked by
# nothing; e2e/validation/error_text_validation.test.ts holds every code to a row.
errtext_ts="$prod/errtext"
mkdir -p "$errtext_ts"
dge() { "$DG" --cwd "$root/c" --flags "$BOTS" --header errtext/error_text.h "$@"; }
dge --table MOVE_REJECT_TEXT         --name MoveRejectText        --ts "$errtext_ts/move_reject.ts"
dge --table MSG_ERROR_TEXT           --name MsgErrorText          --ts "$errtext_ts/msg.ts"
dge --table REPLAY_EXTRAS_ERROR_TEXT --name ReplayExtrasErrorText --ts "$errtext_ts/replay_extras.ts"
dge --table REPLAY_ERROR_TEXT        --name ReplayErrorText       --ts "$errtext_ts/replay.ts"

# ---- what a card's face says (c/cardtext, through datagen) ------------------------
#
# The rank labels by card value and each suit's glyph and ink, written against
# card.h's own numbering (c/cardtext/card_text.h says why it is C). Linked by
# nothing, like c/errtext.
dgc() { "$DG" --cwd "$root/c" --flags "$BOTS" --header cardtext/card_text.h "$@"; }
dgc --table CARD_RANK_LABEL --require-complete --name CardRankLabel --ts "$prod/card_rank.ts"
dgc --table CARD_SUIT_FACE  --require-complete --name CardSuitFace  --ts "$prod/card_suit.ts"

# ---- the promo codes (c/promo, through datagen) ------------------------------------
#
# The short paths on the promo playing cards, each the place it was handed out
# and the language its game opens in (c/promo/promo_codes.h says the rules a row
# keeps). Linked by nothing; the web's route reads the TS module.
"$DG" --cwd "$root/c" --header promo/promo_codes.h --table PROMO_CODES --name PromoCodes \
   --ts "$prod/promo_codes.ts"
"$DG" --cwd "$root/c" --header promo/promo_codes.h --table PROMO_LANG_DEFAULT --require-complete --name PromoLangDefault \
   --ts "$prod/promo_lang_default.ts"

# ---- the bot registry (c/src/bots.c, through datagen) ----------------------------
#
# One row per brain, indexed by its STRAT_* id: its names, the named bot's
# flags and tier, its city and its distance to the Kremlin. A row also holds the
# bot accounts' ids, an array no literal cell can say, so --columns reads only
# the fields a host needs and never evaluates the rest.
#
# The phone app's picker ladder and its km caption (ios/FoolishApp/PhoneOnly/
# BotNames.swift) read the Swift module. It is written to gen/phone/, which only
# the app target compiles (ios/project.yml): FoolishKit ships inside the iMessage
# app, where no bot ladder belongs. The TS module is what the e2e roster tests
# read the source's rows from, instead of parsing C as text.
mkdir -p "$swift/phone"
dgb() { "$DG" --cwd "$root/c" --flags "$BOTS" --header src/bots.c --table BOTS --name BotRegistry "$@"; }
dgb --columns key,tier,city,km --swift "$swift/phone/BotRegistry.swift"
dgb --columns name,key,knobs,uses_logs,seeded,offline,tier,city,km --ts "$prod/bot_registry.ts"

# Genericity fixtures (test/verify.test.ts).
"$SG" --cwd "$sg/test" --header kinds.h --root Kinds --build wasm= --const K_ --const KFLAG_ --ts "$fixtures/kinds.ts"
"$SG" --cwd "$sg/test" --header snap.h --root Snap --root SPtr --build wasm= --snapshot Snap --snapshot SPtr --snapshot-only \
  --count Snap.pairs=n_pairs --count Snap.items=n_items --count Snap.text=n_text --count SItem.text=len --writer Snap \
  --count SPtr.vals=n_vals --count SPtr.items=n_items --count SPtr.name=name_len --count SPtr.none=n_none --ts "$fixtures/snap.ts"

if [ "$publishing" = 1 ]; then
  publish "$prod" "$pub_prod"; publish "$swift" "$pub_swift"
  publish "$kotlin" "$pub_kotlin"; publish "$fixtures" "$pub_fixtures"
  rm -rf "$stage"; trap - EXIT
fi

if [ "$check" = 1 ]; then
  tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
  # Two independent PROCESSES, not two passes in one: whatever a run leaves
  # behind in memory cannot be what makes the second agree with the first.
  SG_OUT_ROOT="$tmp/a" bash "$0"
  SG_OUT_ROOT="$tmp/b" bash "$0"
  if diff -r "$tmp/a" "$tmp/b"; then
    echo "gen: reproducible - two runs of the generator over this tree wrote the same bytes"
    exit 0
  fi
  echo "gen: NOT reproducible - two runs of the generator over one tree disagree"
  exit 1
fi
[ "${1:-}" = "--verify-wasm" ] || exit 0

verify_link() {
  "$CLANG" --target=wasm32 -nostdlib -ffreestanding -O1 -I"$here/test" -I"$sg/test" -I"$root/c/src" -isystem "$root/c/wasm/include" -isystem "$mono/shared/c/wasm/include" \
    -D_Thread_local= -DMAX_LOG_PAIRS=64 -DMAX_LEGAL_MOVES=4096 -DMAX_MOVE_CARDS=28 -DMAX_BATTLES=64 \
    -Wl,--no-entry -Wl,--export-all "$here/test/verify.c" -o "$1"
}
# The same source, linked again: the module the test reads has to be a function
# of verify.c and the headers it includes, and of nothing else.
#
# THE TWO LINKS ARE GIVEN THE SAME BASENAME, in two directories, and that is
# load-bearing. wasm-ld writes a `name` custom section whose module-name
# subsection is the output file's basename, so linking once to `verify.wasm` and
# once to a `mktemp` name produced two modules differing by exactly those bytes:
# identical section tables, identical strings, and `gen: verify.wasm does not
# build reproducibly` on every CI run from the day this check landed. macOS
# homebrew clang emits no module-name subsection at all, which is why it passed
# on the machine it was written on and only Linux ever saw it. With one basename
# the section says the same thing in both, and what is left to differ is what
# the check is for: a __DATE__, an address, an uninitialised pad.
mkdir -p "$here/build/twin"
verify_link "$here/build/verify.wasm"
verify_link "$here/build/twin/verify.wasm"
if ! cmp -s "$here/build/verify.wasm" "$here/build/twin/verify.wasm"; then
  echo "gen: verify.wasm does not build reproducibly - two links of the same source differ"
  exit 1
fi
rm -rf "$here/build/twin"
