"""The facts of the long cut: each number and each claim on screen, with its unit and its source.

story.py prints a fact with `{F13.move}` (the number and its unit) or `{F13.move:n}` (the number alone).
STORYBOARD.md section 5 holds the same list as a table.

Status:
    V   read at the source line that is named
    M   measured: the server's own writers ran on a one-card attack
    D   derived from other facts; the arithmetic is in the code here
    I   inferred: no direct record exists; the note gives the evidence

A source `COMMIT:path lines` is read with `git show COMMIT:path`; a path alone is the file at 8f7817eba.
RESULTS is foolish/docs/bench-history/RESULTS.md. A speed or a time is the mean of 3 runs unless the note says another thing.
"""
from collections import namedtuple

import game_i01

Fact = namedtuple("Fact", "id value unit num text source status note")
F = {}

RESULTS = "RESULTS.md"
SPEEDUPS = "c_base/docs/CBASE_SPEEDUPS.md"


def number(v, places=0):
    """1234.5 with 1 place is 1,234.5."""
    return f"{v:,.{places}f}"


def add(fid, value, unit, source, status="V", places=0, num=None, note=""):
    assert fid not in F, fid
    num = num if num is not None else (number(value, places) if isinstance(value, (int, float)) else str(value))
    F[fid] = Fact(fid, value, unit, num, f"{num} {unit}".strip(), source, status, note)
    return value


# ---- the 14 builds -------------------------------------------------------------------------------
# Screen names M0 to M13 are the rows M-6 to M7 of RESULTS.md, in order. Screen M1 is row M-5fix and
# screen M8 is row M2fix: each is the build with one patch, and its scene says so.

Build = namedtuple("Build", "name row commit date era")
BUILDS = [
    Build("M0", "M-6", "e4245f12e", "26 June 2025", "one process"),
    Build("M1", "M-5fix", "956918be2", "7 August 2025", "the town"),
    Build("M2", "M-4", "30a38591b", "11 January 2026", "the town"),
    Build("M3", "M-3", "8ca788b16", "22 June 2026", "the town"),
    Build("M4", "M-2", "53955c78e", "22 June 2026", "the town"),
    Build("M5", "M-1", "9270d6361", "9 July 2026", "the town"),
    Build("M6", "M0", "2a2ec5974", "18 September 2026", "the town"),
    Build("M7", "M1", "6dca797e6", "14 October 2026", "the town"),
    Build("M8", "M2fix", "bea9d1976", "14 October 2026", "the call"),
    Build("M9", "M3", "63d24ea39", "18 October 2026", "the call"),
    Build("M10", "M4", "cef6bcb3b", "19 October 2026", "the machine"),
    Build("M11", "M5", "439020093", "20 October 2026", "the machine"),
    Build("M12", "M6", "9c5057b64", "11 November 2026", "the machine"),
    Build("M13", "M7", "b347e977e", "14 November 2026", "the machine"),
]
NAMES = [b.name for b in BUILDS]

# ---- the test --------------------------------------------------------------------------------------

add("F01", 48, "moves/s", RESULTS + " Summary", note="96 games, each with 1 move in 2 s on average")
add("F02.lo", 2, "s", RESULTS + " Method, shapes")
add("F02.hi", 4, "s", RESULTS + " Method, shapes")
add("F03.games", 96, "games", RESULTS + " Method")
add("F03.seats", 192, "seats", RESULTS + " Method")
add("F04.window", 60, "seconds", RESULTS + " Method", note="after a 10 s warmup")
add("F04.runs", 3, "runs", RESULTS + " Method")
add("F05", 70, "ms", RESULTS + " Method, vantage points", note="about; us-west-2 to us-east-1 and back")
add("F06.messages", 100, "messages a second", RESULTS + " Method, caps", note="Supabase Free")
add("F07", 500, "moves/s", RESULTS + " Method, caps", note="the ceiling of the client on the Supabase and Lambda rows")
add("F08", "0x5eed00000000b1e1", "", RESULTS + " Method", note="the seed of the test")

# ---- the measured row of each build ------------------------------------------------------------------
# move: move p50, r1. push: push p99, r1. pace: moves/s at human pace, r1.
# crank: moves/s at full crank, r1 (sat40 for M1 to M7, sat96 for the others).
# cpu: server CPU for a move at full crank. far: move p50 from the other coast (r2).

