# movie3d/bots - the city bots film (storyboard)

This folder holds the plan for a 3D film about the eight city bots of foolish.
The film tells how each bot thinks, which bots have no city, and how a bot's turn ran on rented functions.
The plan is a storyboard: scenes, cameras, poses, captions, facts, model sheets, music and work packages.
The film itself is the next step; a builder makes it from this plan with the kit in [`../long/`](../long/).

| file | contents |
|---|---|
| [STORYBOARD_BOTS.md](STORYBOARD_BOTS.md) | the full storyboard, revision 2 (21 December 2026) |

## The film in numbers

| item | value |
|---|---|
| length | 11:50 (710 s), 60 frames a second |
| scenes | 34: B01 to B12, B12a, B13, B14a to B14n, B15 to B20 |
| acts | 7: the ladder, five methods, fusion, the bots with no city, the edge-function trick, smaller and faster, the ladder again |
| music | one motif for each city as note lists for `../long/score.py` |
| shorter cuts | section 13.1 gives cut lists to 9:40 and to 9:00 |

## How to read the storyboard

1. Read section 1 for the story and the scene list.
2. Read section 4 for the camera, text and light conventions.
3. Read one scene in section 7 with its model sheets (section 5) and its facts (section 6).
4. Read section 10 to find the work package of a scene.
5. Read section 15.2 for the decisions that are still open.

## How to build it

Use the kit and the render tools of the long cut.
[`../README.md`](../README.md) gives the quick start for those tools.
Each scene renders alone, so each work package has its own files.
Start with package WP0 (section 10): it writes `facts.py` and checks each fact again in git.
