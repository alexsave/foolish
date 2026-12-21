"""The timeline of the city bots film: every caption, number, plate, camera key, sound time and music lead.

The scenes, the lettering pass, the score and the gates read it. STORYBOARD_BOTS.md section 7 has the beats.
A time is in seconds from the scene start. Nothing here is drawn at random. Standard library only.

    python3 story.py                    the check: one line a rule, exit 1 on a fault
    python3 story.py --srt OUT.srt      the captions with film times
    python3 story.py --scene B07        one scene as text
    python3 story.py --list             the scene list

In a text `{BF13.move}` is the fact with its unit and `{BF13.move:n}` is the number alone (facts.py).
"""
import os
import re
import sys
from collections import namedtuple

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import facts  # noqa: E402
import game_b11  # noqa: E402

FPS = 60
GAP = 0.3               # between two captions
CPS = 17                # characters a second in the reading rule
MIN_READ = 2.5          # the shortest caption, seconds
LINE = 60               # characters in a caption line
DIP = 0.4               # a dip to black, inside the scene at each side
TITLE_HOLD = 2.6        # a TITLE that shares its scene with a TAG shows this long, then the TAG (G4: a city name is wider than the TAG zone)
TAG_GAP = 0.2           # from the end of that TITLE to the start of the TAG

Key = namedtuple("Key", "t az el dist target focal")
Text = namedtuple("Text", "zone t0 t1 text label roll colour src")
Plate = namedtuple("Plate", "t obj text src")          # an empty text takes the plate away
See = namedtuple("See", "t obj")
Sound = namedtuple("Sound", "t name n gap")
Lead = namedtuple("Lead", "doll t0 t1")                 # the city (index into facts.DOLLS) that leads the music from t0 to t1

# Digits that are not facts: card names, seat counts, step and rule numbers, the coin face, runs, worlds, board wires,
# the layers of the transformer, and a month with its year.
_MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December"
ALLOW = [r"\b(?:[2-9]|10) of (?:hearts|clubs|spades|diamonds)\b", r"\b[2-8] seats\b", r"^Step [1-5]\. ", r"\b[Rr]ule [12]\b",
         r"^2 of 3$", r"\brun [12]\b", r"^world \d{1,2}\b", r"^[2-8]: ", r"\b(?:layer|head|worker) [123]\b", r"\bnet [12]\b", r"\bSteps? [1-8](?: and [1-8])?: ", r"^Break [1-6]: ", r"\b[Ff]ix(?:es)? for breaks? [1-6](?: and [1-6])?\b", rf"\b(?:{_MONTHS}) 2026\b"]
from kit.words import BANNED  # noqa: E402  (one list of banned words for the rows and G7: whole words only, so "cabinet" is fine)

# ---- camera poses (az, el, dist, target, focal) --------------------------------------------------------------
HANDOVER = (0, 26, 6.0, (0, -0.2, 0.8), 34)              # the city handover of B04 to B07
FW = (0, 34, 8.6, (0, 0.1, 0.5), 30)                     # the fusion stage: wide
FQ = (-10, 32, 6.2, (-1.75, 0.3, 0.5), 34)               # the quiet track
FN = (10, 32, 6.2, (1.75, 0.3, 0.5), 34)                 # the noisy track
FF = (0, 30, 5.6, (0, -1.5, 0.3), 36)                    # the front: the difference rail and the scale strip
CRATE = (-10, 24, 6.4, (-1.6, -0.4, 0.6), 34)            # the crate of B13 and B14
REST = {"FW": FW, "FQ": FQ, "FN": FN, "FF": FF, "CRATE": CRATE,
        "KW": (-10, 24, 6.4, (0, -0.2, 0.7), 34),                # the trial stage: wide (the borders of B13 to B14n)
        "KV": (-16, 24, 5.4, (-1.9, -0.4, 0.7), 34),             # the trial stage: the verdict (B14a to B14n)
        "TW": (0, 36, 9.2, (0.3, 0.2, 0.6), 30),                 # the town: wide (B15 to B17)
        "PROOF": (6, 28, 7.4, (0.4, -0.2, 0.7), 32)}             # B17 to B18

# ---- the fixed tables ----------------------------------------------------------------------------------------
# A table of places is a list of 12 worlds; each world gives the place of lane 1, 2 and 3. None: the lane was dropped.
B01_TILES = (1, 0, 1, -1, 1, 0, 0, 1, -1, 1, 0, -1)       # the pair rail of B01: 1 gold (better), 0 blank (the same), -1 black (worse)

B02_HAND = ("7H", "9C", "KS", "6C", "JD")                  # Miami's hand; New York gets the same hand
B02_ATTACK, B02_TRUMP, B02_DIE = "6H", "S", 2
B02_LEGAL = (("cover", "7H"), ("cover", "KS"), ("take",))   # the three stands; the die names stand 2

TABLE_B07 = [(1, 2, 3), (2, 1, 3), (1, 3, 2), (1, 2, 4), (3, 1, 2), (1, 2, 3),
             (2, 3, 1), (1, 1, 3), (2, 2, 4), (1, 3, 2), (1, 2, 3), (2, 1, 4)]
_TWIN = (1, 2, 1, 3, 2, 1, 1, 2, 4, 1, 2, 1)
TABLE_B08 = [(a, a, b) for a, b in zip(_TWIN, (3, 3, 2, 4, 3, 2, 3, 4, 3, 2, 3, 3))]     # lanes 1 and 2: the twins


def _worse(table, lane, worlds):
    """The table with `lane` (0 is lane 1) one place worse in the worlds named (1 is the first world)."""
    return [tuple(p + (1 if j == lane and i + 1 in worlds else 0) for j, p in enumerate(w)) for i, w in enumerate(table)]


TABLE_B09A = _worse(TABLE_B08, 0, (3, 7, 11))             # run 1: lane 2 ends ahead
TABLE_B09B = _worse(TABLE_B08, 1, (3, 8, 12))             # run 2: lane 1 ends ahead
TABLE_B10Q = list(zip((1, 2, 1, 1, 2, 1, 2, 1, 1, 2, 1, 2), (2, 1, 2, 2, 1, 3, 1, 2, 2, 1, 2, 1), (3, 3, 3, 2, 4, 2, 3, 3, 4, 3, 3, 3)))
TABLE_B10A = list(zip((2, 1, 2, 3, 1, 2, 3, 1, 2, 1, 2, 3), (1, 1, 2, 2, 2, 2, 2, 1, 2, 2, 2, 2), (4, 3, 4, 4) + (None,) * 8))
TABLES = {"B07": TABLE_B07, "B08": TABLE_B08, "B09A": TABLE_B09A, "B09B": TABLE_B09B, "B10Q": TABLE_B10Q, "B10A": TABLE_B10A}

# The means of the example tables, as D facts BF79.<table>.<lane>.
for _name, _tab in TABLES.items():
    for _lane in range(3):
        _p = [w[_lane] for w in _tab if w[_lane] is not None]
        facts.add(f"BF79.{_name}.{_lane + 1}", sum(_p) / len(_p), "", f"the mean of lane {_lane + 1} of story.TABLE_{_name}", "D", 2)

# B19: the start time of each stop's row, and the x of its post on the time rail.
B19_STARTS = (4.0, 8.5, 13.0, 18.0, 23.0, 28.0, 32.0, 36.0, 40.5)
B19_X = tuple(round(-5.80 + 1.45 * i, 2) for i in range(9))

# ---- the names of the objects ----------------------------------------------------------------------------------
# BP-A and the scene builders give their objects these names (kit.name or kit.actor), or the names change here.
OBJECTS = {}
for _d in facts.DOLLS:
    OBJECTS[_d.key] = f"the {_d.city} doll"
    for _part, _what in (("post", "km post"), ("song", "song plate"), ("rung", "rung plate"), ("small", "small copy"), ("prop", "prop")):
        OBJECTS[f"{_part} {_d.key}"] = f"the {_what} of {_d.city}"
for _name, _what in (
        ("mother", "the mother doll of B01"), ("card_table", "the card table of B01 and B20"), ("strength_table", "the toy table of B01"),
        ("ruler", "the place ruler"), ("slider", "the slider of the place ruler"), ("pair_rail", "the pair rail of B01"),
        ("legend_gold", "the gold tile of a legend: better"), ("legend_cream", "the blank tile of a legend: the same"),
        ("legend_black", "the black tile of a legend: worse"),
        ("game_table", "the game table"), ("rack", "the card rack of the scene's doll"), ("stand1", "candidate stand 1"),
        ("stand2", "candidate stand 2"), ("stand3", "candidate stand 3"), ("stands", "the candidate stands"), ("dice_cup", "the dice cup"),
        ("die", "the die"), ("rulebook", "the rulebook with the marquee"), ("pencil", "the pencil"), ("deal_cup", "the deal cup"),
        ("set_a", "world set A"), ("set_b", "world set B"), ("unseen", "the heap of unseen cards"), ("track", "a mini track"),
        ("notebook", "the notebook"), ("world_rail", "the world rail"), ("piano", "the toy piano"), ("arm", "the arm"),
        ("level", "the level bar"), ("ghost", "the Vienna ghost"), ("result_ruler", "the result ruler"), ("deck_stand", "the deck stand"),
        ("double_clock", "the double clock"), ("tree", "the wire tree"), ("opponent_hand", "the other hand"),
        ("fusion_rail", "the world rail of the fusion stage"), ("quiet_track", "the quiet track"), ("noisy_track", "the noisy track"),
        ("quiet_stands", "the stands at the quiet gate"), ("noisy_stands", "the stands at the noisy gate"),
        ("quiet_flag", "the cream flag: St. Petersburg's pick"), ("noisy_flag", "the red flag: the noisy pick"), ("chutes", "the chutes"),
        ("diff_rail", "the difference rail"), ("example_sign", "the sign at the left end of the difference rail"),
        ("strip", "the scale strip"), ("stick", "the measuring stick"), ("bar", "the gold bar that joins twin horses"),
        ("pin", "the pin"), ("pie", "the pie disc"), ("ribbon", "the rank order ribbon"),
        ("gold_bar", "the gold bar of the mean difference"), ("coin", "the coin"),
        ("scale", "the scale"), ("weight_gain", "the cream weight: the gain"), ("weight_4", "the small red weight"),
        ("weight_6", "the large red weight"), ("pale_moscow", "the pale first Moscow"), ("tops", "the noise tops"),
        ("tray", "the tray of other sensible moves"), ("run_sign", "the run sign over a track"), ("rail_sign", "the sign under the world rail"),
        ("legend", "the legend of the difference rail"), ("verdict", "the verdict sign"), ("brass_strip", "the brass strip of B11"),
        ("hand", "Moscow's hand in B11"), ("trump_mark", "the trump mark"), ("result_board", "the result board of B12"),
        ("clocks", "the two clocks of B12"),
        ("replay_table", "the replay table of B12a"), ("tape", "the tape reel of B12a"), ("oracle", "the Oracle doll"),
        ("lantern", "the Oracle's lantern"), ("balcony", "the balcony of B12a"), ("small_moscow", "the tiny Moscow in the lantern"),
        ("played_flag", "the flag on the played move's stand"), ("converged", "the Converged chip on the lantern"),
        ("browser_frame", "the browser frame on the floor"), ("oracle_crate", "the module crate oracle.wasm"),
        ("server_doll", "the dark server doll of B12a"), ("moscow_clock", "Moscow's two-arc clock"),
        ("oracle_clock", "the Oracle's two-arc clock"), ("lever_on", "the place memory on of the lever"),
        ("lever_off", "the place memory off of the lever"),
        ("dropped_shelf", "the shelf of dropped variants"), ("bench", "the workbench"), ("transformer", "the transformer cabinet"),
        ("reader", "the reader doll"), ("teacher", "the teacher doll"), ("win_ruler", "the win gauge"), ("crate", "the crate"),
        ("token_rail", "the token rail"), ("token_sign", "the token sign"), ("threads", "the attention threads"),
        ("layer1", "layer 1 of the transformer"), ("shape_plate", "the shape plate on the transformer cabinet"),
        ("head1", "the plate of head 1 (cream threads)"), ("head2", "the plate of head 2 (red threads)"),
        ("feed_forward", "the plate at one feed-forward ring"), ("layer2", "layer 2 of the transformer"), ("answer_slot", "the answer slot"),
        ("shelf", "the shelf of B14"), ("grpo", "the GRPO toy"), ("torpex", "the torpex toy"), ("distilled", "the distilled toy"),
        ("novichok", "the novichok toy"), ("cordite_max", "the cordite_max toy"), ("belief_knobs", "the belief knobs"),
        ("matchbox", "the matchbox"), ("side_shelf", "the side shelf"), ("time_rail", "the time rail"), ("free_stool", "the free stool")):
    OBJECTS[_name] = _what
for _name, _what in (
        ("doll", "the function doll of the town (kit.doll(3), green)"), ("kong", "Kong, the gateway arch"), ("postgres", "Postgres, the drum"),
        ("realtime", "Realtime, the bell tower"), ("bells", "the three bells on one bar"), ("cron", "pg_cron, the clock post"),
        ("phoneA", "Player A's phone"), ("phoneB", "Player B's phone"), ("seed", "the gold kernel doll"), ("game_logs", "the paper stack"),
        ("bots table", "the bots' table of the town, with the three bot shells"), ("kernel crate", "the crate bots.wasm"),
        ("step rail", "the step rail of the town"), ("cpu meter", "the CPU meter on the function doll's back"),
        ("wind key", "the wind-up key on the function doll's back"), ("lease token", "the brass token of a game"),
        ("post horn", "the post horn of the clock post"), ("sand timer", "the sand timer beside the function doll"),
        ("row card", "the row card of the game drawer"), ("moscow", "the Moscow doll of the fusion stage (B07 to B12a)")):
    OBJECTS[_name] = _what
for _name, _what in (
        ("baton", "the paper baton of B16"), ("baton peg", "the peg of the paper baton"), ("paper lock", "the paper padlock of B16"),
        ("warm doll", "the small function doll with used dice (warm)"), ("fresh doll", "the clean small function doll (fresh)"),
        ("dead table", "the far table of four Miami shells in B16"), ("coin meter", "the coin meter beside the clock post"),
        ("server doll", "the blue server doll (kit.doll(13)) of B17 and B18"), ("two-arc clock", "the two-arc clock of B17 (M24)")):
    OBJECTS[_name] = _what
for _i in range(1, 9):
    OBJECTS[f"stud {_i}"] = f"stud {_i} of the step rail: step {_i}"
for _i in range(1, 13):
    OBJECTS[f"world {_i}"] = f"world {_i} of a world rail"
for _i in range(1, 5):
    OBJECTS[f"bar{_i}"] = f"the result bar of stand {_i} in B12a"
    OBJECTS[f"chip{_i}"] = f"the class chip of stand {_i} in B12a"
for _i in range(1, 4):
    OBJECTS[f"helper{_i}"] = f"worker {_i} in the browser frame"
for _i in range(1, 4):
    OBJECTS[f"quiet_plate{_i}"] = f"the place plate at the end of quiet lane {_i}"
    OBJECTS[f"noisy_plate{_i}"] = f"the place plate at the end of noisy lane {_i}"
for _i in range(2, 9):
    OBJECTS[f"wire {_i}"] = f"the wire of {_i} seats on the result board"
for _i in range(1, 6):
    OBJECTS[f"drop{_i}"] = f"dropped variant {_i}"
for _i in range(9):
    OBJECTS[f"post {_i}"] = f"the stop post {_i} of the time rail"
    OBJECTS[f"sign {_i}"] = f"the first sign of stop {_i}"
    OBJECTS[f"sign {_i}b"] = f"the second sign of stop {_i}"
    OBJECTS[f"sign {_i}c"] = f"the third sign of stop {_i}"

_REF = re.compile(r"\{(BF[\w.]+)(:n)?\}")


def say(src):
    """The text as printed: each {BF..} is replaced by its fact."""
    def one(m):
        f = facts.F[m.group(1)]
        return f.num if m.group(2) else f.text
    return _REF.sub(one, src)


def wrap(text, width=LINE):
    """One line, or two lines that are as even as they can be; more when two are not enough."""
    if len(text) <= width:
        return text
    words = text.split(" ")
    cuts = [(" ".join(words[:i]), " ".join(words[i:])) for i in range(1, len(words))]
    fit = [c for c in cuts if max(map(len, c)) <= width]
    if fit:
        return "\n".join(min(fit, key=lambda c: max(map(len, c))))
    i = max([i for i in range(1, len(words)) if len(" ".join(words[:i])) <= width] or [1])
    return " ".join(words[:i]) + "\n" + wrap(" ".join(words[i:]), width)


def city(i):
    """The fact reference of the city name of doll i."""
    return "{BF01.%s}" % facts.DOLLS[i].key