#      move, places  push    pace  crank, places    cpu     far, places
ROWS = [
    ((1.14, 2), 993.3, 25.2, (55.5, 1), 1148.2, (72.9, 1)),
    ((1178, 0), 9262, 1.3, (13.1, 1), None, None),
    ((474.0, 0), 15270, 8.9, (7.2, 1), None, (11107, 0)),
    ((148.5, 1), 11612, 28.5, (26.5, 1), None, (423.3, 0)),
    ((137.9, 1), 8293, 31.2, (39.0, 1), None, (389.6, 0)),
    ((532, 0), 6388, 21.0, (27.7, 1), None, (264.7, 0)),
    ((80.4, 1), 4450, 38.2, (154.6, 1), None, (158.2, 0)),
    ((60.4, 1), 3134, 36.8, (151.5, 1), None, (180.4, 0)),
    ((68.0, 1), 2412, 46.8, (333.5, 1), None, (146.2, 0)),
    ((19.1, 1), 115.8, 47.3, (393.6, 1), None, (97.8, 0)),
    ((0.37, 2), 1.28, 48.2, (9752.9, 0), 141.5, (71.7, 1)),
    ((0.21, 2), 0.32, 48.6, (18636.8, 0), 66.2, (70.3, 1)),
    ((0.23, 2), 0.34, 48.3, (33608.8, 0), 41.0, (70.4, 1)),
    ((0.21, 2), 0.32, 48.5, (52671.5, 0), 29.3, (70.3, 1)),
]
ROW_NOTES = {
    (1, "move"): "the one run of three that made a move in the window",
    (5, "move"): "the mean of three runs that gave 95 to 1,392 ms",
    (2, "far"): "runs gave 1,243 to 22,381 ms",
}
for _k, (_move, _push, _pace, _crank, _cpu, _far) in enumerate(ROWS):
    _id, _row = f"F{10 + _k}", f"row {BUILDS[_k].row}"
    add(_id + ".move", _move[0], "ms", f"{RESULTS} hum96 r1, {_row}", places=_move[1], note=ROW_NOTES.get((_k, "move"), ""))
    add(_id + ".push", _push, "ms", f"{RESULTS} hum96 r1, {_row}, push p99", places=0 if _push > 1000 else 1 if _push > 10 else 2)
    add(_id + ".pace", _pace, "moves/s", f"{RESULTS} hum96 r1, {_row}", places=1)
    add(_id + ".crank", _crank[0], "moves/s", f"{RESULTS} {'sat40' if 1 <= _k <= 7 else 'sat96'} r1, {_row}", places=_crank[1])
    if _cpu is not None:
        add(_id + ".cpu", _cpu, "µs", f"{RESULTS} sat96 r1, {_row}, server CPU for a move", places=0 if _cpu > 1000 else 1,
            note="the CPU of the whole server: all threads, and the kernel's network work")
    if _far is not None:
        add(_id + ".far", _far[0], "ms", f"{RESULTS} hum96 r2, {_row}", places=_far[1], note=ROW_NOTES.get((_k, "far"), ""))
add("F12.far_s", F["F12.far"].value / 1000, "s", "F12.far / 1000", "D", places=1)
add("F11.far", None, "", RESULTS + " hum96 r2, row M-5fix", num=f"no move in {F['F04.window'].num} s")

add("F15.lo", 95, "ms", RESULTS + " hum96 r1, row M-1, the runs")
add("F15.hi", 1392, "ms", RESULTS + " hum96 r1, row M-1, the runs")
add("F16.push_s", 4.4, "seconds", RESULTS + " hum96 r1, row M0, push p99 4,450 ms", "D", 1, note="rounded down, for 'more than'")
add("F18.push_s", 2.4, "s", RESULTS + " hum96 r1, row M2fix, push p99 2,412 ms", "D", 1)

