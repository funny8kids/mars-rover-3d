#!/usr/bin/env python3
"""m8 / mega_gate — deterministic 512x512 tileable 'mega_windows' emissive atlas.
One tile = 16m x 16m of facade (8x8 window cells, each 2m). Colours: cyan / amber /
magenta / white lit panes on a near-black frame, matching the shared palette."""
import os, sys
import numpy as np
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out", "mega_gate_windows.png")
S = 512
CELLS = 8
rng = np.random.RandomState(20770708)

img = np.zeros((S, S, 3), dtype=np.float32)
img[:, :] = (1.0, 2.0, 5.0)

# palette of lit panes (RGB 0..255) with weights
PAL = [
    ((30, 222, 255), 0.36),   # cyan
    ((255, 158, 38), 0.24),   # amber
    ((255, 46, 186), 0.17),   # magenta
    ((205, 232, 250), 0.13),  # white
    ((120, 205, 235), 0.10),  # cool dim
]
cols = [np.array(c, dtype=np.float32) for c, _ in PAL]
weights = np.array([w for _, w in PAL]); weights /= weights.sum()

cs = S // CELLS
for gy in range(CELLS):
    for gx in range(CELLS):
        x0, y0 = gx * cs, gy * cs
        # cell frame slightly darker/lighter to read as floor separation
        img[y0:y0 + cs, x0:x0 + cs] = (3.0, 4.0, 8.0)
        # horizontal slab line (2px) at bottom of each cell
        img[y0 + cs - 3:y0 + cs, x0:x0 + cs] = (7.0, 9.0, 14.0)
        # 1 or 2 panes per cell
        style = rng.rand()
        if style < 0.30:
            panes = [(8, 56)]            # one wide pane
        elif style < 0.58:
            panes = [(6, 27), (37, 58)]  # two panes
        elif style < 0.80:
            panes = [(10, 30), (34, 54)] # two narrow
        else:
            panes = [(6, 19), (23, 36), (40, 58)]  # three strips
        for (xa, xb) in panes:
            lit = rng.rand()
            if lit < 0.14:
                # unlit pane: deep blue glass
                col = np.array((9.0, 14.0, 24.0), dtype=np.float32)
                br = 1.0
            else:
                col = cols[rng.choice(len(cols), p=weights)]
                br = 0.50 + 0.50 * rng.rand()
                if rng.rand() < 0.18:
                    br *= 0.55
            ya, yb = 10, 52
            if rng.rand() < 0.22:
                ya, yb = 16, 46  # shorter bay
            img[y0 + ya:y0 + yb, x0 + xa:x0 + xb] = col * br
            # inner core brighter (light fixture / ceiling glow)
            if br > 0.6:
                cy0 = y0 + ya + 3; cy1 = y0 + min(yb, ya + 12)
                img[cy0:cy1, x0 + xa + 2:x0 + xb - 2] = np.clip(col * (br * 1.22), 0, 255)
            # occasional dark mullion across the pane
            if (xb - xa) > 16 and rng.rand() < 0.35:
                xm = x0 + (xa + xb) // 2
                img[y0 + ya:y0 + yb, xm:xm + 2] = (2.0, 3.0, 6.0)

# faint vertical structural seams every 2 cells
for gx in range(0, CELLS, 2):
    img[:, gx * cs:gx * cs + 2] = np.maximum(img[:, gx * cs:gx * cs + 2] * 0.6, 1.5)

out = np.clip(img, 0, 255).astype(np.uint8)
im = Image.fromarray(out, "RGB")
os.makedirs(os.path.dirname(OUT), exist_ok=True)
im.save(OUT, optimize=True)
print("WROTE", os.path.abspath(OUT), os.path.getsize(OUT), "bytes", im.size)
