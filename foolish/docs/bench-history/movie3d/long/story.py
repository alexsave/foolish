"""The timeline of the long cut: every caption, number, plate, trip, bead, camera key and sound time.

The scenes, the lettering pass, the score and the gates read it; STORYBOARD.md 6.1 describes the interface.
A time is in seconds from the scene start. Nothing here is drawn at random. Standard library only.

    python3 story.py                    the check: one line a rule, exit 1 on a fault
    python3 story.py --srt OUT.srt      the captions with film times
    python3 story.py --scene S07        one scene as text
    python3 story.py --list             the scene list

In a text `{F13.move}` is the fact with its unit and `{F13.move:n}` is the number alone (facts.py).
"""
import math
import os
import re
import sys
from collections import namedtuple

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import facts  # noqa: E402

FPS = 60
GAP = 0.3               # between two captions
CPS = 17                # characters a second in the reading rule
MIN_READ = 2.5          # the shortest caption, seconds
LINE = 60               # characters in a caption line
CARD_LINE = 22          # characters in a line of the build card
DIP = 0.4               # a dip to black, inside the scene at each side

Key = namedtuple("Key", "t az el dist target focal")
Text = namedtuple("Text", "zone t0 t1 text label roll colour src")
Plate = namedtuple("Plate", "t obj text src")
Card = namedtuple("Card", "t0 t1 name lines")           # lines: ((job, (line, ...)), ...)
Hop = namedtuple("Hop", "n colour t0 t1 frm to via name back")
See = namedtuple("See", "t obj")
Sound = namedtuple("Sound", "t name n gap")

# Digits that are not facts: names, the numbers of the trips, and the version numbers of the two demos.
ALLOW = [r"\bM\d{1,2}\b", r"\bTrips? \d+(?:, \d+)*(?: and \d+)?\.", r"\bCPU [01]\b", r"\bS3\b", r"^try [234]$",
         r"\bversion 42$", r"\bversion is still 41\b", r"\bOctober 2026\b"]

HANDOVER = (-4, 13, 7.8, (0.1, 0.3, 1.2), 33)
REST = {
    "R1": (-12, 6, 7.2, (1.35, 0, 1.25), 42),
    "R2": (0, 12, 7.8, (0, 0, 1.6), 36),
    "R18": (-30, 20, 2.6, "station1", 40),
    "R19": (40, 34, 6.0, "post1", 34),
    "R22": (30, 12, 6.6, "doll", 37),
}
WIDE = (0, 36, 9.2, (0.3, 0.2, 0.6), 30)                # the town from above, for the trips
WIDE_R = (0, 36, 9.2, (0.85, 0.2, 0.6), 30)             # the same, with the sign of Postgres clear of a wide second number
WIDE_C = (0, 36, 9.2, (0.5, 0.1, 0.8), 30)              # the same for layout C
STAGE = (-8, 34, 3.4, (0, 0, 1.35), 42)                 # layout M, inside a blue doll
LEFT = (16, 24, 5.2, (1.2, 0, 1.3), 38)                 # the stage on the left half, for the build card
LEFT_T = (10, 32, 10.5, (2.4, 0.2, 0.6), 30)            # the same for the town and layout C
PUNCH = (24, 26, 2.6, "punch", 50)

OBJECTS = {
    # shared
    "doll": "the doll of the scene's build, at the rig origin", "ace": "the hero card", "phoneA": "Player A's phone",
    "phoneB": "Player B's phone", "seed": "the C kernel", "icons": "the four job icons on the rail",
    "table": "the game table inside the doll", "blocks": "the row of byte blocks",
    # S01 to S04
    "dolls": "the 14 dolls on the spiral", "m0": "the M0 doll", "seal": "the wax seal on the card's back",
    "ledger": "the ledger book", "screenA": "phone A's screen", "screenB": "phone B's screen", "organ": "the barrel organ",
    "grid": "the 96 small tables", "lantern_near": "the lantern of the server's region", "lantern_far": "the lantern of the other coast",
    "roll": "the punched roll", "clock": "the 1 second clock inside M0", "tray": "the out-tray under the clock",
    # layout T2, the town
    "kong": "Kong, the gateway arch", "gotrue": "GoTrue, the guard booth", "postgrest": "PostgREST",
    "postgres": "Postgres, the drum", "game_logs": "the paper stack", "realtime": "Realtime, the bell tower",
    "cron": "pg_cron, the clock post", "padlock": "the game_locks padlock", "padlock2": "the bot_locks padlock",
    "dial": "the version dial on the drum", "seven": "the second card, the seven of spades", "queue": "the head of the queue at Kong",
    "bot_token": "the grey bot loop token", "beads": "the beads that fall", "bells": "the three bells on one bar",
    "rulebook": "the paper rule book", "scroll": "the paper scroll of JSON text", "frames": "the two player_views frames",
    "outputs": "the four things that the kernel makes", "state_block": "the brass block of the state", "line": "the boards that wait at the tower",
    "bots": "the six city bots", "bell_a": "the bell of seat A", "bell_b": "the bell of seat B", "bell_s": "the bell of the spectators",
    "block_attack": "the kind block", "block_count": "the count block", "block_card": "the card block",
    "output_state": "the state block", "output_a": "seat A's board", "output_b": "seat B's board", "output_push": "the push chip",
    # layout C, the call
    "url": "the Function URL ring", "dynamodb": "DynamoDB, the hexagon stack", "gateway": "API Gateway, the turnstile",
    "iot": "IoT Core, the ringed ball", "boards": "the flat fronts of the town", "other_games": "the cards from other games", "dropped": "the dropped pushes", "c_base": "the program of M8", "outline": "the gold outline of the absent doll",
    "doll2": "the second copy of the doll", "wheel": "the vault wheel", "stamp": "the hand stamp", "rails": "the three lanes", "lane_a": "Player A's lane",
    "lane_b": "Player B's lane", "lane_s": "the spectators' lane", "pawns": "the spectators",
    "tiles": "the strip of 19 tiles", "way_in": "the 14 amber tiles", "program": "the 5 gold tiles",
    # layout M, the machine
    "door": "the door, port 8080", "loop": "the loop ring", "carriage": "the carriage on the loop ring", "worker1": "request worker 1",
    "worker2": "request worker 2", "drum": "SQLite", "press": "the group commit press", "card_tray2": "the second card's tray",
    "wal": "the write-ahead log tray", "checkpointer": "the checkpointer", "hub": "the push hub", "punch": "the punch head of the tape",
    "tape": "the journal", "flusher": "the journal flusher", "shelf": "the shelf of game tables", "frame": "the framed full board",
    "chip": "the move chip", "keys": "the two board check keys", "phone_seed": "the kernel inside phone B", "post0": "the post CPU 0",
    "post1": "the post CPU 1", "collar": "the CRC-32C collar", "pile": "the frames on the floor", "tablet": "Player B's dashboard",
    "stopwatch": "the stopwatch on the loop ring", "chip2": "the push of the next move",
    # the room and the end
    "phone_glass": "the phone with the glass back", "cloudfront": "the lacquer gate", "road": "the road", "room": "the round room",
    "job_worker": "the job worker", "chest": "the chest S3", "station1": "the door station", "station2": "the mirror",
    "station3": "the shelf station", "station4": "the kernel station", "station5": "the tape station", "station6": "the bench with two trays",
    "station7": "the door from inside", "glass_table": "the copy of the game", "j_block": "the block J", "bundles": "the three bundles",
    "reel": "the film reel", "cut_record": "the record that is not whole", "disc": "the disc under the floor", "sliver": "the red sliver",
    "ring": "the ring from above", "socket_tag": "the tag on the door station", "answer_blocks": "the 7 blocks of the answer",
    "record_header": "the 8 header blocks on the tape", "record_body": "the 18 record blocks on the tape",
    "block_format": "the format block", "block_game": "the 7 game blocks", "block_version": "the 4 version blocks",
    "block_move": "the 3 move blocks", "cast_version": "the version blocks of both chips", "cast_move": "the move blocks of both chips",
    "cast_cards": "the empty group of new cards on both chips", "cast_check": "the check blocks of both chips", "ruler": "the ruler", "stack13": "the stack of M13",
    # I01, the iMessage game
    "no_server": "the gold ring where the server stands in the other scenes", "glassA": "Player A's glass phone", "glassB": "Player B's glass phone",
    "boardA": "the board in phone A", "boardB": "the board in phone B", "kernelA": "the kernel in phone A", "kernelB": "the kernel in phone B",
    "ace10": "the ace of hearts of move 10", "menu": "the list of next moves", "wheel10": "the wheel of move 10", "pointer": "the pointer of the wheel",
    "wheels": "the row of 81 wheels", "gold_line": "the gold parts of the 81 wheels in one line", "number": "the strip with the 92 digits", "code_blocks": "the 38 blocks of the number",
    "head_blocks": "the 84 blocks of header and names", "bubble": "the message", "carrier": "the closed box of Apple",
}
for _k in range(14):
    OBJECTS[f"ruler{_k}"] = f"M{_k} on the ruler"
    OBJECTS[f"stack{_k}"] = f"the stack of M{_k}"
    OBJECTS[f"label{_k}"] = f"the count of M{_k} in the finale"
    OBJECTS[f"doll {_k}"] = f"the M{_k} doll"

_REF = re.compile(r"\{([FB][\w.]+)(:n)?\}")


def say(src):
    """The text as printed: each {F..} is replaced by its fact."""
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


def two_digits(x):
    """4,267 is 4,300 and 24.4 is 24."""
    p = 10 ** max(0, math.floor(math.log10(x)) - 1)
    return f"{int(x / p + 0.5) * p:,}"


_TOWN = {"gotrue": ("kong",), "postgres": ("kong", "postgrest"), "game_logs": ("kong", "postgrest"), "realtime": ("kong",)}


def _dest(name):
    """Where a trip of facts.TRIPS goes, and its way points."""
    if name.startswith("GoTrue"):
        to = "gotrue"
    elif "game_logs" in name:
        to = "game_logs"
    elif "broadcast" in name:
        to = "realtime"
    elif name.startswith("POST to phone"):
        return "phone" + name[-1], ("gateway",)
    elif name.startswith("publish"):
        return "iot", ()
    elif name.startswith(("Query", "Transact", "Update")):
        return "dynamodb", ()
    else:
        to = "postgres"
    return to, _TOWN[to]


class Scene:
    def __init__(self, sid, title, length, k, start, end, act):
        self.id, self.title, self.len, self.k, self.start, self.end, self.act = sid, title, length, k, start, end, act
        self.t0 = 0.0
        self.rows, self.keys, self.texts, self.plates, self.card = {}, [], [], [], None
        self.hero, self.studs, self.hops, self.demo, self.marks = None, {}, [], [], {}
        self.see, self.sounds, self.rail, self._caps = [], [], None, []

    frames = property(lambda self: round(self.len * FPS))

    def zone(self, name, t=None):
        """The texts of one zone, or those on screen at t."""
        return [x for x in self.texts if x.zone == name and (t is None or x.t0 <= t < x.t1)]

    # -- the writers, used below only --

    def row(self, name, t0, t1):
        self.rows[name] = (t0, t1)

    def key(self, t, pose):
        self.keys.append(Key(t, *pose))

    def cap(self, t0, src, t1=None):
        self._caps.append((t0, t1, src))

    def text(self, zone, t0, t1, src, label=None, roll=None, colour="gold"):
        self.texts.append(Text(zone, t0, t1, say(src), say(label) if label else None, roll, colour, src + (label or "")))

    def num(self, slot, t0, t1, src, label=None, roll=1.2):
        """A large number that counts up from 0 in `roll` seconds."""
        fid = _REF.search(src).group(1)
        v = facts.F[fid].value
        shown = facts.F[fid].num
        places = len(shown.split(".")[1]) if "." in shown else 0
        self.text(f"NUM{slot}", t0, t1, src, label, (0, v, roll, f"{{:,.{places}f}} {facts.F[fid].unit}") if roll else None,
                  "gold" if slot == 1 else "era")

    def plate(self, t, obj, src):
        self.plates.append(Plate(t, obj, say(src), src))

    def head(self, t=1.6):
        b = facts.BUILDS[self.k]
        self.text("TAG", t, self.len - 0.4, b.name, colour="era")
        self._title = t + 0.2
        self.text("DATE", t + 0.4, self.rows["card"][0], b.date, colour="cream")

    def build_card(self, check, play, keep, tell, trips=None, name=None):
        """The card of a build. trips and name are for a scene that has no build, as I01."""
        t0, t1 = self.rows["card"]
        red, amber = (len(x) for x in facts.TRIPS[self.k]) if trips is None else (0, 0)
        if trips is not None:
            pass
        elif red + amber == 0:
            trips = "{B%d.all:n}" % self.k
        elif amber == 0:
            trips = "{B%d.red:n}: the answer waits for them all" % self.k
        else:
            trips = "{B%d.red:n} the answer waits for, {B%d.amber:n} it does not" % (self.k, self.k)
        src = (("CHECK", check), ("PLAY", play), ("KEEP", keep), ("TELL", tell), ("TRIPS", trips))
        self.card = Card(t0, t1, name or facts.NAMES[self.k], tuple((j, tuple(wrap(say(s), CARD_LINE).split("\n"))) for j, s in src))
        self._card_src = src
        self.sound(t0 + 0.2, "note", 5, 0.45)

    def trips(self, colour, times):
        """The trips of facts.TRIPS in their order, each with its (t0, t1)."""
        names = facts.TRIPS[self.k][0 if colour == "red" else 1]
        for i, (t0, t1) in enumerate(times):
            name = names[i] if i < len(names) else "a trip that facts.py does not know"
            to, via = _dest(name)
            self.hops.append(Hop(i + 1, colour, round(t0, 3), round(t1, 3), "doll", to, via, name, True))

    def fly(self, t0, t1, frm, to, name, via=(), back=False):
        self.demo.append(Hop(0, "plain", t0, t1, frm, to, via, name, back))

    def must(self, *pairs):
        self.see += [See(t, o) for t, o in pairs]

    def sound(self, t, name, n=1, gap=0.0):
        self.sounds.append(Sound(t, name, n, gap))

    def slowed(self, t0, t1, ms, shown=None):
        """The time plate: the screen time over the real time, to two digits (STORYBOARD 4.7)."""
        a, b = shown or (t0, t1)
        self._slow = (t1 - t0) * 1000 / ms
        self.texts.append(Text("PLATE", a, b, f"slowed {two_digits(self._slow)} times", None, None, "cream", ""))

    def done(self):
        starts = sorted(self._caps)
        for i, (t0, t1, src) in enumerate(starts):
            end = t1 or max((b for a, b in self.rows.values() if a <= t0 < b), default=self.len)
            if self.end[0] == "black":
                end = min(end, self.len - DIP)
            if i + 1 < len(starts):
                end = min(end, round(starts[i + 1][0] - GAP, 3))
            self.texts.append(Text("CAP", t0, end, wrap(say(src)), None, None, "cream", src))
        if hasattr(self, "_title"):
            self.text("TITLE", self._title, self.len - 0.4, self.title)
        for h in self.hops:
            self.sound(h.t1, "trip")
        if "KEEP" in self.studs and self.k is not None:
            self.sound(self.studs["KEEP"], "stamp")
        if self.start[0] == "handover":
            self.sound(0.4, "pop")
        self.texts.sort(key=lambda x: (x.t0, x.zone))
        self.sounds.sort()
        self.keys.sort(key=lambda x: x.t)


