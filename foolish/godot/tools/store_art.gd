extends SceneTree
# Draws the Steam capsules, library art and achievement icons from the game's own cards, wool and
# lettering, and writes the two files of Steamworks' achievement import from the kernel's table:
#   godot --path . -s tools/store_art.gd -- <output folder>
# Upload <folder>/achievements/* on Stats & Achievements -> Bulk Import/Export, with
# "Automatically generate unachieved icons" on.

const FoolishTheme := preload("res://scripts/ui/FoolishTheme.gd")
const CardNode := preload("res://scripts/game/CardNode.gd")

# name, px, title [width, centre y], fan [cards, centre, height of a card, radius in
# card heights, step in card widths]. Positions and the first two sizes are parts of the picture.
const PICTURES := [
    ["header_capsule", Vector2i(920, 430), [0.86, 0.27], [7, Vector2(0.5, 0.86), 0.72, 5.0, 0.66]],
    ["small_capsule", Vector2i(462, 174), [0.94, 0.5], []],
    ["main_capsule", Vector2i(1232, 706), [0.84, 0.25], [7, Vector2(0.5, 0.80), 0.66, 5.0, 0.66]],
    ["vertical_capsule", Vector2i(748, 896), [0.90, 0.17], [4, Vector2(0.5, 0.62), 0.52, 1.5, 0.52]],
    ["library_capsule", Vector2i(600, 900), [0.92, 0.15], [4, Vector2(0.5, 0.58), 0.45, 1.5, 0.46]],
    ["library_header", Vector2i(920, 430), [0.86, 0.27], [7, Vector2(0.5, 0.86), 0.72, 5.0, 0.66]],
    ["library_hero", Vector2i(3840, 1240), [], [11, Vector2(0.5, 0.62), 0.72, 5.0, 0.66]],
    ["library_logo", Vector2i(1280, 330), [0.97, 0.5], []],
    ["page_background", Vector2i(1438, 810), [], []],
]
# [suit, value]; -1 is a card that shows its back.
const CARDS := [[0, 13], [3, 12], [-1, 0], [1, 13], [2, 11], [-1, 0], [3, 10], [0, 9], [1, 6], [-1, 0], [2, 13], [1, 12], [0, 8]]

# What an achievement's icon shows: cards, or letters.
const ICONS := {
    "ACH_FIRST_WIN": [[1, 13]], "ACH_WINS_10": "10", "ACH_WINS_100": "100",
    "ACH_BEAT_MIAMI": "MIA", "ACH_BEAT_NEW_YORK": "NYC", "ACH_BEAT_SEOUL": "SEL", "ACH_BEAT_MADRID": "MAD",
    "ACH_BEAT_VIENNA": "VIE", "ACH_BEAT_WARSAW": "WAW", "ACH_BEAT_ST_PETERSBURG": "LED", "ACH_BEAT_MOSCOW": "MOW",
    "ACH_FIRST_ATTACK": [[0, 5]], "ACH_FIRST_COVER": [[2, 9], [2, 12]], "ACH_FIRST_PASS": [[0, 8], [1, 8]],
    "ACH_COVER_6_WITH_7": [[1, 5], [1, 6]], "ACH_COVER_6_WITH_9": [[0, 5], [0, 8]],
    "ACH_QUADRUPLE_ATTACK": [[0, 7], [1, 7], [2, 7], [3, 7]],
    "ACH_WIN_LAST_NONTRUMP_678": [[3, 5], [2, 6], [1, 7]], "ACH_WIN_NO_TRUMP_EVER": [[0, 12], [2, 12]],
    "ACH_COVER_ALL_6_PLUS": [[0, 8], [1, 9], [2, 10], [3, 11], [0, 12], [1, 13]], "ACH_STALEMATE": [[0, 13], [1, 13]],
    "ACH_COVER_4OAK_WITH_4OAK": [[0, 10], [1, 10], [0, 11], [1, 11]],
    "ACH_PASS_CHAIN_3": [[0, 9], [1, 9], [2, 9]], "ACH_PASS_CHAIN_4": [[0, 9], [1, 9], [2, 9], [3, 9]],
    "ACH_ROYAL_FLUSH": [[1, 9], [1, 10], [1, 11], [1, 12], [1, 13]], "ACH_WIN_NO_ATTACK": [[-1, 0]],
    "ACH_WIN_NO_COVER": [[0, 13]], "ACH_COMEBACK_VS_1_CARD": [[3, 12], [-1, 0]],
    "ACH_HOLD_12_AND_WIN": [[0, 5], [1, 6], [2, 7], [3, 8], [0, 9], [1, 10], [2, 11], [3, 12], [0, 13], [1, 5], [2, 6], [3, 7]],
    "ACH_THREE_SIXES": [[0, 5], [1, 5], [3, 5]],
}

func _initialize() -> void:
    var out := OS.get_cmdline_user_args()[0]
    DirAccess.make_dir_recursive_absolute(out)
    for p in PICTURES:
        var view := SubViewport.new()
        view.size = p[1]
        view.transparent_bg = p[0] == "library_logo"
        view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
        root.add_child(view)
        var size := Vector2(p[1])
        if not view.transparent_bg:
            var wool := TextureRect.new()
            wool.size = size
            view.add_child(wool)
            FoolishTheme.apply_wool_bg(wool)
            if p[0] == "page_background":
                var shade := ColorRect.new()    # the page's text lies on it
                shade.color = Color(0, 0, 0, 0.6)
                shade.size = size
                view.add_child(shade)
        if not p[3].is_empty():
            _fan(view, size, p[3])
        if not p[2].is_empty():
            _title(view, size, p[2])
        for _i in 6: await process_frame
        RenderingServer.force_draw(false)
        var image := view.get_texture().get_image()
        if not view.transparent_bg:
            image.convert(Image.FORMAT_RGB8)
        image.save_png("%s/%s.png" % [out, p[0]])
        view.queue_free()
    await _achievements(out + "/achievements")
    quit()

