#!/usr/bin/env python3
"""preview_diff.py — pair-difference table for the CPU preview PNGs (audits/preview_diff.json)."""
import json, os
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
P = os.path.join(ROOT, 'previews')
names = {'night_r10': 'm8_v4_hub_night_r10.png', 'night_enh': 'm8_v4_hub_night_enh.png',
         'showA': 'm8_v4_hub_showA.png', 'showB': 'm8_v4_hub_showB.png', 'showC': 'm8_v4_hub_showC.png'}
ims = {k: np.asarray(Image.open(os.path.join(P, f)).convert('RGB')).astype(np.float64) for k, f in names.items()}
pairs = [('night_r10', 'night_enh'), ('night_r10', 'showA'), ('showA', 'showB'), ('showA', 'showC'), ('showB', 'showC')]
out = {'pipeline': 'm8 CPU previews over docs/g0a-refs/round9/previews/r9_hub.png', 'pairs': {}}
for a, b in pairs:
    d = np.abs(ims[a] - ims[b]).max(axis=2)
    out['pairs'][f'{a}_vs_{b}'] = {
        'meanAbsMaxChannel8': round(float(d.mean()), 3),
        'pixels_gt8': int((d > 8).sum()),
        'pixels_gt24': int((d > 24).sum()),
        'pctFrame_gt8': round(float((d > 8).mean() * 100), 3),
    }
json.dump(out, open(os.path.join(ROOT, 'audits', 'preview_diff.json'), 'w'), indent=1)
print(json.dumps(out['pairs']))
