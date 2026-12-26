#!/usr/bin/env python3
"""render_previews.py — CPU additive preview of out/fireworks.js over the R10 base10 captures.

Reads audits/cpu_preview.json (scripts/cpu_primitives.mjs) and composites every streak capsule /
core disc additively (same FS falloff, an approximate 0.50 night exposure + 8 px bloom) onto the
archived 1280x720 base10_{view}.png frames.  Writes previews/cpu_<prog>_t<t>_<view>.png plus a
contact sheet previews/cpu_fireworks_contact.png and audits/cpu_preview_stats.json.
NOTE: CPU preview, not a WebGL screenshot — used to check framing / density / palette balance.
"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..'))
REPO = os.path.abspath(os.path.join(ROOT, '..', '..', '..'))
POSE = os.path.join(REPO, '.ultramath', 'smy30sq63', 'm13', 'previews')
OUT = os.path.join(ROOT, 'previews')
os.makedirs(OUT, exist_ok=True)

W, H = 1280, 720
EXPOSURE = 0.50

def gauss_blur(a, r=8):
    # separable box blur approx (3 passes) on HxWx3 float
    k = 2 * r + 1
    out = a
    for _ in range(2):
        c = np.cumsum(np.pad(out, ((r + 1, r), (0, 0), (0, 0)), mode='edge'), axis=0)
        out = (c[k:] - c[:-k]) / k
        c = np.cumsum(np.pad(out, ((0, 0), (r + 1, r), (0, 0)), mode='edge'), axis=1)
        out = (c[:, k:] - c[:, :-k]) / k
    return out

def draw_line(contrib, x0, y0, x1, y1, w, col, fade):
    pad = w + 2
    xa = int(max(0, np.floor(min(x0, x1) - pad))); xb = int(min(W, np.ceil(max(x0, x1) + pad) + 1))
    ya = int(max(0, np.floor(min(y0, y1) - pad))); yb = int(min(H, np.ceil(max(y0, y1) + pad) + 1))
    if xb <= xa or yb <= ya: return
    ys, xs = np.mgrid[ya:yb, xa:xb]
    px = xs - x0; py = ys - y0
    dx = x1 - x0; dy = y1 - y0
    L2 = dx * dx + dy * dy
    if L2 < 1e-6: return
    tt = np.clip((px * dx + py * dy) / L2, 0.0, 1.0)
    cx = px - tt * dx; cy = py - tt * dy
    dist = np.sqrt(cx * cx + cy * cy)
    # width tapers 0.45 -> 1.20 along the streak
    wl = w * (0.45 + 0.75 * tt)
    q = np.clip(1.0 - dist / np.maximum(wl * 0.5, 0.35), 0.0, 1.0)
    body = q * q * (3 - 2 * q)
    tail = 0.10 + 0.90 * np.power(tt, 1.35)
    a = body * tail * fade
    c = np.array(col, dtype=np.float32)
    # hot core line toward white
    hot = (body * body * 0.30 * tt)[..., None]
    cc = c[None, None, :] * (1 - hot) + np.array([1.0, 0.97, 0.93], dtype=np.float32)[None, None, :] * hot
    contrib[ya:yb, xa:xb] += cc * a[..., None] * EXPOSURE * 255.0

def draw_disc(contrib, x, y, r, col, fade):
    pad = r + 2
    xa = int(max(0, np.floor(x - pad))); xb = int(min(W, np.ceil(x + pad) + 1))
    ya = int(max(0, np.floor(y - pad))); yb = int(min(H, np.ceil(y + pad) + 1))
    if xb <= xa or yb <= ya: return
    ys, xs = np.mgrid[ya:yb, xa:xb]
    rho = np.sqrt((xs - x) ** 2 + (ys - y) ** 2) / max(r, 0.5)
    core = np.clip(1.0 - rho, 0.0, 1.0)
    glow = np.power(core, 2.4)
    halo = np.power(core, 1.1) * 0.30
    a = (glow + halo) * fade
    c = np.array(col, dtype=np.float32)
    hot = (glow * 0.72)[..., None]
    cc = c[None, None, :] * (1 - hot) + np.array([1.0, 0.96, 0.90], dtype=np.float32)[None, None, :] * hot
    contrib[ya:yb, xa:xb] += cc * a[..., None] * EXPOSURE * 255.0

def render(data, prog, t, view):
    fr = data['frames'][f'{prog}_t{t:g}']
    prims = fr['views'][view]
    base = np.asarray(Image.open(os.path.join(POSE, f'base10_{view}.png')).convert('RGB')).astype(np.float32)
    contrib = np.zeros((H, W, 3), dtype=np.float32)
    for p in prims:
        if p['t'] == 'disc':
            draw_disc(contrib, p['x'], p['y'], p['r'], p['c'], p['f'])
        else:
            draw_line(contrib, p['x0'], p['y0'], p['x1'], p['y1'], p['w'], p['c'], p['f'])
    bloom = gauss_blur(contrib, 8) * 0.55
    out = np.clip(base + contrib + bloom, 0, 255)
    return base, out, contrib

def luma(a):
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]

def main():
    data = json.load(open(os.path.join(ROOT, 'audits', 'cpu_preview.json')))
    want = [
        ('A', 6.0, 'hub'), ('B', 6.0, 'hub'), ('C', 6.0, 'hub'),
        ('A', 23.0, 'hub'), ('B', 23.0, 'hub'), ('C', 23.0, 'hub'),
        ('A', 23.0, 'start'), ('A', 23.0, 'site_e'), ('B', 20.0, 'site_n'), ('C', 13.0, 'site_n'),
    ]
    stats = {}
    tiles = []
    for prog, t, view in want:
        base, out, contrib = render(data, prog, t, view)
        fn = f'cpu_{prog}_t{t:g}_{view}.png'
        Image.fromarray(out.astype(np.uint8)).save(os.path.join(OUT, fn))
        lb, lo = luma(base), luma(out)
        top_b = float(lb[:240].mean()); top_o = float(lo[:240].mean())
        d = lo - lb
        # qa11-style causal diff proxy: changed = max-channel diff > 12; meanAddedLuma = sum positive luma / changed
        maxch = np.abs(out - base).max(axis=2)
        changed = maxch > 12
        nch = int(changed.sum())
        mean_added = float(np.maximum(d, 0)[changed].mean()) if nch else 0.0
        stats[f'{prog}_t{t:g}_{view}'] = {
            'file': fn, 'mean_before': round(float(lb.mean()), 2), 'mean_after': round(float(lo.mean()), 2),
            'top_before': round(top_b, 2), 'top_after': round(top_o, 2),
            'top_delta': round(top_o - top_b, 2),
            'changed_gt12': nch, 'changed_pct': round(100.0 * nch / W / H, 3),
            'mean_added_luma': round(mean_added, 2), 'max_diff': round(float(maxch.max()), 0),
            'px_delta_gt20': int((d > 20).sum()), 'px_delta_gt60': int((d > 60).sum()),
            'max_delta': round(float(d.max()), 1),
        }
        tiles.append((prog, t, view, out))
        print(f'{prog} t={t:g} {view}: top {top_b:.1f}->{top_o:.1f} (+{top_o - top_b:.1f}) changed>12 {nch} ({100.0 * nch / W / H:.2f}%) meanAdded {mean_added:.1f} maxDiff {maxch.max():.0f}')
    # contact sheet: 5 columns x 2 rows, 640x360 tiles
    tw, th = 640, 360
    sheet = Image.new('RGB', (tw * 5, th * 2), (0, 0, 0))
    dr = ImageDraw.Draw(sheet)
    for i, (prog, t, view, out) in enumerate(tiles[:10]):
        im = Image.fromarray(out.astype(np.uint8)).resize((tw, th), Image.LANCZOS)
        x = (i % 5) * tw; y = (i // 5) * th
        sheet.paste(im, (x, y))
        dr.rectangle([x, y, x + 150, y + 20], fill=(0, 0, 0))
        dr.text((x + 5, y + 4), f'{prog} t={t:g} {view}', fill=(255, 255, 255))
    sheet.save(os.path.join(OUT, 'cpu_fireworks_contact.png'))
    json.dump({'tool': 'render_previews.py', 'frames': stats}, open(os.path.join(ROOT, 'audits', 'cpu_preview_stats.json'), 'w'), indent=1)
    print('wrote', len(want), 'previews + contact sheet')

if __name__ == '__main__':
    main()
