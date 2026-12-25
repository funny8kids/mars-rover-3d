#!/usr/bin/env python3
"""Deterministic 512x512 tiling window-grid emissive texture for mega_refinery.glb.

Tile covers 16 m x 16 m (8 x 8 cells of 2 m).  Each cell is one window:
mostly lit (cyan / amber / magenta / white) with a few dark glass panes,
so the shared `mega_windows` material (base near-black + emissiveMap) reads
as a wall of lit windows when repeated with box-projected UVs.
Run:  PYTHONHASHSEED=0 python3 scripts/make_windows_tex.py [out.png]
"""
import os
import random
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "tmp", "windows_tex.png")
OUT = os.path.abspath(OUT)

SIZE = 512
CELL = 64
N = SIZE // CELL

PALETTE = [
    ((0, 236, 255), 0.31),   # cyan
    ((255, 168, 38), 0.31),  # amber
    ((255, 36, 158), 0.13),  # magenta
    ((214, 232, 255), 0.25), # cool white
]


def pick_color(rng):
    r = rng.random()
    acc = 0.0
    for col, w in PALETTE:
        acc += w
        if r <= acc:
            return col
    return PALETTE[-1][0]


def mix(c, k):
    return tuple(max(0, min(255, int(round(v * k)))) for v in c)


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    img = Image.new("RGB", (SIZE, SIZE), (4, 5, 9))
    px = img.load()
    rng0 = random.Random(2077)

    # subtle wall base noise so the unlit part is not a flat colour
    for y in range(SIZE):
        for x in range(SIZE):
            n = rng0.randint(-1, 1)
            px[x, y] = (max(0, 4 + n), max(0, 5 + n), max(0, 9 + n))

    for r in range(N):
        for c in range(N):
            rng = random.Random(2077000 + r * 97 + c * 53)
            cx0 = c * CELL
            cy0 = r * CELL
            # spandrel strip at the bottom of every cell (darker band)
            for y in range(cy0 + CELL - 12, cy0 + CELL):
                for x in range(cx0, cx0 + CELL):
                    px[x, y] = (6, 7, 12)
            # mullion frames (drawn under windows)
            for x in range(cx0, cx0 + CELL):
                px[x, cy0] = (2, 3, 6)
                px[x, cy0 + 1] = (2, 3, 6)
            for y in range(cy0, cy0 + CELL):
                px[cx0, y] = (2, 3, 6)
                px[cx0 + 1, y] = (2, 3, 6)

            # window rect inside cell
            inset_x = rng.choice((8, 9, 10))
            inset_top = rng.choice((8, 9, 10))
            wx0 = cx0 + inset_x
            wx1 = cx0 + CELL - inset_x
            wy0 = cy0 + inset_top
            wy1 = cy0 + CELL - 16
            lit = rng.random() > 0.23
            if not lit:
                for y in range(wy0, wy1):
                    for x in range(wx0, wx1):
                        g = 8 + (3 if y < (wy0 + wy1) // 2 else 0)
                        px[x, y] = (g, g + 2, g + 7)
                continue
            col = pick_color(rng)
            bright = 0.55 + 0.45 * rng.random()
            main = mix(col, bright)
            # outer glow halo (2..4 px) around the lit pane
            for y in range(max(cy0 + 2, wy0 - 4), min(cy0 + CELL - 12, wy1 + 4)):
                for x in range(max(cx0 + 2, wx0 - 4), min(cx0 + CELL - 2, wx1 + 4)):
                    if wx0 <= x < wx1 and wy0 <= y < wy1:
                        continue
                    d = max(wx0 - x, x - (wx1 - 1), wy0 - y, y - (wy1 - 1), 0)
                    k = 0.30 if d <= 2 else 0.15
                    old = px[x, y]
                    add = mix(col, k)
                    px[x, y] = (min(255, old[0] + add[0]), min(255, old[1] + add[1]), min(255, old[2] + add[2]))
            # pane fill
            for y in range(wy0, wy1):
                for x in range(wx0, wx1):
                    px[x, y] = main
            # interior variety: blinds, vertical divider, bright core strip
            mode = rng.randint(0, 4)
            if mode == 0:  # blinds
                for y in range(wy0 + 2, wy1 - 1, 5):
                    for x in range(wx0, wx1):
                        px[x, y] = mix(main, 0.42)
            elif mode == 1:  # vertical mullion
                mx = (wx0 + wx1) // 2
                for y in range(wy0, wy1):
                    px[mx, y] = (3, 4, 7)
                    px[mx + 1, y] = (3, 4, 7)
            elif mode == 2:  # bright strip in the lower half
                for y in range(wy0 + (wy1 - wy0) // 2, wy1 - 2):
                    for x in range(wx0 + 3, wx1 - 3):
                        px[x, y] = mix(col, min(1.0, bright + 0.18))
            elif mode == 3:  # split into two panes with different brightness
                mx = (wx0 + wx1) // 2
                for y in range(wy0, wy1):
                    px[mx, y] = (3, 4, 7)
                for y in range(wy0, wy1):
                    for x in range(mx + 1, wx1):
                        px[x, y] = mix(col, bright * 0.55)
            else:  # darker top edge shadow
                for x in range(wx0, wx1):
                    for y in range(wy0, wy0 + 3):
                        px[x, y] = mix(main, 0.5)

    img.save(OUT, "PNG", optimize=False)
    print("WINDOWS_TEX", OUT, img.size, os.path.getsize(OUT))


if __name__ == "__main__":
    main()
