"""The facts of the city bots film: each number and each claim on screen, with its unit and its source.

story.py prints a fact with `{BF07}` (the number and its unit) or `{BF07:n}` (the number alone).
STORYBOARD_BOTS.md section 6 holds the same list as a table.

Status:
    V   read at the source line that is named
    A   copied by a research agent; read it again before the final render (gate G5 refuses it there)
    D   derived from other facts or from a fixed table of story.py; the arithmetic is in the code
    T   printed by a tool (STORYBOARD_BOTS.md section 8); None until the tool runs, and G5 keeps a None off the screen
    O   open: no number is known; a None value shows nothing

A source `COMMIT:path lines` is read with `git show COMMIT:path`. A path alone is the file at the head of the
branch movie3d-bots-storyboard (20 December 2026). A commit is named by its short hash.
"""
import math
from collections import namedtuple
from decimal import ROUND_HALF_UP, Decimal

import game_b11

Fact = namedtuple("Fact", "id value unit num text source status note")
F = {}

C = "foolish/c/"
FUSION = C + "FUSION.md"
BLACKPOWDER = C + "BLACKPOWDER.md"
CORDITE = C + "CORDITE.md"
OCTOGEN = C + "OCTOGEN.md"
BOTS_C = C + "src/bots.c"
MEMORY = "foolish/docs/BOT_MEMORY.md"
BUDGET = "foolish/docs/WASM_L1_BUDGET.md"
NITRO = "ff0ff3b8~1:cnitro/"


def number(v, places=0):
    """1234.5 with 1 place is 1,234.5. A half goes up: 0.365 with 2 places is 0.37."""
    return f"{Decimal(repr(v)).quantize(Decimal(1).scaleb(-places), ROUND_HALF_UP):,}"


def add(fid, value, unit, source, status="V", places=0, num=None, note=""):
    """One fact. A None value prints as its id in brackets, so that a draft shows the hole."""
    assert fid not in F, fid
    if num is None:
        num = f"[{fid}]" if value is None else number(value, places) if isinstance(value, (int, float)) else str(value)
    text = num if not unit else f"{num}{unit}" if unit == "%" else f"{num} {unit}"
    F[fid] = Fact(fid, value, unit, num, text, source, status, note)
    return value


# ---- 6.1 the ladder ------------------------------------------------------------------------------------
# The eight city dolls in road order (tier order). BF01 to BF04: C/src/bots.c 133-247. The lead colours are the
# model sheets M1 to M8 of STORYBOARD_BOTS.md.

Doll = namedtuple("Doll", "key city tier km colour song")
DOLLS = [
    Doll("random", "Miami", 1, 9600, "#FF5FA2", 'Kygo, "Stole the Show"'),
    Doll("handwritten", "New York", 3, 7500, "#4FA89B", 'Robin S, "Show Me Love"'),
    Doll("robusta", "Seoul", 5, 6600, "#3FB6A8", 'LE SSERAFIM, "Eve, Psyche & The Bluebeard\'s wife"'),
    Doll("firecracker", "Madrid", 6, 3440, "#D7263D", 'Celia Cruz, "La Vida Es un Carnaval"'),
    Doll("blackpowder", "Vienna", 8, 1660, "#EFE3C2", 'Mozart, Requiem, "Lacrimosa"'),
    Doll("cordite", "Warsaw", 9, 1151, "#F08A24", "Chopin, Fantaisie-Impromptu"),
    Doll("octogen", "St. Petersburg", 10, 635, "#1F4E9A", 'Prokofiev, "Dance of the Knights"'),
    Doll("fusion", "Moscow", 11, 0, "#C8102E", "the National Anthem of the Soviet Union"),
]
KEYS = [d.key for d in DOLLS]
CITIES = [d.city for d in DOLLS]
_ROWS = (135, 212, 149, 159, 174, 184, 224, 247)        # the km and tier line of each doll in bots.c
_SONGS = (134, 211, 148, 158, 173, 183, 223, 246)
for _d, _row, _song in zip(DOLLS, _ROWS, _SONGS):
    add(f"BF01.{_d.key}", _d.city, "", f"{BOTS_C} 133-247")
    add(f"BF02.{_d.key}", _d.km, "km", f"{BOTS_C} {_row}")
    add(f"BF03.{_d.key}", _d.tier, "", f"{BOTS_C} {_row}")
    add(f"BF04.{_d.key}", _d.song, "", f"{BOTS_C} {_song}; the rule \"name the piece, never quote its lyrics\": {BOTS_C} 31",
        note="Chopin's opus number stays off the screen")