SCENES = []


def new(sid, title, length, k, start, end, act):
    if SCENES:
        SCENES[-1].done()
    s = Scene(sid, title, length, k, start, end, act)
    SCENES.append(s)
    return s


def unpack(s):
    s.row("unpack", 0.0, 1.5)
    s.key(0.0, HANDOVER)
    s.key(1.5, HANDOVER)


BLACK = ("black",)

# ==== act I ==========================================================================================

s = new("S01", "One tap", 24, None, BLACK, ("rest", "R1"), 1)
s.row("fan", 0.0, 3.0)
s.row("flick", 3.0, 5.0)
s.row("slow", 5.0, 9.0)
s.row("drift", 9.0, 14.5)
s.row("numbers", 14.5, 19.5)
s.row("to_m0", 19.5, 24.0)
s.key(0.0, (-30, 3, 1.2, "ace", 85))
s.key(3.0, (-30, 3, 1.2, "ace", 85))
s.key(5.0, (-30, 5, 1.8, "ace", 70))
s.key(9.0, (60, 8, 2.6, "ace", 50))
s.key(14.5, (72, 8, 2.3, "ace", 50))
s.key(24.0, REST["R1"])
s.text("CENTRE", 5.6, 8.8, "How your move is handled")          # Alex wrote this line
s.cap(9.2, "Between your tap and your friend's screen, a server does its work.")
s.text("NUM1", 14.5, 16.4, "{F10.crank}", "the first server", (0, facts.F["F10.crank"].value, 0.8, "{:,.1f} moves/s"))
s.text("NUM1", 16.5, 19.5, "{F23.crank}", "the last one",
       (facts.F["F10.crank"].value, facts.F["F23.crank"].value, 1.6, "{:,.0f} moves/s"))
s.cap(14.7, "The first server played {F10.crank:n} moves a second. The last one plays {F23.crank:n}.")
s.cap(19.7, "The last one runs on a computer that costs about {F106}.")
s.fly(3.2, 24.0, "phoneA", "m0", "the ace", back=False)
s.must((4, "ace"), (8, "ace"), (12, "ace"), (23, "m0"))
s.sound(0.6, "music box")
s.sound(1.2, "card fan")
s.sound(3.2, "card play")
s.sound(16.5, "wood roll", 24, 0.065)
s.sound(18.1, "bell")

s = new("S02", "The four jobs", 42, None, ("rest", "R1"), ("rest", "R2"), 1)
s.row("arrive", 0.0, 4.0)
s.row("check", 4.0, 11.0)
s.row("play", 11.0, 19.0)
s.row("keep", 19.0, 26.0)
s.row("tell", 26.0, 36.0)
s.row("rest", 36.0, 42.0)
s.key(0.0, REST["R1"])
s.key(3.5, (0, 10, 6.4, (0, 0, 1.5), 40))
s.key(6.0, (-10, 8, 3.2, "ace", 50))
s.key(11.0, (-8, 8, 3.2, "ace", 50))
s.key(13.0, (6, 30, 3.4, (0, 0, 1.4), 42))
s.key(26.0, (6, 30, 3.4, (0, 0, 1.4), 42))
s.key(28.0, (0, 14, 7.6, (0, -0.6, 1.0), 36))
s.key(30.0, (8, 14, 3.4, "phoneB", 42))
s.key(31.4, (8, 14, 3.4, "phoneB", 42))
s.key(33.4, (-8, 14, 3.4, "phoneA", 42))
s.key(35.6, (-8, 14, 3.4, "phoneA", 42))
s.key(42.0, REST["R2"])
s.cap(0.3, "Every server must do four jobs for this card.")
s.cap(4.2, "CHECK: find who sent this move.")
s.cap(11.2, "PLAY: apply the rules and make the new board.")
s.cap(19.2, "KEEP: save the game, in memory or on disk.")
s.cap(26.3, "TELL: show the move to the other seats.")
s.cap(30.8, "Each seat sees only its own cards.")
s.cap(36.2, "You'll see how each build did them.")
for t, obj, word in ((4.6, "icon check", "CHECK"), (11.6, "icon play", "PLAY"), (19.6, "icon keep", "KEEP"), (26.2, "icon tell", "TELL")):
    OBJECTS[obj] = f"the job icon {word}"
    s.plate(t, obj, word)
s.studs = {"CHECK": 7.4, "PLAY": 16.1, "KEEP": 24.4, "TELL": 29.4}
s.marks = {"ledger_line": 22.0, "boards_leave": 27.6, "icons_turn": 38.0}
s.fly(27.6, 29.4, "doll", "phoneB", "board for seat B")
s.fly(27.6, 29.4, "doll", "phoneA", "board for seat A")
s.must((7, "seal"), (14, "table"), (22, "ledger"), (30, "screenB"), (33.5, "screenA"), (39, "icons"))
s.sound(7.2, "stamp")
s.sound(13.4, "card place")
s.sound(22.0, "pen")
s.sound(24.4, "book")
s.sound(26.6, "bell")
s.sound(27.6, "card deal", 2, 0.15)

s = new("S03", "The test", 34, None, ("rest", "R2"), BLACK, 1)
s.row("rise", 0.0, 6.0)
s.row("human_pace", 6.0, 14.0)
s.row("full_crank", 14.0, 21.0)
s.row("two_places", 21.0, 28.0)
s.row("roll", 28.0, 34.0)
s.key(0.0, REST["R2"])
s.key(5.0, (-14, 32, 9.5, (0.4, -0.4, 0.3), 32))
s.key(14.0, (-8, 32, 9.5, (0.6, -0.4, 0.3), 32))
s.key(16.0, (-6, 40, 8.6, "grid", 32))
s.key(21.0, (-4, 40, 8.6, "grid", 32))
s.key(24.5, (10, 26, 12, (1.5, -1.2, 0.3), 30))
s.key(27.5, (10, 26, 12, (1.5, -1.2, 0.3), 30))
s.key(30.5, (-20, 28, 2.4, "roll", 50))
s.key(34.0, (-20, 28, 2.4, "roll", 50))
s.text("TITLE", 0.6, 33.6, s.title)
s.cap(0.8, "One test plays every build: {F03.games}, {F03.seats}.")
s.num(1, 6.6, 14.0, "{F01}", "offered at human pace")
s.cap(6.2, "Human pace: each seat thinks {F02.lo:n} to {F02.hi:n} seconds. That is {F01:n} moves a second.")
s.cap(14.2, "Full load: no think time. The server gets moves as fast as it can take them.")
s.plate(21.6, "lantern_near", "same region")
s.plate(24.0, "lantern_far", "other coast: about +{F05}")
s.cap(21.2, "The test listens from the server's region, and from the other coast, about {F05} away.")
s.plate(28.6, "roll", "seed {F08}")
s.cap(28.2, "Every build gets the same moves: {F04.runs} of {F04.window} for each build.")
s.marks = {"hops_per_second": facts.F["F01"].value}
s.must((3, "organ"), (10, "grid"), (17, "grid"), (25, "lantern_near"), (25, "lantern_far"), (31, "roll"))
s.sound(0.4, "bellows")
s.sound(6.0, "organ slow")
s.sound(14.0, "organ fast")
s.sound(21.6, "bell")
s.sound(24.0, "bell")

# ==== act II =========================================================================================

s = new("S04", "One process and a timer", 50, 0, BLACK, ("handover", 0), 2)
s.row("open", 0.0, 5.0)
s.row("move_in", 5.0, 9.0)
s.row("move_play", 9.0, 12.5)
s.row("restart", 12.5, 17.5)
s.row("tick", 17.5, 30.0)
s.row("full_crank", 30.0, 40.0)
s.row("card", 40.0, 46.0)
s.row("close", 46.0, 50.0)
s.key(0.0, (0, 12, 7.8, (0, 0, 1.3), 36))
s.key(4.5, (4, 30, 3.6, (0, 0, 1.4), 42))
s.key(6.0, (-6, 26, 6.4, (-0.8, -0.8, 1.0), 38))
s.key(9.0, (4, 30, 3.6, (0, 0, 1.4), 42))
s.key(17.0, (4, 30, 3.6, (0, 0, 1.4), 42))
s.key(19.0, (-12, 22, 3.2, "clock", 42))
s.key(27.0, (-12, 22, 3.2, "clock", 42))
s.key(29.0, (6, 26, 6.4, (0.8, -0.6, 1.1), 38))
s.key(39.0, (6, 26, 5.4, (0, 0, 1.3), 38))
s.key(41.0, LEFT)
s.key(46.0, LEFT)
s.key(50.0, HANDOVER)
s.head(0.6)
s.plate(1.2, "doll", "Node, Express")
s.plate(2.6, "table", "every game, in memory")
s.plate(3.6, "clock", "{F51:n} s timer")
s.plate(5.2, "ace", "{F50}")
s.cap(0.8, "M0 is one Node process. It holds every game in memory.")
s.cap(5.2, "There is no login check. The request names its own player.")
s.cap(9.2, "PLAY: TypeScript rules change the game in place.")
s.cap(12.7, "KEEP: memory only. A restart loses every game.")
s.cap(18.0, "TELL: each new board waits for the next tick of a {F51:n} second timer.")
s.cap(24.5, "Player B waits half a second at the median, and up to one second.")
s.cap(30.2, "At full load the server plays {F10.crank:n} moves a second: the other seat cannot answer before the tick.")
s.hero = (5.0, 11.5)
s.slowed(5.0, 11.5, facts.F["F10.move"].value, shown=(5.4, 12.3))
s.text("PLATE", 18.0, 30.0, "real time", colour="cream")
s.num(1, 9.6, 30.0, "{F10.move}", "median move, same region")
s.num(2, 20.0, 29.8, "{F30}", "median push")
s.num(2, 30.4, 40.0, "{F10.crank}", "at full load")
s.studs = {"PLAY": 9.8, "KEEP": 13.0, "TELL": 21.4}
s.marks = {"stud_keep_half": 13.0, "answer": 11.5, "restart": 14.0, "restored": 16.8, "first_tick": 19.8, "tick_s": facts.F["F51"].value}
s.fly(5.2, 9.0, "phoneA", "doll", "POST /attack")
s.fly(10.2, 11.5, "doll", "phoneA", "the answer")
s.fly(19.8, 21.4, "tray", "phoneB", "board for seat B")
s.build_card("none", "TypeScript, in the process", "memory", "a {F51:n} s timer, full boards as JSON")
s.must((10, "table"), (20.6, "clock"), (26, "tray"), (29, "phoneB"))
s.sound(5.2, "card play")
s.sound(9.0, "card place")
s.sound(14.0, "knock")
s.sound(18.8, "tick", 21, 1.0)

# ==== act III ========================================================================================