class Scene:
    def __init__(self, sid, title, length, start, end, act, doll, air):
        self.id, self.title, self.len, self.start, self.end, self.act = sid, title, length, start, end, act
        self.doll, self.air = doll, air          # doll: index into facts.DOLLS, or None; air: a key of world.AIRS
        self.t0 = 0.0
        self.rows, self.keys, self.texts, self.plates, self.marks = {}, [], [], [], {}
        self.see, self.sounds, self.era, self.leads, self.tables, self.cuts, self.decor, self._caps = [], [], [], [], {}, [], [], []
        # The long cut's fields, empty here, so that film.py, hud.py and the gates keep working.
        self.plate_min = 2.0     # the shortest time that a plate shows before the next plate on its object
        self.k, self.hops, self.demo, self.card, self.hero, self.studs, self.rail = None, [], [], None, None, {}, None

    frames = property(lambda self: round(self.len * FPS))

    def zone(self, name, t=None):
        """The texts of one zone, or those on screen at t."""
        return [x for x in self.texts if x.zone == name and (t is None or x.t0 <= t < x.t1)]

    # -- the writers, used below only --

    def row(self, name, t0, t1):
        self.rows[name] = (t0, t1)

    def key(self, t, pose):
        self.keys.append(Key(t, *pose))

    def cut(self, t, before, after):
        """A hard cut at t: the last frame before t holds `before`, frame t shows `after`. The scene's CUTS list gets t."""
        self.key(round(t - 1 / FPS, 5), before)
        self.key(t, after)
        self.cuts.append(t)

    def cap(self, t0, src, t1=None):
        self._caps.append((t0, t1, src))

    def text(self, zone, t0, t1, src, label=None, roll=None, colour="gold"):
        self.texts.append(Text(zone, t0, t1, say(src), say(label) if label else None, roll, colour, src + (label or "")))

    def num(self, slot, t0, t1, src, label=None, roll=1.2):
        """A large number. It counts up from 0 in `roll` seconds when the source is one fact and it prints as a plain number."""
        m = _REF.fullmatch(src)
        f = facts.F[m.group(1)] if m else None
        fmt = None
        if roll and f and isinstance(f.value, (int, float)):
            places = len(f.num.split(".")[1]) if "." in f.num else 0
            if f.num == facts.number(f.value, places):
                fmt = "{:,.%df}" % places
                if not m.group(2) and f.unit:
                    fmt += f.unit if f.unit == "%" else " " + f.unit
                if fmt.format(f.value) != say(src):
                    fmt = None
        self.text(f"NUM{slot}", t0, t1, src, label, (0, f.value, roll, fmt) if fmt else None, "gold" if slot == 1 else "era")

    def tag(self, t0, t1, i, src=None, colour=None):
        """The TAG zone: the city name of doll i in its lead colour (s.era holds the colour for the lettering pass)."""
        self.text("TAG", t0, t1, src or city(i), colour="era")
        self.era.append((t0, t1, colour or facts.DOLLS[i].colour))

    def plate(self, t, obj, src):
        self.plates.append(Plate(t, obj, say(src), src))

    def must(self, *pairs):
        self.see += [See(t, o) for t, o in pairs]

    def sound(self, t, name, n=1, gap=0.0):
        self.sounds.append(Sound(t, name, n, gap))

    def lead(self, i, t0, t1):
        self.leads.append(Lead(i, t0, t1))

    def title_then_tag(self):
        """The one rule for TITLE and TAG: they share the top left corner, so they never show at the same time.
        A TITLE that meets a TAG shows for TITLE_HOLD s; each TAG that starts before its end + TAG_GAP starts there (s.era moves with it)."""
        for i, x in enumerate(self.texts):
            if x.zone != "TITLE" or not any(c.t0 < x.t1 and x.t0 < c.t1 for c in self.zone("TAG")):
                continue
            end = round(min(x.t1, x.t0 + TITLE_HOLD), 3); self.texts[i] = x._replace(t1=end); start = round(end + TAG_GAP, 3)
            for j, c in enumerate(self.texts):
                if c.zone == "TAG" and c.t0 < start:
                    k = [(a, b) for a, b, _ in self.era].index((c.t0, c.t1))
                    self.texts[j] = c._replace(t0=start); self.era[k] = (start, *self.era[k][1:])

    def done(self):
        self.title_then_tag()
        starts = sorted(self._caps)
        for i, (t0, t1, src) in enumerate(starts):
            end = t1 or max((b for a, b in self.rows.values() if a <= t0 < b), default=self.len)
            if self.end[0] == "black":
                end = min(end, self.len - DIP)
            if i + 1 < len(starts):
                end = min(end, round(starts[i + 1][0] - GAP, 3))
            self.texts.append(Text("CAP", t0, end, wrap(say(src)), None, None, "cream", src))
        self.texts.sort(key=lambda x: (x.t0, x.zone))
        self.sounds.sort()
        self.keys.sort(key=lambda x: x.t)
        self.leads.sort(key=lambda x: x.t0)


SCENES = []


def new(sid, title, length, start, end, act, doll=None, air="amber"):
    if SCENES:
        SCENES[-1].done()
    s = Scene(sid, title, length, start, end, act, doll, air)
    SCENES.append(s)
    return s


BLACK = ("black",)


def handover(i):
    return ("handover", i)


def rest(name):
    return ("rest", name)


# ==== act I: the ladder ================================================================================

s = new("B01", "The road to Moscow", 34, BLACK, BLACK, 1)
s.row("open", 0.0, 1.5)
s.row("hop", 1.5, 6.0)
s.row("ride", 6.0, 16.0)
s.row("strength", 16.0, 26.0)
s.row("pairs", 26.0, 34.0)
s.key(0.0, (0, 22, 11.5, (0, 0.2, 0.7), 30))
s.key(1.5, (0, 22, 11.5, (0, 0.2, 0.7), 30))
s.key(6.0, (0, 22, 10.6, (0, 0.2, 0.7), 30))
s.cut(6.3, (0, 22, 10.6, (0, 0.2, 0.7), 30), (-28, 18, 6.0, "random", 34))
s.key(6.6, (-28, 18, 6.0, "random", 34))
s.key(15.4, (24, 18, 6.0, "fusion", 34))
s.cut(16.0, (24, 18, 6.0, "fusion", 34), (-22, 26, 5.2, (-4.2, -1.3, 0.5), 36))
s.cut(26.0, (-22, 26, 5.2, (-4.2, -1.3, 0.5), 36), (20, 24, 5.0, (4.7, -1.4, 0.4), 36))
s.key(34.0, (20, 24, 5.0, (4.7, -1.4, 0.4), 36))
s.marks = {"fan_opens": 0.0, "mother_opens": 1.5, "first_hop": 2.2, "hop_gap": 0.45, "hop_air": 0.9, "mother_closes": 5.65,
           "ride_first": 6.6, "ride_gap": 1.2, "seoul_seat": 18.0, "vienna_seat": 20.2, "warsaw_seat": 22.4, "rewind": 27.4, "tiles": 29.0,
           "tile_gap": 0.2}
s.tables["tiles"] = B01_TILES
s.text("CENTRE", 0.6, 6.0, "Durak: a card game for {BF05.lo:n} to {BF05.hi}.")
s.text("CENTRE2", 2.2, 6.0, "On foolish.cards you can play against eight bots.")
s.text("TITLE", 6.2, 33.6, s.title)
s.cap(6.4, "Each bot has a city. The post gives the distance to Moscow.")
for _i, _d in enumerate(facts.DOLLS):
    _t = 6.6 + 1.2 * _i
    s.plate(_t, f"post {_d.key}", "{BF02.%s}" % _d.key)
    s.plate(_t, _d.key, city(_i))
    # A song plate reads at about 15 characters a second, and shows at least 2.0 s (film manager 3); it never crosses
    # the cut at 16.0 s, so Moscow's plate (1.0 s) has the short name.
    s.plate_min = 1.0
    _song = "{BF04.fusion_short}" if _d.key == "fusion" else "{BF04.%s}" % _d.key
    s.plate(_t, f"song {_d.key}", _song)
    s.plate(min(16.0, round(_t + max(2.0, len(say(_song)) / 15), 1)), f"song {_d.key}", "")
    s.lead(_i, _t, _t + 1.2)
s.lead(7, 0.0, 6.6)
s.lead(7, 16.2, 34.0)
s.cap(16.2, "Strength is the mean place over many games. Lower is better.")
s.num(1, 18.0, 26.0, "{BF06}", "an equal player, 4 seats")
s.text("NOTE", 18.0, 26.0, "Higher on the ruler: a lower mean place.", colour="cream")
# Rev 2 (Alex, Q1): the slider has a name plate and no number; the paired Moscow number (BF10) is the one number on the road.
s.plate(18.6, "slider", city(2))
s.plate(20.8, "slider", city(4))
s.plate(23.0, "slider", city(5))
s.cap(26.2, "The top two play the same deals in the same seat.")
s.num(2, 28.0, 33.6, "{BF10:n}", "places, Moscow against St. Petersburg, 4 seats")
s.text("NOTE", 28.0, 33.6, "{BF10.pairs}", colour="cream")
s.plate(28.6, "legend_gold", "better")
s.plate(28.6, "legend_cream", "the same")
s.plate(28.6, "legend_black", "worse")
s.must((3.5, "random"), (3.5, "fusion"), (9.0, "post handwritten"), (9.0, "handwritten"), (20.5, "ruler"), (20.5, "slider"),
       (30.0, "small octogen"), (30.0, "small fusion"), (30.0, "pair_rail"))
s.sound(2.2 + 0.9, "wood knock", 8, 0.45)
s.sound(18.0, "bead click")
s.sound(20.2, "bead click")
s.sound(22.4, "bead click")
s.sound(29.0, "tile click", 12, 0.2)

# ==== act II: five methods ===========================================================================

s = new("B02", "Dice and a rulebook", 24, BLACK, BLACK, 2, doll=0)
s.row("open", 0.0, 2.0)
s.row("list", 2.0, 6.0)
s.row("roll", 6.0, 11.0)
s.row("new_york", 11.0, 15.0)
s.row("rules", 15.0, 20.5)
s.row("line", 20.5, 24.0)
s.key(0.0, (0, 24, 6.6, (0, 0, 0.8), 34))
s.key(2.0, (0, 24, 6.6, (0, 0, 0.8), 34))
s.key(3.0, (-14, 24, 5.2, (-1.7, -0.5, 0.7), 36))
s.key(6.0, (-14, 24, 5.2, (-1.7, -0.5, 0.7), 36))
s.key(11.0, (-14, 24, 4.9, (-1.7, -0.5, 0.7), 36))
s.key(12.5, (14, 24, 5.2, (1.7, -0.5, 0.7), 36))
s.key(15.0, (14, 24, 5.2, (1.7, -0.5, 0.7), 36))
s.key(20.5, (14, 24, 4.9, (1.7, -0.5, 0.7), 36))
s.key(22.5, (0, 24, 6.6, (0, 0, 0.8), 34))
s.key(24.0, (0, 24, 6.6, (0, 0, 0.8), 34))
s.tables.update(hand=B02_HAND, attack=B02_ATTACK, trump=B02_TRUMP, die=B02_DIE, legal=B02_LEGAL)
s.marks = {"rack_faces": 2.0, "stands_rise": 2.3, "cup_tips": 6.4, "die_stops": 7.4, "king_flies": 8.2, "rewind": 11.0,
           "hand_to_new_york": 11.6, "rule1": 15.6, "rule2": 17.6, "seven_flies": 19.4, "gold_line": 21.0}
s.tag(0.6, 11.0, 0)
s.tag(11.0, 23.6, 1)
s.text("TITLE", 0.6, 3.0, s.title)
s.plate(0.4, "song random", "{BF04.random}")
s.plate(0.4, "song handwritten", "{BF04.handwritten}")
s.plate(2.4, "song random", "")
s.plate(2.4, "song handwritten", "")
s.cap(2.2, "Miami lists the legal moves and rolls a die.")
s.plate(2.8, "stands", "legal moves")
s.plate(2.8, "stand3", "take the cards")
s.cap(6.6, "It plays the move that the die names. Here: a king of trumps on a six.")
s.plate(7.4, "die", "2 of 3")
s.cap(11.2, "New York gets this hand. It follows rules a person wrote.")
s.plate(11.6, "rulebook", "handwritten rules")
s.cap(15.2, "Rule 1: cover when you can. Rule 2: cover with the cheapest card; a trump costs most.")
s.plate(15.6, "pencil", "rule 1")
s.plate(17.6, "pencil", "rule 2")
s.cap(20.6, "Each stronger bot is measured against New York.")
s.must((4.5, "stands"), (4.5, "rack"), (8.5, "die"), (8.5, "game_table"), (18.0, "rulebook"), (18.0, "stand1"))
s.sound(2.3, "wood tick", 3, 0.2)
s.sound(6.4, "dice cup")
s.sound(8.4, "card slap")
s.sound(13.0, "pencil tick")
s.sound(15.6, "pencil tick", 2, 2.0)
s.sound(19.4, "card slap")
s.lead(0, 0.0, 11.0)
s.lead(1, 11.0, 24.0)

s = new("B03", "Many worlds", 30, BLACK, BLACK, 2, doll=2)
s.row("open", 0.0, 3.5)
s.row("one_world", 3.5, 7.0)
s.row("many", 7.0, 14.0)
s.row("six_seats", 14.0, 19.0)
s.row("luck", 19.0, 24.0)
s.row("madrid", 24.0, 30.0)
s.key(0.0, (0, 26, 6.4, (0, -0.4, 0.7), 34))
s.key(3.5, (0, 26, 6.4, (0, -0.4, 0.7), 34))
s.key(4.5, (-8, 28, 4.6, (-0.9, 0.3, 0.8), 38))
s.key(7.0, (-8, 28, 4.6, (-0.9, 0.3, 0.8), 38))
s.key(8.0, (0, 30, 6.6, (0, -0.2, 0.6), 32))
s.key(14.0, (0, 30, 6.6, (0, -0.2, 0.6), 32))
s.key(15.5, (0, 34, 8.4, (0, 0, 0.5), 30))
s.key(24.0, (0, 34, 8.4, (0, 0, 0.5), 30))
s.key(25.0, (16, 26, 7.4, (1.2, 0.4, 0.8), 34))
s.key(30.0, (16, 26, 7.4, (1.2, 0.4, 0.8), 34))
s.marks = {"first_deal": 3.8, "first_marble": 4.2, "set_a": 7.2, "set_b": 10.0, "pick_flies": 12.6, "six_seats": 14.0,
           "sets_shrink": 16.0, "eight_seats": 19.0, "run1": 19.4, "run2": 21.6, "madrid_light": 24.0}
s.tables.update(rng=("B03.setA", "B03.setB"))
s.tag(0.6, 24.0, 2)
s.tag(24.0, 29.6, 3)
s.text("DATE", 1.0, 24.0, "{BF22}", colour="cream")
s.text("TITLE", 0.6, 29.6, s.title)
s.cap(0.6, "Seoul cannot see the other hands.")
s.cap(3.6, "It deals one possible world and plays it to the end.")
s.plate(4.2, "world 1", "a world")
s.plate(6.2, "world 1", "a play-out")
s.cap(7.2, "For each move it plays many worlds and takes the best mean place.")
s.num(1, 9.5, 14.0, "{BF23}", "mean place at 2 seats (equal play: {BF23.equal})")
s.cap(14.2, "With six seats, {BF27} are unseen.")
s.plate(14.6, "unseen", "{BF27} unseen")
s.cap(17.0, "Each move got {BF26.lo:n} or {BF26.hi} of its own.", 19.5)
s.cap(19.8, "With so few worlds, luck picked the move.")
s.plate(19.4, "run_sign", "run 1")
s.plate(21.6, "run_sign", "run 2")
s.num(1, 19.6, 24.0, "{BF24}", "at 6 seats (equal play: {BF24.equal})")
s.num(2, 21.4, 24.0, "{BF25}", "at 8 seats (equal play: {BF25.equal})")
s.cap(24.2, "Madrid plays the worlds out with another rule. It stalled the same way.")
s.must((5.5, "world 1"), (12.0, "set_a"), (12.0, "set_b"), (22.0, "ruler"), (22.0, "slider"), (27.0, "firecracker"))
s.sound(4.2, "marble roll")
s.sound(5.2, "cup knock")
s.sound(7.4, "marble roll", 8, 0.15)
s.sound(12.6, "soft bell")
s.sound(14.0, "low hum")
s.sound(19.4, "marble roll", 2, 2.2)
s.sound(21.0, "low note", 2, 1.0)
s.sound(25.0, "fan snap")
s.sound(25.4, "paper pop", 4, 0.25)
s.lead(2, 0.0, 24.0)
s.lead(3, 24.0, 30.0)

s = new("B04", "The notebook", 30, BLACK, handover(4), 2, doll=4)
s.row("round", 0.0, 4.0)
s.row("pins", 4.0, 9.0)
s.row("stamp", 9.0, 15.0)
s.row("rail", 15.0, 24.0)
s.row("result", 24.0, 30.0)
s.key(0.0, (-10, 28, 7.2, (-1.0, -0.6, 0.8), 34))       # 6.2 away cut Vienna's head
s.key(4.0, (-10, 28, 7.2, (-1.0, -0.6, 0.8), 34))
s.key(5.0, (10, 18, 2.4, (-1.6, -0.3, 0.8), 40))        # the notebook close: at 4.2 away the pins do not read
s.key(9.0, (10, 18, 2.4, (-1.6, -0.3, 0.8), 40))
s.key(10.5, (-4, 30, 3.4, (0.85, 0.55, 0.85), 34))      # worlds 1 to 4 close: the grey rim of world 4 reads
s.key(15.0, (-4, 30, 3.4, (0.85, 0.55, 0.85), 34))
s.key(16.0, (0, 40, 4.2, (1.85, 0.35, 0.75), 32))
s.key(24.0, (0, 40, 4.2, (1.85, 0.35, 0.75), 32))
s.key(25.0, (14, 24, 5.4, (2.8, -0.7, 0.8), 34))
s.key(28.0, (14, 24, 5.4, (2.8, -0.7, 0.8), 34))
s.key(29.4, HANDOVER)
s.key(30.0, HANDOVER)
s.marks = {"seat3_takes": 1.2, "pins": 4.5, "pin_gap": 0.5, "seat2_takes": 9.4, "stamp": 9.8, "four_deals": 10.6, "all_deal": 15.2,
           "pass1": 15.5, "pass2": 18.3, "pass3": 21.1, "card_glides": 24.0, "sliders": 24.4, "handover": 28.0}