add("BF05.lo", 2, "", FUSION + " 7", note="players at a table")
add("BF05.hi", 8, "players", FUSION + " 7")
add("BF06", 2.5, "", BLACKPOWDER + " 86-91", places=3, note="mean place of an equal player at 4 seats: (N + 1) / 2")
add("BF07", 2.469, "", BLACKPOWDER + " 91", places=3, note="Seoul (robusta) at a table of three New York bots, 4 seats")
add("BF07.games", 1000, "games", BLACKPOWDER + " 91", note="seeds 910001 and up")
add("BF08", 2.199, "", BLACKPOWDER + " 91", places=3, note="Vienna (blackpowder), the same table")
add("BF09", 2.039, "", CORDITE + " 287-289", places=3, note="Warsaw (cordite), the same table, row pc 4")
add("BF10", -0.109, "places", FUSION + " 91", places=3, note="Moscow against St. Petersburg, the same deal, 4 seats")
add("BF10.pairs", 2016, "pairs of games", FUSION + " 91")
add("BF11", 92, "%", FUSION + " 111", note="St. Petersburg wins heads-up against New York; off screen for now")
add("BF12", None, "", "none: the repository holds no matrix row for firecracker", "O", note="UNVERIFIED; the Madrid slider shows no number")

# The rough strength of each rung against the rung below it (Alex, Q1: no ladder tool; WP0b read them in git).
# The kinds differ (Elo, mean place at one table, paired difference), so each text names its kind; only the two top
# rungs are paired on the same deals. A rung with None shows no number in B01 and B20.
LADDER = {
    "random": (None, "", "the first rung", "O", ""),
    "handwritten": ("Elo 1,067; Miami 824", "", C + "BLACKPOWDER.md 146, 150", "V", "arena of 3,000 games, 2 to 8 players"),
    "robusta": ("mean place 1.220; New York 1.503", "", "commit ec2141644 body", "V", "2 players at a New York table, 5,000 games"),
    "firecracker": (None, "", "commit 1f7c4894e body", "O",
                    "depends on the table: 1.308 against robusta's 1.220 at a New York table, 1.410 against 1.504 at an espresso table"),
    "blackpowder": ("Elo 1,167; Madrid 916", "", C + "BLACKPOWDER.md 144, 149", "V", "arena"),
    "cordite": ("mean place 2.447; Vienna 2.635", "", C + "CORDITE.md 333", "V", "4 players at a Vienna table, 400 games"),
    "octogen": ("-0.185 places against Warsaw, same deals", "", "531987dbc^:foolish/c/SEMTEX.md 131; " + OCTOGEN + " 9-28", "V",
                "paired, 2 players, 400 pairs, standard error 0.034; measured on semtex, the core of octogen"),
    "fusion": ("-0.109 places against St. Petersburg, same deals", "", FUSION + " 91", "V", "paired, 4 players, 2,016 pairs; BF10"),
}
for _key, (_v, _u, _src, _st, _note) in LADDER.items():
    add(f"BF13.{_key}", _v, _u, _src, _st, note=_note)

# ---- 6.2 the methods ------------------------------------------------------------------------------------

add("BF20", "uses_logs = 0", "", f"{BOTS_C} 133, 210", note="random and handwritten read no game log")
add("BF21", 12, "lines", "foolish/docs/BOT_IDEAS.md 38; " + C + "src/random_strategy.c has 12 lines", note="off screen")
add("BF22", "12 May 2026", "", "commit ec214164 (adds cnitro/src/robusta_strategy.c)", note="robusta, the first Monte Carlo bot")
add("BF23", 1.244, "", BLACKPOWDER + " 89", places=3, note="robusta against New York bots, 2 seats")
add("BF23.equal", 1.5, "", BLACKPOWDER + " 89", places=3)
add("BF24", 3.653, "", BLACKPOWDER + " 93", places=3, note="robusta, 6 seats")
add("BF24.equal", 3.5, "", BLACKPOWDER + " 93", places=3)
add("BF25", 4.844, "", BLACKPOWDER + " 95", places=3, note="robusta, 8 seats")
add("BF25.equal", 4.5, "", BLACKPOWDER + " 95", places=3)
add("BF26.lo", 4, "", BLACKPOWDER + " 20-24", note="worlds for each candidate at large tables")
add("BF26.hi", 5, "worlds", BLACKPOWDER + " 20-24")
add("BF27", 40, "cards", BLACKPOWDER + " 25-26", num="about 40", note="unseen, with 5 or more opponents")
add("BF28", "10 June 2026", "", "commit fe5ed0d3 (adds blackpowder_strategy.c and BLACKPOWDER.md)", note="blackpowder, first commit")
add("BF29.n", 3, "", BLACKPOWDER + " 46-49; " + FUSION + " 10", note="a void holds in 3 of each 4 worlds")
add("BF29.of", 4, "", BLACKPOWDER + " 46-49")
add("BF30", "common random numbers", "", BLACKPOWDER + " 58-63", note="each candidate plays the same worlds with the same play-out numbers")
add("BF31", 3.196, "", BLACKPOWDER + " 93", places=3, note="blackpowder, 6 seats, against New York bots")
add("BF32", 0, "wrong beliefs", BLACKPOWDER + " 51-53", note="off screen")
add("BF32.games", 1600, "games", BLACKPOWDER + " 51-53")
add("BF33", "ties dropped the first candidate; now the last", "", CORDITE + " 20-36; commit f1c5d9c6")
add("BF33.date", "10 June 2026", "", "commit f1c5d9c6")
add("BF34", "a 6 of clubs covered with the queen of spades (trump) in place of the 8 of clubs", "", CORDITE + " 28-30")
add("BF35.before", 2.08, "", CORDITE + " 34-35", places=3, note="mean place, 4 seats, against New York bots")
add("BF35.after", 1.9, "", CORDITE + " 34-35", places=3)
add("BF36", "one line", "", CORDITE + " 34")
add("BF37", 28, "cards", OCTOGEN + " 16-18", note="two players left, deck empty, 28 cards or fewer")
add("BF38.a", 400000, "positions", OCTOGEN + " 17", note="node budget")
add("BF38.b", 250000, "positions", OCTOGEN + " 17", note="the second node budget")
add("BF39.lo", 0.25, "%", OCTOGEN + " 21-23", places=2, note="better in this share of deals")
add("BF39.hi", 0.5, "%", OCTOGEN + " 21-23", places=1, note="worse in 0")
add("BF40", 1.8, "times", OCTOGEN + " 23", places=1, note="the decision time at 2 seats, about")
add("BF41", "2 July 2026", "", "commit 5b85ad69 (adds octogen_strategy.c)", note="octogen, first commit")

