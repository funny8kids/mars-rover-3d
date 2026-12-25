#!/usr/bin/env python3
"""Deterministic 1024x1024 emissive window-wall tile for `mega_windows` (WP m5, R8 megablocks).

Tile layout: 8 window bays x 16 floors per 48 m x 48 m (6 m bay, 3 m floor).
Every cell is a dark facade plate with a ribbon window (mullion split), lit in the shared
cyan / amber / magenta / cool-white palette or left as dark glass.  All content stays
inside its cell, so the texture tiles seamlessly in U and V.

Run:  PYTHONHASHSEED=0 python3 scripts/make_windows_tex.py
Out:  scripts/tex/mega_windows_1024.png
"""
import os

import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, "tex")
OUT = os.path.join(TEX, "mega_windows_1024.png")

W = H = 1024
COLS, ROWS = 8, 16
CW, CH = W // COLS, H // ROWS          # 128 x 64 px  = 6.0 m x 3.0 m

PALETTE = np.array([
    (0.24, 0.86, 1.00),   # cyan
    (1.00, 0.52, 0.14),   # amber
    (1.00, 0.20, 0.62),   # magenta
    (0.80, 0.93, 1.00),   # cool white
], dtype=np.float32)
WEIGHTS = np.array([0.36, 0.29, 0.17, 0.18])


def build():
    rng = np.random.RandomState(8055)
    img = np.zeros((H, W, 3), dtype=np.float32)
    img[:, :] = (0.010, 0.013, 0.021)
    noise = rng.rand(ROWS, COLS).astype(np.float32)

    for gy in range(ROWS):
        for gx in range(COLS):
            y0, x0 = gy * CH, gx * CW
            # ---- facade plate backing (slightly cooler per bay) ----
            base = 0.010 + 0.008 * noise[gy, gx]
            img[y0:y0 + CH, x0:x0 + CW] = (base, base * 1.18, base * 1.75)
            # spandrel slab edge at the bottom of the cell (dark, 0.55 m)
            img[y0 + 54:y0 + CH, x0:x0 + CW] = (0.014, 0.016, 0.024)
            img[y0 + 53:y0 + 55, x0:x0 + CW] = (0.026, 0.030, 0.046)
            # vertical pier shadow between bays
            img[y0:y0 + CH, x0:x0 + 3] = (0.006, 0.007, 0.011)
            img[y0:y0 + CH, x0 + CW - 2:x0 + CW] = (0.006, 0.007, 0.011)

            wx0, wx1 = x0 + 7, x0 + CW - 7
            wy0, wy1 = y0 + 4, y0 + 52
            ww, wh = wx1 - wx0, wy1 - wy0
            state = rng.rand()
            if state < 0.20:
                # ---- unlit pane: dark glass + cool reflection streak ----
                img[wy0:wy1, wx0:wx1] = (0.010, 0.016, 0.031)
                sx = wx0 + int(rng.rand() * (ww - 22))
                img[wy0 + 3:wy1 - 3, sx:sx + 6] = (0.020, 0.036, 0.062)
                img[wy0:wy0 + 2, wx0:wx1] = (0.022, 0.032, 0.052)
                continue

            ci = int(rng.choice(len(PALETTE), p=WEIGHTS))
            col = PALETTE[ci].copy()
            bright = 0.30 + 0.70 * rng.rand() ** 1.35
            col = col * bright
            cell = np.zeros((wh, ww, 3), dtype=np.float32)
            grad = np.linspace(1.10, 0.66, wh, dtype=np.float32)[:, None, None]
            cell[:, :] = col[None, None, :] * grad
            mode = rng.rand()
            if mode < 0.20:
                # blinds: horizontal slats
                for by in range(3, wh - 3, 6):
                    cell[by:by + 2, 2:-2] *= 0.42
            elif mode < 0.36:
                # interior silhouette: bright ceiling strip, dark lower half
                cell[wh // 2:, :] *= 0.40
                cell[2:7, 4:-4] = np.minimum(1.0, col[None, :] * 1.35 + 0.05)
            elif mode < 0.50:
                # transom / cross mullion
                mid = ww // 2
                cell[:, mid - 1:mid + 1] *= 0.28
                mh = wh // 2
                cell[mh - 1:mh + 1, :] *= 0.28
            elif mode < 0.60:
                # over-bright core (feeds bloom / star spikes downstream)
                cell = np.minimum(1.0, cell * 1.25 + 0.10)
            # centre mullion splitting the bay into two panes
            mid = ww // 2
            cell[:, mid - 2:mid + 2] *= 0.30
            # dark window frame inside the opening
            cell[:2, :] *= 0.22
            cell[-2:, :] *= 0.22
            cell[:, :2] *= 0.22
            cell[:, -2:] *= 0.22
            img[wy0:wy1, wx0:wx1] = np.clip(cell, 0.0, 1.0)

    # subtle bloom halo (emissive strength multiplies this in-engine)
    base_img = Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB")
    blur = base_img.filter(ImageFilter.GaussianBlur(2.4))
    a = np.asarray(base_img).astype(np.float32) / 255.0
    b = np.asarray(blur).astype(np.float32) / 255.0
    out = np.clip(a + 0.24 * b, 0.0, 1.0)
    return Image.fromarray((out * 255 + 0.5).astype(np.uint8), "RGB")


def main():
    os.makedirs(TEX, exist_ok=True)
    im = build()
    im.save(OUT, optimize=False)
    px = np.asarray(im).astype(np.float32) / 255.0
    lum = px.mean(axis=2)
    edge_u = np.abs(px[:, 0] - px[:, -1]).mean()
    edge_v = np.abs(px[0, :] - px[-1, :]).mean()
    inner_u = np.abs(px[:, 1:] - px[:, :-1]).mean()
    inner_v = np.abs(px[1:, :] - px[:-1, :]).mean()
    print("TEX_OK %s %dx%d lit=%.1f%% mean=%.4f max=%.3f edgeU=%.4f/%.4f edgeV=%.4f/%.4f" % (
        OUT, im.size[0], im.size[1], 100.0 * (lum > 0.25).mean(), lum.mean(), lum.max(),
        edge_u, inner_u, edge_v, inner_v))


if __name__ == "__main__":
    main()
