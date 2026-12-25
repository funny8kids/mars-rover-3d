#!/usr/bin/env python3
"""Forge the tileable mega_windows emissive atlas (1024x1024, deterministic).

Layout: 8 x 8 cells = 8 bays x 8 floors per tile.  Physical tile size 32 m x 24 m,
so every cell is a 4 m x 3 m window bay.  Base is near-black (unlit facade); lit
panes are cyan / amber / magenta / white in a weighted random pattern with a
bright top band (interior ceiling light) and occasional half-blinds / dark cells.

Output: out/tex/mega_windows.png (RGB, sRGB, opaque)
Run:    PYTHONHASHSEED=0 python3 scripts/make_windows_tex.py
"""
import os
import random
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(HERE, "..", "out", "tex"))
os.makedirs(OUT, exist_ok=True)
PATH = os.path.join(OUT, "mega_windows.png")

SIZE = 1024
CELLS = 8
CELL = SIZE // CELLS  # 128 px

BASE = (6, 8, 13)
PALETTE = [
    # (rgb, weight)
    ((10, 232, 255), 0.42),   # neon cyan
    ((255, 104, 14), 0.24),   # neon amber
    ((255, 22, 164), 0.19),   # neon magenta
    ((214, 240, 255), 0.15),  # cold white
]


def pick_color(rng):
    r = rng.random()
    acc = 0.0
    for rgb, w in PALETTE:
        acc += w
        if r <= acc:
            return rgb
    return PALETTE[0][0]


def scale_rgb(rgb, k):
    return tuple(max(0, min(255, int(round(c * k)))) for c in rgb)


def main():
    rng = random.Random(20771)
    im = Image.new("RGB", (SIZE, SIZE), BASE)
    dr = ImageDraw.Draw(im)
    for row in range(CELLS):
        # every floor gets its own activity factor so the tower reads in storeys
        floor_k = rng.uniform(0.62, 1.0)
        row_dark = rng.random() < 0.10  # a rare fully dark mechanical floor
        for col in range(CELLS):
            x0 = col * CELL
            y0 = row * CELL
            # pane window inside the 4m x 3m bay
            px0, px1 = x0 + 15, x0 + CELL - 15
            py0, py1 = y0 + 34, y0 + CELL - 24
            if row_dark:
                continue
            lit = rng.random() < 0.74
            if not lit:
                # unlit pane: barely-there cold glass sheen
                dr.rectangle([px0, py0, px1, py1], fill=(9, 13, 21))
                continue
            rgb = pick_color(rng)
            k = floor_k * rng.uniform(0.42, 1.0)
            body = scale_rgb(rgb, k * 0.62)
            top = scale_rgb(rgb, min(1.0, k * 1.0))
            mode = rng.random()
            if mode < 0.12:
                # half-drawn blind: only lower 58% lit
                mid = int(py1 - (py1 - py0) * 0.58)
                dr.rectangle([px0, py0, px1, py1], fill=(8, 11, 18))
                dr.rectangle([px0, mid, px1, py1], fill=body)
                dr.rectangle([px0, mid, px1, mid + 8], fill=top)
            else:
                dr.rectangle([px0, py0, px1, py1], fill=body)
                # interior ceiling light band + soft vertical falloff blocks
                h = py1 - py0
                dr.rectangle([px0, py0, px1, py0 + max(8, h // 4)], fill=top)
                if mode > 0.72:
                    # one dimmer half (desk / partition silhouette)
                    xm = px0 + (px1 - px0) // 2
                    dr.rectangle([xm, py0 + h // 4, px1, py1], fill=scale_rgb(rgb, k * 0.42))
            # thin mullion notch for a little bay structure
            if rng.random() < 0.35:
                xm = (px0 + px1) // 2
                dr.rectangle([xm - 1, py0, xm + 1, py1], fill=(7, 9, 15))
    # a few tiny navigation dots along one edge so tiling never reads flat
    for col in range(CELLS):
        if rng.random() < 0.5:
            x = col * CELL + CELL // 2
            dr.rectangle([x - 2, 6, x + 2, 10], fill=(255, 30, 24))
    im.save(PATH, optimize=True)
    print("WROTE", PATH, os.path.getsize(PATH), "bytes")


if __name__ == "__main__":
    main()
