"""The music plan of the city bots film: which Lyria clip plays where (STORYBOARD_BOTS section 12, Q4).

All music is real Lyria audio that Alex graded (~/Dev/lyria-cities/LISTENING_NOTES.md), cut on its own beats.
The audio and the beat tables stay outside git: LYRIA and GRID name them, and an environment variable can move each.
A part starts at a scene time, but its real start is the bar line that the plan finds nearest to that time.
score.py turns the plan into source ranges (score.plan) and the cue list."""
import os

LYRIA = os.environ.get("FOOLISH_LYRIA", os.path.expanduser("~/Dev/lyria-cities"))
# the beat tables of the suite builders: lines "beat TIME POSITION", position 1 is a downbeat
GRID = os.environ.get("FOOLISH_LYRIA_GRID", os.path.expanduser("~/Music/foolish_cities_v7_sampled/work/an"))

# clip id: (city, file under LYRIA, Alex's verdict, the window he approved (seconds, None = to the end))
CLIPS = {
    "miami_02": ("Miami", "1_miami/miami_02_clip_edm_synth_lead.mp3", "fascinating, could be the main melody", (0, None)),
    "miami_21": ("Miami", "1_miami/miami_21_clip_neon_arp_drive.mp3", "keep, gets even better with drums", (0, None)),
    "ny_16": ("New York", "2_newyork/ny_16_clip_rhodes_808_filter_moves.mp3", "YES, that sounds like NYC", (0, None)),
    "se_10": ("Seoul", "3_seoul/se_10_song_kpop_suite.mp3", "excellent: the build at 0:35, the drop and the chorus after it", (35, 70)),
    "ma_30": ("Madrid", "4_madrid/ma_30_clip_carnival_horn_hook_major.mp3", "keep, yes this is salsa music", (0, None)),
    "vi_08": ("Vienna", "5_vienna/vi_08_piano_concerto_storm.mp3", "yes, now this is more like it", (0, None)),
    "wa_03": ("Warsaw", "6_warsaw/wa_03_nocturne_cellos.mp3", "YES YES YES, the Warsaw sound", (0, None)),
    "wa_11": ("Warsaw", "6_warsaw/wa_11_song_long_elegy.mp3", "very good, very solid throughout", (0, None)),
    "sp_21": ("St. Petersburg", "7_stpetersburg/sp_21_clip_dark_palace_waltz.mp3", "keep, YES", (0, None)),
    "sp_19": ("St. Petersburg", "7_stpetersburg/sp_19_clip_lanterns_celesta_darkening.mp3", "keep, yeah good", (0, None)),
    "sp_17": ("Moscow", "7_stpetersburg/sp_17_clip_heavy_dotted_march_plain.mp3", "part: belongs to Moscow, everything before 0:27", (0, 27)),
    "sp_05": ("St. Petersburg", "7_stpetersburg/sp_05_lanterns_celesta.mp3", "good: ok before 0:20, very good after 0:20", (20, None)),
    "sp_14": ("St. Petersburg", "7_stpetersburg/sp_14_clip_swan_interlude.mp3", "ok", (0, None)),
    "sp_18": ("St. Petersburg", "7_stpetersburg/sp_18_clip_ballet_fight_chase_b.mp3", "keep, nice", (0, None)),
    "wa_24": ("Warsaw", "6_warsaw/wa_24_clip_concerto_slow_movement_warm_strings.mp3", "part: 0:19 onwards has potential", (19, None)),
    "wa_27": ("Warsaw", "6_warsaw/wa_27_clip_mazurka_minor_major_minor.mp3", "part: not it, except from 0:25 on", (25, None)),
    "vi_14": ("Vienna", "5_vienna/vi_14_clip_angry_piano_alone.mp3", "yes", (0, None)),
    "vi_16": ("Vienna", "5_vienna/vi_16_clip_quiet_menace_pizzicato.mp3", "yes", (0, None)),
    "vi_17": ("Vienna", "5_vienna/vi_17_clip_angry_piano_alone_b.mp3", "keep, yeah good", (0, None)),
    "mo_14": ("Moscow", "8_moscow/mo_14_clip_soldiers_missing_home.mp3", "YES, the faint folk instrument and the solemn hums", (0, None)),
    "mo_15": ("Moscow", "8_moscow/mo_15_clip_army_arrives_round.mp3", "good", (0, None)),
    "mo_11": ("Moscow", "8_moscow/mo_11_song_unstoppable_army.mp3", "good, pretty good", (0, None)),
    "mo_03": ("Moscow", "8_moscow/mo_03_mens_choir_chant.mp3", "YES, now we're talking, great choir melody", (0, None)),
    "mo_24": ("Moscow", "8_moscow/mo_24_clip_rock_army_march.mp3", "keep, very good if we can make it work", (0, None)),
    "mo_21": ("Moscow", "8_moscow/mo_21_clip_army_arrives_unison_climax.mp3", "part: good after 0:17", (17, None)),
    "mo_06": ("Moscow", "8_moscow/mo_06_army_climax.mp3", "YES", (0, None)),
}