s = new("S05", "Supabase", 83, 1, ("handover", 0), ("handover", 1), 3)
unpack(s)
s.row("town", 1.5, 16.0)
s.row("trips_1_4", 16.0, 27.4)
s.row("play", 27.4, 31.4)
s.row("save", 31.4, 36.2)
s.row("unlock", 36.2, 38.2)
s.row("tell", 38.2, 43.6)
s.row("answer", 43.6, 45.0)
s.row("bot_loop", 45.0, 53.0)
s.row("queue", 53.0, 65.0)
s.row("patch", 65.0, 73.0)
s.row("card", 73.0, 79.0)
s.row("necklace", 79.0, 83.0)
s.key(4.0, (-24, 30, 9.5, (0.3, 0.4, 0.8), 30))
s.key(14.5, (18, 30, 9.0, (0.6, 0.4, 0.8), 30))
s.key(16.4, WIDE)
s.key(27.2, (10, 36, 9.2, (0.3, 0.2, 0.6), 30))
s.key(28.6, (4, 34, 4.2, (0, 0, 1.4), 40))
s.key(30.6, (4, 34, 4.2, (0, 0, 1.4), 40))
s.key(32.0, WIDE)
s.key(38.2, WIDE)
s.key(43.0, (-6, 34, 8.4, (0.9, -0.2, 0.6), 30))
s.key(45.6, (0, 40, 9.4, (0.3, 0.2, 0.6), 30))
s.key(52.6, (0, 40, 9.4, (0.3, 0.2, 0.6), 30))
s.key(55.5, (0, 52, 11, (0, -1.6, 0.3), 30))
s.key(64.6, (0, 52, 11, (0, -1.6, 0.3), 30))
s.key(67.0, (20, 30, 6.0, "phoneB", 36))
s.key(72.4, (20, 30, 6.0, "phoneB", 36))
s.key(74.4, LEFT_T)
s.key(79.0, LEFT_T)
s.key(83.0, HANDOVER)
s.head()
s.text("NOTE", 1.8, 81.6, "Shown with one patch. As shipped, no game started.", colour="cream")
for t, obj, words in ((2.0, "doll", "edge function (Deno)"), (3.0, "kong", "Kong: the gateway"), (5.2, "gotrue", "GoTrue: checks tokens"),
                      (7.4, "postgrest", "PostgREST: HTTP to SQL"), (9.6, "postgres", "Postgres: the game, in {F53}"),
                      (10.4, "padlock", "game_locks"), (10.8, "padlock2", "bot_locks"), (12.2, "realtime", "Realtime: the push")):
    s.plate(t, obj, words)
    if obj not in ("doll", "padlock", "padlock2"):
        s.sound(t, "thud")
        s.must((t + 1.0, obj))
s.cap(3.4, "M1 moves the game to Supabase, on the free plan.")
s.cap(7.9, "Each service is its own program. The function talks to each one over {F52}.")
s.cap(12.8, "One function for each action: attack, cover, pass.")
s.cap(16.2, "Trip 1. GoTrue checks the token.", 18.7)
s.cap(19.0, "Trip 2. Insert the lock row.", 21.5)
s.cap(21.8, "Trip 3. Read the lock back.", 24.3)
s.cap(24.6, "Trip 4. Load the game from {F53}.", 27.1)
s.cap(27.4, "PLAY: {F55} rules. Then the game is copied as JSON text.")
s.cap(31.4, "Trips 5, 6 and 7. Save the game: three writes.")
s.cap(36.2, "Trip 8. Delete the lock.", 38.7)
s.cap(39.0, "Trips 9, 10 and 11. One broadcast for each listener, in turn.")
s.cap(45.2, "Then the bot loop runs: {B1.amber:n} more trips, in a game that has no bots.")
s.cap(53.2, "With {F03.games}, the calls queue at the gateway: {F32.lo:n} to {F32.hi} for each call.")
s.cap(58.1, "The token check alone takes {F33}.")
s.cap(61.4, "The SQL itself takes {F34.lo:n} to {F34.hi}.")
s.cap(64.6, "The games share one list of messages.", 67.1)
s.cap(67.4, "As shipped, another game's bot loop cleared it.")
s.cap(70.5, "The patch takes the message out at once.")
s.cap(79.7, "One bead is one trip.\nRed: the answer waits for it.")
s.hero = (16.0, 44.8)
s.slowed(16.0, 44.8, facts.F["F11.move"].value)
s.trips("red", [(16.2 + 2.8 * i, 19.0 + 2.8 * i) for i in range(4)] + [(31.4 + 1.6 * i, 33.0 + 1.6 * i) for i in range(3)]
        + [(36.2, 38.2)] + [(38.2 + 1.8 * i, 40.0 + 1.8 * i) for i in range(3)])
s.trips("amber", [(45.2 + 0.64 * i, 45.84 + 0.64 * i) for i in range(10)])
s.fly(43.6, 44.8, "doll", "phoneA", "the answer")
s.fly(39.1, 40.4, "realtime", "phoneA", "board for seat A")
s.fly(40.9, 42.2, "realtime", "phoneB", "board for seat B")
s.num(1, 44.0, 73.0, "{F11.move}", "median move, in the one run of three that moved")
s.num(2, 54.0, 73.0, "{F11.pace}", "of the {F01:n} offered")
s.studs = {"CHECK": 19.0, "PLAY": 30.6, "KEEP": 36.2, "TELL": 42.2}
s.rail = (15.6, 73.0)
s.marks = {"padlock_shut": 20.4, "copy_json": 30.6, "padlock_open": 37.2, "threads_fade": 45.0,
           "necklace": 79.4}
s.build_card("GoTrue, one trip", "TypeScript rules", "Postgres, behind a lock row", "Realtime, three POSTs in a row")
s.must((20.6, "padlock"), (37.6, "padlock"), (39.1, "realtime"), (42.4, "phoneB"), (59, "queue"))
s.sound(20.4, "padlock")
s.sound(37.2, "padlock")
s.sound(28.8, "paper")
s.sound(39.1, "bell", 3, 1.8)
s.sound(44.8, "card deal")

s = new("S06", "Ten trips fewer", 22, 2, ("handover", 1), ("handover", 2), 3)
unpack(s)
s.row("fewer", 1.5, 8.0)
s.row("hero", 8.0, 15.0)
s.row("card", 15.0, 19.0)
s.row("necklace", 19.0, 22.0)
s.key(3.2, (0, 34, 9.2, (0.3, 0.2, 0.6), 30))
s.key(15.0, (4, 34, 9.2, (0.3, 0.2, 0.6), 30))
s.key(16.2, LEFT_T)
s.key(19.0, LEFT_T)
s.key(22.0, HANDOVER)
s.head()
s.plate(5.7, "game_logs", "game_logs")
s.cap(2.0, "In M2, a human move no longer starts the bot loop.", 5.1)
s.cap(5.4, "A new table records each move.")
s.cap(8.2, "The answer no longer waits for the broadcasts.")
s.hero = (8.0, 13.9)
s.slowed(8.0, 13.9, facts.F["F12.move"].value)
s.trips("red", [(8.3 + 0.56 * i, 8.86 + 0.56 * i) for i in range(9)])
s.trips("amber", [(13.4, 14.1), (13.4, 14.1), (14.1, 14.7)])
s.fly(13.3, 13.9, "doll", "phoneA", "the answer")
s.num(1, 8.6, 15.0, "{F12.move}", "median move")
s.num(2, 10.0, 15.0, "{F35.M2}", "in the function. It was {F35.M1:n}.")
s.studs = {"CHECK": 8.86, "PLAY": 10.6, "KEEP": 12.22, "TELL": 14.3}
s.rail = (8.0, 15.0)                  # the scene itself shows the beads of M1 before that
s.marks = {"beads_fall": 3.4, "necklace": 19.4}
s.build_card("GoTrue, one trip", "TypeScript rules, a faster copy", "Postgres, behind a lock row", "Realtime, three POSTs")
s.must((4, "beads"), (6.8, "game_logs"), (14, "realtime"))
s.sound(3.6, "beads roll")
s.sound(13.75, "bell", 2, 0.04)
s.sound(14.4, "bell")

s = new("S07", "From locks to version numbers", 56, 3, ("handover", 2), ("handover", 3), 3)
unpack(s)
s.row("to_drum", 1.5, 5.0)
s.row("demo_lock", 5.0, 19.0)
s.row("demo_number", 19.0, 34.0)
s.row("hero", 34.0, 44.0)
s.row("cron", 44.0, 47.5)
s.row("card", 47.5, 52.0)
s.row("necklace", 52.0, 56.0)
DRUM = (34, 28, 4.6, (3.3, 1.7, 1.0), 36)
s.key(4.2, DRUM)
s.key(32.8, (30, 28, 4.6, (3.3, 1.7, 1.0), 36))
s.key(34.8, WIDE_R)
s.key(43.6, WIDE_R)
s.key(45.2, (-20, 30, 6.5, "cron", 34))
s.key(47.2, (-20, 30, 6.5, "cron", 34))
s.key(48.6, LEFT_T)
s.key(52.0, LEFT_T)
s.key(56.0, HANDOVER)
s.head()
s.cap(1.8, "M3: two moves can reach one game at the same time.")
s.cap(5.3, "Before: a lock row guards the game. A second move must wait and try again.")
s.cap(12.0, "Up to {F54.tries}, each wait longer than the one before.")
s.cap(19.3, "Now the game row has a version number.")
s.cap(23.4, "A commit says: write only if the version is still 41.")
s.cap(28.6, "The second move loads the game again and tries again. A human move holds no lock.")
s.cap(34.2, "CHECK: the function verifies the token itself, with {F63}.")
s.cap(39.5, "After each move a bot loop runs: {B3.amber_loop:n} more trips, with no bots in the game.")
s.cap(44.2, "pg_cron wakes the bots every {F59.cron}.")
for t, words in ((8.6, "try 2"), (11.0, "try 3"), (14.0, "try 4")):
    s.plate(t, "seven", words)
s.plate(20.6, "dial", "WHERE version = expected")
s.plate(44.6, "cron", "pg_cron")
s.marks = {"padlock_shut": 6.4, "bounce": 7.6, "bounce2": 9.8, "bounce3": 12.6, "ace_done": 15.6, "padlock_open": 15.8, "seven_in": 17.0,
           "locks_leave": 19.4, "dial_up": 20.4, "dial_42": 25.6, "seven_refused": 27.6, "seven_reload": 29.2, "dial_43": 32.2,
           "booth_dark": 34.8, "dial_turn": 38.8, "versions": (41, 42, 43), "necklace": 52.4}
s.hero = (34.0, 42.0)
s.slowed(34.0, 42.0, facts.F["F13.move"].value, shown=(34.4, 44.0))
s.trips("red", [(35.2, 36.8), (37.8, 39.4), (39.5, 41.1)])
s.trips("amber", [(42.0, 42.6), (42.0, 42.6), (42.6, 43.1)] + [(42.4 + 0.3 * i, 42.7 + 0.3 * i) for i in range(5)])
s.fly(41.2, 42.0, "doll", "phoneA", "the answer")
s.num(1, 35.0, 47.5, "{F13.move}", "median move")
s.num(2, 36.5, 47.5, "{F13.pace}", "at human pace, of {F01:n}")
s.studs = {"CHECK": 34.8, "PLAY": 37.6, "KEEP": 39.4, "TELL": 42.8}
s.rail = (35.2, 47.5)
s.build_card("the function, with a public key", "TypeScript rules", "Postgres, one fenced transaction", "Realtime, three POSTs")
s.must((8, "padlock"), (14, "seven"), (22, "dial"), (26, "dial"), (31, "dial"), (35, "gotrue"), (38.6, "dial"))
s.sound(6.4, "padlock")
s.sound(7.6, "knock")
s.sound(9.8, "knock")
s.sound(12.6, "knock")
s.sound(15.8, "padlock")
s.sound(25.6, "dial")
s.sound(27.6, "buzz")
s.sound(32.2, "dial")
s.sound(38.8, "dial")
s.sound(42.3, "bell", 2, 0.04)
s.sound(42.9, "bell")
s.sound(45.8, "tick")

s = new("S08", "One call for three broadcasts", 20, 4, ("handover", 3), ("handover", 4), 3)
unpack(s)
s.row("bells", 1.5, 7.0)
s.row("hero", 7.0, 13.0)
s.row("card", 13.0, 17.0)
s.row("necklace", 17.0, 20.0)
s.key(3.0, (-22, 26, 5.0, (2.7, -1.2, 0.62), 36))
s.key(6.6, (-22, 26, 5.0, (2.7, -1.2, 0.62), 36))
s.key(7.8, WIDE_R)
s.key(12.8, WIDE_R)
s.key(14.0, LEFT_T)
s.key(17.0, LEFT_T)
s.key(20.0, HANDOVER)
s.head()
s.cap(1.8, "Before: three calls for three broadcasts. M4 sends one POST.")
s.cap(7.2, "The push now leaves before the log is written.")
for t, obj, words in ((4.4, "bell_a", "seat A"), (4.5, "bell_b", "seat B"), (4.6, "bell_s", "spectators")):
    s.plate(t, obj, words)
s.marks = {"old_way": 2.2, "bar_lands": 4.4, "one_pull": 5.4, "necklace": 17.4}
s.hero = (7.0, 12.0)
s.slowed(7.0, 12.0, facts.F["F14.move"].value, shown=(7.4, 13.0))
s.trips("red", [(7.6, 8.7), (9.2, 10.2), (10.4, 11.3)])
s.trips("amber", [(10.2, 11.0)] + [(11.1 + 0.4 * i, 11.5 + 0.4 * i) for i in range(4)])
s.fly(11.3, 12.0, "doll", "phoneA", "the answer")
s.num(1, 8.0, 13.0, "{F14.move}", "median move")
s.num(2, 9.2, 13.0, "{F14.crank}", "at full load, forty games")
s.studs = {"CHECK": 7.5, "PLAY": 9.1, "KEEP": 10.2, "TELL": 11.4}
s.rail = (7.5, 13.0)
s.build_card("the function, with a public key", "TypeScript rules", "Postgres, one fenced transaction", "Realtime, one POST")
s.must((5, "bells"), (10.6, "realtime"))
s.sound(2.4, "bell", 3, 0.5)
s.sound(5.4, "bell", 3, 0.0)
s.sound(10.6, "bell", 3, 0.0)

