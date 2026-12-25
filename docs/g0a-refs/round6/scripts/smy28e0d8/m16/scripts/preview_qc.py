#!/usr/bin/env python3
"""Quantitative QC for Cycles previews (before/after pairs) + optional ASCII preview.

Usage:
  python3 scripts/preview_qc.py <before.png> <after.png> [--ascii]
  python3 scripts/preview_qc.py --run <asset> <candidate.glb> [view ...]   # render spot-check

--run renders baseline public/assets/<asset>.glb -> previews/<asset>_before_<view>.png
and candidate -> previews/<asset>_after_<view>.png via .scratch/blender/preview_cycles.py,
then prints similarity metrics. ASCII prints a 64x40 luminance thumbnail for eyeballing.
"""
import argparse
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..'))
REPO = os.path.abspath(os.path.join(ROOT, '..', '..', '..'))
PREV = os.path.join(ROOT, 'previews')


def load_rgb(p):
    return np.asarray(Image.open(p).convert('RGB'), dtype=np.float64) / 255.0


def fg_mask(a, tol=0.06):
    bg = np.median(np.concatenate([a[:8, :8].reshape(-1, 3), a[:8, -8:].reshape(-1, 3),
                                   a[-8:, :8].reshape(-1, 3), a[-8:, -8:].reshape(-1, 3)], axis=0), axis=0)
    return (np.abs(a - bg).max(axis=2) > tol)


def metrics(b, a):
    if b.shape != a.shape:
        return dict(error='size mismatch %s vs %s' % (b.shape, a.shape))
    mb = fg_mask(b); ma = fg_mask(a)
    inter = int((mb & ma).sum()); union = int((mb | ma).sum())
    bb = b.reshape(-1, 3).mean(axis=1); aa = a.reshape(-1, 3).mean(axis=1)
    def z(v): return (v - v.mean()) / (v.std() + 1e-9)
    corr = float((z(bb) * z(aa)).mean())
    mad = float(np.abs(b - a).mean() * 255)
    mse = float(((b - a) ** 2).mean())
    psnr = 99.0 if mse == 0 else float(10 * np.log10(1.0 / mse))
    return dict(size=[int(a.shape[1]), int(a.shape[0])],
                fg_cov_before=round(float(mb.mean()), 4), fg_cov_after=round(float(ma.mean()), 4),
                fg_iou=round(inter / union, 4) if union else 1.0,
                corr=round(corr, 4), mad=round(mad, 3), psnr=round(psnr, 2),
                mean_lum_before=round(float(b.mean()), 4), mean_lum_after=round(float(a.mean()), 4))


def ascii_thumb(p, w=64, h=32):
    im = Image.open(p).convert('L').resize((w, h))
    g = np.asarray(im, dtype=np.float64) / 255.0
    chars = ' .:-=+*#%@'
    lo, hi = g.min(), g.max()
    gn = (g - lo) / max(1e-6, hi - lo)
    rows = []
    for r in range(h):
        rows.append(''.join(chars[min(9, int(v * 9.999))] for v in gn[r]))
    return '\n'.join(rows)


def run_render(asset, cand, views, clay=False):
    os.makedirs(PREV, exist_ok=True)
    app = os.path.join(REPO, '.scratch', 'blender', 'squashfs-root', 'AppRun')
    script = os.path.join(HERE, 'preview_clay.py') if clay else os.path.join(REPO, '.scratch', 'blender', 'preview_cycles.py')
    base = os.path.join(REPO, 'public', 'assets', asset + '.glb')
    env = dict(os.environ, PYTHONHASHSEED='0', RSB_PREVIEW_OUT=PREV)
    jobs = [(asset + '_before', base), (asset + '_after', os.path.abspath(cand))]
    for tag, glb in jobs:
        cmd = [app, '--background', '--python', script, '--', tag, glb] + list(views)
        p = subprocess.run(cmd, capture_output=True, text=True, env=env, cwd=REPO)
        tail = [ln for ln in (p.stdout + p.stderr).splitlines() if 'PREVIEW_DONE' in ln or 'RENDERED' in ln]
        print('render %s rc=%d %s' % (tag, p.returncode, '; '.join(tail[-len(views) - 1:])))
        if p.returncode != 0:
            print((p.stdout + p.stderr)[-600:])
    return [os.path.join(PREV, '%s_%s_%s.png' % (asset, side, v)) for side in ('before', 'after') for v in views]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('files', nargs='+')
    ap.add_argument('--ascii', action='store_true')
    ap.add_argument('--run', action='store_true')
    ap.add_argument('--clay', action='store_true', help='use clay material override renderer')
    a = ap.parse_args()
    if a.run:
        asset = a.files[0]; cand = a.files[1]
        views = a.files[2:] or ['threeq', 'front']
        paths = run_render(asset, cand, views, clay=a.clay)
        res = {}
        for v in views:
            bp = os.path.join(PREV, '%s_before_%s.png' % (asset, v))
            ap_ = os.path.join(PREV, '%s_after_%s.png' % (asset, v))
            if os.path.isfile(bp) and os.path.isfile(ap_):
                b = load_rgb(bp); c = load_rgb(ap_)
                res[v] = metrics(b, c)
                print('%-8s %s' % (v, json.dumps(res[v])))
                if a.ascii:
                    print('--- before ---'); print(ascii_thumb(bp))
                    print('--- after ----'); print(ascii_thumb(ap_))
        out = os.path.join(ROOT, 'audits', 'preview_qc_%s.json' % asset)
        json.dump(res, open(out, 'w'), indent=1)
        return 0
    if len(a.files) >= 2:
        b = load_rgb(a.files[0]); c = load_rgb(a.files[1])
        r = metrics(b, c)
        print(json.dumps(r, indent=1))
        if a.ascii:
            print('--- before ---'); print(ascii_thumb(a.files[0]))
            print('--- after ----'); print(ascii_thumb(a.files[1]))
    return 0


if __name__ == '__main__':
    sys.exit(main())
