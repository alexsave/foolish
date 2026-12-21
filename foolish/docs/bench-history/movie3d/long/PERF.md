# Where the time of a frame goes

Measured on 20 December 2026: M1 with 8 GPU cores, 16 GB, Blender 5.2.2, EEVEE on Metal.
Another program used up to 4 CPU cores for the whole session, so CPU rows can be high.
The base is `../film.py` at 1920x1080, 16 samples, PNG, one Blender process.

## Is it one hotspot?

Yes in size, no in kind.
The sample loop is 73% of the frame with the PNG save included (1,613 of 2,204 ms, mean of four frames).
It is not one dumb mistake: inside it, light, shadows, reflections and geometry share the cost.
Two dumb ones were under it: the card stacks drew themselves again into the shadow maps, and each frame tore the engine down.

## The top 20

The unit is ms a frame at the base settings.
The numbers are the mean of frames 1500 (Supabase), 8000 (open box), 8950 (card flood) and 9540 (wide shot), unless a row names its frames.
Rows overlap: rows 2 to 9 are mostly parts of row 1, so the shares do not add to 100%.
M is measured. E is an estimate from a measured share.

| # | hotspot | ms | share | how | now |
|---|---|---|---|---|---|
| 1 | The sample loop, 16 x 101 ms | 1,613 | 73% | M: 16 samples against 1 | 4 samples in `fast`, 1 in `prelim` |
| 2 | Shadows, all parts | 597 | 27% | M: shadows off | rows 5 and 6 |
| 3 | Compute work of the deferred layer: reflections, ambient light, shadow tests | 550 | 25% | E: 27% of GPU time in a Metal trace, frame 9540 | falls with the samples |
| 4 | Light and surface shading, 4 area lights | 550 | 25% | E: 27% of GPU time, same trace | falls with the samples |
| 5 | Screen ray tracing with fast ambient light | 368 | 17% | M: ray tracing off | stays: the floor needs it |
| 6 | Shadows of the card stacks: 381 flood, 215 wide, 0 elsewhere | 149 | 7% | M: stacks against stand-in boxes, 16 samples | about 0, hidden boxes cast the shadow |
| 7 | PNG save, of it 62 to 77 in the compression | 170 | 8% | M: 5 saves of each format | 33 as JPEG 98 |
| 8 | Surface data pass (gbuffer) | 140 | 6% | E: 7% of GPU time | falls with the samples |
| 9 | Depth of field | 125 | 6% | M: off | stays |
| 10 | Engine start and stop for each single render call: 60 town, 97 wide, 122 flood, at 1 sample | 93 | 4% | M: single calls against one animation call, three scenes | 0 |
| 11 | Mesh upload again in each call, a part of row 10 | 77 | 3% | E: 14% of `sample` stacks, frame 9540 at 1 sample | about 10 |
| 12 | Depth pass | 73 | 3% | E: 3.6% of GPU time | falls with the samples |
| 13 | Depsgraph build and update, a part of row 10 | 40 | 2% | E: 7% of `sample` stacks, frame 9540 | about 5 |
| 14 | Writing the file, with 8-bit conversion | 39 | 2% | M: BMP without view transform | in the 33 of row 7 |
| 15 | Materials made again in each call, a part of row 10 | 25 | 1% | E: 4.5% of `sample` stacks | about 4 |
| 16 | Compositor and bloom | 21 | 1% | M: off | stays |
| 17 | World light capture in each frame | 16 | 1% | E: Metal trace, scaled to the normal speed | open: `world.probe_resolution` |
| 18 | View transform | 12 | 1% | M: 3 and 21 ms in two frames | stays |
| 19 | Start of Blender, 1.4 s a 300-frame chunk | 5 | 0.2% | M: overnight logs | 1 to 2 with 1,200-frame jobs |
| 20 | Python pose of the scene | 2 to 4 | 0.2% | M: timer in the loop | stays |

Outside the main pass: the lettering of the short cut cost 196 ms a frame (M, overnight logs, two processes).
The long cut draws each distinct picture once, which is 25% to 38% of the frames in S05, S13, S14 and S22 (M).
The join cost 38 ms a frame at 960x540 and now costs 16 (M, S02, busy CPU); the output of the alpha-only blur has the same bytes.