s = new("S09", "Binary messages and C rules", 46, 5, ("handover", 4), ("handover", 5), 3)
unpack(s)
s.row("bytes", 1.5, 12.0)
s.row("kernel", 12.0, 24.0)
s.row("views", 24.0, 31.0)
s.row("hero", 31.0, 39.0)
s.row("card", 39.0, 43.0)
s.row("necklace", 43.0, 46.0)
s.key(3.0, (-28, 22, 3.6, (-3.2, -2.0, 0.8), 45))
s.key(6.0, (-28, 22, 3.6, (-3.2, -2.0, 0.8), 45))
s.key(8.0, (-24, 20, 1.9, "blocks", 55))
s.key(11.4, (-20, 20, 1.9, "blocks", 55))
s.key(13.4, (6, 30, 3.6, (0, 0.1, 1.45), 42))
s.key(23.4, (2, 30, 3.6, (0, 0.1, 1.45), 42))
s.key(25.4, (30, 28, 6.2, (3.0, 0.4, 1.0), 34))
s.key(30.4, (30, 28, 6.2, (3.0, 0.4, 1.0), 34))
s.key(32.0, WIDE)
s.key(38.8, WIDE)
s.key(40.0, LEFT_T)
s.key(43.0, LEFT_T)
s.key(46.0, HANDOVER)
s.head()
s.plate(2.6, "scroll", "JSON text")
s.cap(2.0, "M5 sends a move as {F65.request}. Before, it was JSON text.")
s.cap(7.2, "Three of them are the move: attack, one card, the ace of hearts.")
for t, obj, words in ((7.6, "block_attack", "attack"), (8.0, "block_count", "one card"), (8.4, "block_card", "ace of hearts")):
    s.plate(t, obj, words)
s.cap(12.3, "The rules move from TypeScript to a C kernel, compiled to WASM.")
s.cap(18.4, "This small doll is the kernel. Every later server uses it.")
s.plate(16.2, "seed", "the kernel: the rules in C, as WASM")
s.cap(24.2, "Each commit also stores a ready board for each seat. Postgres announces each one through Realtime.")
s.plate(25.2, "frames", "ready boards")
s.cap(31.2, "M5 is not faster on this test. It rings Realtime more often for each move.", 38.6)
s.marks = {"cut": 4.6, "blocks_stand": 5.4, "seed_lands": 15.6, "book_falls": 16.4, "stud_in_seed": 21.0, "frames_in": 25.6, "necklace": 43.4}
s.hero = (31.0, 37.0)
s.slowed(31.0, 37.0, facts.F["F15.move"].value, shown=(31.4, 39.0))
s.trips("red", [(32.0, 33.4), (34.4, 35.8)])
s.trips("amber", [(35.9, 36.9)] + [(37.0 + 0.45 * i, 37.45 + 0.45 * i) for i in range(4)])
s.fly(36.0, 37.0, "doll", "phoneA", "the answer")
s.num(1, 32.0, 39.0, "{F15.move}", "mean of three runs: {F15.lo:n} to {F15.hi:n}")
s.num(2, 33.4, 39.0, "{F15.crank}", "at full load. M4 had {F14.crank:n}.")
s.studs = {"CHECK": 31.8, "PLAY": 34.2, "KEEP": 35.8, "TELL": 37.4}
s.rail = (31.4, 39.0)
s.build_card("the function, with Web Crypto", "the C kernel, as WASM", "Postgres: packed bytes, as hex text", "Realtime: one POST, and row changes")
s.must((9, "blocks"), (16, "seed"), (21, "seed"), (26, "frames"), (29, "realtime"))
s.sound(4.6, "paper")
s.sound(5.4, "block", 11, 0.09)
s.sound(15.6, "chime")
s.sound(26.4, "bell", 3, 0.0)
s.sound(27.2, "bell", 2, 0.5)
s.sound(28.8, "bell", 2, 0.5)
s.sound(36.4, "bell", 3, 0.0)
s.sound(37.2, "bell", 2, 0.4)
s.sound(38.2, "bell", 2, 0.3)

s = new("S10", "The whole table in C", 46, 6, ("handover", 5), ("handover", 6), 3)
unpack(s)
s.row("table", 1.5, 12.0)
s.row("state", 12.0, 18.0)
s.row("bot_loop", 18.0, 24.0)
s.row("hero", 24.0, 31.0)
s.row("town_wait", 31.0, 38.5)
s.row("card", 38.5, 43.5)
s.row("necklace", 43.5, 46.0)
s.key(3.0, (6, 30, 3.4, (0, 0.1, 1.45), 42))
s.key(11.4, (0, 30, 3.4, (0, 0.1, 1.45), 42))
s.key(13.4, (30, 28, 5.0, (3.3, 1.6, 1.0), 36))
s.key(17.4, (30, 28, 5.0, (3.3, 1.6, 1.0), 36))
s.key(19.2, (6, 30, 4.4, (0, 0.1, 1.4), 40))
s.key(23.2, (6, 30, 4.4, (0, 0.1, 1.4), 40))
s.key(24.8, WIDE)
s.key(30.6, WIDE)
s.key(32.4, (-18, 30, 6.0, (2.2, -1.0, 1.0), 34))
s.key(38.2, (-14, 30, 6.0, (2.2, -1.0, 1.0), 34))
s.key(39.6, LEFT_T)
s.key(43.5, LEFT_T)
s.key(46.0, HANDOVER)
s.head()
s.cap(2.0, "In M6 the kernel holds the whole table: seats, hands and deck.")
s.cap(6.8, "One pass through C applies the move, masks a board for each seat and builds the commit.")
for t, obj, words in ((9.4, "output_state", "state"), (9.7, "output_a", "for seat A"), (10.0, "output_b", "for seat B"),
                      (10.3, "output_push", "push")):
    s.plate(t, obj, words)
s.cap(12.3, "The game row is raw bytes. The state is under {F68}.")
s.plate(14.0, "state_block", "state: under {F68}")
s.cap(18.2, "The bot loop wakes only when the kernel says that a bot must move.")
s.plate(18.6, "beads", "M5: {B5.amber:n} trips after the answer")
s.plate(21.4, "beads", "M6: {B6.amber:n} trip after the answer")
s.marks = {"brass_unfolds": 3.2, "outputs": 9.4, "beads_fall": 20.4, "necklace": 43.7}
s.hero = (24.0, 29.0)
s.slowed(24.0, 29.0, facts.F["F16.move"].value, shown=(24.4, 31.0))
s.trips("red", [(25.0, 26.2), (27.0, 28.2)])
s.trips("amber", [(28.3, 29.3)])
s.fly(28.2, 29.0, "doll", "phoneA", "the answer")
s.fly(28.8, 30.2, "realtime", "phoneB", "board for seat B")
s.num(1, 25.0, 31.0, "{F16.move}", "median move")
s.num(2, 26.4, 31.0, "{F16.crank}", "at full load. M5 had {F15.crank:n}.")
s.cap(31.0, "At human pace it does {F16.pace:n} of {F01:n} moves a second.")
s.cap(34.55, "Realtime is the slow part: one push in a hundred takes over {F16.push_s:n} s.")
s.plate(32.6, "realtime", "Realtime: free plan, {F06.messages}")
s.studs = {"CHECK": 24.8, "PLAY": 26.8, "KEEP": 28.2, "TELL": 30.2}
s.rail = (24.4, 38.5)
s.build_card("the function, with Web Crypto", "the C kernel: the whole table", "Postgres: raw bytes, one transaction", "Realtime, one POST")
s.must((5, "table"), (10.6, "outputs"), (15, "state_block"), (34, "line"))
s.sound(9.4, "chime", 4, 0.3)
s.sound(14.0, "block")
s.sound(20.6, "beads roll")
s.sound(28.8, "bell", 3, 0.0)
s.sound(32.0, "bell", 12, 0.6)

s = new("S11", "The last Supabase build", 18, 7, ("handover", 6), ("handover", 7), 3)
unpack(s)
s.row("bots", 1.5, 8.0)
s.row("hero", 8.0, 13.0)
s.row("card", 13.0, 17.0)
s.row("border", 17.0, 18.0)
s.key(3.0, (-8, 28, 7.6, (0, -0.6, 0.6), 34))
s.key(7.6, (-8, 28, 7.6, (0, -0.6, 0.6), 34))
s.key(8.8, WIDE)
s.key(12.6, WIDE)
s.key(13.8, LEFT_T)
s.key(15.6, LEFT_T)
s.key(18.0, HANDOVER)
s.head()
s.plate(5.0, "bots", "city bots")
s.cap(2.0, "M7 adds the city bots. The path of a move stays the same.")
s.cap(8.2, "The function and its {B7.red:n} database trips take {F35.M7}.")
s.marks = {"necklace": 15.5}
s.hero = (8.0, 12.0)
s.slowed(8.0, 12.0, facts.F["F17.move"].value, shown=(8.4, 13.0))
s.trips("red", [(8.9, 9.8), (10.4, 11.3)])
s.trips("amber", [(11.4, 12.2)])
s.fly(11.3, 12.0, "doll", "phoneA", "the answer")
s.num(1, 8.6, 13.0, "{F17.move}", "median move")
s.num(2, 9.8, 13.0, "{F35.M7}", "of it in the function")
s.studs = {"CHECK": 8.7, "PLAY": 10.3, "KEEP": 11.3, "TELL": 12.6}
s.rail = (8.2, 13.0)
s.build_card("the function, keys pinned", "the C kernel", "Postgres", "Realtime")
s.must((6, "bots"), (9.35, "ace"), (10.85, "ace"))
s.sound(2.4, "step", 6, 0.35)
s.sound(11.8, "bell", 3, 0.0)

# ==== act IV =========================================================================================

s = new("S12", "AWS Lambda", 64, 8, ("handover", 7), ("handover", 8), 4)
unpack(s)
s.row("flats", 1.5, 12.0)
s.row("lambda", 12.0, 22.0)
s.row("hero", 22.0, 42.0)
s.row("stall", 42.0, 52.0)
s.row("fixed", 52.0, 58.0)
s.row("card", 58.0, 62.0)
s.row("border", 62.0, 64.0)
s.key(3.4, (-20, 30, 9.5, (0.4, 0.3, 0.8), 30))
s.key(11.0, (14, 30, 9.0, (0.6, 0.2, 0.8), 30))
s.key(13.0, (0, 20, 6.6, (0, -0.4, 1.4), 36))
s.key(21.2, (0, 20, 6.6, (0, -0.4, 1.4), 36))
s.key(23.0, WIDE_C)
s.key(41.2, (6, 36, 9.2, (0.5, 0.1, 0.8), 30))
s.key(43.4, (-24, 28, 5.4, (2.4, -1.4, 0.8), 34))
s.key(57.4, (-24, 28, 5.4, (2.4, -1.4, 0.8), 34))
s.key(58.8, LEFT_T)
s.key(60.6, LEFT_T)
s.key(64.0, HANDOVER)
s.head()
s.text("NOTE", 1.8, 63.4, "Shown with one patch. As shipped, it stalled at full load.", colour="cream")
# At most three signs show at a time; an empty text takes a sign away.
for t, obj, words in ((2.4, "c_base", "c_base: one C program"), (5.2, "c_base", ""), (3.6, "url", "Function URL"), (6.6, "url", ""), (5.6, "dynamodb", "DynamoDB: the game, one item"), (8.4, "dynamodb", ""),
                      (6.8, "gateway", "API Gateway: the push"), (8.8, "gateway", ""), (12.6, "outline", "AWS Lambda"), (16.8, "outline", ""), (17.0, "other_games", "moves from other games"),
                      (26.2, "dynamodb", "DynamoDB: the game, one item"), (34.2, "dynamodb", ""), (34.3, "gateway", "API Gateway: the push"), (43.6, "dropped", "pushes for other games")):
    s.plate(t, obj, words)