s.tables.update(rng="B04.world.N", grey_world=4)
s.tag(0.6, 29.4, 4)
s.text("DATE", 1.0, 24.0, "{BF28}", colour="cream")
s.text("TITLE", 0.6, 29.4, s.title)
s.cap(0.6, "Vienna writes down what each seat showed.")
s.cap(4.4, "A seat that picks up cards holds them. They are pinned.")
s.plate(5.0, "notebook", "card memory")
s.cap(9.0, "A seat that could not cover has nothing that beats it.")
s.cap(12.6, "Vienna trusts it in {BF29.n:n} of each {BF29.of:n} worlds. A player can bluff.", 16.1)
s.plate(13.0, "world 4", "world 4: the rule is off")
s.cap(16.4, "Each move now plays the same worlds.")
s.plate(16.2, "world_rail", "the same {BF79.rail}")
s.cap(19.6, "The luck of the deal cancels. What is left is the move.")
s.num(1, 24.4, 29.4, "{BF31}", "mean place at 6 seats (equal play: {BF24.equal})")
s.text("NOTE", 24.4, 29.4, city(2) + " had {BF24}", colour="cream")
s.cap(25.6, "Vienna beats New York at each table size.", 29.4)
s.must((6.5, "notebook"), (13.0, "world 4"), (20.0, "world_rail"), (20.0, "track"), (27.0, "ruler"))
s.sound(2.4, "baton tap", 2, 0.4)
s.sound(4.2, "pen scratch")
s.sound(4.5, "pin click", 3, 0.5)
s.sound(9.8, "stamp")
s.sound(10.6, "card deal", 4, 0.3)
s.sound(15.5, "rail click", 3, 2.8)
s.sound(25.0, "clear bell")
s.lead(4, 0.0, 30.0)

s = new("B05", "The cheap card", 28, handover(4), handover(5), 2, doll=5)
s.row("arrive", 0.0, 2.0)
s.row("tie", 2.0, 8.0)
s.row("drop", 8.0, 14.0)
s.row("fix", 14.0, 21.0)
s.row("result", 21.0, 28.0)
s.key(0.0, HANDOVER)
s.key(2.0, (0, 28, 5.6, (0.3, -0.5, 0.7), 36))
s.key(8.0, (0, 28, 5.6, (0.3, -0.5, 0.7), 36))
s.key(9.0, (-8, 26, 5.6, (-0.4, -0.6, 0.7), 36))
s.key(14.0, (-8, 26, 5.6, (-0.4, -0.6, 0.7), 36))
s.key(21.0, (-8, 26, 5.3, (-0.4, -0.6, 0.7), 36))
s.key(22.0, (12, 26, 6.4, (2.4, -0.8, 0.7), 34))
s.key(26.0, (12, 26, 6.4, (2.4, -0.8, 0.7), 34))
s.key(27.6, HANDOVER)
s.key(28.0, HANDOVER)
s.marks = {"stands_rise": 2.4, "marbles": 2.6, "level": 5.6, "arm_pushes": 8.6, "queen_flies": 9.4, "pile_grows": 10.2,
           "rewind": 14.0, "arm_slides": 14.8, "arm_pushes_queen": 16.4, "eight_flies": 17.2, "run": 18.0, "slider": 21.4, "handover": 26.0}
s.tag(0.6, 27.6, 5)
s.text("DATE", 1.0, 21.0, "{BF33.date}", colour="cream")
s.text("TITLE", 0.6, 27.6, s.title)
s.cap(2.2, "Places are small whole numbers. Two moves tie often.")
s.plate(3.0, "stand1", "8 of clubs: cheap")
s.plate(3.0, "stand2", "queen of spades: a trump")
s.plate(5.8, "level", "a tie")
s.cap(8.2, "The old rule dropped the first of the tied moves: the cheap one.")
s.plate(8.4, "arm", "drops the first")
s.cap(12.3, "So the bot spent a trump where the 8 of clubs was enough.", 15.7)
s.cap(16.0, "The fix: at a tie, drop the last move.")
s.plate(15.0, "arm", "drops the last")
s.cap(18.8, "One changed line. The cheap card stays.", 21.4)
s.num(1, 21.4, 27.4, "{BF35.before:n}", "mean place before, 4 seats")
s.num(2, 23.0, 27.4, "{BF35.after:n}", "after")
s.cap(24.0, "It helped at each table size. It was the largest gain of this bot.")
s.must((6.0, "level"), (6.0, "stand1"), (6.0, "stand2"), (10.5, "game_table"), (18.5, "arm"), (24.0, "result_ruler"))
s.sound(2.6, "marble roll", 8, 0.2)
s.sound(8.6, "dry knock")
s.sound(9.2, "sour note")
s.sound(9.6, "card slap")
s.sound(14.8, "ratchet")
s.sound(17.2, "clean note")
s.sound(21.6, "bead slide")
s.sound(22.4, "bell")
s.lead(5, 0.0, 28.0)

s = new("B06", "The exact end", 22, handover(5), handover(6), 2, doll=6)
s.row("arrive", 0.0, 3.5)
s.row("reveal", 3.5, 7.0)
s.row("solve", 7.0, 15.0)
s.row("play", 15.0, 22.0)
s.key(0.0, HANDOVER)
s.key(1.5, (0, 28, 6.0, (0, -1.0, 0.7), 34))
s.key(3.5, (0, 28, 6.0, (0, -1.0, 0.7), 34))
s.key(7.0, (0, 28, 5.6, (0, -1.0, 0.7), 34))
s.key(8.0, (10, 30, 6.6, (0.3, -1.0, 1.2), 32))
s.key(15.0, (20, 30, 6.6, (0.3, -1.0, 1.2), 32))
s.key(16.0, (0, 26, 6.4, (-0.4, -0.6, 0.8), 34))
s.key(20.6, (0, 26, 6.4, (-0.4, -0.6, 0.8), 34))
s.key(22.0, HANDOVER)
s.marks = {"dolls_leave": 0.6, "notebook_opens": 3.6, "cards_fly": 4.0, "card_gap": 0.2, "salute": 7.0, "clock": 7.2,
           "level1": 7.5, "level2": 9.0, "level3": 10.5, "level4": 12.0, "gold_path": 14.0, "card_plays": 15.4, "tree_folds": 16.0,
           "handover": 20.6}
s.decor = ["double_clock counter"]       # the digit wheels are a picture of work; the caption and NUM2 give the real budget
s.tag(0.6, 21.6, 6)
s.text("DATE", 1.0, 15.0, "{BF41}", colour="cream")
s.text("TITLE", 0.6, 21.6, s.title)
s.plate(1.0, "deck_stand", "empty deck")
s.cap(0.6, "Two players left, and the deck is empty.")
s.cap(3.6, "Now each unseen card is in the other hand.")
s.plate(4.0, "opponent_hand", "the other hand")
s.cap(7.2, "It tries each move and each reply, to the end.")
s.plate(7.6, "double_clock", "the exact solver")
s.num(1, 9.0, 15.0, "{BF37:n}", "cards or fewer")
s.num(2, 10.6, 15.0, "{BF38.a:n}", "positions it may search")
s.plate(16.6, "double_clock", "searched to the end")
s.cap(15.2, "A proven win is taken. A proven loss is avoided.")
s.cap(18.4, "It changes few games, and it never plays worse than before.")
s.text("NOTE", 18.4, 21.6, "better in {BF39.lo} to {BF39.hi} of deals; about {BF40} the time at 2 seats", colour="cream")
s.must((5.5, "opponent_hand"), (12.5, "tree"), (17.0, "double_clock"), (17.0, "game_table"))
s.sound(4.0, "soft click", 5, 0.2)
s.sound(7.2, "clock tick")
s.sound(7.5, "wire pluck", 4, 1.5)
s.sound(15.4, "soft click")
s.sound(16.0, "chime")
s.lead(6, 0.0, 22.0)

# ==== act III: fusion (B07 to B11 share one stage) ===================================================

s = new("B07", "One set of worlds, two races", 30, handover(6), rest("FW"), 3, doll=7, air="red-gold")
s.row("arrive", 0.0, 3.0)
s.row("open", 3.0, 6.5)
s.row("deal", 6.5, 13.0)
s.row("quiet", 13.0, 22.0)
s.row("same", 22.0, 30.0)
s.key(0.0, HANDOVER)
s.key(1.5, (-16, 24, 5.0, "fusion", 36))
s.key(6.5, (-16, 24, 5.0, "fusion", 36))
s.key(8.0, FW)
s.key(13.0, FW)
s.key(14.0, FQ)
s.key(22.0, FQ)
s.key(23.5, FW)
s.key(25.5, (4, 30, 3.2, "world 5", 40))
s.key(27.5, (4, 30, 3.2, "world 5", 40))
s.key(29.0, FW)
s.key(30.0, FW)
s.marks = {"moscow_opens": 3.2, "small_hops": 3.9, "moscow_closes": 5.4, "stands_rise": 7.0, "deal": 10.0, "deal_gap": 0.12,
           "race": 14.0, "race_dt": 0.5, "flag": 20.2, "glint": 22.4, "noisy_light": 22.0}
s.tables["quiet"] = TABLE_B07
s.tag(0.0, 30.0, 7)
s.text("TITLE", 0.6, 29.6, "Fusion")
s.cap(0.6, "Moscow is the bot named fusion.", 3.1)
s.cap(3.4, "Inside it is St. Petersburg, plus a second opinion.")
s.plate(4.4, "small octogen", city(6))
s.cap(6.9, "A decision: three candidate moves.")
s.plate(7.4, "quiet_stands", "candidates")
s.cap(9.8, "The bot deals possible worlds, as Vienna does.")
s.plate(10.0, "fusion_rail", "the worlds")
s.plate(10.4, "rail_sign", "shown: {BF79.shown:n} of {BF75.worlds}")
s.cap(13.2, "The quiet race: in a play-out, each seat follows one fixed rule.")
s.plate(13.6, "quiet_track", "quiet race")
for _i in range(3):
    s.plate(20.0, f"quiet_plate{_i + 1}", "{BF79.B07.%d:n}" % (_i + 1))
s.text("NOTE", 20.0, 29.6, "an example: the mean place of each move; lower is better", colour="cream")
s.cap(18.0, "Its winner is St. Petersburg's pick.")
s.plate(20.2, "quiet_flag", "St. Petersburg's pick")
s.cap(22.2, "The second race will use the same worlds, card for card.")
s.plate(22.4, "rail_sign", "one set of worlds")
s.must((4.5, "small octogen"), (4.5, "moscow"), (11.0, "fusion_rail"), (11.0, "quiet_track"), (11.0, "noisy_track"),
       (20.5, "quiet_flag"), (26.0, "world 5"))
s.sound(3.2, "wood pop")
s.sound(4.8, "knock")
s.sound(7.0, "wood tick", 3, 0.3)
s.sound(10.0, "card deal", 12, 0.12)
s.sound(14.0, "marble roll", 12, 0.5)
s.sound(20.2, "knock")
s.sound(22.4, "glass tone")
s.lead(7, 0.0, 30.0)

s = new("B08", "Twins", 26, rest("FW"), rest("FW"), 3, doll=7, air="red-gold")
s.row("new", 0.0, 3.0)
s.row("race", 3.0, 10.0)
s.row("pie", 10.0, 16.0)
s.row("rank", 16.0, 26.0)
s.key(0.0, FW)
s.key(2.0, FQ)
s.key(3.0, FQ)
s.key(10.0, (-10, 32, 5.9, (-1.75, 0.3, 0.5), 34))
s.key(11.0, (-6, 30, 4.8, (-0.9, -0.2, 0.5), 36))
s.key(16.0, (-6, 30, 4.8, (-0.9, -0.2, 0.5), 36))
s.key(17.0, (-12, 28, 4.6, (-3.0, 0.1, 0.5), 36))
s.key(24.5, (-12, 28, 4.6, (-3.0, 0.1, 0.5), 36))
s.key(26.0, FW)
s.marks = {"stands": 0.3, "deal": 1.0, "race": 3.5, "race_dt": 0.5, "join": 4.5, "pie": 10.4, "ribbon": 16.6, "flag": 17.4}
s.tables.update(quiet=TABLE_B08, rng="B08.world.N")
s.tag(0.0, 26.0, 7)
s.text("TITLE", 0.6, 25.6, s.title)
s.cap(0.6, "A new decision. Two moves are close relatives.", 3.7)
s.plate(0.8, "stand1", "two jacks")
s.plate(0.8, "stand2", "one jack")
s.cap(4.0, "They play out the same way in each world.")
s.plate(4.8, "bar", "twins")
s.cap(10.2, "With quiet play-outs, this happens in a third to a half of all decisions.")
s.num(1, 11.4, 16.0, "{BF54.lo} to {BF54.hi}", "of decisions: the top two tie in each world")
for _i in range(3):
    s.plate(9.6, f"quiet_plate{_i + 1}", "{BF79.B08.%d:n}" % (_i + 1))
s.cap(16.2, "At a tie, St. Petersburg takes the move that it ranked first.")
s.plate(16.6, "ribbon", "rank order")
s.plate(17.4, "quiet_flag", "St. Petersburg's pick")
s.cap(20.2, "Its order: get rid of the most cards, and spend the cheapest.")
s.num(2, 22.0, 25.6, "{BF56:n}", "places: what that order is worth")
s.must((7.0, "bar"), (13.0, "pie"), (19.0, "ribbon"), (19.0, "quiet_flag"))
s.sound(0.4, "card riffle")
s.sound(3.5, "marble pair", 12, 0.5)
s.sound(10.4, "held note")
s.sound(17.4, "knock")
s.lead(7, 0.0, 26.0)

s = new("B09", "The coin flip", 26, rest("FW"), rest("FW"), 3, doll=7, air="red-gold")
s.row("noise", 0.0, 8.0)
s.row("coin", 8.0, 15.0)
s.row("scale", 15.0, 26.0)
s.key(0.0, FW)
s.key(1.7, (16, 30, 2.6, "world 7", 42))
s.key(7.8, (16, 30, 2.6, "world 7", 42))
s.key(8.9, FN)
s.key(15.0, FN)
s.key(16.0, (0, 30, 4.2, (0.3, -1.45, 0.6), 36))
s.key(24.5, (0, 30, 4.2, (0.3, -1.45, 0.6), 36))
s.key(26.0, FW)
s.marks = {"turns": 0.8, "turn_gap": 1.8, "red_turn": 4.4, "run1": 8.6, "run_dt": 0.22, "bar_breaks": 9.04, "reset": 11.4, "run2": 11.8,
           "coin": 13.4, "weight_gain": 16.0, "weight_4": 18.0, "weight_6": 20.0, "sink": 25.4}
s.tables.update(run1=TABLE_B09A, run2=TABLE_B09B)
s.tag(0.0, 26.0, 7)
s.text("TITLE", 0.6, 25.6, s.title)
s.cap(0.6, "Noise: in {BF52} of its turns, a seat plays another sensible move.")
s.plate(1.6, "tops", "the noise")
s.plate(4.4, "tray", "other sensible moves")
s.cap(4.7, "So the search stops trusting one fixed opponent.")
s.cap(8.2, "The noise also breaks the ties. Then luck picks between twins.")
s.plate(8.6, "run_sign", "run 1")
s.plate(11.8, "run_sign", "run 2")
s.num(1, 10.0, 15.0, "{BF57.before} to {BF57.after}", "tied decisions at 6 seats, with a trace of noise")
s.plate(13.4, "coin", "a coin flip")
s.cap(15.2, "The first fusion ran one race, with noise.")
s.plate(15.6, "pale_moscow", "the first fusion")
s.plate(16.0, "weight_gain", "the gain")
s.num(1, 16.4, 25.6, "{BF59:n}", "places: the gain of the noise")
s.plate(18.0, "weight_4", "4 seats")
s.num(2, 18.2, 19.9, "{BF58.four:n}", "places lost to broken ties, at 4 seats")
s.plate(20.0, "weight_6", "6 seats")
s.num(2, 20.2, 25.6, "{BF58.six:n}", "places lost at 6 seats")
s.cap(21.6, "At six seats it played worse than St. Petersburg.")
s.must((3.0, "tops"), (3.0, "tray"), (10.5, "noisy_track"), (14.0, "coin"), (20.8, "scale"))
s.sound(0.8, "top spin", 4, 1.8)
s.sound(9.04, "snap")
s.sound(14.0, "coin ring")
s.sound(16.0, "weight", 3, 2.0)
s.sound(20.4, "low tone")
s.lead(7, 0.0, 26.0)

