extends Node

# BackendClient.gd - Thin binary HTTP and WebSocket transport to c_base
# (api.foolish.cards). Speaks the exact cbase/auth_wire.h binary format.

signal session_changed(user_id: String, username: String)
signal auth_refused(why: int, code: int)
signal ws_cast_received(frame: PackedByteArray)
# One of my games changed while the stream carries the list of them.
signal games_changed()

const SF_V := 1
const SF_HELLO := 60
const SF_READY := 61
const SF_SUB := 62
const NW_SUB_GAMES := 1
const NW_SUB_GAME := 2
const NW_WS_VIEW := 51
const NW_WS_CAST := 52
const NW_WS_SPECT := 57

const DEFAULT_API_URL := "https://api.foolish.cards"

const CBW_V := 1
const CBW_SIGNUP := 1
const CBW_SIGNIN := 2
const CBW_SIGNOUT := 4
const CBW_OIDC := 7
const CBW_SESSION := 20
const CBW_IDP_STEAM := 2
const CBW_OIDC_LINK := 1

const CBW_REFUSAL_FORMAT := 1
const CBW_WHY_ACCOUNT := 8
const CBW_ACCOUNT_E_BAD_LOGIN := 1
const CBW_ACCOUNT_E_EXISTS := 2
const CBW_ACCOUNT_E_NEEDS_NAME := 11
const CBW_ACCOUNT_E_LINKED := 12

var api_url: String = DEFAULT_API_URL
var access_token: String = ""
var refresh_token: String = ""
var user_id: String = ""
var username: String = ""

var _http: HTTPRequest
var _ws: WebSocketPeer = null
var _ws_gid: String = ""
var _ws_hello_sent: bool = false
var _ws_sub_sent: bool = false
var _ws_req_id: int = 1

func _ready() -> void:
    _http = HTTPRequest.new()
    add_child(_http)
    var env_url := OS.get_environment("FOOLISH_BACKEND_URL")
    if env_url != "":
        api_url = env_url

func connect_game_stream(gid: String) -> void:
    if gid == "" or access_token == "":
        return
    if _ws != null and _ws_gid == gid and _ws.get_ready_state() == WebSocketPeer.STATE_OPEN:
        return
    _open_stream(gid)

# The stream of every game I sit at, for the dashboard. One stream is open at a time.
func connect_games_stream() -> void:
    if access_token == "":
        return
    if _ws != null and _ws_gid == "" and _ws.get_ready_state() <= WebSocketPeer.STATE_OPEN:
        return
    _open_stream("")

# Subscribes to game `gid`, or to all my games for "".
func _open_stream(gid: String) -> void:
    disconnect_game_stream()
    _ws_gid = gid
    _ws_hello_sent = false
    _ws_sub_sent = false
    _ws = WebSocketPeer.new()
    var ws_url := api_url.replace("https://", "wss://").replace("http://", "ws://") + "/ws"
    _ws.connect_to_url(ws_url)

# The stream is up and subscribed to `gid`, so pushes carry every change of its board.
func is_streaming(gid: String) -> bool:
    return _ws != null and _ws_gid == gid and _ws_sub_sent and _ws.get_ready_state() == WebSocketPeer.STATE_OPEN

func disconnect_game_stream() -> void:
    if _ws != null:
        _ws.close()
        _ws = null
    _ws_gid = ""
    _ws_hello_sent = false
    _ws_sub_sent = false

func _process(_delta: float) -> void:
    if _ws == null:
        return
    _ws.poll()
    var st := _ws.get_ready_state()
    if st == WebSocketPeer.STATE_OPEN:
        if not _ws_hello_sent:
            _ws_hello_sent = true
            var tb := access_token.to_utf8_buffer()
            var hello := PackedByteArray([SF_V, SF_HELLO, tb.size() & 0xFF, (tb.size() >> 8) & 0xFF])
            hello.append_array(tb)
            _ws.send(hello)
        while _ws.get_available_packet_count() > 0:
            var pkt := _ws.get_packet()
            if pkt.size() >= 2 and pkt[0] == SF_V:
                if pkt[1] == SF_READY and not _ws_sub_sent:
                    _ws_sub_sent = true
                    var gb := _ws_gid.to_utf8_buffer()
                    var rid := _ws_req_id
                    _ws_req_id += 1
                    var sub := PackedByteArray([
                        SF_V, SF_SUB,
                        rid & 0xFF, (rid >> 8) & 0xFF, (rid >> 16) & 0xFF, (rid >> 24) & 0xFF,
                        NW_SUB_GAMES if _ws_gid == "" else NW_SUB_GAME, gb.size() & 0xFF
                    ])
                    sub.append_array(gb)
                    _ws.send(sub)
                elif pkt[1] == NW_WS_CAST or pkt[1] == NW_WS_VIEW or pkt[1] == NW_WS_SPECT:
                    if _ws_gid == "":
                        games_changed.emit()
                    else:
                        ws_cast_received.emit(pkt)