# ---- 6.3 fusion -----------------------------------------------------------------------------------------

add("BF50", "octogen whose pick a second, noisy race may overrule", "", FUSION + " 3-6, 12")
add("BF51", "the world seed depends on the strategy stream and the seat only", "", FUSION + " 57")
add("BF52", 30, "%", FUSION + " 5, 30", note="FUSION_NOISE 300 per mille of play-out decisions")
add("BF53", "a uniform pick from a small set of sensible moves", "", FUSION + " 5, 166-185")
add("BF54.lo", 35, "%", FUSION + " 45", note="twins: the top two score the same in each world")
add("BF54.hi", 53, "%", FUSION + " 45")
add("BF55", "the earlier candidate in rank order wins: dump widest, spend cheapest", "", FUSION + " 46")
add("BF56", 0.15, "places", FUSION + " 47", places=2, num="about 0.15", note="the value of the rank order")
add("BF57.before", 50, "%", FUSION + " 48", note="tied share at 6 seats, noise 1 per mille")
add("BF57.after", 22, "%", FUSION + " 48")
add("BF58.four", 0.08, "places", FUSION + " 43, 49", places=2, num="+0.08", note="fixed cost of the first fusion, 4 seats")
add("BF58.six", 0.28, "places", FUSION + " 43, 49", places=2, num="+0.28", note="6 seats")
add("BF59", -0.15, "places", FUSION + " 49", places=2, note="the gain of the noise itself, about, at each size")
add("BF60", "octogen's pick is never culled in the noisy race", "", FUSION + " 6, 57")
add("BF61", 2, "standard errors", FUSION + " 31, 59", note="of the paired difference; FUSION_SHADOW 20")
add("BF62", "an exact tie never overrules", "", FUSION + " 60, 227")
for _i, (_a, _b) in enumerate(((-0.072, -0.041), (-0.128, -0.057), (-0.077, -0.031)), 1):
    add(f"BF63.{_i}", _a, "places", FUSION + " 62", places=3, note=f"bar at {_i} standard errors, 4 seats")
    add(f"BF64.{_i}", _b, "places", FUSION + " 62", places=3, note=f"bar at {_i} standard errors, 6 seats")
_B65 = {2: (-0.164, 0.025), 3: (-0.144, 0.039), 4: (-0.109, 0.043), 5: (-0.099, 0.043), 6: (-0.073, 0.064), 7: (-0.100, 0.062), 8: (-0.009, 0.062)}
for _n, (_m, _w) in _B65.items():
    add(f"BF65.{_n}", _m, "places", FUSION + " 87-95", places=3, note=f"fusion against octogen, {_n} seats, same deal")
    add(f"BF66.{_n}", _w, "places", FUSION + " 87-95", places=3, note="the half width of the 95% interval")
