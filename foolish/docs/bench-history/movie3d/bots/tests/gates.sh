#!/bin/bash
# Proves each gate: the good scene passes, and each bad layout is red in its own gate. gates.sh [WORKDIR]
H=$(cd "$(dirname "$0")" && pwd); L=$H/..; export BH_WORK=${1:-/tmp/bh_gates}; T=$BH_WORK/scenes; rm -rf "$T"; mkdir -p "$T"; bad=0
must() { # WORD of the fault, gate, name, command: the gate must be red, and for that fault
    local o; o=$("${@:4}" 2>&1) && { echo "NOT CAUGHT  $2 $3"; bad=1; return; }
    echo "$o" | grep -q "^$2 FAIL" && echo "$o" | grep -q -- "$1" && echo "caught      $2 $3: $(echo "$o" | grep -m1 -- "$1" | sed 's/^ *//' | sed "s#[^ ]*/tests/##" | cut -c1-130)" || { echo "WRONG RED   $2 $3"; echo "$o" | head -5; bad=1; }
}
run() { env "$1" GATES="$2" "$L/check.sh" "$H/$3"; }
run BAD=none "G1 G2 G3 G4 G8" bad_scene.py > "$BH_WORK/good" 2>&1 && echo "passes      the good scene" || { echo "THE GOOD SCENE IS RED"; cat "$BH_WORK/good"; bad=1; }
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python-exit-code 1 -P "$H/digest_test.py" 2>&1 | grep -E "^(MISSING|digest_test)" | sed "s/^/G1 digest: /"; [ "${PIPESTATUS[0]}" = 0 ] || bad=1
must "scenes that differ: 0" G1 "a pose that counts its calls" run BAD=leak G1 bad_scene.py
must "camera jumps" G2 "a camera jump" run BAD=jump G2 bad_scene.py
must "start border" G2 "a camera that moves at a border" run BAD=border G2 bad_scene.py
must "hidden behind doll3" G3 "the doll of the short cut hides the town" run BAD=town G3 bad_scene.py
must "crosses card 9D" G4 "a number of the short cut crosses a flying card" run BAD=hud G4 bad_scene.py
must "crosses phoneC" G4 "lettering of the short cut crosses a tablet" run BAD=hud G4 bad_scene.py
must "crosses label" G4 "the finale labels of the short cut collide" run LABELS=legacy G4 finale_scene.py
must "plate \"a small sign\" is small" G4 "a stage plate under the size rule" run BAD=small G4 bad_scene.py
must "the fact is" G5 "one block too many" run BAD=blocks G5 bad_scene.py
must "__import__" G6 "a stray random" run BAD=draw G6 bad_scene.py
must "does not fly" G8 "a trip that is left out" run BAD=trip G8 bad_scene.py
# G10: the toys of worlds.py and a card laid with kit.cards.lay pass; two tops in one plane and a card 0.0005 over a block are red
run BAD=none G10 g10_scene.py > "$BH_WORK/good10" 2>&1 && echo "passes      $(grep -m1 '^G10 ' "$BH_WORK/good10")" || { echo "THE GOOD G10 SCENE IS RED"; cat "$BH_WORK/good10"; bad=1; }
must "share a plane" G10 "two block tops in one plane" run BAD=plane G10 g10_scene.py
must "lies on g10 block" G10 "a card 0.0005 over a block" run BAD=near G10 g10_scene.py
# G10 looks under a flat object only where it is: a ring round a post in its hole passes. GROW: a thing that grows at .2 is skipped; at rest it is red
for c in ring grow; do run BAD=$c G10 g10_scene.py > "$BH_WORK/g10$c" 2>&1 && echo "passes      G10 BAD=$c" || { echo "THE G10 $c SCENE IS RED"; grep -A3 '^G10' "$BH_WORK/g10$c"; bad=1; }; done
must "share a plane" G10 "a block at rest at a scale of .2" run BAD=rest G10 g10_scene.py
# G3 hides things for its rays; G4 after G3 must still see them in their right places, so the example stays green
B=/Applications/Blender.app/Contents/MacOS/Blender; TEX=${BH_TEX:-/Users/alex/Dev/foolish-bench-history-raw/movie3d/tex}
"$B" -b --factory-startup -P "$L/film.py" -- "$TEX" "$BH_WORK" S00 0 0 --gates G3,G4 2>&1 | grep -q "^G4 PASS" && echo "passes      G4 after G3 on the example" || { echo "G4 IS RED AFTER G3"; bad=1; }
# G7: an em dash in a scene file
printf 'A = "a \xe2\x80\x94 b"\n' > "$L/tests/zz_dash.py"; must zz_dash G7 "an em dash" run BAD=none G7 bad_scene.py; rm -f "$L/tests/zz_dash.py"
# G7, the words (kit/words.py): whole words pass; an object name, a sign and a string literal with a banned word are red
run7() { env "$1" BH_SCENES="$T" GATES="$2" "$L/check.sh" "$H/$3"; }      # an empty scenes folder: the words of the real scenes are not this test's
run7 BAD=none G7 g7_scene.py > "$BH_WORK/good7" 2>&1 && echo "passes      $(grep -m1 '^G7 PASS G7' "$BH_WORK/good7")" || { echo "THE GOOD G7 SCENE IS RED"; cat "$BH_WORK/good7"; bad=1; }
must "taxi rank" G7 "an object named for a taxi" run7 BAD=name G7 g7_scene.py
must "says 'Robots'" G7 "a sign with a banned word" run7 BAD=font G7 g7_scene.py
{ cat "$L/tests/g7_scene.py"; printf 'W = "two ta%sis"\n' x; } > "$L/tests/zz_words.py"; must "zz_words.py:" G7 "a banned word in a string literal" run7 BAD=none G7 zz_words.py; rm -f "$L/tests/zz_words.py"
# G7, the rows of story.py: they use the one BANNED of kit/words.py, so "cabinet" is green and "cab" is red there too
python3 -c "import sys; sys.path[:0] = ['$L']; import story, kit.words as w; assert story.BANNED is w.BANNED, 'story.py has its own BANNED'; assert not story.BANNED.search('the transformer cabinet'), 'cabinet is red'; assert story.BANNED.search('a cab'), 'cab is green'" > "$BH_WORK/story7" 2>&1 && echo "passes      G7 story.py rows: cabinet is green" || { echo "G7 STORY.PY ROWS ARE WRONG: $(tail -1 "$BH_WORK/story7")"; bad=1; }
# G9, the model sheets: a stand-in doll with its sheet parts passes; a part, a light and a text off the sheet are red
run BAD=none G9 g9_scene.py > "$BH_WORK/good9" 2>&1 && echo "passes      $(grep -m1 '^G9 PASS' "$BH_WORK/good9")" || { echo "THE GOOD G9 SCENE IS RED"; cat "$BH_WORK/good9"; bad=1; }
must "spare arm' is not on the sheet" G9 "a part off the sheet" run BAD=part G9 g9_scene.py
must "is a light under" G9 "a light under a doll" run BAD=light G9 g9_scene.py
must "sign' is not on the sheet" G9 "a text off the sheet" run BAD=word G9 g9_scene.py
must "wears 2 of 'x hat'" G9 "a B14 look made twice" run BAD=look2 G9 g9_scene.py
must "wears 0 of 'x hat'" G9 "a B14 look that lost a part" run BAD=look0 G9 g9_scene.py
must "wears 1 of 'y cape', its look has 0" G9 "a part of another B14 look" run BAD=lookx G9 g9_scene.py
# G2 between two scenes: the same handover on both sides, then one thing moved on one side
two() { for s in S05 S06; do k=1; printf 'ID = "%s"\ndef build(k):\n    global kit; kit = k\ndef pose(t):\n    kit.handover(t, 1)\n    if %s: kit.town("gotrue").e.location.x += .25\n' $s "$([ $s = S06 ] && echo "$1" || echo False)" > "$T/$(echo $s | tr S s)_x.py"; done; BH_SCENES=$T GATES=G2 "$L/check.sh" S05; }
two False > "$BH_WORK/good" 2>&1; grep -q "^G2 PASS S05 to S06" "$BH_WORK/good" && echo "passes      $(grep "S05 to S06" "$BH_WORK/good")" || { echo "THE GOOD BORDER IS RED"; cat "$BH_WORK/good"; bad=1; }
must "G2 FAIL S05 to S06" G2 "a tower that moves over a border" two True
exit $bad
