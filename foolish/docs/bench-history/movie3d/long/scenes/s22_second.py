"""S22, one second, slowed down: one real second of every build, one card for one move. The spiral, the count, the 14 labels, the orbit, the rise to M13."""
ID = "S22"


def build(k):
    """Makes the stacks, the swarm and the labels."""
    global kit, fin, tags
    from kit.finale import Callouts
    kit = k; kit.own_plates("stack"); r = kit.s.rows
    fin = kit.finale(count=r["count"], orbit=r["orbit"], rise=r["rise"])
    text = {p.obj: p.text.split() for p in kit.s.plates}
    rows = [(*text[f"stack{j}"], tuple(len(x) for x in kit.facts.TRIPS[j])) for j in range(14)]
    tags = Callouts(kit, fin, rows, at=22.0, left=(0, 5, 6, 7, 8, 9, 13))


def pose(t):
    """Sets the whole frame from t alone."""
    s = kit.s; fin.frame(t)
    tags.pose(t, s.plates[0].t, s.rows["orbit"][0], beads=s.zone("CAP")[2].t0 + .3)
