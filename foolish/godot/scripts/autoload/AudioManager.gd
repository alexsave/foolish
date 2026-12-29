extends Node

# AudioManager.gd - Autoload for card-table sound cues with randomized takes.
#
# Audio source files live in foolish/public/audio/gen/*.m4a. Godot does not
# import .m4a natively, so convert them to OGG Vorbis into res://assets/audio/
# before shipping:
#
#   mkdir -p foolish/godot/assets/audio
#   for f in foolish/public/audio/gen/*.m4a; do
#       base=$(basename "$f" .m4a)
#       ffmpeg -y -i "$f" -c:a libvorbis -q:a 5 "foolish/godot/assets/audio/${base}.ogg"
#   done
#
# If converted OGG/WAV files are not present yet, play_cue() is a silent no-op.

const AUDIO_DIR := "res://assets/audio"
const POOL_SIZE := 8

# Maps logical cue names and raw stems to {"stem": String, "takes": int}.
const CUE_MAP: Dictionary = {
    "deal": {"stem": "deal", "takes": 8},
    "deal_land": {"stem": "deal_land", "takes": 8},
    "deal_tight": {"stem": "deal_tight", "takes": 4},
    "cover": {"stem": "cover", "takes": 8},
    "attack": {"stem": "place", "takes": 8},
    "place": {"stem": "place", "takes": 8},
    "pass": {"stem": "pass", "takes": 8},
    "pickup": {"stem": "pickup", "takes": 8},
    "discard": {"stem": "sweep", "takes": 8},
    "sweep": {"stem": "sweep", "takes": 8},
    "pile": {"stem": "pile", "takes": 8},
    "lift": {"stem": "lift", "takes": 8},
    "flip": {"stem": "flip", "takes": 8},
    "turn": {"stem": "turn", "takes": 8},
    "into_hand": {"stem": "into_hand", "takes": 8},
    "good": {"stem": "good", "takes": 1},
    "hand_off": {"stem": "hand_off", "takes": 1},
    "out": {"stem": "out", "takes": 1},
    "win": {"stem": "finish", "takes": 1},
    "lose": {"stem": "fool", "takes": 1},
    "finish": {"stem": "finish", "takes": 1},
    "fool": {"stem": "fool", "takes": 1},
}

var muted: bool = false

var _players: Array[AudioStreamPlayer] = []
var _next_player: int = 0
var _stream_cache: Dictionary = {}
var _last_take: Dictionary = {}
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()

func _ready() -> void:
    _rng.randomize()
    for i in range(POOL_SIZE):
        var player := AudioStreamPlayer.new()
        player.name = "CuePlayer_%d" % i
        add_child(player)
        _players.append(player)

func set_muted(value: bool) -> void:
    muted = value
    if muted:
        for player in _players:
            player.stop()

func toggle_muted() -> bool:
    set_muted(not muted)
    return muted

func play_cue(cue: String) -> void:
    if muted:
        return
    var entry: Dictionary = CUE_MAP.get(cue, {"stem": cue, "takes": 1})
    var stem: String = str(entry["stem"])
    var takes: int = maxi(1, int(entry["takes"]))
    var idx := _pick_take(stem, takes)
    var stream := _load_take(stem, idx)
    if stream == null and idx != 0:
        stream = _load_take(stem, 0)
    if stream == null:
        return
    var player := _acquire_player()
    player.stream = stream
    player.play()

func _pick_take(stem: String, takes: int) -> int:
    if takes <= 1:
        return 0
    var prev: int = int(_last_take.get(stem, -1))
    var idx := _rng.randi_range(0, takes - 1)
    if idx == prev:
        idx = (idx + 1) % takes
    _last_take[stem] = idx
    return idx

func _load_take(stem: String, idx: int) -> AudioStream:
    var cache_key := "%s_%d" % [stem, idx]
    if _stream_cache.has(cache_key):
        return _stream_cache[cache_key]
    var stream: AudioStream = null
    for ext in ["ogg", "wav"]:
        var path := "%s/%s_%d.%s" % [AUDIO_DIR, stem, idx, ext]
        if ResourceLoader.exists(path):
            var loaded := load(path)
            if loaded is AudioStream:
                stream = loaded
                break
    _stream_cache[cache_key] = stream
    return stream

func _acquire_player() -> AudioStreamPlayer:
    for player in _players:
        if not player.playing:
            return player
    var fallback := _players[_next_player]
    _next_player = (_next_player + 1) % _players.size()
    return fallback