add("F30", 502.1, "ms", RESULTS + " hum96 r1, row M-6, push p50", num="502")
add("F31", 0, "moves", RESULTS + " Notes on single rows, M-5", note="as shipped, no move in the window in 6 of 6 runs")
add("F32.lo", 300, "ms", RESULTS + " Notes, M-5: REST calls at the gateway, p50")
add("F32.hi", 750, "ms", RESULTS + " Notes, M-5: REST calls at the gateway, p50")
add("F33", 1.4, "seconds", RESULTS + " Notes, M-5: auth/v1/user p50", places=1)
add("F34.lo", 6, "ms", RESULTS + " Notes, M-5: SQL time, mean")
add("F34.hi", 9, "ms", RESULTS + " Notes, M-5: SQL time, mean")
for _k, _v in zip(range(1, 8), (846, 260, 90, 90, 91, 84, 49)):
    add(f"F35.M{_k}", _v, "ms", RESULTS + " Platform numbers, Supabase: function wall time p50",
        note="wall time: the trips that the function waits for are in it")
add("F36", "5.1 to 5.9, then 5.9 to 9.0", "messages", RESULTS + " Platform numbers, Supabase", note="Realtime messages for a move, M4 then M5")
add("F37", 1, "move a minute", RESULTS + " sat96 r1, row M2", note="under 1 move a minute as shipped, 576 errors")
add("F38.rate", 100, "a second", "bea9d1976:c_base/ops/cbase.yaml 318-319", note="ThrottlingRateLimit; the burst is 200")
add("F38.fix", 10000, "a second", RESULTS + " Deviations: the M2fix row", note="burst 5,000")
add("F39.program", 4.9, "ms", "c_base/docs/BENCH_VM_VS_DYNAMO.md 227, 277", places=1,
    note="another run, of 18 October 2026; the sum with F39.entry is 18.9 ms and this test measured 19.1")
add("F39.entry", 14, "ms", "c_base/docs/BENCH_VM_VS_DYNAMO.md 227, 277", note="about; the same run")
add("F39.tiles", F["F39.program"].value + F["F39.entry"].value, "ms", "F39.program + F39.entry", "D", 1)
add("F40", 1750, "moves/s", RESULTS + " sat96 r2", note="about, for each of M10 to M13")
add("F41.M12", 70.0, "µs", RESULTS + " hum96 r1: server CPU for a move at human pace", places=1)
add("F41.M11", 62.8, "µs", RESULTS + " hum96 r1: server CPU for a move at human pace", places=1)
add("F43.cpus", 2, "CPUs", RESULTS + " Method, the server box", note="t4g.nano")
add("F43.memory", 0.5, "GiB", RESULTS + " Method, the server box", places=1)
add("F43.name", "t4g.nano", "", RESULTS + " Method, the server box")
# 0.21 / 70.3 = 0.002987 = 0.3%. The 0.21 ms is the move p50 in the server's region, so it holds
# that short network trip too: it is the most that the server can add, and the caption says "at most".
add("F45", 100 * F["F23.move"].value / F["F23.far"].value, "%", "F23.move / F23.far", "D", num="0.3%", note="at most")
F["F45"] = F["F45"]._replace(text="0.3%")
# 52,671.5 / 55.5 = 949. Both ran on a t4g.nano.
add("F48", 1.0, "s", "the window of S22: throughput is a count for one second", "D", 3)
add("F46", F["F23.crank"].value / F["F10.crank"].value, "times", "F23.crank / F10.crank", "D")
add("F47", F["F16.crank"].value / F["F15.crank"].value, "times", "F16.crank / F15.crank", "D", 1, note="5.58")

# ---- how a build does the four jobs --------------------------------------------------------------------

add("F50", "POST /attack, JSON", "", "e4245f12e:textVersion/network/server.ts 17, 58, 276-287, 340, 480-484",
    note="port 3009, no token, the game is an object in memory, nothing goes to a disk")
add("F51", 1, "s", "e4245f12e:textVersion/network/server.ts 99-117, 1254-1297",
    note="the setInterval that drains public_game_channel; the deal and the refill messages go at once")
add("F52", "HTTP", "", "956918be2:supabase/functions/_shared/utils.ts; auth.ts 23", note="the function has no direct Postgres connection")
add("F53", 4, "tables", "956918be2:supabase/functions/_shared/utils.ts 416-425", note="games, game_decks, player_hands, bot_hands")
add("F54.tries", 9, "tries", "956918be2:supabase/functions/_shared/utils.ts 108-124", note="the wait is 100 ms times the number of the try")
add("F55", "TypeScript", "", "956918be2:supabase/functions/_shared/actions/attack.ts executeAttack",
    note="the rules run first; then JSON.parse(JSON.stringify(game)) makes the copy for the push")