s.cap(2.0, "M8 moves from Supabase to AWS. One C program does all four jobs.")
s.cap(6.8, "It keeps the old addresses, so the apps change one URL and one key.")
s.cap(12.2, "Lambda starts the program when a call arrives. Each copy takes one call at a time.")
s.cap(17.5, "More calls at once: more copies.")
s.cap(22.2, "CHECK needs no trip: the program holds the key.")
s.cap(26.0, "KEEP: one DynamoDB transaction, with the same version rule.")
s.cap(30.6, "Each listener's address is in DynamoDB: five lookups.")
s.cap(34.3, "TELL: one HTTPS call for each listener. The mover waits for all of it.")
s.cap(42.2, "As shipped, the gateway passes {F38.rate:n} calls a second and drops the rest.")
s.cap(46.8, "In the test, a seat that misses its push waits for it. At full load the games stop.")
s.cap(52.2, "This row raises that one limit. Human pace holds now: {F18.pace:n} of {F01:n} moves a second.")
s.plate(42.4, "gateway", "{F38.rate}")
s.plate(47.0, "phoneB", "waits: its push was dropped")
s.plate(53.4, "phoneB", "")          # the push arrived: the plate goes
s.plate(52.4, "gateway", "{F38.fix}")
s.plate(58.0, "gateway", "")
s.plate(20.0, "seed", "the kernel: the rules in C")
s.marks = {"first_call": 13.6, "two_calls": 18.0, "wheel_turns": 28.0, "jam": 43.4, "stand_still": 47.0, "limit_up": 52.4, "necklace": 60.5}
s.hero = (22.0, 41.0)
s.slowed(22.0, 41.0, facts.F["F18.move"].value, shown=(25.6, 42.0))
s.trips("red", [(25.6, 27.0), (27.2, 30.2)] + [(30.4 + 1.3 * i, 31.7 + 1.3 * i) for i in range(7)])
s.fly(39.7, 41.0, "doll", "phoneA", "the answer", via=("url",))
s.num(1, 23.4, 58.0, "{F18.move}", "median move")
s.num(2, 53.0, 58.0, "{F18.crank}", "at full load, with the limit raised")
s.studs = {"CHECK": 23.6, "PLAY": 25.4, "KEEP": 30.2, "TELL": 37.55}
s.rail = (25.6, 58.0)
s.build_card("the program itself", "the C kernel, native", "DynamoDB, one transaction", "API Gateway, one call for each listener")
s.must((5, "boards"), (13.2, "outline"), (14.4, "doll"), (18.6, "doll2"), (28.7, "wheel"), (34.95, "gateway"), (45, "gateway"),
       (49, "phoneB"), (54, "gateway"))
s.sound(2.6, "board flat", 4, 0.5)
s.sound(13.6, "pop")
s.sound(18.0, "pop", 2, 0.1)
s.sound(28.0, "wheel")
s.sound(34.95, "turnstile")
s.sound(37.55, "turnstile")
s.sound(43.4, "buzz", 6, 0.9)
s.sound(52.4, "turnstile", 8, 0.12)

s = new("S13", "A single write, and faster pushes", 46, 9, ("handover", 8), ("handover", 9), 4)
unpack(s)
s.row("one_write", 1.5, 12.0)
s.row("lanes", 12.0, 22.0)
s.row("hero", 22.0, 30.0)
s.row("way_in", 30.0, 38.0)
s.row("card", 38.0, 42.0)
s.row("border", 42.0, 46.0)
s.key(3.0, (30, 26, 4.8, (3.0, 1.5, 1.2), 36))
s.key(11.4, (26, 26, 4.8, (3.0, 1.5, 1.2), 36))
s.key(13.4, (-10, 30, 7.4, (1.4, -0.8, 0.9), 32))
s.key(21.4, (-10, 30, 7.4, (1.4, -0.8, 0.9), 32))
s.key(22.8, WIDE_C)
s.key(29.6, WIDE_C)
s.key(31.2, (-30, 40, 5.4, (-1.0, -2.2, 0.2), 36))
s.key(37.4, (-30, 40, 5.4, (-1.0, -2.2, 0.2), 36))
s.key(39.0, LEFT_T)
s.key(42.0, LEFT_T)
s.key(46.0, HANDOVER)
s.head()
s.text("NOTE", 2.0, 12.0, "{F79.txn_lo:n} to {F79.txn_hi} and {F79.write}: pull request notes, another test.", colour="cream")
s.cap(2.0, "M9: a plain move changes one row, so one conditional write is enough.")
s.cap(6.8, "The transaction stays for a seat change and for a rated game end.")
s.plate(3.4, "stamp", "one write: {F79.write}")
s.plate(6.9, "wheel", "transaction: {F79.txn_lo:n} to {F79.txn_hi}")
s.cap(12.2, "The answer leaves first.")
s.cap(15.4, "Then {B9.amber:n} publishes go out together, on one lane for each user.")
# At most three signs show at a time; an empty text takes a sign away.
for t, obj, words in ((12.0, "stamp", ""), (12.0, "wheel", ""), (13.0, "iot", "IoT Core, {F78}"), (15.3, "iot", ""), (15.4, "lane_a", "lane A"), (15.5, "lane_b", "lane B"), (15.6, "pawns", "spectators")):
    s.plate(t, obj, words)
s.cap(22.2, "One trip, then the answer. The mover does not wait for the pushes.")
s.hero = (22.0, 27.0)
s.slowed(22.0, 27.0, facts.F["F19.move"].value, shown=(22.4, 30.0))
s.trips("red", [(24.2, 25.8)])
s.trips("amber", [(27.0, 27.8), (27.8, 28.6), (27.0, 27.8), (27.8, 28.6), (27.0, 27.8)])
s.fly(16.0, 16.8, "doll", "phoneA", "the answer", via=("url",))
s.fly(25.9, 27.0, "doll", "phoneA", "the answer", via=("url",))
s.num(1, 23.0, 38.0, "{F19.move}", "median move. M8: {F18.move}.")
s.num(2, 24.6, 38.0, "{F19.push}", "one push in a hundred is slower. M8: {F18.push_s}.")
s.text("NOTE", 30.2, 34.2, "{F39.program:n} and {F39.entry}: another run, 18 October 2026.", colour="cream")
s.text("NOTE", 34.4, 38.0, "At full load: {F19.crank}. The test's own ceiling is {F07:n}.", colour="cream")
s.cap(30.2, "The program works for {F39.program}. About {F39.entry} goes to reaching Lambda.")
s.plate(31.4, "way_in", "reaching Lambda: about {F39.entry}")
s.plate(33.0, "program", "the program: {F39.program}")
s.cap(43.3, "The next build does not use Lambda.")
s.marks = {"stamp_down": 4.8, "chips_leave": 17.0, "tiles_amber": facts.F["F39.entry"].value,
           "tiles_gold": round(facts.F["F39.program"].value), "necklace": 40.5}
s.studs = {"CHECK": 22.8, "PLAY": 24.0, "KEEP": 25.8, "TELL": 28.6}
s.rail = (22.4, 38.0)
s.build_card("the program itself", "the C kernel, native", "DynamoDB, one conditional write", "IoT Core, {F78}")
s.must((5.2, "stamp"), (8.5, "wheel"), (14, "iot"), (18, "rails"), (34, "tiles"))
s.sound(4.8, "stamp")
s.sound(8.0, "wheel")
s.sound(10.3, "wheel")
s.sound(17.0, "wood", 5, 0.02)
s.sound(31.2, "tick", 19, 0.12)

# ==== act V ==========================================================================================

s = new("S14", "One small machine", 59, 10, ("handover", 9), ("handover", 10), 5)
unpack(s)
s.row("toys", 1.5, 11.0)
s.row("hero", 11.0, 23.0)
s.row("group", 23.0, 32.0)
s.row("refused", 32.0, 37.0)
s.row("checkpoint", 37.0, 43.0)
s.row("full_crank", 43.0, 49.0)
s.row("card", 49.0, 53.0)
s.row("close", 53.0, 59.0)
s.key(2.5, (-4, 18, 7.2, (0.1, 0.2, 1.2), 33))
s.key(7.0, STAGE)
s.key(11.0, STAGE)
s.key(22.4, (6, 34, 3.4, (0, 0, 1.35), 42))
s.key(24.0, (-22, 30, 2.2, "drum", 50))
s.key(36.4, (-22, 30, 2.2, "drum", 50))
s.key(38.0, (10, 32, 2.4, (-0.2, 0.5, 1.3), 50))
s.key(42.4, (10, 32, 2.4, (-0.2, 0.5, 1.3), 50))
s.key(44.2, STAGE)
s.key(48.6, STAGE)
s.key(50.0, LEFT)
s.key(53.0, LEFT)
s.key(59.0, HANDOVER)
s.head()
s.text("NOTE", 2.0, 23.0, "{F43.name}, October 2026: about {F106}, plus {F106.disk:n} for disk.", colour="cream")
s.cap(2.0, "One process does the work of these three services.")
s.cap(5.3, "It runs on {F43.cpus} and half a gigabyte of RAM.")
s.cap(8.4, "The database and the push hub live here too.")
for t, obj, words in ((7.2, "door", "port {F80}"), (7.8, "loop", "the loop: owns every socket"), (8.4, "worker1", "{F84}"),
                      (9.0, "drum", "SQLite, on the local disk"), (9.5, "seed", "the kernel: the rules in C"), (10.0, "hub", "the push hub"), (15.2, "frames", "boards: one for each seat")):
    s.plate(t, obj, words)
s.cap(11.3, "The same four jobs, all inside one process.")
s.cap(17.5, "A move makes no network trips now.")
s.hero = (11.0, 21.0)
s.slowed(11.0, 21.0, facts.F["F20.move"].value, shown=(11.4, 23.0))
s.num(1, 12.4, 23.0, "{F20.move}", "median move. M9: {F19.move}.")
s.studs = {"CHECK": 12.2, "PLAY": 14.8, "KEEP": 17.4, "TELL": 20.2}
s.rail = (11.4, 23.0)                # it stays empty
s.marks = {"url_drops": 2.8, "dynamodb_drops": 3.6, "iot_drops": 4.4, "carriage_takes": 11.8, "worker_takes": 13.0, "press": 17.4, "boards_leave": 19.2,
           "answer": 21.0, "group_press": 28.6, "tray_out": 33.4, "press_alone": 34.4, "sweep": 38.6}
s.fly(19.2, 20.2, "door", "phoneB", "board for seat B")
s.fly(19.2, 20.2, "door", "phoneA", "board for seat A")
s.fly(20.2, 21.0, "door", "phoneA", "the answer")
s.cap(23.2, "KEEP: writes that arrive together share one transaction.")
s.cap(27.6, "Each write has its own {F82}.")
s.cap(32.2, "If one write is refused, the other still commits.")
s.plate(37.6, "wal", "write-ahead log")
s.plate(38.2, "checkpointer", "checkpointer")
s.cap(37.2, "A separate thread empties the write-ahead log. A move rarely waits for it.")
s.num(2, 43.6, 49.0, "{F20.crank}", "at full load. M9: {F19.crank:n}.")
s.cap(43.2, "Each move costs {F20.cpu} of CPU.")
s.build_card("in memory", "the C kernel, native", "SQLite, group commit", "its own WebSocket hub, full boards")
s.cap(53.2, "The next times are in microseconds.")
s.plate(23.2, "other_games", "moves from other games")
s.must((2.9, "url"), (3.7, "dynamodb"), (4.5, "iot"), (12, "carriage"), (15, "worker1"), (17.4, "press"), (28.6, "press"), (34.4, "press"),
       (33.6, "card_tray2"), (40, "checkpointer"))
s.sound(2.8, "knock", 3, 0.8)
s.sound(11.8, "tick")
s.sound(19.2, "bell")
s.sound(28.6, "stamp")
s.sound(33.4, "buzz")
s.sound(34.4, "stamp")
s.sound(38.6, "broom", 4, 1.0)

s = new("S15", "The journal", 46, 11, ("handover", 10), ("handover", 11), 5)
unpack(s)
s.row("punch", 1.5, 14.0)
s.row("loop_thread", 14.0, 24.0)
s.row("hero", 24.0, 32.0)
s.row("bytes", 32.0, 38.0)
s.row("card", 38.0, 42.0)
s.row("close", 42.0, 46.0)
s.key(3.0, STAGE)
s.key(4.0, STAGE)
s.key(6.0, (24, 26, 3.0, (0.4, -0.5, 1.25), 46))
s.key(9.6, (24, 26, 3.0, (0.4, -0.5, 1.25), 46))
s.key(11.4, STAGE)
s.key(13.6, STAGE)
s.key(15.2, (0, 38, 3.0, (0, -0.1, 1.35), 46))
s.key(31.4, (0, 38, 3.0, (0, -0.1, 1.35), 46))
s.key(33.0, PUNCH)
s.key(37.4, PUNCH)
s.key(39.0, LEFT)
s.key(42.0, LEFT)
s.key(46.0, HANDOVER)
s.head()
s.plate(3.0, "tape", "the journal: a file mapped into memory")
s.plate(10.6, "flusher", "flusher")
s.cap(2.0, "M11 saves a move as one short record in a file mapped into memory.")
s.cap(6.6, "The answer leaves as soon as the record is on the tape.")
s.cap(10.4, "SQLite gets the moves later, in bundles.")
s.cap(14.2, "The loop thread now runs the whole move itself. A worker no longer takes it.")
s.cap(19.0, "The game stays in memory, decoded, with {F86}.")
s.marks = {"holes": (4.4, 5.6, 6.8, 8.0, 9.2), "flusher_walks": 10.8, "drum_glows": 13.0, "workers_sit": 15.0, "strip": 34.0}
s.hero = (24.0, 30.0)
s.slowed(24.0, 30.0, facts.F["F21.move"].value, shown=(24.4, 32.0))
s.num(1, 25.0, 38.0, "{F21.move}", "median move. M10: {F20.move}.")
s.num(2, 27.0, 38.0, "{F21.crank}", "at full load. M10: {F20.crank:n}.")
s.studs = {"CHECK": 24.8, "PLAY": 26.4, "KEEP": 28.0, "TELL": 29.6}
s.text("NOTE", 32.2, 38.0, "{F87.wal} and {F87.journal}: pull request notes, dev rig.", colour="cream")
s.cap(32.2, "Log for one move: {F87.wal} in SQLite became {F87.journal} on the tape. CPU for one move: {F21.cpu}.")
s.plate(19.2, "shelf", "the game, in memory")
s.plate(32.6, "wal", "{F87.wal} in SQLite")
s.plate(34.4, "blocks", "{F87.journal} on the tape")
s.build_card("in memory", "the C kernel, on the loop thread", "a journal in memory, SQLite later", "its own hub, full boards")
s.plate(3.4, "other_games", "moves from other games")
s.must((4, "punch"), (7, "punch"), (12, "flusher"), (16, "worker1"), (21, "shelf"), (36, "blocks"))
s.sound(4.4, "punch", 5, 1.2)
s.sound(15.4, "tick", 8, 1.0)
s.sound(34.0, "block", 16, 0.07)

