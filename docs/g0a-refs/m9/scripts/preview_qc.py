#!/usr/bin/env python3
"""Preview QC for the A6 rework pack: PNG sanity, subject framing, before/after similarity."""
import glob, json, os, sys
import numpy as np
from PIL import Image

PAIRS = {
    'astronaut': ['threeq', 'helm'],
    'sol_rover': ['threeq', 'low34'],
    'starship_stack': ['threeq', 'mid'],
    'drum_crate': ['threeq', 'top'],
}
PREV = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'previews')

def stats(path):
    im = Image.open(path).convert('RGB')
    a = np.asarray(im).astype(np.float64)
    g = a.mean(axis=2)
    border = np.concatenate([g[:12, :].ravel(), g[-12:, :].ravel(), g[:, :12].ravel(), g[:, -12:].ravel()])
    bg = float(np.median(border))
    mask = np.abs(g - bg) > 12
    ys, xs = np.where(mask)
    bbox = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else [0, 0, 0, 0]
    gy, gx = np.gradient(g)
    edge = float(np.hypot(gx, gy).mean())
    p5, p95 = np.percentile(g, [5, 95])
    return {
        'file': os.path.basename(path), 'width': im.width, 'height': im.height,
        'bytes': os.path.getsize(path), 'nonempty': bool(a.max() > a.min()),
        'bg_luma': round(bg, 2), 'mean_luma': round(float(g.mean()), 2),
        'std_luma': round(float(g.std()), 2), 'contrast_p95_p5': round(float(p95 - p5), 2),
        'fg_coverage': round(float(mask.mean()), 4), 'bbox_xyxy': bbox,
        'edge_density': round(edge, 2),
        'rgb_min_max': [int(a.min()), int(a.max())],
    }

def compare(pb, pa):
    b = Image.open(pb).convert('L').resize((350, 430))
    a = Image.open(pa).convert('L').resize((350, 430))
    x = np.asarray(b).astype(np.float64).ravel()
    y = np.asarray(a).astype(np.float64).ravel()
    corr = float(np.corrcoef(x, y)[0, 1])
    mad = float(np.abs(x - y).mean())
    mse = float(((x - y) ** 2).mean())
    psnr = float(10 * np.log10(255.0 ** 2 / mse)) if mse > 1e-9 else 99.0
    bg = float(np.median(np.concatenate([x[:100], x[-100:]])))
    mx = np.abs(x - bg) > 12
    my = np.abs(y - bg) > 12
    iou = float((mx & my).sum() / max(1, (mx | my).sum()))
    return {'corr': round(corr, 5), 'mean_abs_diff_0_255': round(mad, 3),
            'psnr_db': round(psnr, 2), 'silhouette_iou': round(iou, 4)}

def main():
    out = {'previews': {}, 'compare': {}}
    bad = []
    for asset, views in PAIRS.items():
        for v in views:
            for kind in ('before', 'after'):
                p = os.path.join(PREV, f'{asset}_{kind}_{v}.png')
                s = stats(p)
                out['previews'][f'{asset}_{kind}_{v}'] = s
                if s['width'] != 700 or s['height'] != 860 or not s['nonempty'] or s['fg_coverage'] < 0.04 or s['bytes'] < 50000:
                    bad.append(f'{asset}_{kind}_{v}')
            pb = os.path.join(PREV, f'{asset}_before_{v}.png')
            pa = os.path.join(PREV, f'{asset}_after_{v}.png')
            out['compare'][f'{asset}_{v}'] = compare(pb, pa)
    out['qc_pass'] = not bad
    out['bad'] = bad
    json.dump(out, open(os.path.join(PREV, 'preview_qc.json'), 'w'), indent=1)
    print('%-28s %8s %6s %6s %6s %6s %6s' % ('preview', 'bytes', 'cover', 'luma', 'std', 'edge', 'bbox'))
    for k, s in out['previews'].items():
        print('%-28s %8d %6.3f %6.1f %6.1f %6.1f %s' % (k, s['bytes'], s['fg_coverage'], s['mean_luma'], s['std_luma'], s['edge_density'], s['bbox_xyxy']))
    print('\n%-28s %8s %8s %8s %8s' % ('pair', 'corr', 'MAD', 'PSNR', 'IoU'))
    for k, s in out['compare'].items():
        print('%-28s %8.4f %8.2f %8.2f %8.4f' % (k, s['corr'], s['mean_abs_diff_0_255'], s['psnr_db'], s['silhouette_iou']))
    print('\nQC', 'PASS' if out['qc_pass'] else 'FAIL ' + ','.join(bad))
    return 0 if out['qc_pass'] else 1

if __name__ == '__main__':
    sys.exit(main())