add("F56", 3.5, "s", "956918be2:supabase/functions/_shared/utils.ts 371-373; bot_actions.ts 128", places=1,
    note="the sleep of the bot loop, which starts after every call that names a game")
add("F57", "animationEvents", "", "956918be2:supabase/functions/_shared/utils.ts 229, 704-717; scripts/patches/M-5fix-start.patch",
    note="one module-level list for all requests of a worker; another game's bot loop clears it, so the start push is lost")
add("F58", "cloneGame", "", "30a38591b:supabase/functions/_shared/utils.ts 153, 269-330, 657; attack/index.ts 18",
    note="game_logs adds one write; run_bots is false; the broadcasts are not awaited")
add("F59", 5, "tries", "8ca788b16:supabase/migrations/20260616030000_cas_concurrency.sql 56-62; utils.ts 45-77",
    note="commit_game is one transaction WHERE id = p_game_id AND version = p_expected_version")
add("F59.cron", 10, "seconds", "8ca788b16:supabase/migrations/20260616040000_bot_heartbeat_cron.sql 29-31")
add("F63", "the project's public key", "", "8ca788b16:supabase/functions/_shared/auth.ts 44-56", "I",
    note="getClaims checks locally only when the project has asymmetric keys, and the project of this run is deleted. "
         "Evidence that it had them: results/sb/conf-M1.txt 19 shows ES256 keys on the project that the same script made 8 hours "
         "later; the function p50 stays at 90 ms (a GoTrue trip took 1.4 s under this load); the first cold request fell "
         "from 775 to 793 ms (M2) to 393 to 444 ms (M3)")
add("F64", 3, "messages", "53955c78e:supabase/functions/_shared/utils.ts 100-107, 221-296", note="in one POST: seat A, seat B, spectators")
add("F65.move", 3, "bytes", "9270d6361:wire/awire.ts 43-128", note="kind, count, card")
add("F65.request", 11, "bytes", "9270d6361:wire/awire.ts 43-128", note="format 1, length 1, game id 6, move 3")
add("F65.answer", 7, "bytes", "9270d6361:wire/awire.ts 43-128")
add("F66", "ES256", "", "9270d6361:supabase/functions/_shared/auth.ts 85-94; migrations/20260708160000_player_views.sql 52; commit 4fb1c1339",
    note="the C rules run as WASM in the function; Web Crypto checks the token; player_views rows hold each seat's board")
add("F68", 300, "bytes", "2a2ec5974:docs/C_GAME_SHAPE_MIGRATION.md 1397", note="the state is under this; state, roster and logs_packed are BYTEA")
add("F70", "pinned", "", "6dca797e6:foolish/server/impls/supabase/functions/_shared/adapter/auth.ts 215", note="a cold worker fetches no key")
add("F71.memory", 256, "MB", "bea9d1976:c_base/ops/cbase.yaml 217-220", note="provided.al2023, arm64; one call at a time in a container")
add("F72", "HMAC", "", "bea9d1976:c_base/src/auth/auth.c 74-90", note="the token check is local")
add("F74", "dropped", "", "bea9d1976:c_base/src/realtime/rt_apigw.c 232-236", note="a push answer that is not 200 is logged; there is no retry")
add("F75", "the same addresses", "", "c_base/DESIGN.md 5-6; bea9d1976:c_base/src/app/auth_http.c 214-218")
add("F76", "UpdateItem", "", "63d24ea39:c_base/src/json_surface.c 1781-1787; store_dynamo.c 819-827",
    note="one conditional write for a plain move; a seat change, a rated end and bot work keep the transaction")
add("F77.lanes", 3, "lanes", "63d24ea39:c_base/src/realtime/rt_iot.c 29-76; main_lambda.c 166, 173", note="one for each user and one for the spectators")
add("F78", "MQTT", "", "foolish/docs/bench-history/README.md; harness/ad_mqtt.c", note="3.1.1 over a WebSocket")
add("F79.txn_lo", 15, "ms", SPEEDUPS + " 19-20", note="TransactWriteItems p50; a pull request note")
add("F79.txn_hi", 17, "ms", SPEEDUPS + " 19-20", note="TransactWriteItems p50; a pull request note")
add("F79.write", 2.4, "ms", SPEEDUPS + " 19-20", places=1, note="UpdateItem; a pull request note")
add("F80", 8080, "", "c_base/providers/local/ops/cbase.service 18-21; vm.yaml 132-139, 377-420", num="8080",
    note="the port; only CloudFront's prefix list may connect; CloudFront ends TLS")
