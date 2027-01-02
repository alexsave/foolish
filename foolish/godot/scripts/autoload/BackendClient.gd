extends Node

# BackendClient.gd - The HTTP requests and the one WebSocket of the backend. The kernel's
# client (c/src/netclient.h, gdext/net_host.h) says what to send and what an answer means:
# tokens, refreshes, retries, reconnects and stale pushes are its work, as on the website
# (src/common/backend.ts). This file moves the bytes.

signal session_changed(user_id: String, username: String)
# The game on screen moved: the ints of gdext fb_apply_cast, or [-1] to read it again.
signal board_pushed(raw: PackedInt32Array)
# One of my games changed while the list of them is heard.
signal games_changed()

# What the user wants (netclient.h NC_DO_*).
const SIGN_UP := 1
const SIGN_IN := 2
const SIGN_OUT := 3
const CREATE := 6
const PLAY := 7
const ASK := 8
const GAMES := 9
const OPEN_GAME := 10
const BOTS := 13
const LEADERBOARD := 14
const HISTORY := 15

const EV_NONE := 0
const EV_VIEW := 1
const EV_SEATED := 5
const EV_SESSION := 7
const SUB_GAMES := 1
const SUB_GAME := 2

const TEXT_PATH := 0
const TEXT_AUTH := 1
const TEXT_USER_ID := 2
const TEXT_USERNAME := 3
const TEXT_GID := 4
const TEXT_STREAM_PATH := 5

const WHY_ACCOUNT := 8          # ask.h ASK_WHY_ACCOUNT
const ACCOUNT_E_EXISTS := 2     # cbase/auth_wire.h CBW_ACCOUNT_E_*
const ACCOUNT_E_WEAK_PASSWORD := 3
const ACCOUNT_E_BAD_NAME := 5
const ACCOUNT_E_NEEDS_NAME := 11

# The session of the last player, so that a start without Steam does not ask again.
const SESSION_PATH := "user://foolish_session.bin"

const DEFAULT_API_URL := "https://api.foolish.cards"

var api_url: String = DEFAULT_API_URL
var user_id: String = ""
var username: String = ""

var _saved := PackedByteArray()
var _ws: WebSocketPeer = null
var _ws_open: bool = false
var _reopen_at_ms: int = 0
var _heard: Dictionary = {}     # "" for my games, or a game's id: true when the server sends it
var _answers: Dictionary = {}   # a finished ticket's answer, until its caller takes it

func _ready() -> void:
    var env_url := OS.get_environment("FOOLISH_BACKEND_URL")
    if env_url != "":
        api_url = env_url

# ---- what the screens ask -------------------------------------------------------------

func is_signed_in() -> bool:
    return user_id != ""

func sign_in(name: String, password: String) -> Dictionary:
    return await _answer(_kernel().call("net_sign", SIGN_IN, name.to_upper(), password))

func sign_up(name: String, password: String) -> Dictionary:
    return await _answer(_kernel().call("net_sign", SIGN_UP, name.to_upper(), password))

# Signs in with a Steam ticket; `link` adds Steam to the account that is signed in.
func steam_sign_in(ticket_hex: String, name: String, link: bool) -> Dictionary:
    var body: PackedByteArray = _kernel().call("encode_steam_oidc", ticket_hex, name, link)
    if body.is_empty():
        return {"ok": false, "why": 0, "code": 0}
    var res := await _http(true, "/v1/auth/oidc", _kernel().call("net_bearer") if link else "", body)
    if link and int(res[0]) == 204:
        return {"ok": true, "why": 0, "code": 0}
    var a: PackedInt32Array = _kernel().call("net_session", res[0], res[1])
    _show_session()
    return {"ok": a[0] == 0, "why": a[0], "code": a[1]}

# Opens the session that this computer kept. The server must still know it: false when it
# does not, or does not answer.
func resume() -> bool:
    var kept := FileAccess.get_file_as_bytes(SESSION_PATH)
    if kept.is_empty() or not _kernel().call("net_load", kept):
        return false
    _saved = kept
    var a := await ask(GAMES)
    if a["ok"]:
        _show_session()
        return true
    # A refused session is gone (the kernel forgot it); one that did not arrive stays kept.
    if (_kernel().call("net_save") as PackedByteArray).is_empty():
        _keep_session()
    else:
        _kernel().call("net_reset")
    return false

# Ends this session on the server and forgets it here.
func sign_out() -> void:
    await ask(SIGN_OUT)
    if is_signed_in():    # the server did not hear it
        _kernel().call("net_reset")
        _show_session()

# One intent, answered: {ok, why, code, play (TABLE_STATUS_* of a move), rows (of a list),
# shown (the board on screen is new), gid}.
func ask(kind: int, gid: String = "", bytes: PackedByteArray = PackedByteArray(), flag: int = 0) -> Dictionary:
    return await _answer(_kernel().call("net_do", kind, gid, bytes, flag))

# Hears my list of games from now on.
func hear_games() -> void:
    _hear(SUB_GAMES, "")

func hear_game(gid: String) -> void:
    _hear(SUB_GAME, gid)

func forget_game(gid: String) -> void:
    if _heard.erase(gid):
        _kernel().call("net_hear", SUB_GAME, gid, false)

# The server sends every change of `gid`, or of my games for "".
func is_streaming(gid: String) -> bool:
    return _heard.get(gid, false)

# ---- the transport --------------------------------------------------------------------