s = new("S16", "Smaller pushes", 49, 12, ("handover", 11), ("handover", 12), 5)
unpack(s)
s.row("old_way", 1.5, 8.0)
s.row("replay", 8.0, 21.0)
s.row("compare", 21.0, 25.0)
s.row("posts", 25.0, 34.0)
s.row("collar", 34.0, 37.5)
s.row("hero", 37.5, 42.5)
s.row("card", 42.5, 46.5)
s.row("close", 46.5, 49.0)
PAIR = (16, 28, 5.6, (1.2, -0.7, 1.1), 36)
s.key(3.2, PAIR)
s.key(7.8, PAIR)
s.key(9.8, (30, 18, 2.4, "phoneB", 46))
s.key(17.0, (30, 18, 2.4, "phoneB", 46))
s.key(18.4, PAIR)
s.key(20.6, PAIR)
s.key(22.0, (4, 30, 2.6, "chip", 50))
s.key(24.6, (4, 30, 2.6, "chip", 50))
s.key(26.2, STAGE)
s.key(33.4, STAGE)
s.key(34.8, PUNCH)
s.key(37.0, PUNCH)
s.key(38.2, STAGE)
s.key(42.2, STAGE)
s.key(43.4, LEFT)
s.key(46.5, LEFT)
s.key(49.0, HANDOVER)
s.head()
s.cap(1.8, "Before M12, each push carried the whole board.")
s.cap(8.2, "The phone runs the same C kernel as the server.")
s.cap(11.6, "The server sends only the move. The phone replays it.")
s.cap(15.2, "A {F88:n}-byte check compares the two boards.")
s.cap(18.0, "Here they differ, so the phone gets a new board.")
s.text("NOTE", 8.2, 25.0, "{F89.before:n} and {F89.after}: pull request notes, two seats.", colour="cream")
s.plate(4.0, "frame", "{F89.before}")
s.plate(12.0, "chip", "{F89.after}")
s.cap(21.2, "Bytes pushed for one move: {F89.before:n} became {F89.after:n}.")
s.cap(25.2, "M12 runs one worker. M11 had two.")
s.cap(28.5, "The loop thread is pinned to CPU 0.")
s.cap(31.3, "Every other thread shares CPU 1.")
s.plate(26.0, "post0", "CPU 0")
s.plate(26.4, "post1", "CPU 1")
s.plate(26.6, "worker1", "")          # one worker from here on: the sign "2 workers" goes
s.plate(34.4, "collar", "{F90}")
s.cap(34.1, "The record now has a fixed layout and a {F90} checksum.")
s.marks = {"frame_lands": 5.0, "chip_arrives": 12.4, "keys_fit": 16.6, "keys_differ": 19.0, "frame_fetched": 20.4, "posts_rise": 25.6,
           "ring_locks": 28.6, "worker_leaves": 26.6, "collar_on": 35.0}
s.hero = (37.5, 42.5)
s.slowed(37.5, 42.5, facts.F["F22.move"].value, shown=(37.8, 42.5))
s.num(1, 37.8, 42.5, "{F22.move}", "median move. M11: {F21.move}.")
s.num(2, 38.8, 42.5, "{F22.crank}", "at full load. M11: {F21.crank:n}.")
s.cap(37.8, "CPU for one move: {F22.cpu} at full load. {F41.M12} at human pace, above M11.")
s.studs = {"CHECK": 38.2, "PLAY": 39.4, "KEEP": 40.6, "TELL": 42.0}
s.build_card("in memory", "the C kernel, on a pinned thread", "the journal, {F90}", "its own hub: the move, {F89.after}")
s.plate(17.9, "chip2", "the next move")
s.must((5, "frame"), (10, "phone_seed"), (16.6, "keys"), (19.1, "keys"), (28, "post0"), (28, "post1"), (27, "worker2"), (36, "collar"))
s.sound(5.0, "thud")
s.sound(12.8, "chime")
s.sound(16.6, "padlock")
s.sound(19.0, "buzz")
s.sound(25.6, "thud", 2, 0.4)
s.sound(28.6, "padlock")
s.sound(35.0, "bell")

s = new("S17", "Views on demand", 35, 13, ("handover", 12), BLACK, 5)
unpack(s)
s.row("old_way", 1.5, 10.0)
s.row("on_demand", 10.0, 17.0)
s.row("stopwatch", 17.0, 21.0)
s.row("hero", 21.0, 29.0)
s.row("card", 29.0, 33.0)
s.row("hold", 33.0, 35.0)
s.key(3.0, (12, 30, 6.4, (1.2, -0.2, 1.0), 34))
s.key(16.4, (12, 30, 6.4, (1.2, -0.2, 1.0), 34))
s.key(17.8, (0, 38, 2.6, "loop", 50))
s.key(20.6, (0, 38, 2.6, "loop", 50))
s.key(21.8, STAGE)
s.key(25.6, STAGE)
s.key(28.4, (4, 22, 6.8, (0.4, -0.6, 0.9), 34))
s.key(30.2, LEFT)
s.key(35.0, LEFT)
s.head()
s.cap(1.7, "M13: a cast is one move. A view is the full board, for a dashboard.")
s.cap(6.2, "Before, the server built a view for each seat on every move.")
s.plate(2.6, "chip", "cast: only the move")
s.plate(3.4, "frame", "view: the full board")
s.plate(4.0, "tablet", "Player B's dashboard")
s.plate(17.1, "stopwatch", "the CPU clock")
s.cap(10.2, "Now it builds a view only when a screen will take it.")
s.cap(17.1, "A quick move also reads no CPU clock: {F92} less for each move.")
s.marks = {"frames_fall": 6.4, "tablet_on": 14.0, "view_lands": 15.6, "stopwatch_leaves": 18.4, "full_crank": 26.0}
s.hero = (21.0, 26.0)
s.slowed(21.0, 26.0, facts.F["F23.move"].value, shown=(21.4, 26.0))
s.num(1, 21.8, 29.0, "{F23.move}", "median move. M12: {F22.move}.")
s.num(2, 24.0, 29.0, "{F23.crank}", "at full load. M12: {F22.crank:n}.")
s.cap(21.4, "CPU for one move: {F23.cpu}.")
s.studs = {"CHECK": 21.7, "PLAY": 22.9, "KEEP": 24.1, "TELL": 25.6}
s.build_card("in memory", "the C kernel", "the journal", "casts, and a view on demand")
s.plate(26.0, "other_games", "moves from other games")
s.must((7, "pile"), (11.6, "tablet"), (15, "tablet"), (18, "stopwatch"))
s.sound(6.6, "clatter")
s.sound(14.0, "chime")
s.sound(26.0, "punch", 40, 0.07)

# ==== an interlude: the iMessage game =================================================================

s = new("I01", "The same game in iMessage", 63, None, BLACK, BLACK, 5)
s.row("open", 0.0, 7.8)
s.row("list", 7.8, 19.3)
s.row("share", 19.3, 23.5)
s.row("row", 23.5, 28.0)
s.row("fold", 28.0, 37.5)
s.row("link", 37.5, 41.6)
s.row("carry", 41.6, 47.0)
s.row("replay", 47.0, 57.0)
s.row("card", 57.0, 61.8)
s.row("hold", 61.8, 63.0)
s.key(0.0, (0, 14, 8.4, (0, -0.6, 0.98), 32))
s.key(7.4, (0, 14, 7.8, (0, -0.6, 0.98), 32))
s.key(9.4, (-5, 9, 8.2, (-2.2, -0.9, 1.15), 45))
s.key(18.9, (-5, 9, 7.9, (-2.2, -0.9, 1.15), 45))
s.key(20.4, (-3, 8, 5.8, (-1.0, -1.4, 1.2), 45))
s.key(23.4, (-3, 8, 5.7, (-1.0, -1.4, 1.2), 45))
s.key(24.9, (0, 24, 11.2, (-1.0, -1.9, 0.35), 40))
s.key(30.8, (0, 24, 11.0, (-1.0, -1.9, 0.35), 40))
s.key(32.5, (0, 24, 10.3, (0, -1.4, 1.05), 40))
s.key(37.4, (0, 24, 10.2, (0, -1.4, 1.05), 40))
s.key(39.0, (0, 18, 10.8, (0, -1.2, 1.12), 40))
s.key(41.4, (0, 18, 10.6, (0, -1.2, 1.12), 40))
s.key(43.2, (0, 24, 10.6, (0, 0, 0.75), 32))
s.key(45.8, (0, 24, 10.4, (0, 0, 0.75), 32))
s.key(47.6, (8, 13, 6.7, (3.6, -0.8, 0.88), 45))
s.key(54.3, (6, 13, 6.5, (3.6, -0.8, 0.88), 45))
s.key(56.2, (0, 8, 7.4, (1.4, -0.6, 1.05), 40))
s.key(63.0, (0, 8, 7.4, (1.4, -0.6, 1.05), 40))
s.text("TITLE", 0.8, 62.6, s.title)
s.cap(0.5, "An interlude: the same card game, inside iMessage.")
s.cap(3.8, "This version has no server of ours. Each phone holds the C kernel.")
s.plate(4.0, "no_server", "no server of ours")
s.plate(5.4, "kernelA", "the C kernel")
s.plate(5.7, "kernelB", "the C kernel")
s.cap(8.0, "Player A picks the ace of hearts. It is move {F112.move:n} of this game.")
s.cap(11.9, "The kernel lists what can happen next at the table: {F112.of}.")
s.cap(15.8, "The code keeps only the choice: {F112.choice:n} of {F112.of:n}. A wheel holds it.")
s.plate(16.4, "wheel10", "move {F112.move:n}: choice {F112.choice:n} of {F112.of:n}")
s.cap(19.5, "The kernel gives a likely move a wider part of the wheel.")
s.cap(23.7, "Each move of the game has a wheel. This game has {F111.moves:n}.")
s.plate(26.0, "gold_line", "gold rim: the move that was played")
s.cap(28.2, "The wheels fold into one number of {F113.digits}. It is {F113.bytes}.")
s.num(1, 32.6, 37.4, "{F113.bytes}", "the whole game: {F111.moves}", roll=0.4)
s.cap(32.6, "The {F111.moves} take {F114.bits:n} of its {F113.bits}.")
s.num(2, 34.2, 37.4, "{F114.each}", "a move, on average", roll=0.4)
s.cap(37.7, "With a header and the names, the link has {F116.letters}.")
s.plate(38.1, "head_blocks", "header and names")
s.plate(39.9, "bubble", "the link")
s.cap(41.8, "Apple carries the message. Trips to our server: {F117}.")
s.plate(42.6, "carrier", "Apple")
s.cap(47.2, "Phone B holds the same kernel. It plays all {F111.moves} again.")
s.num(1, 48.2, 54.3, "{F111.moves}", "played again in phone B", roll=4.9)
s.cap(51.1, "The kernel checks each move against the rules.")
s.cap(54.2, "Now both phones show the same board.")
s.build_card("no accounts: friends in one chat", "the C kernel, in each phone", "the message holds the game", "Apple carries the message", "{F117} to our server", name="iMessage")
# The choice takes place, the parts light, the wheels come up, turn to their choice, shut, and print the number; the message; the replay.
s.marks = {"ace_up": 8.3, "menu": 12.1, "chosen": 14.4, "ace_down": 14.7, "dial": 15.9, "turn": 17.4, "click": 18.2, "parts": 19.9, "dock": 23.5, "up": 24.3, "align": 25.5,
           "shut": 28.5, "print": 31.0, "printed": 32.3, "blocks": 32.6, "head": 38.0, "bubble": 39.3, "to_a": 41.6, "to_box": 42.7, "out": 44.7, "at_b": 46.2, "opens": 46.9,
           "replay": 48.45, "meet": 54.4}
s.must((5, "no_server"), (6, "kernelA"), (6, "kernelB"), (10, "ace10"), (14, "menu"), (17, "wheel10"), (18.6, "wheel10"), (22, "wheel10"), (27.5, "wheels"), (33, "number"), (36, "number"), (36, "code_blocks"),
       (39, "head_blocks"), (41, "bubble"), (43.8, "carrier"), (49, "kernelB"), (50, "boardB"), (53, "boardB"), (56.6, "boardA"), (56.6, "boardB"), (60, "boardA"), (60, "boardB"))
