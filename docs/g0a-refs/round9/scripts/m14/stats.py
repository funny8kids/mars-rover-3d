#!/usr/bin/env python3
"""Image statistics for R8/R9 night tuning (member m14 offline model).

Definitions (fixed across baseline, sweep, and model predictions):
  Image is decoded to sRGB 8-bit RGB. Luma Y = 0.2126 R + 0.7152 G + 0.0722 B
  on the 0..255 sRGB values (Rec.709 luma), reported as Y/255.
  clip%   : any channel >= 250/255 (near-white clipping; 255-only share also shown)
  dark%   : luma < 0.02 (about 5/255; dead black share)
  band lum: mean luma over top/mid/bottom image thirds
  sat     : mean HSV saturation, max-min / max (0 when max == 0)
  hue shares: pixels with HSV S > 0.15 and V > 0.08 whose hue falls in
              cyan [165, 210), magenta [285, 330), amber [15, 60) degrees
  bar%    : horizontal bright-bar share. Bright mask = luma > 0.72. A bright pixel
            is a horizontal bar pixel when a 41-px horizontal box mean of luma
            exceeds the 41-px vertical box mean by >= 1.12x and its bright run
            is part of a horizontal structure (horizontal mean of mask >= 0.45).
            bar% = 100 * bar pixels / all pixels.
  top/bottom ratio: mean band luma top / bottom.
All functions are deterministic (no random state).
"""
from __future__ import annotations
import argparse, json, math, os, sys
from pathlib import Path
import numpy as np
from PIL import Image

def load_rgb(path):
    im = Image.open(path).convert('RGB')
    return np.asarray(im, dtype=np.float32) / 255.0

def box_mean_1d(a, radius, axis):
    """Box mean along one axis with edge clamping, radius r => window 2r+1."""
    if radius <= 0:
        return a.copy()
    pad_width = [(0, 0), (0, 0)]
    pad_width[axis] = (radius, radius)
    p = np.pad(a, pad_width, mode='edge')
    cs = np.cumsum(p, axis=axis, dtype=np.float64)
    # prepend zero
    z_shape = list(cs.shape); z_shape[axis] = 1
    cs = np.concatenate([np.zeros(z_shape, dtype=np.float64), cs], axis=axis)
    w = 2 * radius + 1
    sl_hi = [slice(None), slice(None)]; sl_lo = [slice(None), slice(None)]
    sl_hi[axis] = slice(w, None); sl_lo[axis] = slice(0, -w)
    return ((cs[tuple(sl_hi)] - cs[tuple(sl_lo)]) / w).astype(np.float32)

def hue_deg(rgb):
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    mx = rgb.max(-1); mn = rgb.min(-1); d = mx - mn
    h = np.zeros_like(mx)
    nz = d > 1e-7
    # standard HSV hue
    rm = nz & (mx == r)
    gm = nz & (mx == g) & ~rm
    bm = nz & ~rm & ~gm
    h[rm] = ((g[rm] - b[rm]) / d[rm]) % 6.0
    h[gm] = (b[gm] - r[gm]) / d[gm] + 2.0
    h[bm] = (r[bm] - g[bm]) / d[bm] + 4.0
    return (h * 60.0) % 360.0

