#!/usr/bin/env python3
"""draw_preview.py — render previews/sky_<view>.png from the projected point lists written by
scripts/sky_preview.mjs (Pillow; no WebGL needed). Pure audit aid, not a renderer."""
import json, glob, os
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
PREV = os.path.join(BASE, "previews")


def lerp(a, b, t):
    return int(round(a + (b - a) * t))


def col(c, k=1.0, add=0):
    return tuple(max(0, min(255, int((c[i] * k + add) * 255))) for i in range(3))


def draw(path):
    d = json.load(open(path))
    W, H = d["W"], d["H"]
    img = Image.new("RGB", (W, H), (4, 5, 10))
    dr = ImageDraw.Draw(img)
    # ground horizon glow line (y=0 at r=260 and r=800 for a rough pit silhouette)
    for frac in (0.5, 0.98):
        pass
    # beams first (behind), with additive-ish alpha via multiple passes
    for b in d["beams"]:
        c = col(b["col"], 0.55)
        dr.line([tuple(b["a"]), tuple(b["b"])], fill=c, width=1)
        dr.line([tuple(b["a"]), tuple(b["b"])], fill=col(b["col"], 0.22), width=3)
    for c in d["cars"]:
        k = 0.35 + 0.65 * c["alpha"] + 0.35 * c["hero"]
        dr.line([tuple(c["a"]), tuple(c["b"])], fill=col(c["col"], k), width=2 if c["hero"] > 0.3 else 1)
    for b in d["beacons"]:
        x, y = b["p"]
        r = 2
        dr.ellipse([x - r - 1, y - r - 1, x + r + 1, y + r + 1], fill=col(b["col"], 0.35))
        dr.ellipse([x - r, y - r, x + r, y + r], fill=col(b["col"], 1.0))
    if d.get("pillar"):
        pts = [tuple(p) for p in d["pillar"]]
        for i in range(len(pts) - 1):
            t = i / max(1, len(pts) - 1)
            c = (int(lerp(150, 200, t)), int(lerp(235, 100, t)), int(lerp(255, 255, t)))
            dr.line([pts[i], pts[i + 1]], fill=c, width=5)
            dr.line([pts[i], pts[i + 1]], fill=col([0.55, 0.9, 1.0], 0.25), width=11)
    dr.text((8, 8), "neon_life v2 · %s · t=30s · %d cars / %d beacons / %d beams in frame" % (
        d["view"], d["stats"]["carsInFrame"], d["stats"]["beaconsInFrame"], d["stats"]["beamsInFrame"]), fill=(180, 200, 220))
    out = os.path.join(PREV, "sky_%s.png" % d["view"])
    img.save(out)
    return out


def main():
    outs = []
    for p in sorted(glob.glob(os.path.join(PREV, "sky_points_*.json"))):
        outs.append(draw(p))
    for o in outs:
        print("wrote", os.path.relpath(o, BASE))


if __name__ == "__main__":
    main()