add("F81", "WAL, synchronous=NORMAL", "", "cef6bcb3b:c_base/providers/local/src/store/store_sqlite.c 7, 756", note="a commit does not sync the disk")
add("F82", "savepoint", "", "cef6bcb3b:c_base/providers/local/src/store/store_sqlite.c 316-388", note="the first writer commits for the whole queue")
add("F83.kick", 1000, "frames", "cef6bcb3b:c_base/providers/local/src/store/store_sqlite.c 312-313, 391-404")
add("F83.cap", 8192, "frames", "cef6bcb3b:c_base/providers/local/src/store/store_sqlite.c 312-313, 391-404", note="a writer waits at this size")
add("F84", 2, "workers", "scripts/milestones.txt rows M4 and M5 (CBASE_REQ_WORKERS)", note="1 from M12")
add("F85", "the loop thread", "", "439020093:c_base/providers/local/src/realtime/rt_local.c 534-591; foolish/server/src/store/journal.c 956")
add("F86", "one owner", "", "439020093:foolish/server/src/app/table_ops.c 122-131", note="the journal's table of games; the row cache is gone")
add("F87.wal", 9.8, "KB", SPEEDUPS + " #395", places=1, note="dev rig; write-ahead log for a move")
add("F87.journal", 16, "bytes", SPEEDUPS + " #395", note="dev rig; the first, range-coded format")
add("F88", 4, "bytes", "foolish/c/src/evwire.h 300-318; client_table.h 340-362", note="the board check; on a mismatch the client fetches the game")
add("F89.before", 244, "bytes", SPEEDUPS + " #407 and #408", note="pushed for a move, 2 seats; a pull request note")
add("F89.after", 58, "bytes", SPEEDUPS + " #407 and #408", note="pushed for a move, 2 seats; a pull request note")
add("F90", "CRC-32C", "", SPEEDUPS + " #412; foolish/server/src/store/journal.c 184-194")
add("F91", "CPU 0, CPU 1", "", "c_base/core/src/util/affinity.c 50-60; " + SPEEDUPS + " #425")
add("F92", 0.85, "µs", "c_base/core/src/net/server.c 500-502; foolish/server/src/app/table_ops.c 933-945, 970-978", places=2,
    note="the two CPU clock reads of a move, measured on the nano at full crank")

# ---- the server of today ----------------------------------------------------------------------------------
# F93: git diff b347e977e..8f7817eba is empty for c_base/core/src/net, c_base/providers/local, table_ops.c,
# fanout.c and journal.c; the kernel's table.c and evwire changed 8 lines and comments.
add("F93", "the path of M13", "", "git diff b347e977e 8f7817eba")
# The five byte counts: a program linked with the server's own objects (the tree of 8f7817eba) dealt a
# two-seat game, played a one-card attack with table_act, and called table_request_encode, sf_put_req,
# table_action_response, table_cast_delta, nw_frame_encode and cb_journal_batch_encode.
_RUN = "run of the server's own writers, 20 December 2026; "
add("F94.request", 15, "bytes", _RUN + "foolish/c/src/table.h table_request_encode", "M")
add("F94.message", 34, "bytes", _RUN + "shared/c/stream_frame.h sf_put_req, path /v1/action", "M",
    note="the WebSocket message; the headers of WebSocket, TCP and IP are extra")
add("F94.wrap", F["F94.message"].value - F["F94.request"].value, "bytes", "F94.message - F94.request", "D", note="9 of head and 10 of path")
add("F94.answer", 7, "bytes", _RUN + "foolish/c/src/table.h table_action_response", "M", note="15 in its socket message")
add("F95", "HMAC-SHA256", "", "c_base/core/src/auth/jwt.c 1-13; c_base/providers/local/src/realtime/rt_local.c 455-467, 588-598",
    note="the socket proves its token in its first message; later messages check only that it has not run out and that its session has not ended")