def analyze_rgb(rgb, file='<array>'):
    rgb = np.asarray(rgb, dtype=np.float32)
    H, W, _ = rgb.shape
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    Y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    mx = rgb.max(-1); mn = rgb.min(-1)
    sat = np.where(mx > 1e-6, (mx - mn) / np.maximum(mx, 1e-6), 0.0)
    hue = hue_deg(rgb)
    qual = (sat > 0.15) & (mx > 0.08)
    cy = float((qual & (hue >= 165) & (hue < 210)).mean())
    mg = float((qual & (hue >= 285) & (hue < 330)).mean())
    am = float((qual & (hue >= 15) & (hue < 60)).mean())
    pct = np.percentile(Y, [1, 5, 50, 95, 99]).astype(float)
    bands = Y[:H//3], Y[H//3:2*H//3], Y[2*H//3:]
    bl = [float(x.mean()) for x in bands]
    clip250 = float((mx >= 250/255.0).mean())
    clip255 = float((mx >= 254.5/255.0).mean())
    dark = float((Y < 0.02).mean())
    dark05 = float((Y < 0.05).mean())
    # horizontal bright-bar share
    yb = box_mean_1d(Y, 20, axis=1)   # horizontal window 41
    ya = box_mean_1d(Y, 20, axis=0)   # vertical window 41
    mask_b = (Y > 0.72)
    mh = box_mean_1d(mask_b.astype(np.float32), 8, axis=1)  # 17 px horizontal density
    bar_mask = mask_b & (yb >= ya * 1.12) & (mh >= 0.45)
    bar = float(bar_mask.mean())
    out = {
        'file': str(file), 'width': W, 'height': H,
        'mean_rgb': [float(r.mean()), float(g.mean()), float(b.mean())],
        'mean_y': float(Y.mean()), 'median_y': float(pct[2]),
        'p1_y': float(pct[0]), 'p5_y': float(pct[1]), 'p95_y': float(pct[3]), 'p99_y': float(pct[4]),
        'mean_y_255': float(Y.mean()*255.0), 'median_y_255': float(pct[2]*255.0),
        'p5_y_255': float(pct[1]*255.0), 'p95_y_255': float(pct[3]*255.0), 'p99_y_255': float(pct[4]*255.0),
        'clip_pct': clip250*100.0, 'clip255_pct': clip255*100.0, 'dark_pct': dark*100.0, 'dark05_pct': dark05*100.0,
        'band_top': bl[0], 'band_mid': bl[1], 'band_bot': bl[2],
        'band_top_255': bl[0]*255.0, 'band_mid_255': bl[1]*255.0, 'band_bot_255': bl[2]*255.0,
        'top_bot_ratio': bl[0] / max(bl[2], 1e-6),
        'sat': float(sat.mean()),
        'mean_r_minus_g': float((r-g).mean()), 'mean_b_minus_r': float((b-r).mean()),
        'b_over_r': float((b.mean() + 1e-6) / (r.mean() + 1e-6)),
        'cyan_pct': cy*100.0, 'magenta_pct': mg*100.0, 'amber_pct': am*100.0,
        'bar_pct': bar*100.0,
        'bright_pct_72': float((Y > 0.72).mean()*100.0),
    }
    return out

def analyze(path, ref=None):
    out = analyze_rgb(load_rgb(path), file=str(path))
    if ref:
        rgb0 = load_rgb(ref); rgb = load_rgb(path)
        if rgb0.shape == rgb.shape:
            s0 = analyze_rgb(rgb0, file=str(ref))
            out['delta_vs_ref'] = {k: out[k] - s0[k] for k in ('mean_y_255','median_y_255','band_top','band_bot','top_bot_ratio','bar_pct','sat','cyan_pct','mean_b_minus_r')}
    return out

def criteria(s):
    """R9 target criteria from the WP, evaluated explicitly."""
    c = {
        'median_255_in_25_50': 25.0 <= s['median_y_255'] <= 50.0,
        'clip_lt_1p5': s['clip_pct'] < 1.5,
        'top_bot_ratio_0p5_1p0': 0.5 <= s['top_bot_ratio'] <= 1.0,
        'dark_gt_5pct': s['dark_pct'] > 5.0,
    }
    return c

def fmt(s):
    return (f"meanY={s['mean_y_255']:.1f} medY={s['median_y_255']:.1f} p5={s['p5_y_255']:.1f} p95={s['p95_y_255']:.1f} "
            f"clip={s['clip_pct']:.2f}% dark={s['dark_pct']:.1f}% bands={s['band_top_255']:.0f}/{s['band_mid_255']:.0f}/{s['band_bot_255']:.0f} "
            f"T/B={s['top_bot_ratio']:.2f} sat={s['sat']:.2f} C/M/A={s['cyan_pct']:.1f}/{s['magenta_pct']:.1f}/{s['amber_pct']:.1f}% bar={s['bar_pct']:.2f}% B-R={s['mean_b_minus_r']:.3f}")

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('images', nargs='+')
    ap.add_argument('--json', default=None)
    ap.add_argument('--criteria', action='store_true')
    a = ap.parse_args()
    rows = []
    for p in a.images:
        s = analyze(p); rows.append(s)
        print(fmt(s), '|', p)
        if a.criteria:
            print('   criteria:', json.dumps(criteria(s)))
    if a.json:
        Path(a.json).parent.mkdir(parents=True, exist_ok=True)
        Path(a.json).write_text(json.dumps(rows, indent=2) + '\n')