add("BF65.pairs", 2016, "pairs", FUSION + " 87-95", note="for each cell")
add("BF66.level", 95, "%", FUSION + " 87-95")
add("BF67", 0.006, "places", FUSION + " 91", places=3, num="+0.006", note="the first fusion at 4 seats, same seeds; off screen")
add("BF68", "56% to 67% (first fusion: 33% to 50%)", "", FUSION + " 99", note="pairs with the same result as octogen; off screen")
add("BF69.lo", 2.3, "", FUSION + " 118-123", places=1, note="times octogen's time for a move")
add("BF69.hi", 2.8, "times", FUSION + " 118-123", places=1)
add("BF70.octogen", 3.6, "ms", FUSION + " 121", places=1, note="a move at 4 seats")
add("BF70.fusion", 8.9, "ms", FUSION + " 121", places=1)
add("BF71", "29 October 2026", "", FUSION + " 11, 305-307", note="live as Moscow")
add("BF72", "31 October 2026", "", FUSION + " 80", note="the shadow measured")
add("BF72.days", 2, "days", "BF72 - BF71", "D")
add("BF73", "separate noise stream; unfinished play-out scored middle; half the worlds; noise 500 per mille; tie bands 0.02 and 0.05",
    "", FUSION + " 67-76")
add("BF74.kestrel", 1.71, "points a game", FUSION + " 130-131", places=2, note="off screen")
add("BF74.ours", 1.43, "points a game", FUSION + " 130-131", places=2, note="off screen")

# BF75: the replayed decision of B11, from the kernel at commit 9883e25e (tools/fusion_facts/run.sh, STORYBOARD_BOTS.md
# 8.1). The values come from game_b11.py, which the tool prints. At move 49 the deck is empty, the trump suit is hearts
# (no trump card), seat 3 has no cards, and Moscow covers the 9 of spades.
_TOOL = "tools/fusion_facts/run.sh, game_b11.py "
add("BF75.seed", game_b11.SEED, "", _TOOL + "SEED", "T", num=str(game_b11.SEED), note="4 seats, fusion at seat 0, octogen at seats 1 to 3")
add("BF75.move", game_b11.MOVE, "", _TOOL + "MOVE", "T")
add("BF75.worlds", game_b11.WORLDS, "worlds", _TOOL + "WORLDS", "T")
add("BF75.pinned", game_b11.PINNED_WORDS, "", _TOOL + "PINNED_WORDS", "T", note="octogen's pick in the quiet race")
add("BF75.noisy", game_b11.NOISY_WORDS, "", _TOOL + "NOISY_WORDS", "T", note="the noisy pick; it clears the bar and is played")
add("BF75.diff", game_b11.DIFF, "places", _TOOL + "DIFF", "T", 2, note="0.365: the mean paired difference")
add("BF75.bar", game_b11.BAR, "places", _TOOL + "BAR", "T", 2, note="2 standard errors; one standard error is 0.030")
add("BF75.twins_move", game_b11.TWINS_MOVE, "", _TOOL + "TWINS_MOVE", "T",
    note="the jack of clubs and the jack of spades against the jack of clubs: a tie in all 840 worlds; octogen plays the pair")
add("BF75.twins_a", game_b11.TWINS_CANDIDATES[game_b11.TWINS[0]][2], "", _TOOL + "TWINS_CANDIDATES", "T")
add("BF75.twins_b", game_b11.TWINS_CANDIDATES[game_b11.TWINS[1]][2], "", _TOOL + "TWINS_CANDIDATES", "T")

# The example cases of B10: a positive difference means that the noisy pick placed better in that world.
EXAMPLES = {
    "BF76": (+1, 0, 0, +1, -1, 0, +1, 0, 0, -1, 0, +1),      # case A: kept
    "BF77": (+1, +1, 0, +1, +1, 0, +1, +1, 0, +1, 0, +1),    # case B: changed
    "BF78": (0,) * 12,                                       # case C: twins, kept
}


def paired(d):
    """(mean, two standard errors) of a list of paired differences."""
    n = len(d)
    m = sum(d) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in d) / (n - 1))
    return m, 2 * sd / math.sqrt(n)


for _fid, _d in EXAMPLES.items():
    _m, _bar = paired(_d)
    add(f"{_fid}.mean", _m, "places", f"the mean of the {len(_d)} differences of {_fid}", "D", 2)
    add(f"{_fid}.bar", _bar, "places", f"2 x sd / sqrt({len(_d)}) of the differences of {_fid}", "D", 2)
    add(f"{_fid}.verdict", "changed" if _m > _bar else "kept", "", f"{_fid}.mean against {_fid}.bar; BF62", "D")
add("BF79.shown", 12, "worlds", "the world rail of the fusion stage holds 12 toy tables (STORYBOARD_BOTS.md, the fusion stage)", "D")
add("BF79.rail", 8, "worlds", "the world rail of B04 holds 8 toy tables (STORYBOARD_BOTS.md B04)", "D")
# story.py adds the means of its example tables (TABLE_B07 and the others) as D facts BF79.<table>.<lane>.

# ---- 6.4 bots that left -------------------------------------------------------------------------------

