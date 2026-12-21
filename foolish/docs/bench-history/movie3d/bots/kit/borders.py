"""Prints the borders of a scene that must join, for check.sh: BEFORE LASTFRAME AFTER FIRSTFRAME KIND. Runs without Blender."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import story

ids = [s.id for s in story.SCENES]
for a, b in zip(story.SCENES, story.SCENES[1:]):
    if sys.argv[1] in (a.id, b.id) and a.end[0] != "black": print(a.id, a.frames - 1, b.id, 0, a.end[0])