add("F96.bytes", 992, "bytes", "foolish/c/src/table.h TABLE_RESIDENT_SMALL; the same run", "M", note="a game with no bot that remembers cards")
add("F96.games", 4096, "games", "foolish/server/src/store/journal.c 48 OV_MAX_GAMES")
add("F97.lo", 0.25, "µs", SPEEDUPS + " The orders of magnitude", places=2, note="table_act on the dev rig, 250 ns; a pull request note")
add("F97.hi", 0.3, "µs", SPEEDUPS + " The orders of magnitude", places=1, note="table_act on the dev rig, 300 ns; a pull request note")
add("F98", 26, "bytes", _RUN + "foolish/server/src/store/journal.c cb_journal_batch_encode", "M",
    note="one move of a game that the segment has named; the first move of a game in a segment is 35")
add("F98.header", 8, "bytes", "foolish/server/src/store/journal.h CB_JOURNAL_BATCH_HDR")
add("F98.record", F["F98"].value - F["F98.header"].value, "bytes", "F98 - F98.header", "D")
add("F99", "no sync", "", "foolish/server/src/app/foolish_app.c 104; store/journal.h 7-13",
    note="CBASE_JOURNAL_SYNC is 0 by default; a process crash keeps the move, an OS crash can lose the last ones")
add("F100", 19, "bytes", _RUN + "foolish/c/src/evwire.h evwire_delta_put", "M", note="36 in its socket message; the same size for each seat")
add("F101", 1, "send", SPEEDUPS + " One send per connection per loop pass; c_base/core/src/net/server.c 745")
add("F102", 5, "threads", "store_sqlite.c 512 (checkpointer); journal.c 2912 (flusher); ingress_process.c 156-157 and config.c 36, 190 (one request, one job worker); the loop",
    note="the long-lived ones")
add("F103.age", 10, "minutes", "foolish/server/src/store/journal.c 2853")
add("F103.game", 256, "KiB", "foolish/server/src/store/journal.c 2854", note="16 MiB for all games together")
add("F104", "replay", "", "foolish/server/src/store/journal.c 2651-2760", note="through table_act; a batch that is not whole is dropped")
add("F105", 60, "seconds", "c_base/providers/local/ops/VM_RUNBOOK.md Backups; c_base/DESIGN.md 206-211", note="only when the data changed; the journal files go too")
# $0.0042 an hour x 730 hours = $3.07. The line was written on 19 October 2026 (commit b3da79fc3) for a
# t4g.nano on demand in us-east-1. Nobody read the price list again for this film.
add("F106", 3.07, "a month", "c_base/providers/local/ops/VM_RUNBOOK.md 251, written 19 October 2026", places=2, num="$3.07",
    note="about; the machine alone, on demand, us-east-1")
add("F106.disk", 0.16, "a month", "c_base/providers/local/ops/VM_RUNBOOK.md 251, written 19 October 2026", places=2, num="$0.16")
add("F107", "one kernel", "", "foolish/c/Makefile 1594 (web.wasm), 451 (Foolish.xcframework); c_base/Makefile 38-45",
    note="the same sources build the server, the web module and the iOS library")
add("F108", "free", "", "c_base/REPORT.md 17", note="the Supabase plan of the test is Free; the plan cost $0")
add("F109", "masked", "", "foolish/c/src/view.c 46-73", note="a hand that the viewer may not see is written as hidden cards, with its count")

