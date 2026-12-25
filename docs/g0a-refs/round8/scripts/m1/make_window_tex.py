#!/usr/bin/env python3
"""mega_windows emissive atlas for mega_rimwall.glb — deterministic 1024x1024 RGB PNG.
16x16 window cells, 62% lit, cyan/amber/magenta/white/deep-blue mix. Fixed seed.
"""
import os
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "tex", "mega_windows.png")
N = 1024
CELL = 64
rng = np.random.default_rng(20801)

PAL = np.array([
    [16, 236, 255],    # cyan
    [255, 112, 14],    # amber
    [255, 22, 160],    # magenta
    [214, 238, 255],   # white
    [54, 120, 255],    # deep blue
    [255, 168, 70],    # pale amber
], dtype=np.float32)
WEIGHT = np.array([0.30, 0.22, 0.15, 0.17, 0.08, 0.08])

img = np.zeros((N, N, 3), dtype=np.float32)
img[:, :] = (4, 5, 8)
for r in range(16):
    y = r * CELL
    img[y:y + 2, :] = (7, 9, 13)
    img[y + 2:y + 3, :] = (12, 15, 21)
for c in range(16):
    x = c * CELL
    img[:, x:x + 2] = (6, 8, 12)
    img[:, x + 2:x + 3] = (10, 13, 18)

for r in range(16):
    for c in range(16):
        x0, y0 = c * CELL, r * CELL
        px0, px1 = x0 + 9, x0 + 56
        py0, py1 = y0 + 14, y0 + 50
        lit = rng.random() < 0.62
        if not lit:
            pane = np.zeros((py1 - py0, px1 - px0, 3), dtype=np.float32)
            pane[:, :] = (8, 10, 15)
            grad = np.linspace(1.5, 0.55, py1 - py0)[:, None]
            if rng.random() < 0.35:
                pane[:, :] = (11, 16, 26) * grad[:, :, None]
            img[py0:py1, px0:px1] = pane
            continue
        ci = rng.choice(len(PAL), p=WEIGHT)
        col = PAL[ci]
        bright = 0.42 + 0.62 * rng.random()
        if rng.random() < 0.16:
            bright = 1.25
        gy = np.linspace(1.08, 0.72, py1 - py0)[:, None]
        gx = np.linspace(1.04, 0.86, px1 - px0)[None, :]
        pane = col[None, None, :] * bright * gy[:, :, None] * gx[:, :, None]
        if rng.random() < 0.30:
            step = int(rng.integers(4, 8))
            pane[::step, :, :] *= 0.55
        if rng.random() < 0.22:
            bx = int(rng.integers(px1 - px0 - 12))
            pane[8:py1 - py0 - 2, bx:bx + 6, :] *= 0.35
        img[py0:py1, px0:px1] = np.clip(pane, 0, 255)
        img[py0 - 1, px0 - 1:px1 + 1] = np.maximum(img[py0 - 1, px0 - 1:px1 + 1], (col * 0.12 + 8))
        img[py1, px0 - 1:px1 + 1] = np.maximum(img[py1, px0 - 1:px1 + 1], (col * 0.10 + 6))

arr = np.clip(img, 0, 255).astype(np.uint8)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
Image.fromarray(arr, "RGB").save(OUT, format="PNG", optimize=False, compress_level=9)
print("WROTE", OUT, os.path.getsize(OUT), "bytes")
