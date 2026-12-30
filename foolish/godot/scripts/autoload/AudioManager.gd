extends Node

# AudioManager.gd - Thin sound player driven by the C kernel's cue_table_strike.
# The kernel picks each take, start_ms, gain_db, pitch, and backwards flag;
# AudioManager only caches WAV streams from res://assets/audio/ and plays them.

const AUDIO_DIR := "res://assets/audio"
const PREFS_PATH := "user://foolish_prefs.cfg"
const POOL_SIZE := 12

var muted: bool = false

var _players: Array[AudioStreamPlayer] = []
var _next_player: int = 0
var _stream_cache: Dictionary = {}

func _ready() -> void:
    var cfg := ConfigFile.new()
    if cfg.load(PREFS_PATH) == OK:
        muted = bool(cfg.get_value("audio", "muted", false))
    for i in range(POOL_SIZE):
        var player := AudioStreamPlayer.new()
        player.name = "CuePlayer_%d" % i
        add_child(player)
        _players.append(player)

func set_muted(value: bool) -> void:
    muted = value
    var cfg := ConfigFile.new()
    cfg.load(PREFS_PATH)
    cfg.set_value("audio", "muted", muted)
    cfg.save(PREFS_PATH)
    if muted:
        for player in _players:
            player.stop()

func toggle_muted() -> bool:
    set_muted(not muted)
    return muted

func play_strike(take: String, gain_db: float = 0.0, pitch: float = 1.0, backwards: bool = false) -> void:
    if muted or take == "":
        return
    var stream := _load_take_name(take, backwards)
    if stream == null:
        return
    var player := _acquire_player()
    player.stream = stream
    player.volume_db = clampf(gain_db, -48.0, 6.0)
    player.pitch_scale = clampf(pitch, 0.25, 4.0)
    player.play()

func play_cue(cue: String) -> void:
    play_strike(cue + "_0", 0.0, 1.0, false)

func _load_take_name(take: String, backwards: bool) -> AudioStream:
    var cache_key := take + ("_rev" if backwards else "")
    if _stream_cache.has(cache_key):
        return _stream_cache[cache_key]
    var base: AudioStream = _stream_cache.get(take, null)
    if base == null:
        for ext in ["wav", "ogg"]:
            var path := "%s/%s.%s" % [AUDIO_DIR, take, ext]
            if ResourceLoader.exists(path):
                var loaded := load(path)
                if loaded is AudioStream:
                    base = loaded
                    break
        _stream_cache[take] = base
    if base == null or not backwards:
        return base
    if base is AudioStreamWAV:
        var src := base as AudioStreamWAV
        var rev := src.duplicate() as AudioStreamWAV
        var bytes := src.data
        var bps := 2 if src.format == AudioStreamWAV.FORMAT_16_BITS else 1
        var frame_bytes := bps * (2 if src.stereo else 1)
        var n_frames := bytes.size() / frame_bytes
        var out := PackedByteArray()
        out.resize(bytes.size())
        for fi in range(n_frames):
            var dst_off := fi * frame_bytes
            var src_off := (n_frames - 1 - fi) * frame_bytes
            for bi in range(frame_bytes):
                out[dst_off + bi] = bytes[src_off + bi]
        rev.data = out
        _stream_cache[cache_key] = rev
        return rev
    _stream_cache[cache_key] = base
    return base

func _acquire_player() -> AudioStreamPlayer:
    for player in _players:
        if not player.playing:
            return player
    var fallback := _players[_next_player]
    _next_player = (_next_player + 1) % _players.size()
    return fallback
