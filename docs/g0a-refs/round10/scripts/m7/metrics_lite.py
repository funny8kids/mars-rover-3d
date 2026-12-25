#!/usr/bin/env python3
"""Numpy-only subset of stats.py metrics on a float RGB [0,1] image (H,W,3)."""
import numpy as np

def metrics(img):
    a = np.clip(img, 0, 1) * 255.0
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    mx = np.maximum(np.maximum(r, g), b); mn = np.minimum(np.minimum(r, g), b)
    ch = mx - mn
    sat = np.where(mx > 1e-6, ch / np.maximum(mx, 1e-6), 0.0)
    val = mx / 255.0
    hue = np.zeros_like(mx)
    nz = ch > 1e-6
    rmax = nz & (mx == r); gmax = nz & (mx == g) & ~rmax; bmax = nz & ~rmax & ~gmax
    hue[rmax] = ((g - b)[rmax] / ch[rmax]) % 6.0
    hue[gmax] = ((b - r)[gmax] / ch[gmax]) + 2.0
    hue[bmax] = ((r - g)[bmax] / ch[bmax]) + 4.0
    hue *= 60.0
    out = {
        'mean': float(lum.mean()),
        'median': float(np.median(lum)),
        'clip_any': float(100.0 * (mx >= 250).mean()),
        'dark': float(100.0 * (lum <= 10).mean()),
        'br': float(b.mean() / max(r.mean(), 1e-6)),
        'tb': float(lum[:lum.shape[0] // 3].mean() / max(lum[2 * lum.shape[0] // 3:].mean(), 1e-6)),
    }
    for name, (h0, h1, smin, vmin) in {
        'cyan': (160, 210, 0.22, 0.12), 'magenta': (275, 335, 0.22, 0.12),
        'amber': (15, 60, 0.28, 0.12), 'neon': (0, 360, 0.45, 0.55),
    }.items():
        m = (hue >= h0) & (hue < h1) & (sat >= smin) & (val >= vmin)
        out[name] = float(100.0 * m.mean())
    return out