func _achievements(out: String) -> void:
    DirAccess.make_dir_recursive_absolute(out)
    await process_frame
    var kernel: Object = root.get_node("GameSession").kernel
    var what := FileAccess.open(out + "/achievements-definitions.csv", FileAccess.WRITE)
    what.store_csv_line(["api_name", "setid", "permission", "spoiler", "archived", "progress_stat_name", "progress_stat_min", "progress_stat_max"])
    var text := FileAccess.open(out + "/achievements-localization.csv", FileAccess.WRITE)
    text.store_csv_line(["api_name", "field", "english"])
    var i := 0
    while kernel.call("achievement_text", i, 0) != "":
        var id: String = kernel.call("achievement_text", i, 0)
        what.store_csv_line([id, "", "Client", "true" if kernel.call("achievement_text", i, 3) == "hidden" else "false", "false", "", "", ""])
        text.store_csv_line([id, "name", kernel.call("achievement_text", i, 1)])
        text.store_csv_line([id, "description", kernel.call("achievement_text", i, 2)])
        if not ICONS.has(id):
            push_error("no icon for " + id)
        else:
            await _icon(out + "/" + id + "_ACHIEVED.png", ICONS[id])
        i += 1

func _icon(path: String, shows: Variant) -> void:
    var view := SubViewport.new()
    view.size = Vector2i(256, 256)
    view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
    root.add_child(view)
    var wool := TextureRect.new()
    wool.size = view.size
    view.add_child(wool)
    FoolishTheme.apply_wool_bg(wool)
    if shows is String:
        _title(view, view.size, [0.92, 0.5], shows)
    else:
        var n: int = shows.size()
        var tall := 0.84 if n == 1 else 0.72 if n < 4 else 0.62
        _fan(view, view.size, [n, Vector2(0.5, 0.5 if n < 4 else 0.56), tall, 1.2, minf(0.56, 1.5 / n)], shows)
    for _i in 4: await process_frame
    RenderingServer.force_draw(false)
    var image := view.get_texture().get_image()
    image.convert(Image.FORMAT_RGB8)
    image.save_png(path)
    view.queue_free()

func _fan(view: SubViewport, size: Vector2, fan: Array, cards: Array = CARDS) -> void:
    var n: int = fan[0]
    var zoom: float = fan[2] * size.y / CardNode.CARD_SIZE.y
    var radius: float = fan[3] * CardNode.CARD_SIZE.y * zoom
    var step: float = fan[4] * CardNode.CARD_SIZE.x * zoom / radius
    for i in n:
        var c = cards[i]
        var turn := (i - (n - 1) / 2.0) * step
        var holder := Node2D.new()
        holder.position = fan[1] * size + Vector2(0, radius) + Vector2(0, -radius).rotated(turn)
        holder.rotation = turn + (PI / 2.0 if c[0] < 0 else 0.0)    # a pile's back lies on its side
        view.add_child(holder)
        var shade := Panel.new()
        var box := StyleBoxFlat.new()
        box.bg_color = Color.BLACK
        box.set_corner_radius_all(roundi(5 * zoom))
        box.shadow_color = Color(0, 0, 0, 0.45)
        box.shadow_size = roundi(4 * zoom)
        shade.add_theme_stylebox_override("panel", box)
        shade.size = CardNode.CARD_SIZE * zoom - Vector2(4, 4)
        shade.position = -shade.size / 2.0
        if c[0] < 0:
            shade.size = Vector2(shade.size.y, shade.size.x)
            shade.position = -shade.size / 2.0
        holder.add_child(shade)
        var card := CardNode.new()
        card.setup(maxi(c[0], 0), maxi(c[1], 1), c[0] < 0)
        card.size = CardNode.CARD_SIZE
        card.scale = Vector2.ONE * zoom
        card.position = -CardNode.CARD_SIZE * zoom / 2.0
        holder.add_child(card)

# The website's lettering: the fern shows through the letters. A cream edge keeps it readable
# at the 120 px that a search result has.
func _title(view: SubViewport, size: Vector2, title: Array, letters: String = "FOOLISH") -> void:
    var black := FoolishTheme._get_ui_font_black()
    var px := floori(1000.0 * title[0] * size.x / (black.get_string_size(letters, HORIZONTAL_ALIGNMENT_LEFT, -1, 1000).x + 130.0))
    for pass_ in 2:
        var l := Label.new()
        l.text = letters
        l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
        l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
        view.add_child(l)
        FoolishTheme.style_brand_title(l)
        l.add_theme_font_size_override("font_size", px)
        l.size = Vector2(size.x, px * 1.3)
        l.position = Vector2(0, size.y * title[1] - l.size.y / 2.0)
        if pass_ == 0:
            l.material = null
            l.add_theme_color_override("font_color", Color("#fbf1da"))
            l.add_theme_color_override("font_outline_color", Color("#fbf1da"))
            l.add_theme_constant_override("outline_size", roundi(px * 0.13))
            l.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.55))
            l.add_theme_constant_override("shadow_outline_size", roundi(px * 0.16))
            l.add_theme_constant_override("shadow_offset_y", roundi(px * 0.04))
        else:
            l.add_theme_constant_override("outline_size", 0)