add("BF80.date", "10 May 2026", "", "commit eb903200", note="the first C transformer")
add("BF80.files", 23, "files", "commit eb903200 shortstat")
add("BF80.lines", 3714, "lines", "commit eb903200 shortstat")
add("BF81", "2 layers, 2 heads, width 64, feed-forward 128", "", NITRO + "src/nn.h 13-17")
add("BF81.layers", 2, "layers", NITRO + "src/nn.h 13-17")
add("BF81.heads", 2, "heads", NITRO + "src/nn.h 13-17")
add("BF82", 50000, "parameters", NITRO + "HANDOFF.md 8", note="about")
add("BF83.kinds", 91, "kinds", NITRO + "src/tokenize.h 13, 63-64 (VOCAB_SIZE = TOK_CARD_BASE 39 + NUM_CARDS 52)", num="90",
    note="about 90 (BF85b); the comment beside VOCAB_SIZE says 79, which is wrong")
add("BF83.length", 192, "tokens", NITRO + "src/tokenize.h 73 (MAX_SEQ_LEN)")
add("BF84", "one card (its suit set relative to trump), or a marker such as role, hand, table, history or seat", "",
    NITRO + "src/tokenize.h 20-37, 53-60, 93-95", note="corrected: the markers also hold size buckets, progress and battle")
add("BF85", 54, "actions", NITRO + "src/tokenize.h 14-20; " + NITRO + "src/nn.h 112",
    note="52 cards, pickup, stop; the answer comes from the first position (CLS)")
add("BF85.cards", 52, "cards", NITRO + "src/tokenize.h 13 (NUM_CARDS)")
add("BF86.games", 80000, "games", NITRO + "HANDOFF.md 9-10", note="espresso self-play")
add("BF86.epochs", 5, "epochs", NITRO + "HANDOFF.md 9-10")
add("BF86.hours", 2.3, "h", NITRO + "HANDOFF.md 9-10", places=1, note="about")
add("BF87.random", 96.2, "%", NITRO + "HANDOFF.md 16", places=1, note="heads-up against random")
add("BF87.espresso", 40.4, "%", NITRO + "HANDOFF.md 17", places=1, note="heads-up against espresso")
add("BF88.date", "11 June 2026", "", "commit ff0ff3b8", note="the C code is deleted")
add("BF88.commit", "ff0ff3b8", "", "commit ff0ff3b8")
add("BF88.files", 44, "files", "commit ff0ff3b8 shortstat")
add("BF88.lines", 12574, "lines", "commit ff0ff3b8 shortstat", note="removed")
add("BF89.date", "7 July 2026", "", "commit 3eb63b3c", note="the TypeScript side is deleted")
add("BF89.lines", 3701, "lines", "commit 3eb63b3c shortstat")
add("BF90", "Both ML tracks plateaued below the handwritten ceiling", "", C + "README.md 133-135")
add("BF91.params", 2.4, "million parameters", "commit a8354745 body line 1", places=1, note="GRPO network dynamite, 11 May 2026, about")
add("BF91.copied", 82, "%", "commit a8354745 subject and body line 2", note="of handwritten's moves copied (top-1)")
for _n, _v in ((2, 15), (4, 9), (6, 5.5), (8, 7.5)):
    add(f"BF92.{_n}", _v, "%", "commit a8354745 body line 16", places=0 if _v == int(_v) else 1,
        note=f"GRPO wins against handwritten, 200 games, {_n} seats")
add("BF93.params", 123000, "parameters", "eb46abc9~1:foolish/c/TORPEX.md 34")
add("BF93.worse", 0.473, "places", "eb46abc9~1:foolish/c/TORPEX.md 30, 34", places=3, num="+0.473",
    note="worse at 4 seats, paired against semtex at cordite tables")
add("BF93.date", "3 July 2026", "", "commit 81d54508c, the first torpex commit")
add("BF94", "learning loses to simulation in this game", "", "eb46abc9~1:foolish/c/TORPEX.md 60-61", note="at this compute scale")
add("BF95.speed", 255, "times", C + "CORDITE_RESEARCH.md 188-190; commit b38db9db, 4 July 2026", note="faster")
add("BF95.place", 3.23, "", C + "CORDITE_RESEARCH.md 188-190", places=2, note="mean place where 2.5 is level")
add("BF95.level", 2.5, "", C + "CORDITE_RESEARCH.md 188-190", places=1)
add("BF96", "at 3 or more seats it stays below octogen", "", "eb46abc9~1:foolish/c/NOVICHOK.md 1, 4-5, 20-21; " + OCTOGEN + " 167-169")
add("BF96.seats", 3, "", "eb46abc9~1:foolish/c/NOVICHOK.md 20-21")
add("BF97.date", "11 October 2026", "", "commit eb46abc9", note="semtex, torpex and novichok are deleted")
add("BF97.lines", 4573, "lines", "commit eb46abc9 shortstat")
add("BF98", "a flat world budget; about half the worlds at 6 to 8 seats", "", f"{BOTS_C} 122-129", note="cordite_max")
add("BF99.knobs", 7, "knobs", C + "RETRO_BELIEF.md 3-5, 194-198", note="belief knobs tried on fusion, 31 October to 1 November 2026")
add("BF99.gains", 0, "proven gains", C + "RETRO_BELIEF.md 3-5, 194-198", note="PR #456 closed on 9 November 2026")
add("BF100", "parked for later. Nothing here is built.", "", "foolish/docs/BOT_IDEAS.md 3-5", note="Tiny Durak Bots")
add("BF101", "removed from play 10 January 2026 (slow issue); file deleted 16 July 2026", "", "commits af390a25, 6df96452",
    note="the bot that asked a hosted language model")

