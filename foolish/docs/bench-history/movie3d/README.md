# The backend history as fourteen nested dolls

A 3D movie of the foolish backend, M0 to M13, made in Blender 5.2 from the numbers in `../RESULTS.md`.
The screen names M0 to M13 are the rows M-6 to M7 of that file; M1 and M8 show the rows M-5fix and M2fix.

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
