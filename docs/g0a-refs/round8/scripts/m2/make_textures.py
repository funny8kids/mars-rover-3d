#!/usr/bin/env python3
"""Deterministic mega_windows texture for mega_skyring.glb (WP m2, R8).

Output (next to this script, in ./tex/):
  mega_windows_512.png   512x512  4x4 tileable lit-window grid for mega_windows
                         (embedded in the GLB; same recipe/seed as R7 palette).

Run:  PYTHONHASHSEED=0 python3 make_textures.py
"""
import os
import random
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, "tex")
os.makedirs(TEX, exist_ok=True)

CYAN = (60, 232, 255)
MAGENTA = (255, 46, 168)
AMBER = (255, 158, 44)
WHITE = (228, 244, 255)


def build_windows():
    rnd = random.Random(20770507)
    S = 512
    cell = 128
    img = Image.new("RGB", (S, S), (8, 10, 18))
    px = img.load()
    palette = [(CYAN, 22), (AMBER, 22), (MAGENTA, 18), (WHITE, 14)]
    for gy in range(4):
        for gx in range(4):
            x0, y0 = gx * cell, gy * cell
            for yy in range(y0, y0 + cell):
                for xx in range(x0, x0 + cell):
                    px[xx, yy] = (9, 11, 20) if (xx + yy) % 2 else (8, 10, 18)
            ix0, iy0, ix1, iy1 = x0 + 18, y0 + 16, x0 + cell - 18, y0 + cell - 18
            roll = rnd.random()
            if roll < 0.20:
                col = (5, 7, 13)
                k = 1.0
            else:
                acc = rnd.choices(palette, weights=[p[1] for p in palette], k=1)[0][0]
                k = rnd.choice((0.50, 0.68, 0.82, 1.0, 1.0))
                col = tuple(min(255, int(c * k)) for c in acc)
            for yy in range(iy0, iy1):
                g = 1.0 - 0.22 * ((yy - iy0) / max(1, iy1 - iy0))
                for xx in range(ix0, ix1):
                    if xx in (ix0 + 44, ix0 + 45, ix0 + 46):
                        px[xx, yy] = (12, 15, 26)
                    elif yy in (iy0 + 46, iy0 + 47):
                        px[xx, yy] = (12, 15, 26)
                    else:
                        pn = 1.0 if xx < ix0 + 45 else 0.86
                        px[xx, yy] = (int(col[0] * g * pn), int(col[1] * g * pn), int(col[2] * g * pn))
            for xx in range(ix0 - 2, ix1 + 2):
                px[xx, iy1 + 2] = (26, 32, 48)
                px[xx, iy1 + 3] = (16, 20, 32)
    out = os.path.join(TEX, "mega_windows_512.png")
    img.save(out, format="PNG", optimize=True)
    return out


if __name__ == "__main__":
    w = build_windows()
    print("WROTE", w, os.path.getsize(w), "bytes")
