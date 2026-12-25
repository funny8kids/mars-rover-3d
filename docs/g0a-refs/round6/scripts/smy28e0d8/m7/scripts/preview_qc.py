#!/usr/bin/env python3
"""Preview QC: before/after Cycles frame comparison + composition sanity."""
import json, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
MY = os.path.dirname(HERE)
B = os.path.join(MY, 'previews', 'before')
A = os.path.join(MY, 'previews', 'after')

def load(p):
    im = Image.open(p).convert('RGB')
    a = np.asarray(im, dtype=np.float64) / 255.0
    lum = a.mean(2)
    # background = corner-median luminance; subject mask = lum differs or >bg+0.05
    bg = np.median(np.concatenate([lum[:12].ravel(), lum[-12:].ravel(), lum[:, :12].ravel(), lum[:, -12:].ravel()]))
    mask = np.abs(lum - bg) > 0.045
    return a, lum, mask, bg

def psnr(x, y):
    mse = ((x - y) ** 2).mean()
    return 99.0 if mse < 1e-12 else 10 * np.log10(1.0 / mse)

res = {'pairs': {}, 'pass': True}
names = sorted(os.listdir(B))
for fn in names:
    pb = os.path.join(B, fn); pa = os.path.join(A, fn.replace('_before', '_after'))
    if not os.path.exists(pa):
        res['pass'] = False; continue
    a, la, ma, bga = load(pb)
    b, lb, mb, bgb = load(pa)
    inter = (ma & mb).sum(); uni = (ma | mb).sum()
    cov_b = ma.mean(); cov_a = mb.mean()
    if cov_a < 0.02 or cov_a > 0.85: res['pass'] = False
    h, w = ma.shape
    def border_frac(m):
        b = np.concatenate([m[0], m[-1], m[:, 0], m[:, -1]])
        return float(b.mean())
    edge = border_frac(ma) > 0.04
    edgea = border_frac(mb) > 0.04
    res['pairs'][fn.replace('_before.png', '')] = {
        'psnr_db': round(float(psnr(a, b)), 2),
        'mad': round(float(np.abs(a - b).mean()), 4),
        'iou': round(float(inter / max(uni, 1)), 4),
        'subject_before': round(float(cov_b), 4),
        'subject_after': round(float(cov_a), 4),
        'touches_edge_before': bool(edge), 'touches_edge_after': bool(edgea),
    }
res['all_pairs'] = len(res['pairs'])
res['pass'] = res['pass'] and all(0.02 <= v['subject_after'] <= 0.90 and v['mad'] < 0.25 for v in res['pairs'].values())
json.dump(res, open(os.path.join(MY, 'previews', 'preview_qc.json'), 'w'), indent=1)
for k, v in res['pairs'].items():
    print('%-42s psnr=%5.2f mad=%.4f iou=%.4f subj %.3f->%.3f edge=%s/%s' % (
        k, v['psnr_db'], v['mad'], v['iou'], v['subject_before'], v['subject_after'],
        v['touches_edge_before'], v['touches_edge_after']))
print('PREVIEW_QC', 'PASS' if res['pass'] else 'FAIL', 'pairs', len(res['pairs']))

def ascii_art(path, w=96):
    a, lum, mask, bg = load(path)
    H, W = lum.shape
    h = int(w * H / W * 0.46)
    small = np.asarray(Image.fromarray((lum * 255).astype('uint8')).resize((w, h), Image.BOX), dtype=float) / 255.0
    lo, hi = np.percentile(small, 2), np.percentile(small, 99)
    small = np.clip((small - lo) / (hi - lo + 1e-9), 0, 1)
    chars = ' .:-=+*#%@'
    return '\n'.join(''.join(chars[min(9, int(v * 9.999))] for v in row) for row in small)

if '--ascii' in sys.argv:
    for rel in sys.argv[sys.argv.index('--ascii') + 1:]:
        print('=' * 20, rel)
        print(ascii_art(os.path.join(MY, rel)))
