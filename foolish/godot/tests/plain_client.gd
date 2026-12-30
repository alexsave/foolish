extends Node

# plain_client.gd - A second player for a live test, by plain HTTP requests. The kernel's
# client (BackendClient) is one user per process.

const V := 1
const SIGNUP := 1

var token := ""

func call_server(path: String, body: PackedByteArray, post := true, bearer := token) -> Dictionary:
    var req := HTTPRequest.new()
    add_child(req)
    var headers := PackedStringArray(["Content-Type: application/octet-stream"])
    if bearer != "":
        headers.append("Authorization: Bearer " + bearer)
    req.request_raw(BackendClient.api_url + path, headers, HTTPClient.METHOD_POST if post else HTTPClient.METHOD_GET, body)
    var res: Array = await req.request_completed
    req.queue_free()
    return {"status": res[1], "body": res[3]}

func sign_up(name: String, password: String) -> Dictionary:
    var body := PackedByteArray([V, SIGNUP, name.length()])
    body.append_array(name.to_utf8_buffer())
    body.append(password.length())
    body.append_array(password.to_utf8_buffer())
    var res := await call_server("/v1/auth/signup", body)
    if res["status"] == 200:
        var b: PackedByteArray = res["body"]
        token = b.slice(4, 4 + b.decode_u16(2)).get_string_from_utf8()
    return {"ok": token != ""}

# Creates a game: its id, which the answer has before the title "<name>'s Game".
func create(name: String) -> String:
    var res := await call_server("/v1/create", PackedByteArray())
    var b: PackedByteArray = res["body"]
    var title := name.to_utf8_buffer()
    for i in range(8, b.size() - title.size()):
        if b.slice(i, i + title.size()) == title:
            return b.slice(i - 8, i - 2).get_string_from_utf8()
    return ""