s = new("B10", "The pin and the measuring stick", 42, rest("FW"), rest("FF"), 3, doll=7, air="red-gold")
s.row("quiet", 0.0, 4.0)
s.row("pin", 4.0, 7.0)
s.row("noisy", 7.0, 15.0)
s.row("tiles", 15.0, 25.0)
s.row("verdict", 25.0, 33.0)
s.row("case_b", 33.0, 38.0)
s.row("case_c", 38.0, 42.0)
s.key(0.0, FW)
s.key(0.3, FW)                  # a hold at the border from B09 (G2)
s.key(0.8, FQ)
s.key(4.0, FQ)
s.key(5.0, (-4, 30, 5.0, (-1.6, 0.2, 0.5), 36))
s.key(7.0, (-4, 30, 5.0, (-1.6, 0.2, 0.5), 36))
s.key(7.6, FN)
s.key(15.0, FN)
s.key(16.0, FF)
s.key(25.0, FF)
s.key(33.0, (0, 30, 5.3, (0, -1.6, 0.25), 36))
s.key(38.0, (0, 30, 5.3, (0, -1.6, 0.25), 36))
s.key(42.0, FF)
s.marks = {"quiet_race": 0.8, "quiet_dt": 0.22, "flag": 3.4, "pins": 4.4, "noisy_race": 7.6, "noisy_dt": 0.5, "cull": 9.8,
           "red_flag": 13.8, "rail_rises": 15.0, "tiles": 16.6, "tile_gap": 0.6, "merge": 25.4, "stick_flies": 27.6, "kept_a": 30.5,
           "tiles_b": 33.2, "tile_gap_b": 0.1, "pins_lift": 35.6, "tiles_c": 38.2}
s.tables.update(quiet=TABLE_B10Q, noisy=TABLE_B10A, tiles_a=facts.EXAMPLES["BF76"], tiles_b=facts.EXAMPLES["BF77"],
                tiles_c=facts.EXAMPLES["BF78"], rng="B10.world.N")
s.tag(0.0, 42.0, 7)
s.text("TITLE", 0.6, 41.6, s.title)
s.cap(0.6, "Step 1. The quiet race gives St. Petersburg's pick.")
s.plate(0.4, "stand1", "the 9 of clubs")
s.plate(0.4, "stand2", "the 9 of clubs and the 9 of hearts")
s.plate(0.4, "stand3", "the jack of spades: a trump")
s.plate(3.4, "quiet_flag", "St. Petersburg's pick")
s.cap(4.2, "Step 2. That pick gets a pin.")
s.plate(4.6, "pin", "the pin")
s.cap(7.2, "Step 3. The noisy race, on the same worlds.")
s.cap(10.2, "A race drops weak moves early. The pinned move stays to the end.")
s.plate(10.0, "pin", "stays in each world")
s.plate(13.8, "noisy_flag", "the noisy pick")
s.cap(15.2, "Step 4. In each world: how much better the noisy pick placed.")
s.plate(15.4, "example_sign", "an example with {BF79.shown}")
s.plate(15.8, "diff_rail", "the difference, world by world")
s.plate(16.0, "legend_gold", "better")
s.plate(16.0, "legend_cream", "the same")
s.plate(16.0, "legend_black", "worse")
s.cap(25.0, "Step 5. The gold bar is the mean difference.")
s.cap(28.0, "The stick is two standard errors: how far luck alone can reach.")
s.num(1, 28.4, 33.0, "{BF76.mean:n}", "the lead, in places")
s.num(2, 29.4, 33.0, "{BF76.bar:n}", "the stick")
s.text("NOTE", 28.0, 33.0, "The stick is long when the worlds disagree.", colour="cream")
s.plate(30.6, "verdict", "{BF76.verdict}")
s.cap(33.2, "Another decision. The lead is longer than the stick.")
s.num(1, 33.6, 38.0, "{BF77.mean:n}", "the lead, in places")
s.num(2, 34.4, 38.0, "{BF77.bar:n}", "the stick")
s.plate(36.0, "verdict", "{BF77.verdict}: the noisy pick is played")
s.cap(38.0, "Twins: the difference is zero. St. Petersburg's rank order stays.")
s.plate(39.0, "verdict", "{BF78.verdict}")
s.must((5.5, "pin"), (5.5, "quiet_flag"), (10.5, "pin"), (21.0, "diff_rail"), (29.5, "gold_bar"), (29.5, "stick"),
       (35.5, "gold_bar"), (40.0, "diff_rail"))
s.sound(0.8, "gallop")
s.sound(4.4, "firm tap", 2, 0.3)
s.sound(7.6, "top spin")
s.sound(7.6, "marble roll", 12, 0.5)
s.sound(10.4, "knock")
s.sound(16.6, "tile click", 12, 0.6)
s.sound(25.4, "sliding rule")
s.sound(30.5, "knock")
s.sound(33.2, "tile click", 12, 0.1)
s.sound(35.6, "bright chord")
s.sound(39.0, "knock")
s.lead(7, 0.0, 42.0)

s = new("B11", "One real decision", 22, rest("FF"), BLACK, 3, doll=7, air="red-gold")
s.row("position", 0.0, 6.0)
s.row("races", 6.0, 12.0)
s.row("tiles", 12.0, 22.0)
s.key(0.0, FF)
s.key(1.5, (-14, 30, 6.0, (-3.4, -0.9, 0.5), 34))
s.key(6.0, (-14, 30, 6.0, (-3.4, -0.9, 0.5), 34))
s.key(7.0, FW)
s.key(12.0, FW)
s.key(13.0, FF)
s.key(22.0, FF)
s.marks = {"stage_slides": 0.0, "quiet_race": 6.6, "pin": 8.3, "noisy_race": 8.6, "race_dt": 0.12, "tiles": 12.0, "tile_gap": 0.03,
           "pins_lift": 16.0, "card_flies": 17.0, "next_moves": 17.6}
s.tables.update(quiet=game_b11.QUIET, noisy=game_b11.NOISY_PLACES, tiles=game_b11.TILES, hand=game_b11.HAND,
                candidates=game_b11.CANDIDATES)
s.tag(0.0, 21.6, 7)
s.text("TITLE", 0.6, 21.6, s.title)
s.cap(0.6, "A real game: 4 seats, seed {BF75.seed}, move {BF75.move}.")
s.plate(0.8, "brass_strip", "game seed {BF75.seed}")
s.plate(2.0, "hand", "Moscow's hand")
s.plate(2.4, "trump_mark", "trump: hearts")
s.cap(6.2, "St. Petersburg's pick: {BF75.pinned}.")
s.plate(7.0, "rail_sign", "{BF75.worlds}")
s.cap(9.2, "The noisy race prefers {BF75.noisy}.")
s.num(1, 13.4, 21.6, "{BF75.diff:n}", "places: the mean difference")
s.num(2, 14.6, 21.6, "{BF75.bar:n}", "two standard errors")
s.text("NOTE", 12.2, 18.0, "One plate for each world. Gold: the noisy pick placed better. Black: worse.", colour="cream")
s.cap(14.4, "The lead clears the stick. Moscow plays {BF75.noisy}.")
s.cap(18.3, "Each number here comes from the kernel, at this seed.")
s.must((3.0, "game_table"), (3.0, "hand"), (10.5, "quiet_flag"), (10.5, "noisy_flag"), (17.0, "diff_rail"), (17.0, "gold_bar"),
       (17.0, "stick"))
s.sound(0.4, "card riffle")
s.sound(6.6, "gallop")
s.sound(8.3, "firm tap")
s.sound(8.6, "gallop")
s.sound(12.0, "tile click", 40, 0.03)
s.sound(15.6, "bright chord")
s.sound(17.0, "card slap", 3, 0.6)
s.lead(7, 0.0, 22.0)

s = new("B12", "Measured, and live", 20, BLACK, BLACK, 3, doll=7, air="red-gold")
s.row("board", 0.0, 9.0)
s.row("cost", 9.0, 14.0)
s.row("live", 14.0, 20.0)
s.key(0.0, (8, 24, 6.2, (1.6, 0.3, 0.9), 34))
s.key(9.0, (8, 24, 5.9, (1.6, 0.3, 0.9), 34))
s.key(10.0, (-10, 24, 6.2, (-2.4, -0.3, 0.9), 34))
s.key(12.5, (6, 22, 5.0, (1.9, -1.1, 0.4), 36))
s.key(14.0, (6, 22, 5.0, (1.9, -1.1, 0.4), 36))
s.key(15.0, (-12, 22, 5.0, "fusion", 36))
s.key(20.0, (-12, 22, 5.0, "fusion", 36))
s.marks = {"beads": 0.8, "bead_gap": 0.8, "bead_fall": 0.6, "clocks": 9.4, "tape": 11.6, "tape_gap": 0.3, "post": 14.4, "stars": 14.6}
s.tag(0.6, 19.6, 7)
s.text("TITLE", 0.6, 19.6, "Measured")
s.cap(0.6, "Moscow against St. Petersburg, same deals, {BF65.pairs} for each table size.")
s.plate(0.4, "result_board", "below the line: Moscow is better")
s.text("NOTE", 1.0, 9.0, "mean place; the bracket is the {BF66.level} interval", colour="cream")
for _n in range(2, 9):
    s.plate(0.8 + 0.8 * (_n - 2) + 0.6, f"wire {_n}", "%d: {BF65.%d:n}" % (_n, _n))
s.cap(9.2, "Two races cost {BF69.lo:n} to {BF69.hi} the time. A move still takes milliseconds.")
s.num(1, 9.8, 14.0, "{BF70.fusion}", "a move at 4 seats (St. Petersburg: {BF70.octogen})")
s.plate(11.0, "dropped_shelf", "tried and dropped")
for _i, _w in enumerate(("own noise stream", "middle place for an unfinished game", "half the worlds", "more noise", "a tie band")):
    s.plate(11.6 + 0.3 * _i, f"drop{_i + 1}", _w)
s.plate(14.4, "post fusion", "{BF02.fusion}")
s.text("DATE", 14.0, 19.6, "{BF71}", colour="cream")
s.cap(14.0, "Moscow went live on {BF71}.")
s.cap(16.8, "{BF72.days} later the stick helped large tables too.")
s.must((6.0, "result_board"), (12.8, "dropped_shelf"), (17.0, "fusion"), (17.0, "post fusion"))
s.sound(1.4, "bead click", 7, 0.8)
s.sound(9.4, "clock sweep", 2, 0.0)
s.sound(11.6, "tape", 5, 0.3)
s.lead(7, 0.0, 20.0)

s = new("B12a", "The Oracle", 24, BLACK, BLACK, 3, doll=7, air="red-gold")
s.row("replay", 0.0, 5.0)
s.row("numbers", 5.0, 12.0)
s.row("inside", 12.0, 18.0)
s.row("clocks", 18.0, 24.0)
s.key(0.0, (-8, 18, 6.4, (0, 0.25, 1.75), 32))
s.key(5.0, (-8, 18, 6.4, (0, 0.25, 1.75), 32))
s.key(5.6, (0, 30, 4.4, (0, -0.5, 0.9), 38))
s.key(12.0, (0, 30, 4.4, (0, -0.5, 0.9), 38))
s.key(12.8, (0, 20, 1.5, (0, -0.06, 2.5), 40))
s.key(13.4, (0, 20, 1.5, (0, -0.06, 2.5), 40))
s.key(14.4, (-18, 30, 5.6, (-1.9, -0.9, 0.5), 34))
s.key(18.0, (-18, 30, 5.6, (-1.9, -0.9, 0.5), 34))
s.key(18.6, (4, 22, 6.6, (1.3, 0.1, 1.45), 30))
s.key(24.0, (4, 22, 6.6, (1.3, 0.1, 1.45), 30))
s.marks = {"tape": 0.0, "tape_gap": 0.25, "stop": 1.8, "waddle": 1.9, "swing": 3.2, "rise": 5.0, "bars": 5.3, "whisker1": 5.6,
           "whisker_gap": 0.8, "settle": 9.6, "door": 12.0, "crate_open": 14.6, "helpers": 15.0, "threads": 15.6, "moscow_plays": 18.4,
           "lever_off": 21.0, "regrow": 21.2, "lever_on": 22.6, "light_best": 23.0}
# The four rows of step 51 (BF233), in stand order; the played move is stand 3; the chips name the class of each row.
s.tables.update(rows=(("BF233.best", "Best"), ("BF233.b", "Good"), ("BF233.played", "Good"), ("BF233.og", "Inaccuracy")), played=3)
s.tag(0.6, 23.6, None, "the Oracle", "#FFE2A0")
s.text("DATE", 0.6, 12.0, "{BF230.date}", colour="cream")
s.text("DATE", 12.0, 23.6, "{BF231.date}", colour="cream")
s.text("TITLE", 0.6, 3.0, s.title)
s.cap(0.6, "The Oracle plays no seat. It studies one moment of a finished game.")
s.plate(0.4, "replay_table", "a replay")
s.plate(1.8, "tape", "paused")
s.cap(5.0, "Each move gets a number: its expected place. Lower is better.")
s.cap(8.9, "It samples worlds until each number is steady.")
s.num(1, 9.0, 12.0, "{BF232.worlds}", "worlds for each move", roll=0.6)
for _i, (_f, _c) in enumerate(s.tables["rows"]):
    s.plate(9.6, f"bar{_i + 1}", "{%s}" % _f)
    s.plate(9.6 + 0.15 * _i, f"chip{_i + 1}", _c)
s.plate(9.8, "played_flag", "played")
s.plate(9.8, "converged", "Converged")
s.cap(12.0, "Its brain is Moscow's: two races and the stick.")
s.plate(14.6, "browser_frame", "your browser")
for _i in range(1, 4):
    s.plate(15.0, f"helper{_i}", f"worker {_i}")
s.plate(14.6, "oracle_crate", "oracle.wasm")
s.plate(15.6, "server_doll", "the server: no work")
s.cap(15.1, "It runs in your browser, on several workers.")
s.cap(18.0, "A bot at a seat must answer in milliseconds.")
s.plate(18.4, "moscow_clock", "Moscow: {BF70.fusion}")
s.plate(19.0, "oracle_clock", "the Oracle: {BF236.s}")
s.cap(20.9, "The Oracle takes seconds and shows its work.")
s.plate(20.4, "lever_on", "memory on")
s.plate(20.4, "lever_off", "memory off")
s.text("NOTE", 21.4, 23.6, "memory off: what a player with no memory of the cards can know", colour="cream")
s.must((3.0, "oracle"), (3.0, "lantern"), (7.0, "bar1"), (10.5, "chip1"), (10.5, "converged"), (13.5, "small_moscow"),
       (16.0, "helper1"), (16.0, "server_doll"), (22.0, "moscow_clock"), (22.0, "oracle_clock"), (22.0, "lever_off"))
s.sound(0.0, "tape run")
s.sound(1.8, "stop click")
s.sound(3.2, "lantern creak")
s.sound(5.6, "marble roll", 4, 0.8)
s.sound(9.6, "chip drop", 4, 0.15)
s.sound(12.0, "small door")
s.sound(15.0, "marble roll", 3, 0.3)
s.sound(18.4, "quick tick")
s.sound(19.0, "slow tick")
s.sound(21.0, "lever")
s.sound(22.6, "lever")
s.sound(23.0, "soft chord")
s.lead(7, 0.0, 24.0)           # cue ORACLE: Moscow's phrase as a music box

# ==== act IV: what left ================================================================================

s = new("B13", "The transformer", 28, BLACK, rest("KW"), 4, air="grey-blue")
s.row("tokens", 0.0, 7.0)
s.row("layer1", 7.0, 11.0)
s.row("layer2", 11.0, 15.0)
s.row("teacher", 15.0, 21.0)
s.row("crate", 21.0, 28.0)
# 0 to 15 s: the keys of scenes/b13_transformer.py CAM (the storyboard key cut off the game table and the fan).
s.key(0.0, (-16, 24, 6.6, (-1.0, -0.1, 1.0), 34))
s.key(3.2, (-16, 24, 6.6, (-1.0, -0.1, 1.0), 34))
s.key(4.6, (-6, 10, 4.4, (-0.2, 0.15, 1.5), 36))
s.key(7.0, (-6, 10, 4.4, (-0.2, 0.15, 1.5), 36))
s.key(8.2, (-7, 22, 6.4, (0, 0.6, 1.85), 36))
s.key(15.0, (7, 22, 6.4, (0, 0.6, 1.85), 36))
s.key(16.0, (12, 24, 6.0, (2.6, -0.2, 0.7), 34))
s.key(21.0, (12, 24, 6.0, (2.6, -0.2, 0.7), 34))
s.key(22.0, CRATE)
s.key(26.8, CRATE)
s.key(28.0, REST["KW"])            # the trial stage layout (table at 0, 0): B14a starts on KW
s.marks = {"tokens": 0.4, "token_gap": 0.25, "attend1": 7.4, "ring1": 7.9, "attend2": 11.2, "answer": 13.0, "play": 13.6,
           "teacher": 15.6, "copies": 16.0, "copy_gap": 1.4, "slack": 21.2, "paper": 21.8, "into_crate": 24.6, "lid": 26.6}
# The token row: 24 tiles in this order (the model shows 24 of up to 192). "card" and "event" tiles carry no word.
s.tables.update(tokens=("CLS", "ATTACK", "HAND", "card", "card", "card", "card", "card", "TRUMP", "card", "TABLE", "card", "card",
                        "SIZES", "size", "size", "HISTORY", "event", "event", "event", "event", "event", "event", "event"),
                answer="9H", ruler=facts.F["BF87.espresso"].value)