# ---- the iMessage game of I01 ----------------------------------------------------------------------------
# tools/imsg_facts/run.sh plays one game with the real kernel (commit 291e9f5f4) and prints these numbers; game_i01.py holds its rows.
_IM = "tools/imsg_facts/run.sh, "
add("F110", "no server", "", "foolish/c/src/msg_wire.h 1-5", note="the URL of the message holds the whole game")
add("F111.moves", len(game_i01.WHEELS), "moves", _IM + "coded moves", "M", note="the kernel applied 104 actions; most \"done\" declarations need no place")
add("F112.move", 10, "", _IM + "the menu of move 10", "M", note="seat 0, attack, the ace of hearts")
add("F112.choice", game_i01.WHEELS[9][0], "", _IM + "the menu of move 10", "M")
add("F112.of", game_i01.WHEELS[9][1], "moves", _IM + "the menu of move 10; its order is fixed, foolish/c/src/replay.c build_top_menu", "M")
add("F113.digits", len(game_i01.NUMBER), "digits", _IM + "code decimal", "M", note="one mixed-radix number over the menus, foolish/c/src/replay.h 1-4")
add("F113.bytes", 38, "bytes", _IM + "code bytes", "M")
add("F113.bits", 8 * F["F113.bytes"].value, "bits", "8 x F113.bytes", "D")
add("F114.bits", 136, "bits", _IM + "bits for the moves 135.9", "M", note="the sum of log2(all notches / notches of the choice) over the 81 moves")
add("F114.each", 135.9 / 81, "bits", "135.9 / F111.moves", "D", 1)
add("F116.letters", len(game_i01.LINK[1]), "letters", _IM + "last link", "M", note="the last message is 122 bytes in base 32; the address before the letters is extra")
add("F116.head", 122 - F["F113.bytes"].value, "bytes", "122 - F113.bytes", "D", note="62 of header, 2 of count and 20 for the names Player A and Player B")
add("F117", 0, "", "F110; foolish/ios/FoolishMessages and foolish/ios/FoolishKit open no network connection", note="trips to our server")
add("F118", "each move is checked", "", "foolish/c/src/msg_wire.h 77-92, msg_replay", note="it deals again and applies each move with the kernel's own rules; the first move that they refuse ends it")
add("F120", "no accounts", "", "foolish/docs/IMESSAGE_GAME_DESIGN.md 315-363")
add("F121", "the same kernel", "", "F107; foolish/c/src/msg_wire.h 9-11")

# One move in S19. The film shows 58.6 s of ride: 58.6 s / 29.3 µs = 2,000,000. story.py computes the
# plate from the ride and F23.cpu, so the two cannot differ.

# ---- the trips: one bead each ------------------------------------------------------------------------------
# Red: the answer waits for the trip. Amber: it does not (a push may leave before the answer, but the
# mover does not wait for it). Counted for a one-card attack with 2 humans, no bots, no conflict and a
# warm worker. M5 to M7 count a load, because a worker's cache of the game may be cold.

_BOT_M3 = ("bot loop: take the lease", "bot loop: load", "bot loop: commit with no change")
TRIPS = [
    ((), ()),
    (("GoTrue: the token", "insert the lock row", "read the lock row", "load the game", "save games", "save game_decks",
      "save player_hands", "delete the lock row", "broadcast to seat A", "broadcast to seat B", "broadcast to the spectators"),
     ("bot loop: insert the bot lock", "bot loop: read the bot lock", "bot loop: insert the game lock", "bot loop: read the game lock",
      "bot loop: load", "bot loop: save games", "bot loop: save game_decks", "bot loop: save player_hands",
      "bot loop: delete the game lock", "bot loop: delete the bot lock")),
    (("GoTrue: the token", "insert the lock row", "read the lock row", "load the game", "save games", "save game_decks",
      "save player_hands", "write game_logs", "delete the lock row"),
     ("broadcast to seat A", "broadcast to seat B", "broadcast to the spectators")),
    (("load the game", "commit_game", "write game_logs"),
     ("broadcast to seat A", "broadcast to seat B", "broadcast to the spectators") + _BOT_M3
     + ("bot loop: write game_logs", "bot loop: release the lease")),
    (("load the game", "commit_game", "write game_logs"),
     ("one POST, three broadcasts",) + _BOT_M3 + ("bot loop: release the lease",)),
    (("load the game", "commit_game"),
     ("one POST, three broadcasts",) + _BOT_M3 + ("bot loop: release the lease",)),
    (("load the game", "commit_table"), ("one POST, three broadcasts",)),
    (("load the game", "commit_table"), ("one POST, three broadcasts",)),
    (("Query: the seats", "TransactWriteItems", "Query: the listeners of view A", "Query: the listeners of view B",
      "Query: the listeners of cast A", "POST to phone A", "Query: the listeners of cast B", "POST to phone B",
      "Query: the spectators"), ()),
    (("UpdateItem",), ("publish view A", "publish cast A", "publish view B", "publish cast B", "publish to the spectators")),
    ((), ()), ((), ()), ((), ()), ((), ()),
]
TRIP_SOURCES = [
    "F50",
    "956918be2:supabase/functions/_shared/utils.ts 37-39, 80-84, 98, 243-301, 371-373, 416-425, 526-549; auth.ts 23; bot_actions.ts 128",
    "30a38591b:supabase/functions/_shared/utils.ts 153, 269-330; attack/index.ts 18",
    "8ca788b16:supabase/functions/_shared/utils.ts 83, 243-289, 443, 601; bot_actions.ts 93-111, 197-200",
    "53955c78e:supabase/functions/_shared/utils.ts 100-107, 221-296; bot_actions.ts (the loaded logs are lazy, so the loop writes none)",
    "9270d6361:supabase/functions/_shared/packed_action.ts 49-63, 99, 159; action/index.ts 30-31",
    "2a2ec5974:server/impls/supabase/functions/_shared/adapter/table_io.ts 157-184, 343-386, 413",
    "6dca797e6:foolish/server/impls/supabase/functions/_shared/adapter/table_io.ts",
    "bea9d1976:c_base/src/store_dynamo.c 655-671; json_surface.c 1289-1309; app/fanout.c 31-62; realtime/rt_apigw.c 218-239",
    "63d24ea39:c_base/src/json_surface.c 1781-1787; main_lambda.c 166, 173; realtime/rt_iot.c 29-76",
    "cef6bcb3b:c_base/providers/local/src/realtime/rt_local.c 483", "F85", "F85", "F85",
]
for _k, (_red, _amber) in enumerate(TRIPS):
    add(f"B{_k}.red", len(_red), "", TRIP_SOURCES[_k], note="the answer waits for them")
    add(f"B{_k}.amber", len(_amber), "", TRIP_SOURCES[_k], note="the answer does not wait for them")
    add(f"B{_k}.all", len(_red) + len(_amber), "", TRIP_SOURCES[_k], "D")

