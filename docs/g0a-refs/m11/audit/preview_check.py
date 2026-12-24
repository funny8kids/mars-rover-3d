#!/usr/bin/env python3
"""Numeric inspection of the Cycles previews (size, exposure, colour classes, framing).

Reads previews/kestrel_{threeq,low34,back}.png (700x860, 24 samples) and, when present,
dbg/kestrel_*.png rendered with RSB_NOGROUND=1 to measure the silhouette rectangle.
"""
import glob, json, os
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
MEMBER = HERE.parent
PREV = MEMBER / 'previews'
DBG = MEMBER / 'dbg'
out = {}
for view in ('threeq', 'low34', 'back'):
    p = PREV / f'kestrel_{view}.png'
    im = Image.open(p).convert('RGB')
    a = np.asarray(im).astype(float) / 255
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    rec = dict(pixels=list(im.size), bytes=p.stat().st_size,
               mean_lum=round(float(lum.mean()), 4), p50=round(float(np.median(lum)), 4),
               p99=round(float(np.percentile(lum, 99)), 4), clipped_px=int((lum >= 0.999).sum()),
               warm_pct=round(float(((r > g * 1.45) & (r > 0.18)).mean() * 100), 2),
               cyan_pct=round(float(((b > 0.4) & (g > 0.35) & (r < g * 0.75)).mean() * 100), 3),
               bright_pct=round(float((lum > 0.75).mean() * 100), 2),
               nonblank=bool(lum.std() > 0.05))
    d = DBG / f'kestrel_{view}.png'
    if d.exists():
        d_im = np.asarray(Image.open(d).convert('RGB')).astype(float) / 255
        bg = np.median(np.array([d_im[0, 0], d_im[0, -1], d_im[-1, 0], d_im[-1, -1]]), axis=0)
        m = np.abs(d_im - bg).max(-1) > 0.03
        ys, xs = np.where(m)
        h, w = m.shape
        rec['silhouette'] = dict(x=[round(xs.min() / w, 2), round(xs.max() / w, 2)],
                                 y=[round(ys.min() / h, 2), round(ys.max() / h, 2)],
                                 area_pct=round(float(m.mean() * 100), 1),
                                 touches_edge=bool(xs.min() == 0 or ys.min() == 0 or xs.max() == w - 1 or ys.max() == h - 1))
    out[view] = rec
    print(view, json.dumps(rec))
(PREV / 'previews.json').write_text(json.dumps(out, indent=1))
