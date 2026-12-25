#!/usr/bin/env python3
"""gen_tex.py — forge the single tiling `mega_windows` emissive texture for mega_skyline.glb.

1024x1024 sRGB PNG, 8 window bays x 10 floors per tile (tile = 32 m wide x 40 m tall).
Mostly near-black curtain wall; lit windows in cyan / amber / magenta / white with a few
"office floor" runs, elevator shafts and dark-glass panes so the facade reads as a city,
not a checkerboard. Deterministic (fixed seed). Run with the system python3 (has PIL+numpy).
"""
import os
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(HERE, "..", "out", "tex"))
os.makedirs(OUT, exist_ok=True)

W = H = 1024
SEED = 20770401
rng = np.random.default_rng(SEED)

COLS, ROWS = 8, 10
CW, CH = W / COLS, H / ROWS

# sRGB palette of the window emitters (multiplied by per-window intensity)
PAL = {
    "cyan": (46, 226, 255),
    "amber": (255, 158, 46),
    "magenta": (255, 74, 178),
    "white": (222, 236, 255),
    "warm": (168, 118, 62),
}
MIX = ["cyan", "cyan", "cyan", "amber", "amber", "amber", "magenta", "white", "white", "warm"]

img = Image.new("RGB", (W, H), (5, 6, 11))
dr = ImageDraw.Draw(img)

# faint structural grid (curtain-wall mullions) so unlit facade still has form
for c in range(COLS + 1):
    x = int(round(c * CW))
    dr.rectangle([x - 1, 0, x + 1, H], fill=(9, 11, 18))
for r in range(ROWS + 1):
    y = int(round(r * CH))
    dr.rectangle([0, y - 2, W, y + 2], fill=(11, 13, 21))

# per-floor theme: 0 mixed, 1 office run cyan, 2 office run amber, 3 dark floor
floor_theme = []
for r in range(ROWS):
    u = rng.random()
    if u < 0.16:
        floor_theme.append(1)
    elif u < 0.30:
        floor_theme.append(2)
    elif u < 0.42:
        floor_theme.append(3)
    else:
        floor_theme.append(0)

shaft_cols = [1, 5]  # elevator / stair shafts: thin bright vertical slit

for r in range(ROWS):
    theme = floor_theme[r]
    y0 = r * CH
    # window rectangle inside the cell
    wy0 = y0 + CH * 0.24
    wy1 = y0 + CH * 0.80
    for c in range(COLS):
        x0 = c * CW
        wx0 = x0 + CW * 0.17
        wx1 = x0 + CW * 0.83
        u = rng.random()
        if theme == 1:
            lit = u < 0.88
            key = "cyan" if rng.random() < 0.82 else "white"
        elif theme == 2:
            lit = u < 0.86
            key = "amber" if rng.random() < 0.82 else "warm"
        elif theme == 3:
            lit = u < 0.10
            key = MIX[int(rng.integers(0, len(MIX)))]
        else:
            lit = u < 0.44
            key = MIX[int(rng.integers(0, len(MIX)))]
        if lit:
            inten = 0.38 + 0.62 * rng.random()
            if theme in (1, 2):
                inten = 0.45 + 0.35 * rng.random()
            col = tuple(int(min(255, ch * inten)) for ch in PAL[key])
            dr.rectangle([wx0, wy0, wx1, wy1], fill=col)
            # brighter upper / lower band = blinds or ceiling strip
            if rng.random() < 0.55:
                yy = wy0 if rng.random() < 0.5 else wy1 - (wy1 - wy0) * 0.30
                dr.rectangle([wx0 + 3, yy, wx1 - 3, yy + (wy1 - wy0) * 0.26],
                             fill=tuple(min(255, int(v * 1.32 + 6)) for v in col))
            # center mullion
            mx = (wx0 + wx1) / 2
            dr.rectangle([mx - 1.5, wy0, mx + 1.5, wy1], fill=(8, 10, 16))
        else:
            # unlit glass: dark blue, a little sheen toward the top
            g = 0.5 + 0.5 * rng.random()
            col = (int(10 + 10 * g), int(20 + 16 * g), int(38 + 26 * g))
            dr.rectangle([wx0, wy0, wx1, wy1], fill=col)
            if rng.random() < 0.35:
                dr.rectangle([wx0, wy0, wx1, wy0 + (wy1 - wy0) * 0.22],
                             fill=(int(col[0] * 1.5), int(col[1] * 1.5), int(col[2] * 1.45)))

# double-height bright lobby / sky-lobby panels (replace two stacked floors in a bay)
for _ in range(7):
    c = int(rng.integers(0, COLS))
    r = int(rng.integers(0, ROWS - 1))
    key = ["cyan", "white", "magenta", "amber"][int(rng.integers(0, 4))]
    x0 = c * CW
    wx0 = x0 + CW * 0.13
    wx1 = x0 + CW * 0.87
    wy0 = r * CH + CH * 0.18
    wy1 = (r + 2) * CH - CH * 0.16
    col = tuple(int(v * 0.82) for v in PAL[key])
    dr.rectangle([wx0, wy0, wx1, wy1], fill=col)
    for k in range(3):
        yy = wy0 + (wy1 - wy0) * (0.22 + 0.26 * k)
        dr.rectangle([wx0 + 4, yy, wx1 - 4, yy + 3], fill=(6, 8, 14))
    dr.rectangle([wx0, wy0, wx0 + 5, wy1], fill=tuple(min(255, int(v * 1.4)) for v in col))

# elevator shafts: segmented glowing slit per floor
for c in shaft_cols:
    x0 = c * CW - 6
    for r in range(ROWS):
        y0 = r * CH + CH * 0.10
        y1 = (r + 1) * CH - CH * 0.10
        b = 0.35 + 0.65 * rng.random()
        key = "white" if rng.random() < 0.5 else "cyan"
        col = tuple(int(v * b) for v in PAL[key])
        dr.rectangle([x0, y0, x0 + 12, y1], fill=col)

# a few irregular broken panes (dark) to break the grid
for _ in range(26):
    c = int(rng.integers(0, COLS))
    r = int(rng.integers(0, ROWS))
    x0 = c * CW + CW * 0.17
    y0 = r * CH + CH * 0.24
    w = rng.random() * CW * 0.4
    h = rng.random() * CH * 0.25
    dr.rectangle([x0, y0, x0 + w, y0 + h], fill=(6, 7, 12))

arr = np.asarray(img).astype(np.float32) / 255.0
# soften 1px hard edges slightly via a tiny vertical/horizontal average (keeps it crisp but anti-aliased)
blur = arr.copy()
blur[1:-1, 1:-1] = (arr[1:-1, 1:-1] * 0.6 + arr[:-2, 1:-1] * 0.1 + arr[2:, 1:-1] * 0.1
                    + arr[1:-1, :-2] * 0.1 + arr[1:-1, 2:] * 0.1)
arr = blur
# cap so the texture keeps head-room under emission strength 2.6
arr = np.clip(arr, 0.0, 1.0)
out = (arr * 255.0 + 0.5).astype(np.uint8)
path = os.path.join(OUT, "mega_windows_1024.png")
Image.fromarray(out, "RGB").save(path, optimize=False, compress_level=9)

lit_frac = float((out.max(axis=2) > 40).mean())
print("WROTE", path, os.path.getsize(path), "lit_frac=%.3f" % lit_frac,
      "mean_rgb=", [round(float(out[..., i].mean()), 2) for i in range(3)])