# ---- 6.5 fake consistency and real consistency (Act V) ------------------------------------------------------
# Act V will go here when Alex has rewritten it. The facts are copied as the storyboard writes them; nobody has read
# them again. Old Supabase paths are at the repository root. The status letter is the weakest part of the
# storyboard's status; the note holds that status as written.
_ACT_V = (
    ("BF110", "17 July 2025", "commit 952bee40 \"better locking for the bot loop\"", "V", "V (subject); the bot loop's lock: a row in bot_locks"),
    ("BF111", "19 July 2025; 9 tries, sleep 100 ms times the try", "commit a61b4207; 956918be2:supabase/functions/_shared/utils.ts 108-124", "A", "V (subject); A (lines); the game's lock: a row in game_locks"),
    ("BF112", "10 s", "956918be2:supabase/functions/_shared/utils.ts about 47-60", "A", "A; a game lock older than 10 s is deleted and taken"),
    ("BF113", "The table-row locks were advisory and unfenced: a stale lock could be stolen while its holder was still writing", "commit 5ebe11c8 body, lines 1-2", "V", "V; quote"),
    ("BF114", "stale for 150 s; the runtime killed at about 15 s", "commit 093cb0bd, 16 June 2026, \"fix the ~5-min deadlock\"", "A", "V (subject); A (body)"),
    ("BF115", "5", "commit 5ebe11c8 body, lines 2-3", "V", "V; 5 tables in 5 separate transactions"),
    ("BF116", "two 4 of spades on the table", "commit 5ebe11c8 body, lines 3-4", "V", "V; a reader saw a half-applied state"),
    ("BF117", "about 7 min", "commit 73b659b6 body, 16 June 2026", "A", "A; a quiet tab stalled a bots-only game"),
    ("BF118", "fix for deadlock bot situation (14 July 2025); quick bot bump method to get stuck games out of a rut (20 July 2025)", "commits 3691f40d, 1d05bb4c", "A", "A"),
    ("BF119", "80 of 80 runs; the table stayed wrong in 68 of 80", "caaa41d5:tests/stress/FINDINGS_CLIENT.md", "A", "A; phantom card with reordered pushes"),
    ("BF120", "949 and 1,620 in 6 games", "caaa41d5:tests/stress/FINDINGS.md 55-56", "V", "V; pushes older than the screen's state at 120 ms and 250 ms"),
    ("BF121", "8 July 2026", "commit 3b6b6fd1 body, line 3", "V", "V; the belief bots ran blind on the server"),
    ("BF122", "self-test red for 6 brains: random, robusta, firecracker, gunpowder, cordite, octogen", "commit 31e7e59b, 17 September 2026; docs/ARCHITECTURE_AS_A_PATTERN.md 355", "A", "V (doc); A (names)"),
    ("BF123", "found at 4, 5, 6 and 7 seats in 40 seeds for each seat count", "commit 4fef3fe1; ARCHITECTURE_AS_A_PATTERN.md 356", "V", "V; random bots repeated one board"),
    ("BF124", "-", "foolish/docs/RULES_DUPLICATION_FINDINGS.md 28-44", "A", "A (off screen); two rule sets disagreed"),
    ("BF125", "49 duplicate rows", "foolish/server/src/store/bot_seed.c 10-12", "V", "V"),
    ("BF130", "16 June 2026", "commit 5ebe11c8; migration 20260616030000_cas_concurrency.sql", "V", "V; a version number on the game row"),
    ("BF131", "0 card faults in about 25,000 committed moves; about 6,000 conflicts, each one done again", "caaa41d5:tests/stress/FINDINGS.md 12", "A", "V (25k); A (6k)"),
    ("BF132", "18 June 2026", "commit caaa41d5 subject", "V", "V; each push carries the version"),
    ("BF133", "0% in each test cell (before: up to 98%)", "caaa41d5:tests/stress/FINDINGS_FIX.md 47, 50", "A", "V (0%); A (98%)"),
    ("BF134", "2 July 2026", "commit 9a341551 subject", "V", "V; the logs go into the same transaction"),
    ("BF135", "each 10 s; lease 25 s", "commit 73b659b6; 8ca788b16:supabase/functions/_shared/bot_actions.ts 39; migration 20260616040000_bot_heartbeat_cron.sql 26-31", "V", "V"),
    ("BF136", "17 September 2026", "commits b42c6df7, 5b665ade; TypeScript game deleted in bc7f31cf", "A", "A; V (bc7f31cf)"),
    ("BF137", "TABLE_STALE_ROUND", "commit 58d27b2e, 13 July 2026; C/src/table.h 44, 60-64", "A", "A"),
    ("BF138", "17 September 2026", "commit cfc48115 subject", "V", "V; a bot decision is a function of the stored row and the deal seed"),
    ("BF139", "3,520 test positions", "commit 4fef3fe1 subject; ARCHITECTURE_AS_A_PATTERN.md 357-358", "V", "V"),
    ("BF140", "15 October 2026", "commit 0c73c837 subject", "V", "V; a game's pushes go out in its commit order"),
    ("BF141", "19 October 2026; 26 bytes for a one-card move", "commit a2412588 subject; L/facts.py F98", "V", "V; the journal"),
    ("BF142", "6 rounds of kill -9; the recovered game equals the acknowledged game", "foolish/server/test/unit_journal.c 465", "A", "A"),
    ("BF143", "0 of 10,000 games differ; before the fix 196 of 9,988", "commit cca6c8b1, 17 October 2026, subject and body", "V", "V"),
    ("BF144", "31 October 2026; 1,024 bytes", "commit 00704895; foolish/docs/BOT_MEMORY.md 1, 17-20, 29", "V", "V; the bot memory is one block"),
    ("BF145", "-", "BOT_MEMORY.md 25, 44", "V", "V; the block is stored in the game row"),
    ("BF146", "0 differences in 50,438 moves and 41,586 rows, on 2 builds", "BOT_MEMORY.md 96-109", "V", "V"),
    ("BF147", "2,105 games, 53 million cards, 0 fake", "commit 1309b7ca, 1 November 2026", "A", "A"),
    ("BF148", "29 October 2026", "commit 17b09a7a", "V", "V; one bot registry"),
    ("BF149", "7; 8; 56", "C/src/bots.h 13; C/src/bots.c 76-78", "V", "V; accounts for each city; cities; accounts"),
    ("BF150", "%Moscow 1 to %Moscow 7", "foolish/server/src/store/bot_seed.c 3-4, 15-16", "V", "V"),
    ("BF151", "2c58c4a2-a254-4a75-a465-db25fce8de79; 1,000", "C/src/bots.c 248; C/src/table.h 682", "V", "V"),
    ("BF152", "29 October 2026: 14 accounts renamed, 7 added, 49 rows kept", "C/FUSION.md 308-313", "V", "V"),
    ("BF153", "a process crash keeps the page cache, an OS crash may not", "foolish/server/src/store/journal.h 7-10; L/facts.py F99", "A", "A"),
)
for _fid, _v, _src, _st, _note in _ACT_V:
    add(_fid, _v, "", _src, _st, note=_note)

