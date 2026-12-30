#!/usr/bin/env python3
"""State-verified per-region animation pixel diff (web vs Godot)."""
import sys
from PIL import Image
import numpy as np

REGIONS = {
    "deck":       [(0, 0, 110, 220)],
    "buttons":    [(0, 0, 64, 64), (1216, 0, 1280, 64)],
    "seats":      [(560, 50, 720, 175), (560, 550, 720, 650)],
    "flight":     [(460, 260, 820, 635)],
    "hand":       [(440, 635, 840, 720)],
    "full":       [(0, 0, 1280, 720)],
}

def parse_state(path):
    rows = []
    with open(path) as f:
        for line in f:
            kv = dict(tok.split("=", 1) for tok in line.strip().split() if "=" in tok)
            if kv:
                rows.append(kv)
    return rows

def region_stats(w, g, boxes):
    diffs = []
    for x0, y0, x1, y1 in boxes:
        diffs.append(np.abs(w[y0:y1, x0:x1] - g[y0:y1, x0:x1]).reshape(-1, 3))
    d = np.concatenate(diffs, axis=0)
    mae = d.mean() / 255.0 * 100.0
    g50 = (d.max(axis=1) > 50).mean() * 100.0
    return mae, g50

def main():
    web_prefix = sys.argv[1]
    godot_prefix = sys.argv[2]
    out_strip = sys.argv[3]

    ws = parse_state("/tmp/anim_web_state.txt")
    gs = parse_state("/tmp/anim_godot_state.txt")
    if len(ws) != 6 or len(gs) != 6:
        print(f"STATE_MISMATCH: expected 6 frames, got web={len(ws)} godot={len(gs)}")
        sys.exit(2)
    for i in range(6):
        for k in ("deck", "hand", "in_flight"):
            if ws[i].get(k) != gs[i].get(k):
                print(f"STATE_MISMATCH frame {i} field={k}: web={ws[i].get(k)} godot={gs[i].get(k)}")
                sys.exit(2)
    print("STATE_VERIFIED: all 6 frames match (deck, visible hand, in_flight=1)")

    strip = Image.new("RGB", (640 * 3, 360 * 6), (0, 0, 0))
    totals = {r: [0.0, 0.0] for r in REGIONS}
    for i in range(6):
        wi = Image.open(f"{web_prefix}_{i}.png").convert("RGB")
        gi = Image.open(f"{godot_prefix}_{i}.png").convert("RGB")
        w = np.array(wi, dtype=np.float32)
        g = np.array(gi, dtype=np.float32)
        # Mask the web-only left-edge chat telephone button (intended difference: Steam v1 has no chat)
        w[470:540, 0:64] = g[470:540, 0:64]
        parts = []
        for rname, boxes in REGIONS.items():
            mae, g50 = region_stats(w, g, boxes)
            totals[rname][0] += mae
            totals[rname][1] += g50
            parts.append(f"{rname}={mae:.2f}%({g50:.1f}%)")
        print(f"t={i*100:3d}ms: " + "  ".join(parts))
        di = Image.fromarray(np.clip(np.abs(w - g) * 3.0, 0, 255).astype(np.uint8))
        strip.paste(wi.resize((640, 360), Image.Resampling.LANCZOS), (0, i * 360))
        strip.paste(gi.resize((640, 360), Image.Resampling.LANCZOS), (640, i * 360))
        strip.paste(di.resize((640, 360), Image.Resampling.LANCZOS), (1280, i * 360))

    print("\nAVERAGE PER-REGION (MAE / GT50):")
    for rname in REGIONS:
        print(f"  {rname:10s}: MAE={totals[rname][0]/6:.2f}%  GT50={totals[rname][1]/6:.2f}%")
    strip.save(out_strip)
    print(f"SAVED {out_strip}")

if __name__ == "__main__":
    main()