func _kernel() -> Object:
    return GameSession.kernel

func _hear(what: int, gid: String) -> void:
    if is_signed_in() and not _heard.has(gid):
        _heard[gid] = false
        _kernel().call("net_hear", what, gid, true)

func _answer(ticket: int) -> Dictionary:
    if ticket == 0:
        return {"ok": false, "why": 0, "code": 0, "play": 0, "rows": -1, "shown": false, "gid": ""}
    _answers[ticket] = {}
    while _answers[ticket].is_empty():
        await get_tree().process_frame
    var a: Dictionary = _answers[ticket]
    _answers.erase(ticket)
    return a

func _settle(a: PackedInt32Array) -> void:
    if not a.is_empty():
        _answers[a[0]] = {"ok": a[1] == 0, "why": a[1], "code": a[2], "play": a[4], "rows": a[5],
            "shown": a[6] != 0, "gid": _kernel().call("net_text", TEXT_GID)}

func _http(post: bool, path: String, auth: String, body: PackedByteArray) -> Array:
    var req := HTTPRequest.new()
    add_child(req)
    var headers := PackedStringArray()
    if post:
        headers.append("Content-Type: application/octet-stream")
    if auth != "":
        headers.append("Authorization: " + auth)
    var method := HTTPClient.METHOD_POST if post else HTTPClient.METHOD_GET
    var out := [0, PackedByteArray()]    # status 0: it never arrived
    if req.request_raw(api_url + path, headers, method, body) == OK:
        var res: Array = await req.request_completed
        out = [int(res[1]) if res[0] == HTTPRequest.RESULT_SUCCESS else 0, res[3]]
    req.queue_free()
    return out

func _send(id: int, post: bool) -> void:
    var k := _kernel()
    var res := await _http(post, k.call("net_text", TEXT_PATH), k.call("net_text", TEXT_AUTH), k.call("net_body"))
    if _kernel() == null:
        return
    var a: PackedInt32Array = k.call("net_answer", id, res[0], res[1])
    _settle(a)
    _changed()

# What the last answer or message changed.
func _changed() -> void:
    var i := 0
    while true:
        var e: PackedInt32Array = _kernel().call("net_event", i)
        if e.is_empty():
            return
        i += 1
        var gid: String = _kernel().call("net_text", TEXT_GID)
        if e[0] == EV_SESSION:
            _show_session()
        elif e[0] == EV_SEATED or (e[0] == EV_NONE and e[1] == SUB_GAMES):
            if _heard.has(gid):
                _heard[gid] = true
        elif e.size() > 3:
            board_pushed.emit(e.slice(3))
        if e[0] == EV_VIEW and e[1] == SUB_GAMES:
            games_changed.emit()

# Keeps the session's newest tokens: a refresh makes the old ones useless.
func _keep_session() -> void:
    var now: PackedByteArray = _kernel().call("net_save")
    if now == _saved:
        return
    _saved = now
    if now.is_empty():
        DirAccess.remove_absolute(ProjectSettings.globalize_path(SESSION_PATH))
        return
    var f := FileAccess.open(SESSION_PATH, FileAccess.WRITE)
    if f != null:
        f.store_buffer(now)
        f.close()
        FileAccess.set_unix_permissions(SESSION_PATH, FileAccess.UNIX_READ_OWNER | FileAccess.UNIX_WRITE_OWNER)

func _show_session() -> void:
    _keep_session()
    var id: String = _kernel().call("net_text", TEXT_USER_ID)
    var name: String = _kernel().call("net_text", TEXT_USERNAME)
    if id == user_id and name == username:
        return    # a refresh
    user_id = id
    username = name
    _heard.clear()    # what was heard was the last user's
    if _ws != null:
        _ws.close()
    session_changed.emit(user_id, username)

func _process(_delta: float) -> void:
    if _kernel() == null:
        return
    _poll_socket()
    while true:
        var r: PackedInt32Array = _kernel().call("net_next")
        if r.is_empty():
            break
        _send(r[0], r[1] != 0)
    while true:
        var d: PackedInt32Array = _kernel().call("net_done")
        if d.is_empty():
            break
        _settle(d)

func _poll_socket() -> void:
    if _ws == null:
        if not _heard.is_empty() and Time.get_ticks_msec() >= _reopen_at_ms:
            _ws = WebSocketPeer.new()
            _ws.connect_to_url(api_url.replace("http", "ws") + _kernel().call("net_text", TEXT_STREAM_PATH))
        return
    _ws.poll()
    var st := _ws.get_ready_state()
    if st == WebSocketPeer.STATE_OPEN and not _ws_open:
        _ws_open = true
        _kernel().call("net_opened")
    while _ws.get_available_packet_count() > 0:
        var p := _ws.get_packet()
        _kernel().call("net_in", p, _ws.was_string_packet())
        _changed()
    if st == WebSocketPeer.STATE_CLOSED:
        _lost()
        return
    while _ws_open and st == WebSocketPeer.STATE_OPEN:
        var m: PackedByteArray = _kernel().call("net_out")
        if m.is_empty():
            break
        if m.size() == 1:    # the client says that this socket is dead
            _ws.close()
            _lost()
            break
        _ws.send(m)

func _lost() -> void:
    _ws = null
    _ws_open = false
    for gid in _heard:
        _heard[gid] = false
    _reopen_at_ms = Time.get_ticks_msec() + int(_kernel().call("net_closed"))