# ---- 6.6 size and speed: one stop of B19 for each commit --------------------------------------------------------
# Each row shows one commit's own before and after; the machines and builds differ between rows.

STOPS = [   # (fact, the date on the post, the short hash on the post)
    ("BF160", "10 June", "439412a3"),
    ("BF161", "12 June", "98cfbbc9"),
    ("BF162", "4 July", "eb8e0b32"),
    ("BF164", "6 to 9 July", "dbf0cfe3"),
    ("BF167", "9 to 10 July", "39fd171e"),
    ("BF168", "11 July", "665a1c46"),
    ("BF169", "17 September", "bc7f31cf"),
    ("BF171", "9 November", "d0680469"),
    ("BF172", "19 December", "422d8265"),
]
for _fid, _date, _hash in STOPS:
    add(f"{_fid}.date", _date, "", f"commit {_hash}", note="the date on the stop post; the year is 2026")
    add(f"{_fid}.commit", _hash, "", f"commit {_hash}")
add("BF160", 8, "times smaller", CORDITE + " 38-44", num="about 8", note="compact worlds: the copy of a world in the hot loop")
add("BF161.bytes", 200, "bytes", "commit 98cfbbc9 body; " + CORDITE + " 81", num="about 200", note="bitboard play-out state")
add("BF161.times", 4, "times the play-outs", "commit 98cfbbc9 body", num="about 4")
add("BF162.before", 900, "", f"{BOTS_C} 100-103; commit eb8e0b32 body line 6", note="worlds, about, before the early stop")
add("BF162.after", 50, "worlds", f"{BOTS_C} 100-103; commit eb8e0b32 body line 6", note="about, on a clear lead")
add("BF163.before", 2008, "µs", "commit eb8e0b32 body line 9", note="cordite in wasm, one decision")
add("BF163.after", 1410, "µs", "commit eb8e0b32 body line 9")
add("BF164.before", 56, "MB", "commit dbf0cfe3 subject", note="wasm memory of the bot modules")
add("BF164.after", 10, "MB", "commit dbf0cfe3 subject")
add("BF165.a", 299, "KB", "commit 58089d10 body line 14", note="bots.wasm as shipped")
add("BF165.b", 155, "KB", "commit 58089d10 body line 14")
add("BF165.c", 47, "KB", "commit 58089d10 body line 14")
add("BF165.commit", "58089d10", "", "commit 58089d10")
add("BF166.before", 64, "pages", "commit cbf60174 body line 9; " + BUDGET + " 44-51", note="bots.wasm linear memory; 4 MiB")
add("BF166.after", 18, "pages", "commit cbf60174 body line 9; " + BUDGET + " 44-51", note="1.13 MiB")
add("BF166.commit", "cbf60174", "", "commit cbf60174")
add("BF167.a", 1, "MiB", BUDGET + " 281-282", note="the solver's table")
add("BF167.b", 128, "KiB", BUDGET + " 281-282")
add("BF167.b2", 64, "KiB", BUDGET + " 281-282", note="corrected: the storyboard left out this step")
add("BF167.c", 32, "KiB", BUDGET + " 281-282")
add("BF167.ratio", 32, "times", "BF167.a / BF167.c: 1,024 KiB / 32 KiB", "D")
add("BF167.faster", 6, "%", "commit eed82782 body", num="about 6")
add("BF167.games", 3000, "games", "commit eed82782 body", note="0 outcome flips over 3,000 espresso games")
add("BF167.commit2", "eed82782", "", "commit eed82782")
add("BF168.size", 2.6, "KiB", "commit 665a1c46 body; " + C + "LEAFBOOK.md 50", places=1, note="LEAFBOOK: a book of solved ends")
add("BF168.before", 64, "", "commit 665a1c46 body", num="about 64", note="p50 ms")
add("BF168.after", 56, "ms", "commit 665a1c46 body")
add("BF169", 15488, "lines", "commit bc7f31cf shortstat", note="the TypeScript game shape and its bots are deleted")
add("BF170", "two more brains cost +5.1 KB gzip; the research brains cost the phone +62 KB of code and +335 KB of data", "",
    f"{BOTS_C} 57-67, 255-262", note="29 October 2026, 17b09a7a; off screen")