class Part:
    """One clip in a run.

    at: (scene id, seconds into the scene) where the part should start.
    src: the source time to start from; the plan starts at the first downbeat at or after it.
    loop: the source time to jump back to (on a downbeat) when the part reaches the end of its window.
    unit: "bar" (stop on a bar line) or "beat" (stop on a beat; for the short pieces of the rides).
    end: the part ends with the clip's own ending; the plan counts it back from the end of the run.
    gain: dB against the common part loudness."""

    def __init__(self, clip, at, src=0.0, loop=None, unit="bar", end=False, gain=0.0, why=""):
        self.clip, self.at, self.src, self.loop, self.unit, self.end, self.gain, self.why = clip, at, src, loop, unit, end, gain, why


class Run:
    """Parts that play without a gap from the start of scene a to the end of scene b. Between runs the picture dips to black."""

    def __init__(self, a, b, parts, why=""):
        self.a, self.b, self.parts, self.why = a, b, parts, why


# The order of the dolls on the road (storyboard 1.4) and the hook of each city for the two rides.
# The second ride (B20) takes another bar of each clip, so the return comes back changed.
RIDE1 = [("miami_02", 9.0), ("ny_16", 5.0), ("se_10", 45.0), ("ma_30", 8.0), ("vi_08", 0.3), ("wa_03", 2.0), ("sp_21", 6.0)]
RIDE2 = [("miami_02", 17.0), ("ny_16", 20.0), ("se_10", 52.0), ("ma_30", 20.0), ("vi_08", 17.0), ("wa_03", 16.0), ("sp_21", 15.0)]
RIDE1_T, RIDE1_DT = 6.6, 1.2          # B01: the camera passes doll i at 6.6 + 1.2 * i
RIDE2_T, RIDE2_DT = 0.0, 1.0          # B20: at 0.6 + 1.0 * i; the first piece starts with the scene

TRIALS = [("sp_05", 20.0), ("sp_18", 0.0), ("sp_14", 0.0), ("sp_05", 26.0), ("sp_18", 10.0), ("sp_14", 8.0), ("sp_05", 21.5),
          ("sp_18", 5.0), ("sp_14", 4.0), ("sp_05", 24.0), ("sp_18", 15.0), ("sp_14", 12.0), ("sp_05", 22.5), ("sp_18", 20.0)]

