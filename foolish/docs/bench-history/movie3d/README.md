# The backend history as fourteen nested dolls

A 3D film of the foolish backend, M0 to M13, made in Blender 5.2 on this Mac from the numbers in `../RESULTS.md`.
Each build is a painted nesting doll, and the film follows one move (the ace of hearts) through each build's server.
The screen names M0 to M13 are the rows M-6 to M7 of that file; M1 and M8 show the rows M-5fix and M2fix.

There are two cuts:

- The long cut, in `long/`: 17:28, 24 scenes (S01 to S23 and the iMessage interlude I01), 169 captions.
  This is the one to watch.
  The rough cut is `/Users/alex/Dev/foolish-bench-history-raw/movie3d-long/race/film_race.mp4` (960x540, 30 fps, with lettering and music).
- The first cut, in this folder: 2:46, the same dolls and the finale.
  Its files are listed at the end of this page.

## Quick start: the next film

1. Copy `long/` to a new folder.
2. Write the storyboard: scenes, beats, captions, facts (see `STORYBOARD.md`).
3. Put the times, the text and the numbers in `story.py`, and the sourced numbers in `facts.py`.
4. Build one scene per file in `scenes/`, from the parts in `kit/` (see `long/README.md`).
5. Check each scene: `./check.sh SNN`.
6. Make the music: `python3 check_sound.py OUT.wav`.
7. Make a rough cut: put `score.wav` in a folder, then run `fast/race.sh FOLDER/race 2` (about 45 minutes for 17 minutes of film).
   Run `fast/letter.sh FOLDER/race 2` in a second terminal to do the lettering at the same time.
8. Watch it, fix, and make the rough cut again.
9. Make the final: `./render.sh WORKDIR --preset fast`, then `./grade.sh WORKDIR OUT.mp4`.

## How it was made

The work took about 20 hours, from 23:27 on 19 Dec 2026 to 19:43 on 20 Dec 2026.
Agents did all of it, and Alex reviewed pictures and set the rules.

1. The first cut (2:46) came in one night.
   Alex sent it back: too short, and it must go over the architecture.
2. A Fable agent wrote `STORYBOARD.md`: 23 scenes, the facts each scene shows, a shared kit, and work packages.
3. One Opus agent built the kit (`long/kit/`): dolls, cards, phones, the town of Supabase, the AWS clouds, the clockwork machine, the camera, lettering zones and the gates.
4. Builder agents (Opus and Sonnet) built the scenes in parallel, a few scenes each, in one shared worktree.
   Each builder followed `BUILDER_NOTES.md`: stills first, then a motion draft, then a fresh critic agent judges the pictures against the beats.
5. Audit agents looked for things on screen that no caption explains.
   Alex's rule: if a viewer can ask "what was that?", remove it or name it.
6. A Sonnet agent wrote the music in `score.py`: a folk tune, a bed for each act, and a sound for each event, checked by `check_sound.py`.
7. Integrator agents ran every gate on every scene, fixed what blocked, and joined the scenes.
8. A race made the rough cut: a new renderer (`long/fast/`) against the normal one.
   The new one finished in 45 minutes; the normal one would have needed about 2.5 hours.

Alex added the iMessage interlude (I01) in the middle of the work.
`tools/imsg_facts/` takes its numbers from the real kernel, so the replay link and the bits a move are true.

## The rules that made it work

- A frame is a pure function of its number.
  Each pose sets the whole scene from the time, and `kit/state.py` puts every value back first.
  So a stopped render continues, two Blenders can share the frames, and a gate can test one frame alone.
- All text, times and numbers live in `story.py` and `facts.py`.
  A number on screen without a fact is a gate failure (G5).
- Randomness comes only from `kit/rng.py`, with names for each draw (G6).
- Gates check each scene before anyone looks at it.
  They find text on text, hidden key objects, camera jumps, and state that leaks between frames.
  See the gate table in `long/README.md`.
- Words on screen are plain: they name the thing and say what it does.
- Two Blenders at a time at most, through `long/tools/gpu.sh`, a fair queue with two slots.
  More gave no speed, because the GPU is the limit.

## Rendering

| way | size, rate | time a frame | whole film | use |
|---|---|---|---|---|
| `fast/race.sh` | 960x540, 30 | 78 ms | 45 min | rough cut |
| `render.sh --preset rough2` | 960x540, 30 | 130 to 180 ms | about 1.5 h | rough cut with shadows |
| `render.sh --preset fast` | 1920x1080, 60 | 480 ms | about 9 h | final |
| `render.sh --preset full` | 1920x1080, 60 | 1.0 to 1.4 s | 18 to 25 h | final, 12 samples |

- `fast/race.py` draws the EEVEE viewport into a GPU buffer and pipes raw frames into ffmpeg.
  It skips the scene copy and the image files of a normal render.
  It has no shadows and no depth of field, and ffmpeg adds the glow.
- At full quality, 79% of a frame is the GPU drawing shadows for each sample.
  `PERF.md` has every profile and what each change gained.
- `long/tools/live/` shows the newest frames in a browser while a render runs: `python3 live.py FOLDER`, then open `live.html`.

## Lessons for next time

- Make the rough cut early, with the fast renderer.
  A full-quality render of 17 minutes takes a day.
- Check every scene against "nothing unexplained on screen" before the join, not after.
- A soft dark band behind captions keeps them readable on bright brass (`hud.py`).
- Dust near the camera shows as a large blurred orb; `kit/world.py` shrinks any mote nearer than 1.5 units.
- A `-0.0` that a pose left behind broke the frame purity check.
  `kit/state.py` now puts values back bit for bit, and `tests/rest_test.py` proves it.
- Agents that edit one worktree at once must commit only their own hunks (`git apply --cached`).

## Where things are

- `long/README.md`: how to build a scene, the kit, the gates, render and join.
- `long/PERF.md`: speed measurements.
- `BUILDER_NOTES.md`: the notes every builder agent got.
- `STORYBOARD.md`, `STORYBOARD_I01.md`: the storyboards.
- `/Users/alex/Dev/foolish-bench-history-raw/movie3d/tex`: the textures (`./make_textures.sh` makes them).
- `/Users/alex/Dev/foolish-bench-history-raw/movie3d-long/`: renders, the score and the rough cut.

## The first cut

```sh
./make_textures.sh WORKDIR/tex
./render.sh WORKDIR PATH/TO/foolish/public/audio/gen OUT.mp4
```

- `story.py`: the timeline and the numbers. Every other file reads it.
- `film.py`: the main pass. A frame is a pure function of its number, so a stopped render continues where it was.
- `hud.py`: the lettering, on a transparent film.
- `score.py`: the music (the folk tune Korobeiniki) and the sounds.
- `grade.sh`: joins the passes and the sound.
- `camcheck.py`: checks that the camera path has no jumps.

In the finale, one card is one move: each stack holds one second of that build's moves at full load.
