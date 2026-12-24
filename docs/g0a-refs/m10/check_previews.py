#!/usr/bin/env python3
"""Validate the 6 M-2 preview PNGs: 700x860, non-empty, subject not clipped."""
import json, glob, os
from PIL import Image
import numpy as np

rows = []
ok = True
for fn in sorted(glob.glob(os.path.join(os.path.dirname(__file__), 'previews', '*.png'))):
    im = Image.open(fn).convert('RGB')
    a = np.asarray(im).astype(float)
    corners = np.concatenate([a[:20, :20].reshape(-1, 3), a[:20, -20:].reshape(-1, 3),
                              a[-20:, :20].reshape(-1, 3), a[-20:, -20:].reshape(-1, 3)])
    bg = np.median(corners, axis=0)
    mask = np.abs(a - bg).sum(2) > 40
    ys, xs = np.where(mask)
    bbox = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None
    clipped = bool(bbox and (bbox[0] <= 1 or bbox[1] <= 1 or bbox[2] >= im.width - 2 or bbox[3] >= im.height - 2))
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    orange = int(((r > 120) & (r > 1.6 * g) & (g > 1.2 * b) & mask).sum())
    row = {'file': os.path.basename(fn), 'size': list(im.size), 'bytes': os.path.getsize(fn),
           'subject_fraction': round(float(mask.mean()), 4), 'subject_bbox': bbox,
           'clipped': clipped, 'orange_px': orange,
           'mean_rgb': [round(float(v), 1) for v in a[mask].mean(0)] if mask.any() else None}
    ok = ok and im.size == (700, 860) and 0.05 < row['subject_fraction'] < 0.8 and not clipped and row['bytes'] > 50000
    rows.append(row)
out = {'ok': ok, 'images': rows}
open(os.path.join(os.path.dirname(__file__), 'audit', 'preview_check.json'), 'w').write(json.dumps(out, indent=1))
for r in rows:
    print(r['file'], r['size'], r['bytes'], 'frac', r['subject_fraction'], 'bbox', r['subject_bbox'],
          'clipped', r['clipped'], 'orange_px', r['orange_px'])
print('PREVIEW_CHECK', 'PASS' if ok else 'FAIL')