s.tag(0.6, 27.6, None, "nitro", "#8FA6C8")
s.text("DATE", 1.0, 21.0, "{BF80.date}", colour="cream")
s.text("DATE", 21.0, 27.6, "{BF88.date}", colour="cream")
s.text("TITLE", 0.6, 27.6, s.title)
s.plate(0.0, "shape_plate", "The shape of the net. Not what it learned.")
s.cap(0.6, "An early bot was a neural network: a small transformer.")
s.plate(2.0, "token_rail", "tokens")
s.cap(4.2, "Input: the game as a row of tokens. A token is a card or a marker.", 8.1)
s.plate(4.6, "token_sign", "up to {BF83.length}, about {BF83.kinds}")
s.cap(8.4, "Attention: each position looks at each other position.", 11.7)
s.plate(7.4, "layer1", "layer 1")
s.plate(7.6, "head1", "head 1")
s.plate(7.6, "head2", "head 2")
s.plate(8.0, "feed_forward", "feed-forward")
s.cap(12.0, "Two layers, two heads. Output: one of {BF85}.")
s.num(1, 11.6, 15.0, "{BF82.cap}", "parameters")
s.plate(11.2, "layer2", "layer 2")
s.plate(11.6, "counter_plate", "{BF82.cap} parameters")
s.plate(13.0, "answer_slot", "{BF85.cards}, pick up, stop")
s.cap(15.2, "It learned by copying another bot over {BF86.games}.")
s.plate(15.6, "teacher", "the teacher: espresso")
s.num(2, 17.0, 21.0, "{BF87.espresso}", "wins against its teacher, heads-up")
s.text("NOTE", 17.0, 21.0, "{BF87.random} against the dice bot", colour="cream")
s.cap(21.2, "It stayed below the handwritten rules. Search did better.")
s.plate(21.4, "crate", "{BF88.commit}")
s.cap(24.9, "{BF88.date}: the code is deleted. {BF88.lines}.")
s.must((5.0, "token_rail"), (5.0, "shape_plate"), (10.0, "threads"), (10.0, "shape_plate"), (13.5, "answer_slot"),
       (13.5, "shape_plate"), (18.0, "win_ruler"), (25.0, "crate"))
s.sound(0.4, "soft tick", 24, 0.25)
s.sound(7.4, "glass tone")
s.sound(11.2, "glass tone")
s.sound(13.6, "card place")
s.sound(15.6, "low note")
s.sound(21.8, "paper fall")
s.sound(26.6, "lid close")
# cue SHELF (section 12.4): no city leads the music.

# ---- the trial stage (B14a to B14n): one short scene for each bot with no city ---------------------------------
KW = (-10, 24, 6.4, (0, -0.2, 0.7), 34)                    # the whole trial stage; each trial scene starts and ends here
KH = (0, 30, 3.6, (0, -0.9, 0.8), 40)                      # the trial doll's hand and the table
KV = (-16, 24, 5.4, (-1.9, -0.4, 0.7), 34)                 # the verdict: the ruler, the name board and the crate


def KT(toy):
    """The toy of a trial scene."""
    return (14, 22, 4.0, toy, 40)


TRIALS = (   # id, scene title, length, TITLE text, the toy object, how it ends ("crate": deleted; "shelf": research brain or parked;
             # "octogen": into the St. Petersburg doll)
    ("B14a", "The one-card bot", 8, "One card", "chute", "crate"),
    ("B14b", "Hacker", 10, "Hacker", "periscope", "shelf"),
    ("B14c", "Champion and Ultimate Champion", 10, "Champion", "switch_board", "shelf"),
    ("B14d", "NEAT", 10, "NEAT", "jar", "crate"),
    ("B14e", "The console bot", 10, "The console bot", "terminal", "crate"),
    ("B14f", "The GPT bot", 10, "The GPT bot", "telephone", "crate"),
    ("B14g", "Dynamite", 10, "Dynamite", "grpo", "crate"),
    ("B14h", "Fulminate", 10, "Fulminate", "masks", "shelf"),
    ("B14i", "Semtex", 8, "Semtex", "small_clock", "octogen"),
    ("B14j", "Torpex", 10, "Torpex", "glass_ball", "crate"),
    ("B14k", "Novichok", 10, "Novichok", "mirror", "crate"),
    ("B14l", "Distilled", 8, "Distilled", "steel_ruler", "shelf"),
    ("B14m", "Cordite Max", 8, "Cordite Max", "stacks", "crate"),
    ("B14n", "The last three", 8, "The last three", "belief_knobs", "shelf"),
)


def trial(sid, board, date):
    """The row of trial TRIALS[sid]: the scene, its toy, its end ("crate" or "shelf") and the name board (the key, the date)."""
    i = [x[0] for x in TRIALS].index(sid)
    _, title, length, words, toy, end = TRIALS[i]
    x = new(sid, title, length, rest("KW"), BLACK if i == len(TRIALS) - 1 else rest("KW"), 4, air="grey-blue")
    x.tables.update(toy=toy, end=end, board=(board, say(date)), stencil="research only")
    x.text("TITLE", 0.4, length - 0.4 if i == len(TRIALS) - 1 else length, words)
    x.key(0.0, KW)
    return x


def verdict(x, t):
    """The last beat: to KV by t, hold, then back to KW (the doll's seat is empty) for the matched cut."""
    x.key(t, KV)
    x.key(x.len - 1.0, KV)
    x.key(x.len - 0.2, KW)
    x.key(x.len, KW)


OBJECTS.update({
    "trial_doll": "the trial doll", "name_board": "the name board of the trial stage", "trial_table": "the trial table",
    "chute": "the card chute of B14a", "periscope": "the periscope of B14b", "wire_tree": "the small wire tree of B14b",
    "referee_card": "the red referee card of B14b", "tile_grid": "the grid of 1,024 tiles of B14c",
    "switch_board": "the switch board of B14c", "switch": "switch 3 of the switch board", "dial": "dial 7 of the switch board (B14c); the version dial on the drum (B17)",
    "crown_doll": "the second trial doll of B14c (the crown)", "jar": "the jar rack of B14d", "flag1": "score flag 1 of B14d",
    "flag2": "score flag 2 of B14d", "flag3": "score flag 3 of B14d", "terminal": "the terminal of B14e",
    "tube": "the speaking tube of B14e", "telephone": "the telephone of B14f", "cloud": "the cloud and its doll in B14f",
    "clock": "the wall clock of B14f", "bubble": "the speech bubble of B14f", "move_scores": "the score bars of B14g",
    "masks": "the mask stand of B14h", "result_weak": "the green result plate of B14h", "result_strong": "the grey result plate of B14h",
    "small_clock": "the small double clock of B14i", "glass_ball": "the glass ball of B14j", "target_1": "target board 1 of B14j",
    "target_2": "target board 2 of B14j", "delta_1": "place slider 1 of B14j", "delta_2": "place slider 2 of B14j",
    "mirror": "the hand mirror of B14k", "cheat_row": "the three equal toy tables of B14k",
    "honest_row": "the three toy tables of the honest St. Petersburg in B14k", "steel_ruler": "the steel ruler of B14l",
    "distilled_clock": "the two-arc clock of B14l", "tower": "Warsaw's stack of toy tables in B14l", "stacks": "the two stacks of B14m",
    "tower_max": "the stack of Max in B14m", "tower_warsaw": "the stack of Warsaw in B14m", "seat_dial": "the seat dial of B14m",
    "astrolite": "the astrolite scroll of B14n"})

K1B = (66, 30, 3.0, (0.0, 0.0, 0.80), 40)                              # B14b: the periscope and the two grey hands
KH2B = (66, 34, 3.6, (0.05, -0.30, 0.75), 40)                 # B14b: the doll, the table, the tree and the attack (KH hides the table)
KH1 = (74, 34, 3.3, (0.40, -0.60, 0.80), 38)             # B14a: the doll, the chute and the table (KH hides the table)

s = trial("B14a", "one_card", "{BF210.added}")
s.row("draw", 0.0, 3.0)
s.row("cover", 3.0, 6.0)
s.row("crate", 6.0, 8.0)
s.key(0.5, KW)
s.key(1.6, KH1)
s.key(5.0, KH1)
verdict(s, 6.6)
s.tables.update(hand=("6H", "KC", "6S", "9D", "6C"), seats=3)
s.marks = {"draw": 0.5, "slide": 1.6, "bell": 2.0, "cover": 3.2, "round": 4.2, "hop": 6.0}
s.cap(0.4, "It played one card for each attack. Then it stopped.", 3.6)
s.cap(3.9, "One card is easy to cover. Its hand stayed full.", 6.9)
s.plate(6.6, "crate", "removed, {BF210.date}")
s.must((2.0, "chute"), (2.0, "trial_doll"), (7.0, "crate"))
s.sound(1.6, "chute click")
s.sound(2.0, "desk bell")
s.sound(3.2, "card place")
s.sound(4.2, "soft hop")
s.sound(6.7, "lid close")

s = trial("B14b", "hacker", "{BF211.added}")
s.row("look", 0.0, 4.0)
s.row("tree", 4.0, 7.5)
s.row("shelf", 7.5, 10.0)
s.key(0.5, KW)
s.key(1.6, K1B)
s.key(4.0, K1B)
s.key(4.4, KH2B)
s.key(7.0, KH2B)
s.key(8.0, KW)
s.key(s.len, KW)
s.tables.update(seats=3)
s.marks = {"rise": 0.4, "arms": 0.8, "glass": 1.6, "attack": 4.2, "tree": 4.6, "dark": 6.0, "play": 6.6, "unfair": 7.6, "slide": 8.2}
s.cap(0.4, "It looked at each player's cards.", 3.9)
s.cap(4.2, "With no hidden cards it tried each way to cover and took the best.", 8.3)
s.plate(4.6, "wire_tree", "each leaf: one way to cover")
s.plate(7.6, "referee_card", "unfair")
s.plate(8.2, "side_shelf", "a test opponent only: it has no city")
s.must((3.0, "periscope"), (6.5, "wire_tree"), (9.0, "side_shelf"))
s.sound(0.8, "mirror glint", 3, 0.3)
s.sound(4.6, "wire tick", 4, 0.2)
s.sound(6.6, "card place", 2, 0.3)
s.sound(7.6, "whistle")
s.sound(8.2, "slide")

s = trial("B14c", "champion", "{BF212.added}")
s.row("tournament", 0.0, 4.0)
s.row("switches", 4.0, 7.5)
s.row("shelf", 7.5, 10.0)
s.key(1.4, KW)
s.key(2.6, KT("switch_board"))
s.key(4.0, KT("switch_board"))
s.key(4.4, (10, 24, 4.6, (1.2, -0.5, 0.8), 38))
s.key(7.0, (10, 24, 4.6, (1.2, -0.5, 0.8), 38))
s.key(8.0, KV)
s.key(8.5, KV)
s.key(9.1, KW)
s.key(s.len, KW)
s.tables.update(seats=4, tiles=facts.F["BF212.variants"].value, waves=4)
s.marks = {"waves": 0.4, "wave_gap": 0.6, "fly": 2.8, "snap": 3.2, "snap_gap": 0.05, "attack": 4.2, "marker": 4.4, "switch": 4.6,
           "dial": 5.0, "play": 5.6, "crown": 6.4, "redial": 6.6, "ruler": 7.6, "slide": 8.4}
s.cap(0.4, "{BF212.variants:n} sets of rules played a tournament. The best became a bot.", 4.6)
s.cap(4.9, "Its play was a list of switches and chances. It never searched.", 8.8)
s.plate(4.6, "switch", "save trumps")
s.plate(5.0, "dial", "stop the attack: a chance")
s.plate(6.4, "crown_doll", "Ultimate Champion: the same switches, new chances")
s.plate(7.6, "ruler", "search")
s.plate(8.4, "side_shelf", "fixed rules. Search passed them.")
s.must((2.0, "tile_grid"), (6.0, "switch_board"), (6.0, "dial"), (9.0, "side_shelf"))
s.sound(0.4, "tile rattle", 4, 0.6)
s.sound(3.2, "switch click", 10, 0.05)
s.sound(4.6, "ratchet")
s.sound(5.0, "pointer spin")
s.sound(8.4, "slide")

s = trial("B14d", "neat", "{BF213.added}")
s.row("score", 0.0, 3.5)
s.row("breed", 3.5, 7.5)
s.row("crate", 7.5, 10.0)
s.key(0.8, KH)
s.key(3.5, KH)
s.key(3.9, KT("jar"))
s.key(7.5, KT("jar"))
verdict(s, 8.0)
s.tables.update(seats=4, jars=12, beads=8, scores=tuple(facts.F[f"BF213e.{k}"].value for k in "abc"), best=1)
s.marks = {"lift": 0.6, "net1": 1.0, "net2": 1.5, "net3": 2.0, "play": 2.8, "wave1": 4.0, "wave2": 5.0, "wave3": 6.0, "wave_len": 1.0,
           "ruler": 7.6, "hop": 8.4}
s.cap(0.4, "A small net gave each legal move a score. The best one played.", 4.1)
s.cap(4.4, "Evolution bred the nets: the winners had children with small changes.", 8.6)
s.plate(1.2, "flag1", "{BF213e.a}")
s.plate(1.7, "flag2", "{BF213e.b}")
s.plate(2.2, "flag3", "{BF213e.c}")
s.plate(4.4, "jar", "fitness: wins against New York bots, {BF213.lo} to {BF213.hi}")
s.plate(7.6, "ruler", "search")
s.plate(8.2, "crate", "it stopped below the search bots. Deleted {BF213.date}.")
s.must((2.5, "flag2"), (6.0, "jar"), (9.0, "crate"))
s.sound(1.0, "bead click", 3, 0.5)
s.sound(2.8, "soft chime")
s.sound(4.0, "marble", 12, 0.08)
s.sound(4.6, "soft swell", 3, 1.0)
s.sound(8.7, "lid close")

CE = (12, 24, 5.2, (1.2, -0.5, 0.8), 36)                  # B14e: the doll, the tube and the terminal

s = trial("B14e", "console", "{BF214.date}")
s.row("empty", 0.0, 3.5)
s.row("typed", 3.5, 7.5)
s.row("crate", 7.5, 10.0)
s.key(1.0, CE)
s.key(4.5, CE)
s.key(6.0, (12, 24, 4.9, (1.2, -0.5, 0.8), 36))
s.key(7.5, (12, 24, 4.9, (1.2, -0.5, 0.8), 36))
verdict(s, 8.0)
s.tables.update(seats=3)
s.marks = {"open": 0.4, "lines": 1.2, "line_gap": 0.15, "key": 4.0, "ball": 4.3, "close": 5.1, "play": 5.3, "turn": 5.8,
           "chair": 7.6, "hop": 8.4}
s.cap(0.4, "This bot was empty. It showed its cards on a terminal.", 3.7)
s.cap(4.0, "A person typed a number. The doll played that card.", 7.3)
s.plate(1.2, "terminal", "your turn: {BF214.keys}")
s.plate(4.3, "tube", "a person")
s.plate(8.2, "crate", "a test tool for the developer. Dropped {BF214.dropped}.")
s.must((2.5, "terminal"), (2.5, "trial_doll"), (5.5, "tube"), (9.0, "crate"))
s.sound(0.4, "hollow knock")
s.sound(1.2, "terminal tick", 5, 0.15)
s.sound(4.0, "key press")
s.sound(4.3, "rolling ball")
s.sound(5.3, "card place")
s.sound(8.7, "lid close")

CG = (8, 20, 7.4, (0.9, -0.2, 1.4), 32)                   # B14f: the doll, the wire and the cloud in one frame

s = trial("B14f", "gpt", "{BF215.date}")
s.row("ask", 0.0, 3.0)
s.row("wait", 3.0, 7.0)
s.row("crate", 7.0, 10.0)
s.key(0.8, CG)
s.key(3.2, CG)
s.key(5.0, (8, 20, 7.0, (0.9, -0.2, 1.4), 32))
s.key(7.0, (8, 20, 7.0, (0.9, -0.2, 1.4), 32))
verdict(s, 7.6)
s.tables.update(seats=3, clock_from=0, clock_to=facts.F["BF215.limit"].value)
s.marks = {"receiver": 0.4, "strip_up": 0.8, "coin": 1.2, "clock": 3.0, "clock_len": 2.4, "strip_down": 5.4, "play": 5.9,
           "bubble": 6.2, "slack": 7.0, "drift": 7.2, "hop": 8.0}
s.text("DATE", 7.0, 10.0, "{BF215.removed}", colour="cream")
s.cap(0.4, "It sent the table and its moves to a language model.", 3.6)
s.cap(3.9, "The answer could take many seconds. The table waited.", 7.2)
s.plate(1.0, "cloud", "a language model")
s.plate(3.2, "clock", "time limit: {BF215.limit}")
s.plate(6.2, "bubble", "...")
s.plate(7.8, "crate", "too slow for a live table. Removed after two days.")
s.must((2.0, "telephone"), (2.0, "cloud"), (4.5, "clock"), (9.0, "crate"))
s.sound(0.4, "receiver click")
s.sound(1.2, "coin")
s.sound(1.0, "line hum")
s.sound(3.0, "fast tick")
s.sound(5.9, "card place")
s.sound(7.0, "dial tone")
s.sound(8.3, "lid close")

s = trial("B14g", "dynamite (GRPO)", "{BF91.date}")
s.row("score", 0.0, 3.5)
s.row("learn", 3.5, 7.0)
s.row("crate", 7.0, 10.0)
s.key(0.8, KH)
s.key(3.5, KH)
s.key(3.9, KT("grpo"))
s.key(7.0, KT("grpo"))
verdict(s, 7.6)
s.tables.update(seats=2, bars=(0.05, 0.20, 0.12, 0.08), places=(1, 2, 2, 4), grow=0.04)
s.marks = {"lift": 0.4, "bars": 0.8, "play": 1.6, "games": 2.0, "tokens": 3.8, "lean": 4.8, "grow": 5.4, "new_york": 7.0, "hop": 8.2}
s.cap(0.4, "A net scored each legal move. It played a group of games with itself.", 4.5)
s.cap(4.8, "Moves from the better games got more weight.", 7.4)
s.plate(1.0, "move_scores", "move scores")
s.plate(4.0, "grpo", "learn from your own places")
s.num(1, 7.4, 10.0, "{BF92.2}", "wins against New York, heads-up, before this training")
s.plate(7.8, "crate", "deleted {BF216.date}")
s.must((2.0, "move_scores"), (5.0, "grpo"), (8.5, "win_ruler"), (9.0, "crate"))
s.sound(0.8, "rising tone")
s.sound(2.0, "marble", 4, 0.3)
s.sound(3.8, "token", 4, 0.15)
s.sound(5.4, "ratchet")
s.sound(7.4, "low note")
s.sound(8.7, "lid close")