What did not help, all measured:

- Persistent data gives nothing on top of one animation call.
- Fast ambient light off is slower by about 100 ms, because EEVEE then traces those rays.
- The denoiser costs 330 ms, as much as 3 samples.
- A planar probe for the floor costs about 75 ms a sample and turns the brown floor blue-black.
- No shadow on the two weak lights saves 60 ms at 4 samples and changes the light in the whole picture (27 dB).
- The edge filter at 4 samples makes flicker a little worse, so only `prelim` uses it.
- A third Blender process: 110 ms against 103 with two, in the card flood.

## The presets

| | prelim | fast | full |
|---|---|---|---|
| size, rate | 960x540, 30 | 1920x1080, 60 | 1920x1080, 60 |
| samples | 1 | 4 | 12 |
| shadow detail | .25 | .5 | 1 |
| edge filter | on | off | off |
| file | JPEG 92 | JPEG 98 | PNG |

Main pass with two processes, in ms a frame of throughput.
`prelim` is over 300 frames with the start of Blender included.
`fast` is the time of each process divided by two, over 120 frames, without the start, and with the edge filter still on.

| scene, frames | prelim | fast | full |
|---|---|---|---|
| S01 | 81 | 438 | open |
| S05, Supabase | 93 | 506 | 1,467 |
| S14, open box | 111 | 491 | open |
| S22, card flood | 111 | 494 | 1,326 |
| S22, wide shot | 92 | 469 | open |
| mean | 98 | 480 | 1,397, two scenes |

Hours for the whole film.
These are estimates from the table and from the lettering rates, without the join for `fast` and `full`.

| | 59,100 frames, 60 a second | 29,550 frames, 30 a second |
|---|---|---|
| before: 1.68 s and 0.20 s a frame | 30.9 | 15.4 |
| full | 23.5 | 11.7 |
| fast | 8.4 | 4.2 |
| fast with `--samples 2` | 5.9 | 3.0 |
| prelim, join included | - | 1.0 to 1.1 |

The target of `prelim` is 1 hour, which is 122 ms a frame.
It is not proven: the parts add to 120 to 130 ms.
The GPU is the limit: even a frame with almost nothing in it takes 58 ms at this size.

## Picture checks

- Noise of EEVEE: the same frame twice differs by at most 2 levels, in 0.002% of the pixels.
- One animation call against single calls: 0 pixels differ in the 3 frames compared.
- Stand-in boxes against real stack shadows: 48 dB flood, 57 dB at frame 9300, 55 dB wide. By eye I see no difference, except a slightly cleaner stack side.
- 4 samples: the floor mirror is a little weaker, and the card edges of the stacks show grain in the flood.
- 2 samples: the floor mirror is at about half strength, with more grain on stacks and gold edges.
- 1 sample: no floor mirror and grain on gold. EEVEE traces the mirror from the sample before, so the first sample has none.

Flicker is the mean change from frame to frame that the 16-sample version does not have, in levels of 255, over 32 frames:

| samples | town | card flood |
|---|---|---|
| 1 with edge filter | 2.3 | 7.1 |
| 2 with edge filter | 1.4 | 3.4 |
| 4 | 0.9 | 2.2 |
| 8 | 0.5 | 1.0 |

The noise pattern is the same in each frame already, so a fixed seed is no extra gain.

## Still open

- `prelim` over 300 frames in each scene when the scenes are final, with lettering and join in one run.
- `full` on S01, S14 and the wide shot; `fast` without the edge filter.
- The flicker clip of a slow camera move over the floor. The clip of the card flood exists.
- `world.probe_resolution`, at 128 and 256.
- The lettering pass through `boot.run()`: 14 s against 19 s for 145 pictures, 60 of 60 compared frames equal. The patch is ready but not in `hud.py`.

## Work renders (20 December, one Blender in the queue)

| part of a 960x540 picture with 1 sample, 134 to 140 ms | share |
|---|---|
| Blender waits for the GPU to end the picture | 23% |
| Blender waits for the GPU's answer about shadows | 21% |
| scene copy for the renderer | 20% |
| bloom and edge filter | 10% |
| colour change and file | 9% |