add("BF171.before", 2016, "", MEMORY + " 82-83, 127, 172-176", note="bytes for the resident of a game whose seats read no memory")
add("BF171.after", 992, "bytes", MEMORY + " 82-83, 127, 172-176")
add("BF171.rss", 3.0, "MiB", MEMORY + " 172-176", places=1, note="RSS at 4,096 games, down; off screen")
add("BF172.share", "2/5", "", "commit 422d8265 body (ANIM_BRISK)", note="animations at this share of their time")
add("BF172.wait", 300, "ms", "commit 422d8265 body", note="the server started a bot move this long after the commit; off screen")
add("BF173", 102188, "bytes", FUSION + " 246", note="web.wasm, the same with and without fusion; off screen")


def check():
    """A list of the faults in this file."""
    bad = []
    for f in F.values():
        if not f.source or f.status not in ("V", "A", "D", "T", "O"):
            bad.append(f"{f.id}: no source or status")
        if f.status in ("V", "A", "D") and f.value is None:
            bad.append(f"{f.id}: status {f.status} with no value")
        if "\u2014" in f"{f.text} {f.source} {f.note}":
            bad.append(f"{f.id}: a long dash")
    want = {"BF76": (0.17, 0.41, "kept"), "BF77": (0.67, 0.28, "changed"), "BF78": (0.0, 0.0, "kept")}
    for fid, (m, b, v) in want.items():
        got = (round(F[fid + ".mean"].value, 2), round(F[fid + ".bar"].value, 2), F[fid + ".verdict"].value)
        if got != (m, b, v):
            bad.append(f"{fid}: {got}, and the storyboard has {(m, b, v)}")
    if not F["BF75.diff"].value > F["BF75.bar"].value or game_b11.VERDICT != "overrule":
        bad.append("BF75: the real decision of B11 does not clear the bar")
    if len(game_b11.TILES) != game_b11.WORLDS or abs(sum(game_b11.TILES) / game_b11.WORLDS - game_b11.DIFF) > 0.0005:
        bad.append(f"BF75: the {len(game_b11.TILES)} tiles of game_b11.py do not give the mean {game_b11.DIFF}")
    if F["BF167.ratio"].value != F["BF167.a"].value * 1024 / F["BF167.c"].value:
        bad.append("BF167.ratio is not 1 MiB / 32 KiB")
    if len(DOLLS) != 8 or [d.tier for d in DOLLS] != sorted(d.tier for d in DOLLS) or list(LADDER) != KEYS:
        bad.append("the eight dolls and their rungs are not in tier order")
    return bad


def pending():
    """The facts that have no value: a T fact before its tool ran, or an O fact."""
    return [f.id for f in F.values() if f.value is None]


if __name__ == "__main__":
    for f in F.values():
        print(f"{f.id:16} {f.status}  {f.text[:40]:40} {f.source}")
    raise SystemExit("\n".join(check()) or None)