CH = (12, 24, 4.2, (1.1, -1.2, 0.5), 38)                  # B14h: the toy world table with its masks

s = trial("B14h", "fulminate", "{BF217.date}")
s.row("label", 0.0, 3.5)
s.row("playout", 3.5, 7.0)
s.row("shelf", 7.0, 10.0)
s.key(3.5, KW)
s.key(3.9, CH)
s.key(7.0, CH)
verdict(s, 7.6)
s.tables.update(seats=4, masks=("dice", "rules", "greedy", "strong"), seat_masks={2: "dice", 3: "strong"})
s.marks = {"trump": 0.4, "log": 1.0, "mask1": 1.6, "mask2": 2.3, "marble": 4.0, "die": 4.6, "results": 7.0, "slide": 8.2}
s.cap(0.4, "It watched how each player played and gave each one a label.", 4.0)
s.cap(4.3, "In its play-outs each seat then played in that style.", 7.5)
s.plate(7.0, "result_weak", "{BF217.weak} against weak players")
s.plate(7.3, "result_strong", "{BF217.strong_lo} to {BF217.strong_hi} against strong players")
s.text("NOTE", 7.0, 10.0, "points of win rate against Warsaw, at 4 seats and 6 seats", colour="cream")
s.plate(8.2, "side_shelf", "it gained against weak tables only")
s.must((2.5, "masks"), (5.5, "masks"), (8.0, "result_weak"), (9.2, "side_shelf"))
s.sound(1.0, "page")
s.sound(1.6, "paper flap", 2, 0.7)
s.sound(4.6, "die")
s.sound(4.8, "marble")
s.sound(8.2, "slide")

CI = (6, 24, 5.6, (2.2, -0.1, 0.7), 34)                   # B14i: the trial doll and the St. Petersburg doll

s = trial("B14i", "semtex", "{BF218.date}")
s.row("solve", 0.0, 4.0)
s.row("into", 4.0, 8.0)
s.key(0.8, KT("small_clock"))
s.key(4.0, KT("small_clock"))
s.key(4.4, CI)
s.key(7.0, CI)
s.key(7.8, KW)
s.key(8.0, KW)
s.tables.update(seats=4, cup=2, groove_end=0.67)
s.marks = {"marble": 0.6, "button": 2.0, "tree": 2.1, "drop": 2.6, "light": 4.2, "hop": 4.6, "close": 5.3, "fly": 5.6}
s.cap(0.4, "Warsaw's copy. It solved the last part of each play-out exactly.", 4.2)
s.cap(4.5, "Its ideas went into St. Petersburg.", 7.0)
s.plate(2.0, "small_clock", "the exact end")
s.plate(5.0, "octogen", "research only, then deleted {BF97.date}")
s.must((2.5, "small_clock"), (6.0, "octogen"))
s.sound(0.6, "marble")
s.sound(2.0, "clock button")
s.sound(5.3, "wooden pop")

CJ = (16, 22, 4.6, (2.8, 0.2, 0.9), 38)                   # B14j: the two target boards and their sliders

s = trial("B14j", "torpex", "{BF93.date}")
s.row("guess", 0.0, 3.5)
s.row("darts", 3.5, 7.0)
s.row("crate", 7.0, 10.0)
s.key(0.8, KT("glass_ball"))
s.key(3.5, KT("glass_ball"))
s.key(3.9, CJ)
s.key(7.0, CJ)
verdict(s, 7.6)
s.tables.update(seats=4, stop=0.10, cup=2, copies=3, darts=5)
s.marks = {"marble": 0.4, "stop": 0.8, "cloud": 1.0, "jump": 1.8, "copies": 2.2, "copy_gap": 0.3, "darts1": 4.0, "darts2": 4.6,
           "dart_gap": 0.1, "sliders": 5.6, "clear": 7.0, "hop": 8.2}
s.cap(0.4, "It did not play a world out. A net looked once and guessed the place.", 4.5)
s.cap(4.8, "The net that guessed better played worse.", 7.5)
s.plate(1.0, "glass_ball", "the guessed place: {BF219e}")
s.plate(3.9, "target_1", "net 1")
s.plate(4.2, "target_2", "net 2: better guesses")
s.plate(5.8, "delta_1", "{BF93.worse} worse")
s.plate(6.0, "delta_2", "{BF219.v2} worse")
s.plate(7.8, "crate", "learning lost to simulation here. Deleted {BF97.date}.")
s.must((2.0, "glass_ball"), (6.0, "target_2"), (6.0, "delta_2"), (9.0, "crate"))
s.sound(0.4, "glass hum")
s.sound(2.2, "click", 4, 0.3)
s.sound(4.0, "dart", 10, 0.1)
s.sound(5.6, "low note")
s.sound(8.7, "lid close")

CK = (8, 26, 5.0, (0.6, -1.3, 0.5), 36)                   # B14k: the equal tables and the honest tables

s = trial("B14k", "novichok", "{BF220.date}")
s.row("see", 0.0, 3.5)
s.row("worlds", 3.5, 7.5)
s.row("crate", 7.5, 10.0)
s.key(0.8, KT("mirror"))
s.key(3.5, KT("mirror"))
s.key(3.9, CK)
s.key(7.5, CK)
verdict(s, 8.0)
s.tables.update(seats=3, glass=3, tables=3)
s.marks = {"mirror": 0.4, "mirror_gap": 0.4, "glass": 1.6, "tables": 2.2, "honest": 3.8, "crosses": 4.6, "sliders": 6.0,
           "fade": 7.6, "hop": 8.4}
s.cap(0.4, "A test: St. Petersburg, but it sees each hand and the next cards.", 4.3)
s.cap(4.6, "With {BF96.seats:n} or more players the honest bot still placed better.", 8.5)
s.plate(4.0, "cheat_row", "sees all")
s.plate(4.2, "honest_row", "honest")
s.text("NOTE", 5.6, 9.6, "Each true world repeats the same wrong guess of the others' moves.", colour="cream")
s.plate(8.2, "crate", "research only. Deleted {BF97.date}.")
s.must((2.5, "mirror"), (6.0, "cheat_row"), (6.0, "honest_row"), (9.0, "crate"))
s.sound(0.4, "mirror glint", 3, 0.4)
s.sound(4.6, "click", 3, 0.0)
s.sound(6.0, "soft chord")
s.sound(8.7, "lid close")

s = trial("B14l", "distilled", "{BF95.date}")
s.row("copy", 0.0, 4.0)
s.row("ruler", 4.0, 8.0)
s.key(0.8, KH)
s.key(4.0, KH)
verdict(s, 4.4)
s.tables.update(seats=4, marks=facts.F["BF95.weights"].value, tower=8, place=facts.F["BF95.place"].value,
                level=facts.F["BF95.level"].value)
s.marks = {"tower": 0.4, "warsaw_plays": 1.6, "ruler": 2.0, "glint": 2.4, "rise": 2.6, "sliders": 4.4, "slide": 5.6}
s.cap(0.4, "A formula of {BF95.weights} copied Warsaw. It searched nothing.", 3.9)
s.cap(4.2, "Fast, and much weaker: place {BF95.place} where {BF95.level} is level.", 7.4)
s.plate(1.0, "tower", "Warsaw: toy worlds")
s.plate(2.2, "distilled_clock", "{BF95.speed} faster")
s.plate(4.4, "ruler", "level play")
s.must((2.5, "steel_ruler"), (2.5, "distilled_clock"), (6.0, "ruler"))
s.sound(1.0, "tick", 2, 2.0)
s.sound(2.4, "glint")
s.sound(5.6, "slide")

s = trial("B14m", "cordite_max", "")
s.row("dial", 0.0, 4.0)
s.row("crate", 4.0, 8.0)
s.key(0.8, (-4, 20, 6.6, (1.1, -0.6, 1.1), 34))
s.key(3.6, (-4, 20, 6.6, (1.1, -0.6, 1.1), 34))
KV_M = (-16, 24, 5.4, (-1.9, -0.4, 0.3), 34)          # B14m only: the crate is lower in the picture, so the whole crate shows
s.key(4.6, KV_M)
s.key(7.0, KV_M)
s.key(7.8, KW)
s.key(s.len, KW)
s.tables.update(seats=6, dial=(2, 6), max_tables=4, warsaw_tables=(4, 8))
s.marks = {"dial": 0.8, "dial_len": 0.8, "crown": 4.2, "hop": 4.8, "flutter": 5.0}
s.cap(0.4, "Max had one fixed number of worlds. At a large table Warsaw had twice as many.", 5.2)
s.plate(0.8, "seat_dial", "seats at the table")
s.plate(1.2, "tower_max", "Max")
s.plate(1.4, "tower_warsaw", "Warsaw")
s.plate(4.0, "seat_dial", "")
s.plate(4.0, "tower_max", "")
s.plate(4.0, "tower_warsaw", "")
s.plate(4.6, "crate", "removed from the roster: no strength number")
s.plate(7.0, "crate", "")
s.must((3.0, "tower_max"), (3.0, "tower_warsaw"), (6.0, "crate"))
s.sound(0.8, "click", 4, 0.2)
s.sound(4.2, "paper rustle")
s.sound(5.2, "lid close")

s = trial("B14n", "", "")
s.row("knobs", 0.0, 3.0)
s.row("scroll", 3.0, 5.5)
s.row("parked", 5.5, 8.0)
KB = (0, 34, 3.4, (0, 0.05, 0.85), 40)               # B14n: close on the table, so the 2.5 times toys read
KS = (-8, 20, 5.0, (1.8, 0.5, 1.2), 34)             # B14n: the table and the research shelf in one picture
s.key(0.4, KW)
s.key(1.0, KB)
s.key(5.2, KB)
s.key(5.7, KS)
s.key(7.0, KS)
s.key(7.8, KW)
s.key(s.len, KW)
s.tables.update(stencil="parked", doll=False, knobs=facts.F["BF99.knobs"].value, seals=3)
s.marks = {"knobs": 0.4, "knob_gap": 0.15, "unroll": 3.1, "slide": 5.6}
s.cap(0.3, "Seven changes to Moscow's notebook. No gain.", 2.9)
s.cap(3.2, "Astrolite: Warsaw with three rules for the defender.", 6.3)
s.plate(0.4, "belief_knobs", "belief knobs, November 2026: {BF99.gains}")
s.plate(3.2, "astrolite", "a research brain: no result in the repository")
s.plate(5.6, "matchbox", "a contest for very small bots: parked")
s.must((2.0, "belief_knobs"), (4.5, "astrolite"), (6.5, "matchbox"))
s.sound(0.4, "click", 7, 0.15)
s.sound(3.1, "paper roll")
s.sound(5.6, "slide")

# ==== act V: the edge-function trick (B15 to B18) ======================================================

TW = (0, 36, 9.2, (0.3, 0.2, 0.6), 30)                     # the town: wide
TD = (26, 28, 5.6, (3.3, 1.6, 0.9), 36)                    # the drum
TT = (-20, 28, 5.4, (-2.2, 1.2, 0.6), 36)                  # the bots' table
TF = (-6, 30, 5.0, (-0.2, -0.3, 1.0), 36)                  # the function doll, the crate and the step rail
TP = (22, 28, 6.0, (3.3, -1.9, 0.9), 36)                   # the phones
PROOF = (6, 28, 7.4, (0.4, -0.2, 0.7), 32)                 # the rest key of B17 to B18

TFP = (-6, 32, 5.6, (-0.4, -0.4, 0.9), 36)                 # TF pushed 6% to the crate
TC = (-2, 40, 5.6, (-0.1, -0.2, 1.0), 36)                  # the function doll whole, with the four worlds on its stage
TPH = (0, 30, 7.0, (0, -2.2, 0.7), 30)                     # both phones in one frame

# The storyboard's captions of B15 need about 49 s; the scene is 38 s. The eight steps go in pairs where two are short (WP0d plan).
s = new("B15", "A table with nobody at it", 38, BLACK, rest("TW"), 5, air="town green")
s.k = 3
s.row("rest", 0.0, 5.0)
s.row("player_move", 5.0, 10.0)
s.row("bot_turn", 10.0, 29.2)
s.row("budget", 29.2, 35.3)
s.row("screens", 35.3, 38.0)
# B15 own keys: the step rail (13 s), the meter and four worlds (20 s) and both phones (36 s) are whole in the frame.
_B15 = dict(RAIL=(-6, 40, 9.0, (-0.2, -0.6, 0.6), 36), PUSH=(-6, 34, 6.2, (-0.4, -0.8, 0.7), 36), WORLDS=(-2, 46, 5.0, (0.35, -0.4, 0.9), 36),
            PHONES=(0, 36, 9.0, (0, -2.2, -0.1), 30), WAKE=(0, 38, 10.8, (0.0, 0.0, 0.8), 30))
for _t, _k in ((0.0, TW), (4.4, TW), (5.8, TF), (11.6, TF), (12.6, _B15["RAIL"]), (15.0, _B15["RAIL"]), (16.2, _B15["PUSH"]),
               (18.0, _B15["PUSH"]), (19.2, _B15["WORLDS"]), (21.8, _B15["WORLDS"]), (23.0, TW), (30.6, TW),
               (31.8, _B15["WAKE"]), (34.6, _B15["WAKE"]), (35.2, _B15["PHONES"]), (36.4, _B15["PHONES"]), (38.0, TW)):
    s.key(_t, _k)
# step N: the bead reaches stud N. vienna: steps 4 to 8 again, fast, from vienna to vienna_end. wake_*: the three wake-ups, 0.6 s each.
s.marks = {"move": 5.0, "rise": 5.6, "rise_end": 6.9, "row_out": 7.4, "dial": 8.4, "bell": 8.8, "answer": 9.3,
           "step1": 10.0, "step2": 12.2, "step3": 14.4, "step4": 16.5, "step5": 18.6, "step6": 22.0, "step7": 25.5, "step8": 26.6,
           "vienna": 27.2, "vienna_end": 28.6, "stop": 29.2, "sink": 29.6, "sink_end": 30.1,
           "wake_move": 32.0, "wake_tab": 33.0, "wake_clock": 34.0}
s.text("TITLE", 0.6, 5.0, s.title)
s.text("DATE", 0.6, 5.0, "{BF180.span}", colour="cream")
s.cap(0.6, "No program stayed awake for a game.")
s.cap(5.2, "A move woke a function: load the row, play, write it back.")
s.cap(10.0, "Step 1: the function stays awake. Step 2: it takes the game's token.")
s.cap(14.4, "Steps 3 and 4: it loads the kernel and the game's row.")
s.cap(18.6, "Step 5: the kernel thinks for Madrid.")
s.cap(22.0, "Step 6: the row goes back if its version is unchanged.")
s.cap(25.5, "Step 7: a push to each screen. Step 8: it waits a moment.")
s.cap(29.2, "After {BF189.cpu} of CPU the function stops.")
s.cap(32.0, "A move, a browser tab or a database clock woke it.")
s.cap(35.3, "Each screen showed one live table.")
s.plate(0.6, "bots table", "a bot: no process")
s.plate(5.6, "doll", "cold start: about {BF188.cold}")
s.plate(7.8, "doll", "a warm call: about {BF188.warm}")
s.plate(10.2, "doll", "still running after the answer")
s.plate(12.4, "lease token", "one loop for each game, {BF191.lease}")
s.plate(14.4, "kernel crate", "bots.wasm")
s.plate(18.8, "seed", "under {BF190.s} of thought")
s.plate(19.6, "cpu meter", "CPU budget: {BF189.cpu} for each call")
for _i, (_w, _t) in enumerate((("WAKE", 10.0), ("TOKEN", 12.2), ("KERNEL", 14.4), ("ROW", 16.5), ("THINK", 18.6), ("WRITE", 22.0),
                                ("PUSH", 25.5), ("WAIT", 26.6)), 1):
    s.plate(_t, f"stud {_i}", _w)
s.plate(32.0, "phoneA", "a move")
s.plate(33.0, "phoneB", "a browser tab")
s.plate(34.0, "cron", "each {BF135.clock}")
s.must((2.5, "bots table"), (7.0, "doll"), (13.0, "lease token"), (13.0, "step rail"), (16.0, "kernel crate"), (20.0, "seed"),
       (20.0, "cpu meter"), (24.0, "postgres"), (34.0, "cron"), (36.0, "phoneA"), (36.0, "phoneB"))
s.sound(5.0, "wind rise")
s.sound(7.4, "drawer")
s.sound(8.4, "ratchet")
s.sound(8.8, "bell")
s.sound(10.0, "key ratchet")
s.sound(12.2, "coin ring")
s.sound(14.4, "crate lid")
s.sound(16.5, "paper unfold")
s.sound(18.6, "marble roll", 4, 0.25)
s.sound(22.0, "ratchet")
s.sound(25.5, "bell")
s.sound(26.6, "sand")
s.sound(27.2, "quick tick", 5, 0.3)
s.sound(29.6, "wind fall")
s.sound(32.0, "ping")
s.sound(33.0, "small bell")
s.sound(34.0, "post horn")