add("B3.amber_loop", sum(t.startswith("bot loop") for t in TRIPS[3][1]), "", TRIP_SOURCES[3], note="the part of the bot loop")

# ---- the byte blocks: one block is one byte ---------------------------------------------------------------
BLOCKS = {
    "m5_request": (("format", 1), ("length", 1), ("game", 6), ("attack", 1), ("1 card", 1), ("ace of hearts", 1)),
    "wrapping": (("socket message", 9), ("path", 10)),
    "request": (("format", 1), ("game", 7), ("version", 4), ("move", 3)),
    "record": (("J", 1), ("format", 1), ("length", 2), ("checksum", 4), ("record", 18)),
    "cast": (("version", 5), ("seat and flags", 3), ("move", 6), ("your new cards", 1), ("board check", 4)),
    "answer": (("format", 1), ("applied", 1), ("reason", 1), ("version", 4)),
    "m11_journal": (("record", 16),),
    "code": (("the game", 38),),
    "head": (("header and names", 84),),
}
for _name, _n in BLOCKS["request"]:
    add(f"F94.{_name}", _n, "bytes", "foolish/c/src/table.h 96-124", note="game is a length byte and 6 characters" if _name == "game" else "")
BLOCK_FACTS = {"m5_request": "F65.request", "wrapping": "F94.wrap", "request": "F94.request", "record": "F98", "cast": "F100",
               "answer": "F94.answer", "m11_journal": "F87.journal", "code": "F113.bytes", "head": "F116.head"}


def check():
    """A list of the faults in this file."""
    bad = []
    for name, groups in BLOCKS.items():
        n, want = sum(c for _, c in groups), F[BLOCK_FACTS[name]].value
        if n != want:
            bad.append(f"blocks {name}: {n}, and {BLOCK_FACTS[name]} is {want}")
    for f in F.values():
        if not f.source or f.status not in "VMDI":
            bad.append(f"{f.id}: no source or status")
    if len(ROWS) != 14 or len(BUILDS) != 14 or len(TRIPS) != 14:
        bad.append("not 14 builds")
    if round(F["F45"].value, 1) != 0.3:
        bad.append(f"F45 is {F['F45'].value}")
    return bad


if __name__ == "__main__":
    for f in F.values():
        print(f"{f.id:14} {f.status}  {f.text:32} {f.source}")
    raise SystemExit("\n".join(check()) or None)