One Blender waits for almost half of the time, so a second one fills the gaps.
80 pictures take 15.0 s with one process, and 160 take 20.0 s with two: 1.5 times the rate (S09 and S14, start included).
Size has little effect: 480x270 costs 134 ms and 960x540 costs 140 ms.
Four samples at 960x540 cost 391 ms, and 314 ms with the light shadows of `prelim`.
The gates draw no picture, and most of G4 is Blender's own update of the scene, about 25 ms for each time it looks at.

## Rough (20 December, a profile of the live prelim render)

`/usr/bin/sample` on a Blender of the full prelim render (S03, 960x540, 1 sample), share of the render loop:

| part | share |
|---|---|
| GPU work of the picture (render_sample) | 24% |
| Blender waits for the GPU to end the picture | 23% |
| compositor: bloom, edge filter, and a new compile of its shaders for each frame (10%) | 18% |
| colour change, dither and JPEG file | 18% |
| shadows: shadow render 9%, wait for the shadow answer 8% | 17% |
| scene copy and scene update | 19% |

The preset `rough` keeps size and samples, and sets `lite`: shadows, traced light, fast GI, dither and the compositor go off, and the JPEG quality is 80.
It removes the compositor and the shadow parts above, about a third of each frame.
Measured on the live film render (two Blenders, frame file times): prelim 163 to 175 ms a frame for each Blender (S01 to S04), rough 104 to 127 ms (S04 end, S05), so 1.4 to 1.6 times the rate.
In rough, the wait for the GPU picture (32%) and the colour change and file (24%) are now the largest parts.

The preset `rough2` gives back cheap shadows and bloom: shadows only from the key light, at shadow scale .25 (.125 with a 2 cm texel gave speckles on faces), 1 step and no jitter, light threshold .1, coarse volumes, and the bloom at Low quality on the CPU compositor.
The GPU compositor compiles its shaders for each frame because `RE_RenderAnim` frees the compositor before each frame (`RE_FreeGPUTextureCaches`), and Python has no setting to stop this; the CPU compositor has no shaders to compile.
A first rough2 with a 128 MB shadow pool cost 130 ms a frame with one Blender: the wait for the shadow answer grew to 35% of the frame (8% with 512), so the pool stays at 512.

## Full, measured (20 December, the live final render)

The final render runs `render.sh --preset full` with two Blenders: 1920x1080, 12 samples, PNG.
In S01 and S02, each Blender takes 1.8 to 2.0 s a frame, and the two give one frame each 0.95 to 1.0 s (frame file times, 126 frames in 2 minutes).
The GPU is 91% to 100% busy, 99% in most of 20 readings (`ioreg`, "Device Utilization %").

`/usr/bin/sample` for 15 s on each Blender (S01 and S02 at the same time), share of the render loop, mean of the two:

| part | share |
|---|---|
| Blender waits for the GPU in the shadow answer, once a sample | 79% |
| other GPU work of the 12 samples | 2% |
| read of the picture from the GPU, mostly a wait for the GPU | 6% |
| PNG file: deflate 5%, filter choice 2.6%, the rest 0.5% | 8% |
| colour change | 2% |
| compositor (bloom), of it 0.3% for the shader compile | 2% |
| scene update for the frame, depsgraph build included | 1% |

The GPU is the limit: each Blender waits for it 87% of the time, and the other Blender fills its CPU parts.
So a cut of CPU time gains at most the time when the GPU is idle, about 2%.

What was checked, all with the same picture:

- PNG compression 0 instead of 15: the save is 80 ms instead of 139 ms (5 saves, one frame), with the same pixels (`framemd5`).
  But a frame is 6.2 MB instead of 1.5 to 1.9 MB, so 275 GB more for the film, for a gain of 2% or less. It is not in the preset.
- Shadow pool 1024 MB instead of 512: the same picture (PSNR against the final frames 86.6, 82.5 and 75.5 dB, as with 512, which is the noise of EEVEE), and no gain in the time (3 frames of S01 at a time with the final render).
- `state.finish()` already sets `hide_render` only on the objects that change; the scene update is 1% at this preset.
- The view layer has only the combined pass, so there is no extra pass to read.
