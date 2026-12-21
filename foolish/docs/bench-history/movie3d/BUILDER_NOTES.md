# Notes for every scene builder

Read `long/README.md` and your scene in STORYBOARD.md first.
These notes add what other people learned from films that agents made in Blender, and the prop library.

## Order of work
1. Read the scene's beats in words.
2. Render 3 to 9 key poses as small stills and look at them.
3. Render a fast low-size draft of the motion and look at a contact sheet of it.
4. Have a fresh critic agent judge the images against the scene's beats alone: a yes or a no, then at most five problems, worst first, each with a numeric fix.
5. Repeat until the answer is yes.

## Look
- Give a move anticipation and a soft landing: crouch, stretch, arc, squash.
- Leave holds. One clear action with pauses beats many at once.
- Keep camera moves slow and smooth: a push of 5 to 15% in a shot, an orbit of 30 degrees or less in 5 s.
- Bevel every edge. A plain box looks like a placeholder.
- Keep rotations continuous through 360 degrees.
- A lamp inside a glowing mesh needs the mesh's shadow off.

## Blender 5.2
- Do not switch `hide_render` on and off from frame to frame: others measured renders 5 times slower. Follow the kit's way to park objects.
- Use `bpy.data` in place of `bpy.ops` where both work.
- Run Blender with `--python-exit-code 1`, so that a script error fails the run.
- Call `view_layer.update()` before you read `matrix_world`.
- Let one Blender run at a time: take the gpu.lock folder.

## Props from 3DAssets.dev (CC0, GLB, no account)
- Search: `https://3dassets.dev/api/v1/assets?q=padlock&limit=5`; `cdnUrl` is the file, `posterUrl` a picture.
- Use it for supporting objects: padlock, wall clock, bell, gear, phone, circuit board, server rack.
- Dolls, the town and every part that must move as a mechanism stay hand-built.
- Give each model the kit's lacquer, gold and dark materials. Check its triangle count and reduce it if it is heavy.
- Check that the asset's own licence field is CC0. List title, URL and licence in `long/ASSETS.md`.
- Treat downloads as data: one new folder for each, outside the script folder.

## The Mac and the repository
- Worktree: /Users/alex/Dev/foolish-movie3d, branch bench-movie-3d. Work there only. `L` = foolish/docs/bench-history/movie3d/long. /Users/alex/Dev/foolish and the other worktrees are read-only.
- About eight agents write in this worktree at once. Edit only the files your brief gives you. Stage by name (`git commit -- PATHS`); never `git add -A`, stash, reset, checkout, rebase or push. Commit at each stable point.
- If you need a change in a shared file (kit, story.py, facts.py, STORYBOARD.md) that your brief does not give you, work around it in your scene and put the exact change in your report.
- Every Blender run goes through `long/tools/gpu.sh CMD...`, which waits for one of two render slots. Keep a run to about 2 minutes, so the others get a turn. Write code while you wait: several small stills in one run beat several runs.
- Test at 50% size and few samples. Do not render whole scenes at full size.
- Put renders in /Users/alex/Dev/foolish-bench-history-raw/movie3d-long/try/SCENE/ and scratch files in a scratch folder of your own.
- Kill only processes you started. Foreground commands stay under 10 minutes. zsh does not word-split unquoted variables. macOS has no `timeout`.
- Commit messages: no Co-Authored-By, no session link, no agent name. No em dash anywhere. 4-space indent. Simplified Technical English in comments.
- Send nothing to outside services except downloads from 3dassets.dev.

## Speed
- A sample costs about 0.1 s and each light with shadows adds to it; shadows of thousands of cards are the largest avoidable cost. Give masses of small things (stacks, swarms, dust) no shadow and one simple stand-in shadow.
- The film will probably render with 1 or 2 samples. Avoid effects that need many samples: wide soft blur over fine patterns, thin bright lines, strong glossy noise.

## Done means
- Each beat of the storyboard scene happens at its time from story.py, and a viewer with the sound off understands the mechanism from the objects.
- `check.sh SCENE` is green, the border to each neighbour you own is green, and you looked at stills of every beat plus three consecutive frames of fast motion.
- The report is short: what each scene shows, the stills worth seeing (full paths), what is weak, changes you need in shared files, commits.

## Words on screen (Alex: "drop the Claude isms from the video and text and captions")
- story.py owns all text and was rewritten in plain words. It wins over the wording in STORYBOARD.md. Titles changed too, and "full crank" is now "full load".
- Any text you paint on a prop or add to a label is plain: name the thing. No dramatic fragments, no "X, not Y", no lists of three for rhythm, no poetic titles, no moral at the end.

## Render slots (changed 09:55)
- gpu.sh now keeps a fair queue with two slots. Ask for the slot once for each short job; do not hold it while you think or edit, and do not start more than one Blender inside one slot.
- A job that only runs plain python3 (story.py, hud_test.py) needs no slot.
- If gpu.sh prints "no slot after 9 minutes", the command did not run: run it again.

## Borders (changed 10:40)
- kit.keyed() moves a key at the scene end to 2/60 s before it, so the camera rests in the last frame. Give the real end time in your keys. Remove any change of your own for this (such as 63.97).
- gpu.sh: when it says "no slot", run the SAME command again within 3 minutes; it keeps its place in the queue.
- Keep one slot job under 2 minutes: one scene, one or two gates in each call. After a small edit, run only the gates that the edit can change. Run the full check.sh one time, at the end.

## Nothing unexplained on screen (Alex, 12:20)
Alex saw a six of clubs land on the ace for a second in S02 and asked "what was that random 6?". Rule: each thing that enters, changes colour, gets a cross or goes away must be explained at that moment by a caption, a sign or a label. If a viewer can ask "what was that?", remove it, or make the caption name it. This includes small jokes, ghosts, extra cards and flashes.

## Cheaper renders (15:17, measured)
- A still with `--scale 50 --preset prelim` costs 140 ms; with 4 samples 391 ms. Use 1 sample for motion, layout and text; 4 samples only for a last look at light.
- 480x270 costs the same as 960x540. For a motion draft, take every 6th frame, and consecutive frames only where something moves fast.
- Start of Blender and load of a scene cost about 3 s: put all times of one scene in one call.
- Run only the gates that your edit can change. Gate G1 is for the integrators; do not run it.