s = new("B16", "Where the turn broke", 34, rest("TW"), rest("TW"), 5, air="town green")
for _n, (_a, _b) in enumerate(((0.0, 5.5), (5.5, 11.0), (11.0, 17.0), (17.0, 23.0), (23.0, 29.4), (29.4, 34.0)), 1):
    s.row(f"break{_n}", _a, _b)
# The keys of the builder (scenes/b16_broke.py): each beat moves to its key in about 1 s and holds.
_B16 = dict(TAB=(8, 28, 6.0, (3.3, -2.0, 0.2), 34), PEG=(-10, 30, 5.0, (1.6, 1.6, 0.8), 36), DRUM=(10, 30, 7.4, (2.2, 0.9, 0.9), 34),
            TABLE=(-20, 52, 5.0, (-2.2, 1.3, 0.5), 36), PHONE=(14, 28, 6.0, (3.0, -1.9, -0.7), 36), TWINS=(10, 30, 5.2, (1.0, 2.6, 0.7), 36),
            DEAD=(-18, 32, 6.4, (-3.8, 3.0, 1.2), 34), TBPG=(-10, 48, 9.5, (0.6, 1.6, 0.4), 36))
for _t, _k in ((0.0, TW), (1.4, TW), (2.6, _B16["TAB"]), (5.2, _B16["TAB"]), (6.2, _B16["PEG"]), (10.8, _B16["PEG"]), (11.8, _B16["DRUM"]),
               (14.4, _B16["DRUM"]), (15.4, _B16["TBPG"]), (16.2, _B16["TBPG"]), (17.2, _B16["PHONE"]), (22.6, _B16["PHONE"]),
               (23.6, _B16["TABLE"]), (25.8, _B16["TABLE"]), (26.8, _B16["TWINS"]), (28.6, _B16["TWINS"]), (29.6, _B16["DEAD"]),
               (32.6, _B16["DEAD"]), (34.0, TW)):
    s.key(_t, _k)
# breakN: the bead jumps to the stud of tables["studs"][N - 1] and that stud turns red.
s.tables["studs"] = (1, 2, (4, 6), 7, 5, 8)
s.marks = {"break1": 0.0, "clock_run": 1.0, "bump": 4.0, "break2": 5.5, "fade": 6.6, "baton_drop": 7.0, "new_doll": 9.0, "break3": 11.0,
           "writes": 11.4, "write_gap": 0.5, "reader": 12.4, "twin_card": 15.0, "tear": 16.0, "break4": 17.0, "twin_kite": 17.6, "kites": 20.0,
           "phantom": 21.0, "break5": 23.0, "trump": 24.6, "split": 26.0, "two_cards": 27.4, "break6": 29.0, "days": 29.5, "days_end": 32.0}
s.text("TITLE", 0.5, 5.2, s.title)
s.text("DATE", 0.5, 5.2, "{BF110.span}", colour="cream")
s.text("DATE", 5.5, 10.7, "fixed {BF114.date}", colour="cream")
s.text("DATE", 11.0, 16.7, "{BF115.span}", colour="cream")
s.text("DATE", 17.0, 22.7, "June 2026", colour="cream")
s.text("DATE", 23.0, 25.7, "{BF121}", colour="cream")
s.text("DATE", 26.0, 28.7, "{BF138}", colour="cream")
s.text("DATE", 29.0, 34.0, "{BF199}", colour="cream")
# The storyboard's eleven captions need about 43 s; the scene is 34 s. Each break gets one caption; break 5 gets two (two dates).
s.cap(0.5, "Break 1: a lost wake-up. With no move and a sleeping tab, the bots stood still.")
s.cap(5.7, "Break 2: the service stopped the function after about {BF114.kill}. Its lock stayed {BF114.stale}.")
s.cap(11.2, "Break 3: a save took five writes. A second function read a half-saved game.")
s.cap(17.2, "Break 4: pushes had no number. A move showed two times, and a gone card came back.")
s.cap(23.2, "Break 5: the bots got an empty log and played blind.")
s.cap(26.6, "One row, two functions, two moves.")
s.cap(29.4, "Break 6: for {BF198.days} the clock woke a dead table. Each wake-up kept it alive.")
s.num(1, 20.6, 23.0, "{BF119.runs}", "test games with a phantom card")
s.text("NOTE", 23.6, 25.7, "with the log and without it, {BF01.octogen} chose another move in {BF197.part} of positions", colour="cream")
s.num(2, 31.0, 34.0, "about {BF198.runs}", "wake-ups a day")
s.plate(1.0, "realtime", "{BF117}")
s.plate(1.0, "phoneB", "a browser tab")
s.plate(4.0, "phoneA", "bump")
s.plate(6.0, "baton", "bot_locks")
s.plate(7.6, "baton peg", "{BF114.stale}")
s.plate(12.2, "postgres", "write two of five")
s.plate(14.0, "paper lock", "game_locks")
s.plate(15.0, "bots table", "the 10 of spades, two times")
s.plate(21.0, "phoneB", "a phantom card")
s.plate(23.4, "notebook", "the notebook: blank")
s.plate(26.4, "warm doll", "warm")
s.plate(26.4, "fresh doll", "fresh")
s.plate(26.4, "row card", "the same row")
s.plate(31.0, "coin meter", "{BF198.free} of the month's free calls")
s.must((3.0, "phoneB"), (3.0, "realtime"), (8.5, "baton peg"), (8.5, "sand timer"), (15.5, "postgres"), (15.5, "bots table"),
       (21.5, "phoneB"), (24.5, "notebook"), (28.0, "warm doll"), (28.0, "fresh doll"), (32.0, "dead table"), (32.0, "coin meter"))
s.sound(1.0, "clock run")
s.sound(4.0, "paper flap")
s.sound(6.6, "string breath")
s.sound(7.6, "sand")
s.sound(9.4, "soft bounce", 2, 0.4)
s.sound(11.4, "drawer click", 5, 0.5)
s.sound(16.0, "paper tear")
s.sound(16.4, "wrong chord")
s.sound(17.6, "bell", 2, 0.5)
s.sound(20.0, "bell", 3, 0.3)
s.sound(21.0, "wrong chord")
s.sound(23.4, "page flutter")
s.sound(24.6, "dry card")
s.sound(27.4, "tritone")
s.sound(29.5, "quick tick", 8, 0.3)
s.sound(31.0, "coins")

# The storyboard's eleven captions need about 45 s; the scene is 34 s. Fixes go in pairs; the last line is a NOTE. No scene file yet:
# this row is the spec for its builder.
s = new("B17", "Each break closed, then one server", 34, rest("TW"), rest("PROOF"), 5, air="town green")
for _n, _a, _b in (("fix23", 0.0, 7.0), ("fix14", 7.0, 13.0), ("fix5", 13.0, 20.0), ("fold", 20.0, 27.0), ("server", 27.0, 34.0)):
    s.row(_n, _a, _b)
_B17 = dict(CLOCK=(-14, 30, 7.0, (-1.6, 1.4, 0.8), 32), TWINS=(10, 30, 5.2, (1.4, 2.6, 0.7), 36), RUN=(8, 28, 6.4, (0.2, -0.4, 0.7), 34))
for _t, _k in ((0.0, TW), (0.3, TW), (1.0, TD), (6.6, TD), (7.4, _B17["CLOCK"]), (9.2, _B17["CLOCK"]), (10.0, TP), (12.6, TP), (13.3, TT),
               (15.4, TT), (16.2, _B17["TWINS"]), (19.2, _B17["TWINS"]), (20.0, TW), (20.4, TW), (22.0, PROOF), (26.6, PROOF),
               (27.4, _B17["RUN"]), (33.0, _B17["RUN"]), (34.0, PROOF)):
    s.key(_t, _k)
# air: town green to machine blue from air to air_end (smer); fold: Kong, the drum, the bell tower and the clock post fold, fold_gap apart;
# runs: the bead runs the four studs run_n times, faster each time.
s.marks = {"bundle": 0.6, "dial42": 2.0, "red_flash": 2.8, "dial43": 4.2, "baton_burn": 5.0, "token_home": 6.6, "tick1": 7.6, "tick2": 8.6,
           "kites": 10.2, "kite_drop": 11.6, "log_tie": 13.4, "split": 16.4, "lamps": 18.4, "air": 20.0, "air_end": 22.0, "fold": 20.4,
           "fold_gap": 0.4, "paper_doll": 22.4, "server_rise": 23.4, "studs_fold": 25.0, "runs": 27.4, "run_n": 5}
s.text("TITLE", 0.4, 4.0, "Each break closed")
s.text("DATE", 0.4, 6.7, "{BF130}", colour="cream")
s.text("DATE", 7.0, 12.7, "{BF132.span}", colour="cream")
s.text("DATE", 13.0, 19.7, "{BF138.span}", colour="cream")
s.text("DATE", 20.0, 26.7, "{BF202}", colour="cream")
s.cap(0.4, "Fix for breaks 2 and 3: one version number and one write.")
s.cap(4.1, "The baton became a token that returns by itself.")
s.cap(7.3, "Fixes for breaks 1 and 4: a clock wakes the bots, and each push carries the version.")
s.cap(13.1, "Fix for break 5: the log travels with the row.")
s.cap(16.2, "Random numbers come from the row: same row, same move.")
s.cap(20.2, "October 2026: one server replaced the functions. The game lives in its memory.")
s.cap(27.2, "A bot's turn is now four steps inside one program.")
s.cap(30.5, "The kernel is the one thing that changes a game.")
s.num(1, 3.8, 7.0, "{BF131.faults}", "card faults in about {BF131.moves} racing moves")
s.num(2, 11.4, 13.0, "{BF133.after}", "wrong tables in the same test")
s.num(1, 17.6, 20.0, "{BF139.n}", "test positions for each build")
s.text("NOTE", 8.6, 12.7, "fix for break 6, {BF199}: the clock reads the time of the last move", colour="cream")
s.text("NOTE", 30.8, 34.0, "each server, browser and phone runs the same kernel", colour="cream")
s.plate(1.0, "dial", "version")
s.plate(5.0, "lease token", "{BF191.lease}")
s.plate(7.4, "cron", "each {BF135.clock}")
s.plate(16.4, "warm doll", "warm")
s.plate(16.4, "fresh doll", "fresh")
s.plate(23.4, "server doll", "one small server")
s.plate(23.8, "seed", "the C kernel")
s.plate(28.0, "two-arc clock", "a move's server time: about {BF204.before}, then {BF204.after}")
for _i, _w in enumerate(("TIMER", "KERNEL", "JOURNAL", "PUSH"), 5):
    s.plate(25.0, f"stud {_i}", _w)
s.must((4.0, "dial"), (4.0, "postgres"), (12.0, "phoneB"), (18.0, "warm doll"), (18.0, "fresh doll"), (24.5, "server doll"),
       (24.5, "phoneA"), (24.5, "phoneB"), (31.0, "seed"), (31.0, "step rail"), (31.0, "two-arc clock"))
s.sound(1.6, "ratchet")
s.sound(2.8, "low buzz")
s.sound(4.2, "ratchet")
s.sound(5.0, "spring")
s.sound(7.6, "quick tick", 2, 1.0)
s.sound(7.8, "post horn")
s.sound(10.2, "bell", 3, 0.3)
s.sound(11.6, "paper drop")
s.sound(13.4, "page flutter")
s.sound(17.0, "clean unison")
s.sound(20.0, "deep bell")
s.sound(20.4, "fold", 4, 0.4)
s.sound(22.4, "paper fall")
s.sound(27.4, "quick tick", 20, 0.25)
s.sound(29.0, "held chord")

for _name, _what in (
        ("punch", "the tape punch (kit.machine(\"punch\")) of B18"), ("tape", "the journal tape of B18, winding on a reel at (4.2, -0.6)"),
        ("game table", "the shelf with one brass table and three lit bot shells (a game in RAM)"), ("game drawer", "the drawer \"games\" in a small drum"),
        ("twin notebook", "the second notebook, rebuilt from the whole tape (hidden until 13 s)"), ("comb", "the brass comb of 20 teeth"),
        ("accounts rack", "the accounts rack (M22), hidden until 20 s, with the scroll bots.c"), ("hammer", "the wooden mallet that kills the server"),
        ("counter_plate", "the brass plate 0.40 x 0.12 on the right side wall of B13: under 100,000 parameters"),
        ("reel", "the small reel of a replay code"), ("kernel copy", "the second kernel doll at (2.2, -1.4)"),
        ("rack drawer 1", "drawer 1 of the accounts rack: id, name, bot, rating")):
    OBJECTS[_name] = _what

# 0 to 7 s: the tape and the kill; 7 to 12 s: the replay and the eight threads; 12 to 20 s: the notebook and the comb; 20 to 26 s: the seven accounts.
# The storyboard's nine captions need about 32 s; the scene is 26 s. The two tape beats and the two notebook beats are merged.
s = new("B18", "The proof", 26, rest("PROOF"), BLACK, 5, air="machine blue")
for _n, _a, _b in (("tape", 0.0, 7.0), ("replay", 7.0, 12.0), ("notebook", 12.0, 20.0), ("accounts", 20.0, 26.0)):
    s.row(_n, _a, _b)
for _t, _k in ((0.0, PROOF), (6.4, PROOF), (7.4, (14, 28, 6.0, (1.6, -0.9, 0.6), 34)), (11.4, (14, 28, 6.0, (1.6, -0.9, 0.6), 34)),
               (12.4, (2, 30, 5.4, (0.9, 1.0, 0.8), 36)), (19.2, (2, 30, 5.4, (0.9, 1.0, 0.8), 36)),
               (20.2, (-14, 28, 5.6, (-3.2, 1.7, 0.7), 36)), (26.0, (-14, 28, 5.6, (-3.2, 1.7, 0.7), 36))):
    s.key(_t, _k)
# hit: the mallet strikes at hit; the server doll and the game table are outlines for 3.8 - hit; the tape runs back 3.8 to 5.3; moves: one each 0.5 s;
# threads: 8 gold threads, a wave 8.0 to 10.0; pins: the three records of the notebook; comb: the comb passes 17.8 to 18.6; rack: the rack rises at 20.0.
s.marks = {"moves": 0.5, "move_gap": 0.5, "hit": 2.6, "new_server": 3.8, "rewind": 3.8, "rewind_end": 5.3, "reel": 7.4, "threads": 8.0,
           "threads_end": 10.0, "pins": 12.4, "pin_gap": 0.3, "drop": 14.0, "reload": 15.0, "twin": 16.0, "comb": 17.8, "rack": 20.0, "scroll": 21.0,
           "card": 24.0}
s.text("TITLE", 0.4, 6.7, s.title)
s.text("DATE", 0.4, 6.7, "{BF141.date}", colour="cream")
s.text("DATE", 7.0, 11.7, "{BF143.date}", colour="cream")
s.text("DATE", 12.0, 19.7, "{BF144.date}", colour="cream")
s.text("DATE", 20.0, 26.0, "{BF148.date}", colour="cream")
s.cap(0.2, "The server writes each move on a tape.")
s.cap(3.0, "The test kills it. The tape runs again; each answered move is back.")
s.text("NOTE", 5.6, 6.9, "by default the tape is not forced to disk at each move", colour="cream")
s.cap(7.4, "A replay code rebuilds the final board.")
s.num(1, 8.4, 11.9, "{BF143.diff}", "of {BF143.n:n} games differ")
s.text("NOTE", 8.6, 11.9, "before the fix: {BF143.before} of {BF143.of:n}", colour="cream")
s.cap(12.0, "A bot's notebook is {BF144.bytes}, built from the log.")
s.cap(15.4, "It lives in the game's row. After a reload it is the same.")
s.num(2, 17.2, 19.9, "{BF146.diff}", "differences in {BF146.moves:n} moves and {BF146.rows:n} rows")
s.text("NOTE", 17.4, 19.9, "with a reload at each {BF146.step}th step", colour="cream")
s.cap(20.0, "Each city has {BF149.per} accounts; ids are data.")
s.cap(22.9, "Each answer is computed from the stored row.")
s.plate(0.6, "server doll", "one small server")
s.plate(1.0, "punch", "the journal")
s.plate(1.0, "game table", "a game in RAM")
s.plate(1.0, "game drawer", "the board; bot memory")
s.plate(12.4, "notebook", "{BF144.bytes}")
s.plate(17.8, "comb", "byte for byte")
s.plate(21.0, "accounts rack", "bots.c")
s.plate(22.0, "rack drawer 1", "id {BF151.id}; name {BF150.first}; bot fusion; rating {BF151.rating:n}")
s.must((3.2, "server doll"), (3.2, "tape"), (9.5, "game table"), (9.5, "kernel copy"), (16.5, "notebook"), (16.5, "twin notebook"),
       (16.5, "comb"), (22.5, "accounts rack"), (22.5, "moscow"), (25.0, "accounts rack"))
s.sound(0.5, "punch click", 5, 0.5)
s.sound(2.6, "mallet")
s.sound(3.8, "fast tape run")
s.sound(7.4, "reel")
s.sound(10.0, "chime")
s.sound(12.4, "pins", 3, 0.3)
s.sound(14.0, "drawer")
s.sound(17.8, "comb glide")
s.sound(20.6, "knock", 7, 0.2)
s.sound(23.4, "soft bounce")
s.sound(24.0, "final chord")


# ==== act VI: smaller and faster ======================================================================

s = new("B19", "Smaller and faster", 44, BLACK, BLACK, 6, air="machine blue")
s.row("intro", 0.0, 4.0)
for _i, _a in enumerate(B19_STARTS):
    s.row(f"stop{_i}", _a, (B19_STARTS + (44.0,))[_i + 1])