# Ends this session on the server and forgets it here.
func sign_out() -> void:
    var bearer := access_token
    disconnect_game_stream()
    access_token = ""
    refresh_token = ""
    user_id = ""
    username = ""
    session_changed.emit("", "")
    if bearer != "":
        await post_binary("/v1/auth/signout", PackedByteArray([CBW_V, CBW_SIGNOUT, 0]), bearer)

func is_signed_in() -> bool:
    return access_token != "" and user_id != ""

# Encodes POST /v1/auth/oidc binary request for CBW_IDP_STEAM (cbase/auth_wire.h).
func encode_steam_oidc(ticket_hex: String, nonce: String, name: String, link_flag: bool) -> PackedByteArray:
    var t := ticket_hex.to_utf8_buffer()
    var n := nonce.to_utf8_buffer()
    var u := name.to_utf8_buffer()
    var out := PackedByteArray()
    out.append(CBW_V)
    out.append(CBW_OIDC)
    out.append(CBW_IDP_STEAM)
    out.append(CBW_OIDC_LINK if link_flag else 0)
    out.append(t.size() & 0xFF)
    out.append((t.size() >> 8) & 0xFF)
    out.append_array(t)
    out.append(n.size() & 0xFF)
    out.append_array(n)
    # Empty authorization code (str16 = 0)
    out.append(0)
    out.append(0)
    out.append(u.size() & 0xFF)
    out.append_array(u)
    return out

# Encodes POST /v1/auth/signin binary request (cbase/auth_wire.h).
func encode_plain_signin(name: String, password: String) -> PackedByteArray:
    var u := name.to_upper().to_utf8_buffer()
    var p := password.to_utf8_buffer()
    var out := PackedByteArray()
    out.append(CBW_V)
    out.append(CBW_SIGNIN)
    out.append(u.size() & 0xFF)
    out.append_array(u)
    out.append(p.size() & 0xFF)
    out.append_array(p)
    return out

func encode_plain_signup(name: String, password: String) -> PackedByteArray:
    var u := name.to_upper().to_utf8_buffer()
    var p := password.to_utf8_buffer()
    var out := PackedByteArray()
    out.append(CBW_V)
    out.append(CBW_SIGNUP)
    out.append(u.size() & 0xFF)
    out.append_array(u)
    out.append(p.size() & 0xFF)
    out.append_array(p)
    return out

func get_binary(path: String, bearer: String = "") -> Dictionary:
    var req := HTTPRequest.new()
    add_child(req)
    var headers := PackedStringArray()
    if bearer != "":
        headers.append("Authorization: Bearer " + bearer)
    var err := req.request_raw(api_url + path, headers, HTTPClient.METHOD_GET)
    if err != OK:
        req.queue_free()
        return {"status": 0, "body": PackedByteArray()}
    var res: Array = await req.request_completed
    req.queue_free()
    return {"status": int(res[1]), "body": res[3] as PackedByteArray}

func post_binary(path: String, body: PackedByteArray, bearer: String = "") -> Dictionary:
    var req := HTTPRequest.new()
    add_child(req)
    var headers := PackedStringArray(["Content-Type: application/octet-stream"])
    if bearer != "":
        headers.append("Authorization: Bearer " + bearer)
    var err := req.request_raw(api_url + path, headers, HTTPClient.METHOD_POST, body)
    if err != OK:
        req.queue_free()
        return {"status": 0, "body": PackedByteArray()}
    var res: Array = await req.request_completed
    req.queue_free()
    return {"status": int(res[1]), "body": res[3] as PackedByteArray}

func parse_refusal(body: PackedByteArray) -> Dictionary:
    if body.size() < 10 or body[0] != CBW_REFUSAL_FORMAT:
        return {"why": 0, "code": 0}
    var why := body[1]
    var code := body[2] | (body[3] << 8) | (body[4] << 16) | (body[5] << 24)
    return {"why": why, "code": code}

func apply_session_body(body: PackedByteArray) -> bool:
    if body.size() < 4 or body[0] != CBW_V or body[1] != CBW_SESSION:
        return false
    var at := 2
    var alen := body[at] | (body[at + 1] << 8)
    at += 2
    access_token = body.slice(at, at + alen).get_string_from_utf8()
    at += alen
    var rlen := body[at]
    at += 1
    refresh_token = body.slice(at, at + rlen).get_string_from_utf8()
    at += rlen
    # u48 expires_at
    at += 6
    var idlen := body[at]
    at += 1
    user_id = body.slice(at, at + idlen).get_string_from_utf8()
    at += idlen
    var nlen := body[at]
    at += 1
    username = body.slice(at, at + nlen).get_string_from_utf8()
    session_changed.emit(user_id, username)
    return true