RUNS = [
    Run("B01", "B01", [Part("mo_14", ("B01", 0.0), 0.0, unit="beat", gain=-2, why="the road to Moscow opens on Moscow's solemn hums")]
        + [Part(c, ("B01", RIDE1_T + RIDE1_DT * i), s, unit="beat", why="the ride: one piece of each city as the camera passes its doll")
           for i, (c, s) in enumerate(RIDE1)]
        + [Part("mo_15", ("B01", RIDE1_T + RIDE1_DT * 7), 0.0, why="Moscow, the last doll, carries the strength table and the plaza")],
        "B01: one clip a city on the ride"),
    Run("B02", "B02", [Part("miami_02", ("B02", 0.0), 0.0, why="Miami rolls dice: its main melody"),
                       Part("ny_16", ("B02", 11.0), 0.0, why="New York gets the same hand")]),
    Run("B03", "B03", [Part("se_10", ("B03", 0.0), 36.8, why="the build of 0:35; the drop lands as the seven tables deal (scene 7 s)"),
                       Part("ma_30", ("B03", 24.0), 0.0, why="the light on Madrid comes up")]),
    Run("B04", "B04", [Part("vi_08", ("B04", 0.0), 0.0, loop=16.6, why="Vienna: the storm concerto")]),
    Run("B05", "B05", [Part("wa_03", ("B05", 0.0), 0.0, unit="beat", why="Warsaw: the cello nocturne from its first note")]),
    Run("B06", "B06", [Part("sp_21", ("B06", 0.0), 0.0, why="St. Petersburg: the dark palace waltz")]),
    Run("B07", "B12", [Part("sp_17", ("B07", 0.0), 0.0, loop=12.0, why="Moscow arrives with heavy steps: the dotted march Alex moved to Moscow"),
                       Part("mo_11", ("B08", 0.0), 17.4, why="the twins: the band of the unstoppable army"),
                       Part("mo_03", ("B09", 0.0), 0.0, why="the coin flip: the choir chant"),
                       Part("mo_24", ("B10", 0.0), 0.0, loop=16.0, why="the pin and the stick: the rock march, near the top of the act"),
                       Part("mo_21", ("B11", 0.0), 17.0, why="one real decision: the unison climax, once"),
                       Part("mo_06", ("B11", 10.4), 0.0, loop=16.4, why="the card is played, and Moscow goes live: the army climax")],
        "the fusion stage is Moscow's; each scene takes another Moscow clip"),
    # Rev 2 scenes (guarded: score.py skips a run whose scenes are not in story.py).
    Run("B12a", "B12a", [Part("wa_24", ("B12a", 0.0), 19.0, loop=19.0, why="the Oracle: warm strings that wait, the slow movement from 0:19")]),
    Run("B13", "B13", [Part("sp_19", ("B13", 0.0), 0.0, loop=16.3, why="the transformer has no city: celesta that darkens, for glass tones and a bot that was deleted")]),
    Run("B14", "B14", [Part("wa_11", ("B14", 0.0), 0.0, end=True, why="six bots that left: the last part of the elegy, to its own ending")]),
    # B14a to B14n: short trial scenes of bots with no city. One playful family (the celesta toy-box of St. Petersburg
    # and its ballet chase), cut on beats; each scene takes another clip or another bar range of one.
    Run("B14a", "B14n", [Part(c, ("B14" + k, 0.0), s_, loop=s_, unit="beat", why="a bot with no city: the toy-box celesta, another piece each scene")
                         for k, (c, s_) in zip("abcdefghijklmn", TRIALS)]),
    # B15 to B18: tense, then resolving.
    Run("B15", "B18", [Part("vi_16", ("B15", 0.0), 0.0, loop=8.0, why="quiet menace in pizzicato: the tension starts"),
                       Part("vi_14", ("B16", 0.0), 0.0, loop=8.0, why="the piano turns angry: the tension grows"),
                       Part("vi_17", ("B17", 0.0), 0.0, loop=8.0, why="the angry piano again, the peak"),
                       Part("wa_27", ("B18", 0.0), 25.0, loop=25.0, why="minor turns to major: the arc resolves")]),
    Run("B19", "B19", [Part("miami_21", ("B19", 0.0), 0.0, loop=17.4, why="smaller and faster: the arp drive, drums from 0:17, for speed and progress")]),
    Run("B20", "B20", [Part(c, ("B20", RIDE2_T + RIDE2_DT * i), s, unit="beat", why="the ride again, other bars of each city")
                       for i, (c, s) in enumerate(RIDE2)]
        + [Part("mo_11", ("B20", RIDE2_T + RIDE2_DT * 7), 0.0, end=True, why="Moscow ends the film with the army song's own last chord")]),
]


# The doll on screen (storyboard section 7): scene id -> the cities that may play at a time into the scene.
# A change of doll inside a scene may move by MARGIN seconds, so that the music changes on a bar line.
MARGIN = 1.5


def _two(first, second, at):
    return lambda t: {first} if t < at - MARGIN else {second} if t >= at + MARGIN else {first, second}


DOLL = {"B02": _two("Miami", "New York", 11.0), "B03": _two("Seoul", "Madrid", 24.0),
        "B04": lambda t: {"Vienna"}, "B05": lambda t: {"Warsaw"}, "B06": lambda t: {"St. Petersburg"}}
DOLL.update({f"B{k:02d}": (lambda t: {"Moscow"}) for k in range(7, 13)})