s.key(0.0, (0, 30, 12.0, (0, 0.4, 0.4), 30))
s.key(3.0, (0, 30, 12.0, (0, 0.4, 0.4), 30))
# The stop keys are near enough that the signs read (BP-J3): dist 3.9; stop 2 (the race) and stop 8 have their own key.
B19_CLOSE = {2: (0, 46, 3.1, (-2.95, 1.05, 0.30), 36), 8: (0, 30, 3.9, (round(B19_X[8] + 0.25, 2), 0.55, 0.45), 36)}
for _i, _a in enumerate(B19_STARTS):
    _k = B19_CLOSE.get(_i, (0, 30, 3.9, (B19_X[_i], 0.55, 0.45), 36))
    s.key(_a, _k)
    s.key((B19_STARTS + (45.0,))[_i + 1] - 1.0, _k)
s.marks = {"rail_lights": 0.0, "stops": B19_STARTS, "x": B19_X}
s.tables["stencils"] = {"ts": "TypeScript"}          # the stencil of the paper shelf at stop 6
s.text("TITLE", 0.4, 43.6, s.title)
s.cap(0.4, "June to December 2026. Each stop is one commit.")
_POSTS = ("{BF160.date}, {BF160.commit}", "{BF161.date}, {BF161.commit}", "{BF162.date}, {BF162.commit}",
          "{BF164.date}, {BF164.commit}, {BF165.commit}, {BF166.commit}", "{BF167.date}, {BF167.commit}, {BF167.commit2}",
          "{BF168.date}, {BF168.commit}", "{BF169.date}, {BF169.commit}", "{BF171.date}, {BF171.commit}", "{BF172.date}, {BF172.commit}")
for _i, (_a, _p) in enumerate(zip(B19_STARTS, _POSTS)):
    s.plate(_a + 0.3, f"post {_i}", _p)
s.cap(4.2, "A world keeps only the log lines that a play-out reads.")
s.plate(5.4, "sign 0", "{BF160}")
s.cap(8.7, "A play-out's state becomes {BF161.bytes} of bits.")
s.plate(9.8, "sign 1", "{BF161.times}")
s.cap(13.2, "A race with a clear leader stops early.")
s.num(1, 14.2, 18.0, "{BF162.before:n} to {BF162.after:n}", "worlds, about, on a clear lead")
s.plate(14.6, "sign 2", "{BF163.before:n} to {BF163.after} for a decision")
s.cap(18.2, "The bot module for the browser loses memory and download size.")
s.plate(18.8, "sign 3", "{BF164.before} to {BF164.after}")
s.plate(19.4, "sign 3b", "{BF165.a} to {BF165.b} to {BF165.c}")
s.plate(20.0, "sign 3c", "{BF166.before:n} to {BF166.after}")
s.cap(23.2, "The solver's table of seen positions shrinks {BF167.ratio}.")
s.plate(23.8, "sign 4", "{BF167.a} to {BF167.b} to {BF167.b2} to {BF167.c}")
s.plate(25.0, "sign 4b", "{BF167.faster} faster; the same results in {BF167.games}")
s.cap(28.2, "A small book of solved ends answers at once.")
s.plate(28.8, "sign 5", "{BF168.size}")
s.plate(29.4, "sign 5b", "{BF168.before} to {BF168.after}")
s.cap(32.2, "The bots now live in C only. The TypeScript copy is deleted.")
s.plate(33.0, "sign 6", "{BF169}")
s.cap(36.2, "A game whose seats read no notebook holds none.")
s.num(2, 37.2, 40.5, "{BF171.before:n} to {BF171.after:n}", "bytes for a game in RAM")
s.cap(40.7, "A table of bots alone now plays at bot speed.")
s.plate(41.6, "sign 8", "animations at {BF172.share} of their time")
s.must(*((_a + 2.5, f"post {_i}") for _i, _a in enumerate(B19_STARTS)))
for _a in B19_STARTS:
    s.sound(_a, "ratchet tick")
for _t in (5.4, 18.8, 19.4, 20.0, 23.8, 37.4):
    s.sound(_t, "falling tone")
for _t in (9.8, 14.6, 25.0, 29.4, 42.0):
    s.sound(_t, "rising tone")
s.sound(32.6, "paper fall")

# ==== act VII: the ladder again ========================================================================

s = new("B20", "The ladder again", 18, BLACK, BLACK, 7, air="violet")
s.row("ride", 0.0, 9.0)
s.row("nest", 9.0, 14.0)
s.row("road", 14.0, 18.0)
s.key(0.0, (-28, 18, 6.0, "random", 34))
s.key(0.6, (-28, 18, 6.0, "random", 34))
s.key(8.4, (24, 18, 6.0, "fusion", 34))
s.key(10.0, (16, 22, 4.6, "fusion", 36))
s.key(14.0, (16, 22, 4.6, "fusion", 36))
s.key(15.0, (0, 26, 11.5, (0, 0.2, 0.7), 30))
s.key(18.0, (0, 26, 11.5, (0, 0.2, 0.7), 30))
s.plate_min = 1.0      # the prop plates are one or three words and the camera passes a doll each 1.0 s
s.marks = {"ride_first": 0.6, "ride_gap": 1.0, "opens": 9.0, "open_gap": 0.8, "closed": 13.6, "turn": 14.0, "stool": 15.0}
_PROPS = ("dice", "rules", "many worlds", "many worlds", "a notebook", "the cheap card", "the exact end", "two races and a stick")
for _i, (_d, _w) in enumerate(zip(facts.DOLLS, _PROPS)):
    _t = 0.6 + 1.0 * _i
    s.plate(_t, f"prop {_d.key}", _w)
    s.plate(_t + 1.0, f"prop {_d.key}", "")         # 1.0 s each, so that two prop plates never show at once
    s.lead(_i, 0.0 if _i == 0 else _t, _t + 1.0)
s.lead(7, 8.6, 18.0)
s.cap(9.2, "Each of the top four holds the one before it and adds one idea.")
s.text("CENTRE", 14.4, 17.6, "foolish.cards")
s.text("CENTRE2", 15.4, 17.6, "One seat is free.")
s.must((4.0, "prop blackpowder"), (11.5, "fusion"), (11.5, "small octogen"), (16.5, "free_stool"), (16.5, "card_table"))
s.sound(9.0, "wood pop", 4, 0.8)
s.sound(15.0, "stool slide")
s.done()

# The film times: each scene starts where the one before it ends.
_t = 0.0
for _s in SCENES:
    _s.t0, _t = _t, _t + _s.len
LENGTH = _t
FRAMES = round(LENGTH * FPS)


def scene(sid):
    return next(x for x in SCENES if x.id == sid)


# ---- the .srt ------------------------------------------------------------------------------------------

def stamp(t):
    ms = round(t * 1000)
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def srt(path):
    """The captions, and the centre lines of B01 and B20, with film times."""
    cues = []
    for x in SCENES:
        for c in x.texts:
            if c.zone in ("CAP", "CENTRE", "CENTRE2"):
                cues.append((x.t0 + c.t0, x.t0 + c.t1, c.text))
    cues.sort()
    with open(path, "w", encoding="utf-8") as f:
        for i, (a, b, text) in enumerate(cues):
            if i + 1 < len(cues):
                b = min(b, cues[i + 1][0])
            f.write(f"{i + 1}\n{stamp(a)} --> {stamp(b)}\n{text}\n\n")
    return len(cues)


# ---- the check -------------------------------------------------------------------------------------------

def strings(x):
    """Every string of a scene that reaches the screen: (where, the source with its references, as printed)."""
    for c in x.texts:
        if c.src:
            yield f"{c.zone} at {c.t0}", c.src, f"{c.text} {c.label or ''}"
    for p in x.plates:
        yield f"plate {p.obj} at {p.t}", p.src, p.text


def loose_digits(src):
    """The digits of a text that are neither in a fact nor allowed."""
    src = _REF.sub("", src)
    for a in ALLOW:
        src = re.sub(a, "", src)
    return re.findall(r"\d[\d.,]*", src)


IDS = ([f"B{i:02d}" for i in range(1, 13)] + ["B12a", "B13"] + [f"B14{c}" for c in "abcdefghijklmn"]
       + [f"B{i}" for i in range(15, 21)])        # the film order


def check():
    """{rule: [faults]}."""
    r = {k: [] for k in ("facts", "film time", "rows", "camera", "reading", "zones", "digits", "words", "objects", "events",
                         "leads", "tables")}
    r["facts"] = facts.check()
    if [x.id for x in SCENES] != IDS:
        r["film time"].append(f"the scenes are {[x.id for x in SCENES]}, not {IDS}")
    t = 0.0
    for i, x in enumerate(SCENES):
        if abs(x.t0 - t) > 1e-9 or x.len != int(x.len):
            r["film time"].append(f"{x.id} starts at {x.t0}, and the one before it ends at {t}")
        t += x.len
        if i and SCENES[i - 1].end != x.start:
            r["film time"].append(f"{x.id} starts on {x.start}, and {SCENES[i - 1].id} ends on {SCENES[i - 1].end}")
        rows = sorted(x.rows.values())
        if rows[0][0] != 0 or rows[-1][1] != x.len or any(a[1] != b[0] for a, b in zip(rows, rows[1:])):
            r["rows"].append(f"{x.id}: the rows do not join up: {rows}")
        if x.air not in ("amber", "red-gold", "grey-blue", "town green", "violet", "machine blue"):
            r["rows"].append(f"{x.id}: no air {x.air!r}")

        for a, b in zip(x.keys, x.keys[1:]):
            if b.t <= a.t:
                r["camera"].append(f"{x.id}: two keys at {b.t}")
        if x.keys[0].t != 0 or x.keys[-1].t != x.len:
            r["camera"].append(f"{x.id}: the keys run from {x.keys[0].t} to {x.keys[-1].t}")
        for side, border, k in (("start", x.start, x.keys[0]), ("end", x.end, x.keys[-1])):
            pose = HANDOVER if border[0] == "handover" else REST.get(border[-1]) if border[0] == "rest" else None
            if border[0] == "rest" and pose is None:
                r["camera"].append(f"{x.id}: no rest pose {border[-1]!r}")
            if pose and tuple(k[1:]) != pose:
                r["camera"].append(f"{x.id}: does not {side} on its border {border}")

        caps = x.zone("CAP")
        for c in caps:
            n, have = len(c.text.replace("\n", " ")), c.t1 - c.t0
            need = max(MIN_READ, n / CPS)
            if have < need - 1e-6:
                r["reading"].append(f"{x.id} at {c.t0}: {n} characters need {need:.2f} s and have {have:.2f}: {c.text!r}")
            if c.text.count("\n") > 1 or max(map(len, c.text.split("\n"))) > LINE:
                r["reading"].append(f"{x.id} at {c.t0}: more than 2 lines of {LINE}: {c.text!r}")
        for a, b in zip(caps, caps[1:]):
            if b.t0 - a.t1 < GAP - 1e-6:
                r["reading"].append(f"{x.id} at {b.t0}: less than {GAP} s after the caption before it")

        for c in x.texts:
            if not 0 <= c.t0 < c.t1 <= x.len:
                r["zones"].append(f"{x.id}: {c.zone} from {c.t0} to {c.t1} in {x.len} s")
            if c.roll and c.roll[3].format(c.roll[1]) != c.text:
                r["zones"].append(f"{x.id}: {c.zone} runs to {c.roll[3].format(c.roll[1])!r} and stands on {c.text!r}")
            for d in x.texts:
                if d is not c and d.zone == c.zone and c.t0 <= d.t0 < c.t1:
                    r["zones"].append(f"{x.id}: two texts in {c.zone} at {d.t0}")
        tags = x.zone("TAG")
        for c in tags:
            for d in x.zone("TITLE"):
                if c.t0 < d.t1 and d.t0 < c.t1:
                    r["zones"].append(f"{x.id}: TAG {c.t0} to {c.t1} and TITLE {d.t0} to {d.t1} show at the same time (G4)")
        if [(c.t0, c.t1) for c in tags] != [(a, b) for a, b, _ in x.era]:
            r["zones"].append(f"{x.id}: the TAG texts and s.era do not match")

        for where, src, printed in strings(x):
            for d in loose_digits(src):
                r["digits"].append(f"{x.id} {where}: {d} is not a fact: {src!r}")
            for m in _REF.finditer(src):
                if facts.F[m.group(1)].value is None:
                    r["facts"].append(f"{x.id} {where}: {m.group(1)} has no value")
            low = printed.lower().replace("\n", " ")
            if "\u2014" in printed or "\u2013" in printed:
                r["words"].append(f"{x.id} {where}: a long dash")
            if BANNED.search(printed):
                r["words"].append(f"{x.id} {where}: {BANNED.search(printed).group(0)!r}")
            if re.search(r"\bnot\b[^.]*\bbut\b", low):
                r["words"].append(f"{x.id} {where}: 'not ... but'")
            if where.startswith("CAP"):
                if low.rstrip().endswith("?"):
                    r["words"].append(f"{x.id} {where}: ends in a question mark")
                parts = [p for p in re.split(r"[.!?:]\s+", low.strip(". ")) if p]
                if sum(len(p.split()) < 4 for p in parts) >= 3:
                    r["words"].append(f"{x.id} {where}: three short sentences")

        used = [(p.obj, "plate") for p in x.plates] + [(m.obj, "MUST_SEE") for m in x.see]
        used += [(k.target, "camera") for k in x.keys if isinstance(k.target, str)]
        r["objects"] += [f"{x.id}: {what} names {o!r}, which is not in OBJECTS" for o, what in used if o not in OBJECTS]
        # A new plate on an object takes the place of the old one, so the old one must have had time to be read.
        r["objects"] += [f"{x.id}: a second plate on {b.obj} at {b.t}, {b.t - a.t:.1f} s after the first" for i, b in enumerate(x.plates)
                         for a in x.plates[:i] if a.obj == b.obj and b.t - a.t < x.plate_min - 1e-6]

        times = [(m.t, f"MUST_SEE {m.obj}") for m in x.see] + [(p.t, f"plate {p.obj}") for p in x.plates]
        times += [(n.t + (n.n - 1) * n.gap, f"sound {n.name}") for n in x.sounds]
        r["events"] += [f"{x.id}: {what} at {at} is outside the scene" for at, what in times if not 0 <= at <= x.len]

        # A scene with no city in its music (the cues SHELF, TOWN and MACHINE) has no leads; a scene with leads fills its time.
        if x.leads and (x.leads[0].t0 != 0 or x.leads[-1].t1 != x.len):
            r["leads"].append(f"{x.id}: the leads do not run from 0 to {x.len}")
        for a, b in zip(x.leads, x.leads[1:]):
            if b.t0 < a.t1 - 1e-9:
                r["leads"].append(f"{x.id}: two leads at {b.t0}")
        r["leads"] += [f"{x.id}: lead {ld} is no doll" for ld in x.leads if not 0 <= ld.doll < len(facts.DOLLS)]

    for name, w in OBJECTS.items():
        if BANNED.search(f"{name} {w}"):
            r["words"].append(f"OBJECTS {name!r}: {BANNED.search(name + ' ' + w).group(0)!r}")
    if tuple(a - b for a, b, _ in TABLE_B10A) != facts.EXAMPLES["BF76"]:
        r["tables"].append("TABLE_B10A: lane 1 minus lane 2 is not the case A of BF76")
    if any(a != b for a, b, _ in TABLE_B08):
        r["tables"].append("TABLE_B08: lanes 1 and 2 are not twins in each world")
    if (B01_TILES.count(1), B01_TILES.count(-1), B01_TILES.count(0)) != (5, 3, 4):
        r["tables"].append("B01_TILES: not 5 gold, 3 black and 4 blank")
    for name, tab in TABLES.items():
        if len(tab) != 12 or any(len(w) != 3 for w in tab):
            r["tables"].append(f"TABLE_{name}: not 12 worlds of 3 lanes")
    for name, lead in (("B09A", 1), ("B09B", 0), ("B07", 0), ("B10Q", 0)):
        means = [facts.F[f"BF79.{name}.{j}"].value for j in (1, 2, 3)]
        if min(range(3), key=lambda j: means[j]) != lead:
            r["tables"].append(f"TABLE_{name}: lane {lead + 1} does not lead: {means}")
    return r


def main(argv):
    if argv[:1] == ["--srt"]:
        print(f"{srt(argv[1])} captions in {argv[1]}")
        return 0
    if argv[:1] == ["--list"]:
        for x in SCENES:
            d = facts.DOLLS[x.doll].city if x.doll is not None else "-"
            print(f"{x.id} {int(x.t0) // 60}:{int(x.t0) % 60:02d} {x.len:3d} s  {x.air:12} {d:15} {x.title}")
        print(f"length {int(LENGTH) // 60}:{int(LENGTH) % 60:02d}, {FRAMES:,} frames")
        return 0
    if argv[:1] == ["--scene"]:
        x = scene(argv[1])
        print(f"{x.id} {x.title}: film time {x.t0:.0f}, {x.len} s, {x.start} to {x.end}, doll {x.doll}, air {x.air}")
        for name in ("rows", "marks", "era", "tables"):
            print(name, getattr(x, name))
        for name in ("keys", "texts", "plates", "see", "sounds", "leads"):
            for item in getattr(x, name):
                print(" ", item)
        return 0
    faults = check()
    for rule, bad in faults.items():
        print(f"{'FAIL' if bad else 'ok  '} {rule}" + "".join(f"\n       {b}" for b in bad))
    print(f"{len(SCENES)} scenes, {LENGTH:.0f} s, {FRAMES:,} frames, {sum(len(x.zone('CAP')) for x in SCENES)} captions")
    return 1 if any(faults.values()) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