s.sound(8.3, "card play")
s.sound(12.1, "tick", 4, 0.35)
s.sound(14.7, "card place")
s.sound(18.2, "chime")
s.sound(19.9, "tick", 4, 0.8)
s.sound(24.3, "tick", 27, 0.1)
s.sound(28.5, "tick", 40, 0.06)
s.sound(31.0, "wheel")
s.sound(32.3, "chime")
s.sound(32.6, "block", facts.F["F113.bytes"].value, 0.04)
s.sound(38.0, "block", facts.F["F116.head"].value, 0.012)
s.sound(39.3, "paper")
s.sound(41.6, "air")
s.sound(43.7, "low note")
s.sound(46.2, "card place")
s.sound(46.9, "tick", 14, 0.08)
# The replay runs fast and slows down to the last board, as the number at the right does (hudplan.number): a sound for each move, at least 0.07 s apart.
_last = 0.0
for _i in range(1, 82):
    _t = round(48.45 + 4.9 * (1 - (1 - (_i - 0.5) / 81) ** (1 / 3)), 3)
    if _t - _last >= 0.07:
        s.sound(_t, "card deal")
        _last = _t
s.sound(55.8, "chime")

# ==== act VI =========================================================================================

s = new("S18", "Inside the last server", 34, 13, BLACK, ("rest", "R18"), 6)
s.row("model", 0.0, 4.0)
s.row("way", 4.0, 10.0)
s.row("threads", 10.0, 18.0)
s.row("games", 18.0, 26.0)
s.row("down", 26.0, 34.0)
s.key(0.0, (0, 62, 15, (0, 0, 0), 30))
s.key(3.6, (0, 62, 15, (0, 0, 0), 30))
s.key(5.4, (0, 40, 8.0, (-6, 0, 0.4), 30))
s.key(9.6, (0, 40, 8.0, (0, 0, 0.4), 30))
s.key(11.4, (-14, 44, 7.0, (1.0, 0, 0.6), 32))
s.key(17.4, (-10, 44, 7.0, (1.0, 0, 0.6), 32))
s.key(19.4, (10, 36, 5.0, (0.6, 0.6, 0.6), 36))
s.key(25.4, (10, 36, 5.0, (0.6, 0.6, 0.6), 36))
s.key(34.0, REST["R18"])
s.text("TAG", 0.6, 33.6, "NOW", colour="era")
s.text("TITLE", 0.8, 33.6, s.title)
s.cap(0.4, "The server of today takes a move the same way as M13.")
s.cap(4.2, "A phone holds one WebSocket, through CloudFront, to one door: port {F80}.")
s.cap(10.2, "One process runs five threads on two CPUs.")
s.cap(18.2, "The loop thread owns every socket and every game in play.")
s.cap(26.2, "Next: one move through this server.")
for t, obj, words in ((0.8, "phone_glass", "web: WASM. iPhone: a static library."), (5.6, "cloudfront", "CloudFront: TLS ends here"),
                      (7.0, "road", "plain {F52}"), (8.4, "door", "port {F80}: only CloudFront may enter"), (10.8, "loop", "the loop"),
                      (10.9, "post0", "CPU 0"), (12.0, "worker1", "request worker"), (12.1, "post1", "CPU 1"), (13.2, "job_worker", "job worker"),
                      (14.4, "flusher", "journal flusher"), (15.6, "checkpointer", "checkpointer"), (16.6, "tape", "journal"),
                      (17.0, "drum", "SQLite"), (18.6, "shelf", "games in play: up to {F96.games:n}, {F96.bytes} each"),
                      (1.4, "chest", "S3: a copy every {F105:n} s")):
    s.plate(t, obj, words)
s.must((6, "phone_glass"), (6.6, "cloudfront"), (9.4, "door"), (11.8, "loop"), (12.8, "worker1"), (14, "job_worker"), (15.2, "flusher"),
       (16.4, "checkpointer"), (21, "shelf"))
s.sound(0.6, "clockwork", 66, 0.5)
s.sound(4.2, "rising run")
s.sound(10.8, "note", 5, 1.2)

s = new("S19", "One move, slowed two million times", 80, 13, ("rest", "R18"), ("rest", "R19"), 6)
s.row("wait", 0.0, 4.0)
s.row("socket", 4.0, 13.0)
s.row("check", 13.0, 21.0)
s.row("game", 21.0, 30.0)
s.row("play", 30.0, 39.0)
s.row("keep", 39.0, 49.0)
s.row("tell", 49.0, 59.0)
s.row("send", 59.0, 68.0)
s.row("above", 68.0, 76.0)
s.row("to_post", 76.0, 80.0)
s.key(0.0, REST["R18"])
for _i, (_name, _t) in enumerate((("socket", 5.0), ("check", 14.2), ("game", 22.2), ("play", 31.2), ("keep", 40.2), ("tell", 50.2), ("send", 60.2))):
    # 51 degrees a station, counter-clockwise from the door; the camera rides 25 degrees behind the carriage
    s.key(_t, (-30 + 51 * _i, 24, 2.8, f"station{_i + 1}", 40))
    s.key(s.rows[_name][1], (-30 + 51 * _i, 24, 2.8, f"station{_i + 1}", 40))
s.key(70.5, (360, 70, 8.5, "ring", 30))
s.key(75.6, (360, 70, 8.5, "ring", 30))
s.key(80.0, (360 + REST["R19"][0],) + REST["R19"][1:])
s.text("TAG", 0.4, 79.6, "NOW", colour="era")
s.text("TITLE", 0.6, 79.6, s.title)
s.num(1, 2.6, 76.0, "{F23.cpu}", "CPU for one move, full load")
s.hero = (5.0, 63.6)                # 58.6 s / 29.3 µs = 2,000,000
s.slowed(5.0, 63.6, facts.F["F23.cpu"].value / 1000, shown=(2.6, 68.0))
s.cap(0.3, "One move takes {F23.cpu} of CPU. Here that lasts a minute.")
s.cap(4.2, "The message on the open socket is {F94.message}.")
s.cap(8.0, "{F94.request:n} are the request: the game, the version the player saw, and the move.")
for _i, _g in enumerate(("format", "game", "version", "move")):
    s.plate(8.4 + 0.3 * _i, f"block_{_g}", "%s: {F94.%s:n}" % (_g, _g))
s.cap(13.2, "CHECK: the socket proved its token once, with {F95}, when it connected.")
s.plate(4.2, "socket_tag", "Player A")
s.cap(21.2, "The game waits in memory, decoded: {F96.bytes}.")
s.cap(25.6, "The move works on a copy.")
s.cap(30.2, "PLAY: the kernel checks the round and the rules, then applies the move.")
s.cap(35.0, "The rules take about {F97.hi}.")
s.text("NOTE", 30.2, 39.0, "{F97.lo:n} to {F97.hi}: measured on the dev rig.", colour="cream")
s.cap(39.1, "KEEP: {F98} onto the tape. It is a write to memory.")
s.cap(42.6, "The first byte goes in last and marks the record complete.")
s.cap(46.4, "The copy replaces the kept game.")
s.plate(41.0, "record_header", "header: {F98.header:n}")
s.plate(42.0, "record_body", "record: {F98.record:n}")
s.cap(49.2, "TELL: one cast for each seat, {F100}.")
s.cap(53.4, "It holds the move, that seat's own new cards, and a board check.")
for t, obj, words in ((50.4, "cast_version", "version"), (51.0, "cast_move", "move"), (51.6, "cast_cards", "your new cards"),
                      (52.2, "cast_check", "board check")):
    s.plate(t, obj, words)
s.cap(59.2, "The mover's answer is {F94.answer}. It joins that seat's cast.")
s.cap(63.2, "At the end of the pass, each socket gets one send.")
s.plate(60.4, "answer_blocks", "applied, version 42")
s.cap(68.2, "The whole move ran on one thread, in memory.")
for _i, _n in enumerate(("socket", "CHECK", "the game", "PLAY", "KEEP", "TELL", "send")):
    s.plate(0.2, f"station{_i + 1}", _n)
s.marks = {"blocks_enter": 5.0, "wrapping_off": 7.0, "copy_lifts": 25.6, "round_ok": 31.6, "ace_on_glass": 34.4, "j_block": 45.5, "copy_replaces": 47.0,
           "chips": 50.4, "answer_joins": 60.4, "bundles_leave": 63.6, "version_now": 41, "version_next": 42, "round_began": 38}
s.studs = {"CHECK": 16.0, "PLAY": 34.4, "KEEP": 45.5, "TELL": 63.6}
s.must((10, "blocks"), (16, "station2"), (26.4, "glass_table"), (33, "station4"), (45.5, "j_block"), (54, "station6"), (63.6, "bundles"))
s.sound(0.0, "clockwork", 136, 0.5)
s.sound(5.0, "block", 34, 0.04)
s.sound(16.0, "bell")
s.sound(25.6, "glass")
s.sound(34.4, "chime")
s.sound(40.6, "block", 25, 0.1)
s.sound(45.5, "bell")
s.sound(50.4, "block", 19, 0.06)
s.sound(52.0, "block", 19, 0.06)
s.sound(60.4, "block", 7, 0.06)
s.sound(63.6, "whoosh", 3, 0.25)

s = new("S20", "What happens later", 38, 13, ("rest", "R19"), BLACK, 6)
s.row("flush", 0.0, 9.0)
s.row("replay", 9.0, 15.0)
s.row("crash", 15.0, 24.0)
s.row("no_sync", 24.0, 31.0)
s.row("copy", 31.0, 34.5)
s.row("up", 34.5, 38.0)
s.key(0.0, REST["R19"])
s.key(3.0, (30, 28, 3.6, "drum", 40))
s.key(14.6, (30, 28, 3.6, "drum", 40))
s.key(17.0, (0, 46, 6.5, "ring", 32))
s.key(23.4, (0, 46, 6.5, "ring", 32))
s.key(25.4, (-20, 30, 5.0, "tape", 36))
s.key(30.6, (-20, 30, 5.0, "tape", 36))
s.key(32.0, (10, 28, 5.6, "chest", 36))
s.key(34.5, (10, 28, 5.6, "chest", 36))
s.key(38.0, (0, 58, 13, (0, 0, 0), 30))
s.text("TAG", 0.4, 37.4, "NOW", colour="era")
s.text("TITLE", 0.6, 37.4, s.title)
s.cap(0.2, "Later, the flusher writes the moves to SQLite: at a rated game end, after {F103.age}, or at {F103.game} for one game.")
s.cap(9.2, "A job thread stores the replay of each finished game.")
s.cap(15.2, "After a crash, the server replays the tape through the same kernel.")
s.cap(19.8, "A record without its first byte was never answered. It is dropped.")
s.cap(24.2, "The tape is not synced to the disk on every move. A crash of the whole machine can lose the last moves.")
s.cap(31.1, "Every {F105}, a copy goes to S3 if the data changed.")
s.marks = {"tape_in": 5.0, "medal": 5.4, "hourglass": 6.4, "scale": 7.4, "lights_out": 15.0, "lights_on": 15.8, "tape_forward": 17.0, "cut": 22.5,
           "drum_copy": 31.6}
s.must((5, "flusher"), (12, "reel"), (19, "shelf"), (22.5, "cut_record"), (29, "disc"), (33, "chest"))
s.sound(1.0, "paper")
s.sound(12.0, "reel")
s.sound(17.0, "punch", 50, 0.1)
s.sound(22.5, "knock")
s.sound(25.0, "low note")

s = new("S21", "From the other coast", 28, None, BLACK, BLACK, 6)
s.row("road", 0.0, 8.0)
s.row("sliver", 8.0, 15.0)
s.row("ruler", 15.0, 23.0)
s.row("four", 23.0, 28.0)
s.key(0.0, (0, 28, 9.5, "road", 30))
s.key(7.6, (0, 28, 9.5, "road", 30))
s.key(9.6, (20, 20, 0.9, "sliver", 60))
s.key(14.4, (20, 20, 0.9, "sliver", 60))
s.key(17.0, (0, 34, 12, "ruler", 28))
s.key(28.0, (0, 34, 12, "ruler", 28))
s.text("TITLE", 0.4, 27.6, s.title)
s.num(1, 2.8, 15.0, "{F23.far}", "median move, from the other coast")
s.cap(0.6, "From the other coast, a move on M13 takes {F23.far}.")
s.cap(8.2, "The server's share is at most {F23.move}: {F45:n} of the wait.")
s.cap(15.2, "Every build since M10 gives the far player about {F05}. Almost all of it is distance.")
s.cap(23.2, "From that coast, M10 to M13 each reach about {F40:n} moves a second.")
for _k in range(14):
    s.plate(16.0 + 0.3 * _k, f"ruler{_k}", "M%d: {F%d.far%s}" % (_k, 10 + _k, "_s" if _k == 2 else ""))
s.marks = {"tiles": facts.F["F05"].value, "sliver_tiles": facts.F["F23.move"].value}
s.must((11, "sliver"), *((21, f"ruler{_k}") for _k in range(14)))
s.sound(0.4, "accordion note")
s.sound(9.8, "tick")
s.sound(16.0, "falling note", 14, 0.3)

# ==== act VII ========================================================================================

s = new("S22", "One second at full load", 43, None, BLACK, ("rest", "R22"), 7)
s.row("spiral", 0.0, 4.0)
s.row("count", 4.0, 16.0)
s.row("labels", 16.0, 28.0)
s.row("orbit", 28.0, 37.0)
s.row("rise", 37.0, 43.0)
s.key(0.0, (58, 32, 75, (0, 0, -5), 35))       # rig units of M13: the whole spiral
s.key(4.4, (71, 17, 13, (0, 0, 2.3), 35))       # the ride: the height of the stack comes on top of the target
s.key(16.6, (124, 24, 137, (0, 0, 13.2), 37))    # the pull back: the four tall stacks stand side by side
s.key(37.0, (68, 19, 134, (0, 0, 13), 37))
s.key(43.0, REST["R22"])
s.text("TITLE", 0.4, 3.8, s.title)
s.cap(0.4, "One real second at full load. One card is one move.")
s.text("NUM1", 4.0, 17.4, "{F48}", None, (0.0, 1.0, 12.0, "{:.3f} s"))
s.text("NUM2", 4.0, 17.4, "M13: {F23.crank:n} moves", None, (0, facts.F["F23.crank"].value, 12.0, "M13: {:,.0f} moves"), "era")
s.slowed(4.0, 16.0, 1000, (4.0, 17.4))
for _k in range(14):
    s.plate(17.6 + 0.12 * _k, f"stack{_k}", "M%d {F%d.crank:n}" % (_k, 10 + _k))
