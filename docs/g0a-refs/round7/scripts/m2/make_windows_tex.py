#!/usr/bin/env python3
"""Deterministic 1024x1024 emissive window atlas for material `mega_windows`
(RED STARBASE round 7, m2 mega_arcology_a).

16x16 window cells (64 px each).  Each cell is a dark facade panel with a lit
window (cyan / amber / magenta / white) or an unlit pane.  All lit content is
contained inside its cell, so the texture tiles seamlessly (U/V repeat).
Run:  PYTHONHASHSEED=0 python3 make_windows_tex.py <out.png>
"""
import sys, os
import numpy as np
from PIL import Image, ImageFilter

W = H = 1024
CELLS = 16
CELL = W // CELLS  # 64 px


def build():
    rng = np.random.RandomState(2077)
    img = np.zeros((H, W, 3), dtype=np.float32)
    # facade base: near-black blue steel with faint panel noise
    img[:, :] = (0.012, 0.016, 0.026)
    noise = rng.rand(CELLS, CELLS).astype(np.float32)
    palettes = [
        (0.24, 0.86, 1.00),   # cyan
        (1.00, 0.52, 0.14),   # amber
        (1.00, 0.20, 0.62),   # magenta
        (0.78, 0.92, 1.00),   # cool white
    ]
    weights = np.array([0.36, 0.30, 0.17, 0.17])

    for gy in range(CELLS):
        for gx in range(CELLS):
            y0, x0 = gy * CELL, gx * CELL
            # cell backing plate
            base = 0.012 + 0.010 * noise[gy, gx]
            img[y0:y0 + CELL, x0:x0 + CELL] = (base, base * 1.25, base * 1.9)
            # structural grout line at the top/left edge of the cell
            img[y0:y0 + 2, x0:x0 + CELL] = (0.006, 0.007, 0.011)
            img[y0:y0 + CELL, x0:x0 + 2] = (0.006, 0.007, 0.011)
            # window opening (inset)
            mx, my = 8, 7
            wx0, wx1 = x0 + mx, x0 + CELL - mx
            wy0, wy1 = y0 + my, y0 + CELL - my
            state = rng.rand()
            if state < 0.24:
                # unlit pane: dark glass with faint reflection streak
                img[wy0:wy1, wx0:wx1] = (0.010, 0.016, 0.030)
                st = rng.rand()
                sx0 = wx0 + int(rng.rand() * 20)
                img[wy0 + 2:wy1 - 2, sx0:sx0 + 6] = (0.022, 0.040, 0.066)
                continue
            ci = int(rng.choice(len(palettes), p=weights))
            col = np.array(palettes[ci], dtype=np.float32)
            bright = 0.32 + 0.68 * rng.rand() ** 1.4
            col = col * bright
            cell = np.zeros((wy1 - wy0, wx1 - wx0, 3), dtype=np.float32)
            # vertical gradient: brighter at top (ceiling lights), falling off at sill
            h = wy1 - wy0
            grad = np.linspace(1.08, 0.68, h, dtype=np.float32)[:, None, None]
            cell[:, :] = col[None, None, :] * grad
            # some windows: blinds (horizontal dark bands)
            mode = rng.rand()
            if mode < 0.30:
                for by in range(3, h - 3, 6):
                    cell[by:by + 2, 3:-3] *= 0.45
            elif mode < 0.48:
                # interior silhouette: darker lower half, bright ceiling strip
                cell[h // 2:, :] *= 0.42
                cell[2:6, 4:-4] = np.minimum(1.0, col[None, :] * 1.25)
            elif mode < 0.62:
                # mullion cross
                mid = (wx1 - wx0) // 2
                cell[:, mid - 1:mid + 1] *= 0.25
                mh = h // 2
                cell[mh - 1:mh + 1, :] *= 0.25
            # dark frame border inside the opening
            cell[:2, :] *= 0.25
            cell[-2:, :] *= 0.25
            cell[:, :2] *= 0.25
            cell[:, -2:] *= 0.25
            img[wy0:wy1, wx0:wx1] = np.clip(cell, 0, 1)

    # small bloom halo from lit panes (kept subtle; emissive strength does the rest)
    base_img = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8), 'RGB')
    blur = base_img.filter(ImageFilter.GaussianBlur(2.2))
    a = np.asarray(base_img).astype(np.float32) / 255.0
    b = np.asarray(blur).astype(np.float32) / 255.0
    out = np.clip(a + 0.30 * b, 0, 1)
    return Image.fromarray((out * 255 + 0.5).astype(np.uint8), 'RGB')


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        os.path.dirname(os.path.abspath(__file__)), '..', 'out', 'tex', 'mega_windows.png')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    im = build()
    im.save(out, optimize=False)
    px = np.asarray(im).astype(np.float32) / 255.0
    lum = px.mean(axis=2)
    print('TEX_OK %s %dx%d lit=%.1f%% mean=%.4f max=%.3f' % (
        out, im.size[0], im.size[1], 100.0 * (lum > 0.25).mean(), lum.mean(), lum.max()))


if __name__ == '__main__':
    main()