s.cap(16.5, "The same type of small computer ran M0 and M13: {F10.crank:n} moves a second, then {F23.crank:n}.")
s.cap(22.4, "The beads are the trips for one move. M0 and the tall stacks have none.")
s.text("NOTE", 28.2, 37.0, "Full load is {F03.games}, or forty on Supabase. The test's own ceiling is near M9.", colour="cream")
s.cap(28.2, "CPU for one move: {F10.cpu} on M0, {F23.cpu} on M13.")
s.must(*((t, f"label{_k}") for t in (20, 25) for _k in range(14)), *((25, f"doll {_k}") for _k in range(14) if _k != 5), (36, "doll 5"))
s.sound(0.2, "held chord")
s.sound(4.0, "accelerando")
s.sound(16.0, "final chord")
s.sound(37.2, "music box")

s = new("S23", "The card lands", 22, None, ("rest", "R22"), BLACK, 7)
s.row("open", 0.0, 3.0)
s.row("fall", 3.0, 8.0)
s.row("lands", 8.0, 15.0)
s.row("end", 15.0, 22.0)
s.key(0.0, REST["R22"])
s.key(3.0, REST["R22"])
s.key(7.6, (19, 43, 4.35, (2.53, -4.95, 0.42), 42))        # over phone B; the place above the phone is for the last lines
s.key(22.0, (16, 43, 4.25, (2.53, -4.95, 0.42), 42))
s.text("CENTRE", 8.3, 14.7, "{F23.crank:n} moves a second.")
s.text("CENTRE2", 10.8, 14.7, "On a computer with {F43.cpus}, for about {F106}.")
s.text("CENTRE", 15.2, 21.6, "foolish.cards")
s.text("CENTRE2", 16.2, 21.6, "Play Durak with your friends.")
s.marks = {"doll_opens": 0.4, "tips": 3.2, "lands": 7.4, "screen_on": 7.6}
s.fly(3.2, 7.4, "stack13", "phoneB", "the ace")
s.must((2, "seed"), (5, "ace"), (7.6, "ace"), (9, "phoneB"))
s.sound(0.2, "music box")
s.sound(3.2, "air")
s.sound(7.4, "card place")
s.sound(7.6, "bell")
s.sound(20.0, "last chord")
s.done()

# The film times: each scene starts where the one before it ends.
_t = 0.0
for _s in SCENES:
    _s.t0, _t = _t, _t + _s.len
LENGTH = _t
FRAMES = round(LENGTH * FPS)
N = [int(b[3][0] + 0.5) for b in facts.ROWS]            # cards in each stack of S22: one card a move in one second


def scene(sid):
    return next(x for x in SCENES if x.id == sid)


# ---- the .srt ------------------------------------------------------------------------------------------

def stamp(t):
    ms = round(t * 1000)
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def srt(path):
    """The captions, and the centre lines of S01 and S23, with film times."""
    cues = []
    for x in SCENES:
        for c in x.texts:
            if c.zone in ("CAP", "CENTRE", "CENTRE2"):
                cues.append((x.t0 + c.t0, x.t0 + c.t1, c.text))
    cues.sort()
    # A centre line stays under the one that joins it; a cue ends where the next one starts.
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
    if x.card:
        for job, src in x._card_src:
            yield f"card {job}", src, say(src)


def loose_digits(src):
    """The digits of a text that are neither in a fact nor allowed."""
    src = _REF.sub("", src)
    for b in facts.BUILDS:
        src = src.replace(b.date, "")
    for a in ALLOW:
        src = re.sub(a, "", src)
    return re.findall(r"\d[\d.,]*", src)


IDS = [f"S{i:02d}" for i in range(1, 18)] + ["I01"] + [f"S{i:02d}" for i in range(18, 24)]        # the film order; I01 is an interlude


def check():
    """{rule: [faults]}."""
    r = {k: [] for k in ("facts", "film time", "rows", "camera", "reading", "zones", "digits", "words", "beads", "blocks", "hero", "objects", "events")}
    r["facts"] = facts.check()
    if len(SCENES) != len(IDS):
        r["film time"].append(f"{len(SCENES)} scenes, not {len(IDS)}")
    t = 0.0
    for i, x in enumerate(SCENES):
        if x.id != IDS[i] or abs(x.t0 - t) > 1e-9 or x.len != int(x.len):
            r["film time"].append(f"{x.id} starts at {x.t0}, and the one before it ends at {t}")
        t += x.len
        if i and SCENES[i - 1].end != x.start:
            r["film time"].append(f"{x.id} starts on {x.start}, and {SCENES[i - 1].id} ends on {SCENES[i - 1].end}")
        rows = sorted(x.rows.values())
        if rows[0][0] != 0 or rows[-1][1] != x.len or any(a[1] != b[0] for a, b in zip(rows, rows[1:])):
            r["rows"].append(f"{x.id}: the rows do not join up: {rows}")

        for a, b in zip(x.keys, x.keys[1:]):
            if b.t <= a.t:
                r["camera"].append(f"{x.id}: two keys at {b.t}")
        poses = {"handover": HANDOVER, "rest": REST.get(x.start[-1]), "black": None}
        if x.keys[0].t != 0 or x.keys[-1].t != x.len:
            r["camera"].append(f"{x.id}: the keys run from {x.keys[0].t} to {x.keys[-1].t}")
        if poses[x.start[0]] and x.keys[0][1:] != poses[x.start[0]]:
            r["camera"].append(f"{x.id}: does not start on its border")
        poses["rest"] = REST.get(x.end[-1])
        last = (x.keys[-1].az % 360 if x.keys[-1].az >= 360 else x.keys[-1].az,) + x.keys[-1][2:]
        if poses[x.end[0]] and last != poses[x.end[0]]:
            r["camera"].append(f"{x.id}: does not end on its border")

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
            if x.card and c.zone in ("NUM1", "NUM2", "PLATE") and c.t1 > x.card.t0 and c.t0 < x.card.t1:
                r["zones"].append(f"{x.id}: {c.zone} is on screen with the build card")
        if x.card:
            if x.card.t1 - x.card.t0 < 4:
                r["zones"].append(f"{x.id}: the build card holds less than 4 s")
            if x.rail and x.rail[1] > x.card.t0:
                r["zones"].append(f"{x.id}: the bead rail is on screen with the build card")
            r["zones"] += [f"{x.id}: card {j} has more than 2 lines of {CARD_LINE}: {ls}" for j, ls in x.card.lines
                           if len(ls) > 2 or max(map(len, ls)) > CARD_LINE]

        for where, src, printed in strings(x):
            for d in loose_digits(src):
                r["digits"].append(f"{x.id} {where}: {d} is not a fact: {src!r}")
            low = printed.lower().replace("\n", " ")
            if "\u2014" in printed or "\u2013" in printed:
                r["words"].append(f"{x.id} {where}: a long dash")
            if re.search(r"\bnot\b[^.]*\bbut\b", low):
                r["words"].append(f"{x.id} {where}: 'not ... but'")
            if where.startswith("CAP"):
                if low.rstrip().endswith("?"):
                    r["words"].append(f"{x.id} {where}: ends in a question mark")
                parts = [p for p in re.split(r"[.!?:]\s+", low.strip(". ")) if p]
                if sum(len(p.split()) < 4 for p in parts) >= 3:
                    r["words"].append(f"{x.id} {where}: three short sentences")

        if x.k is not None and x.act <= 5:
            for colour, names in zip(("red", "amber"), facts.TRIPS[x.k]):
                got = [h.name for h in x.hops if h.colour == colour]
                if got != list(names):
                    r["beads"].append(f"{x.id}: {len(got)} {colour} trips, and facts.py has {len(names)}")
            reds = [h for h in x.hops if h.colour == "red"]
            if any(b.t0 < a.t1 - 1e-6 for a, b in zip(reds, reds[1:])):
                r["beads"].append(f"{x.id}: two red trips at once")
            if reds and reds[-1].t1 > x.hero[1]:
                r["beads"].append(f"{x.id}: a red trip ends after the answer")
            if x.hops and not (x.rail and x.rail[0] <= min(h.t0 for h in x.hops) and max(h.t1 for h in x.hops) <= x.rail[1]):
                r["beads"].append(f"{x.id}: a trip outside the time of the bead rail")
            missing = {"CHECK", "PLAY", "KEEP", "TELL"} - set(x.studs) - ({"CHECK"} if x.k == 0 else set())
            if missing:
                r["hero"].append(f"{x.id}: no stud time for {missing}")
        if x.hero and not any(c.zone == "PLATE" for c in x.texts):
            r["hero"].append(f"{x.id}: a hero move with no time plate")
        if x.id == "S19" and two_digits(x._slow) != "2,000,000":
            r["hero"].append(f"S19 is slowed {two_digits(x._slow)} times, and its title says two million")

        used = [(h.frm, "hop") for h in x.hops + x.demo] + [(h.to, "hop") for h in x.hops + x.demo]
        used += [(v, "hop") for h in x.hops + x.demo for v in h.via] + [(p.obj, "plate") for p in x.plates]
        used += [(m.obj, "MUST_SEE") for m in x.see] + [(k.target, "camera") for k in x.keys if isinstance(k.target, str)]
        r["objects"] += [f"{x.id}: {what} names {o!r}, which is not in OBJECTS" for o, what in used if o not in OBJECTS]

        # A new plate on an object takes the place of the old one, so the old one must have had time to be read.
        r["objects"] += [f"{x.id}: a second plate on {b.obj} at {b.t}, {b.t - a.t:.1f} s after the first" for i, b in enumerate(x.plates)
                         for a in x.plates[:i] if a.obj == b.obj and b.t - a.t < 2]

        times = [(m.t, f"MUST_SEE {m.obj}") for m in x.see] + [(p.t, f"plate {p.obj}") for p in x.plates]
        times += [(n.t, f"sound {n.name}") for n in x.sounds] + [(t1, f"stud {j}") for j, t1 in x.studs.items()]
        times += [(h.t1, f"hop {h.name}") for h in x.hops + x.demo]
        r["events"] += [f"{x.id}: {what} at {at} is outside the scene" for at, what in times if not 0 <= at <= x.len]
        r["events"] += [f"{x.id}: {h.name} ends before it starts" for h in x.hops + x.demo if h.t1 <= h.t0]

    for sid, plates, name in (("S09", None, "m5_request"), ("S19", {"format": 1, "game": 7, "version": 4, "move": 3}, "request")):
        groups = dict(facts.BLOCKS[name])
        if plates:
            shown = dict(p.text.split(": ") for p in scene(sid).plates if p.obj.startswith("block_"))
            if {a: int(b) for a, b in shown.items()} != groups:
                r["blocks"].append(f"{sid}: the plates say {shown}, and facts.BLOCKS[{name!r}] is {groups}")
    for sid, at, n in (("S09", 5.4, "F65.request"), ("S15", 34.0, "F87.journal"), ("S19", 5.0, "F94.message"), ("S19", 50.4, "F100"),
                       ("S19", 60.4, "F94.answer"), ("S13", 31.2, "F39.tiles")):
        got = [q.n for q in scene(sid).sounds if q.t == at and q.name in ("block", "tick")]
        if got != [round(facts.F[n].value)]:
            r["blocks"].append(f"{sid} at {at}: {got} ticks, and {n} is {facts.F[n].value}")
    return r


def main(argv):
    if argv[:1] == ["--srt"]:
        print(f"{srt(argv[1])} captions in {argv[1]}")
        return 0
    if argv[:1] == ["--list"]:
        for x in SCENES:
            print(f"{x.id} {int(x.t0) // 60}:{int(x.t0) % 60:02d} {x.len:3d} s  {facts.NAMES[x.k] if x.k is not None else '-':4} {x.title}")
        print(f"length {int(LENGTH) // 60}:{int(LENGTH) % 60:02d}, {FRAMES:,} frames")
        return 0
    if argv[:1] == ["--scene"]:
        x = scene(argv[1])
        print(f"{x.id} {x.title}: film time {x.t0:.0f}, {x.len} s, {x.start} to {x.end}, hero {x.hero}, studs {x.studs}")
        for name in ("rows", "marks"):
            print(name, getattr(x, name))
        for name in ("keys", "texts", "plates", "hops", "demo", "see", "sounds"):
            for item in getattr(x, name):
                print(" ", item)
        print(" ", x.card)
        return 0
    faults = check()
    for rule, bad in faults.items():
        print(f"{'FAIL' if bad else 'ok  '} {rule}" + "".join(f"\n       {b}" for b in bad))
    print(f"{len(SCENES)} scenes, {LENGTH:.0f} s, {FRAMES:,} frames, {sum(len(x.zone('CAP')) for x in SCENES)} captions")
    return 1 if any(faults.values()) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
