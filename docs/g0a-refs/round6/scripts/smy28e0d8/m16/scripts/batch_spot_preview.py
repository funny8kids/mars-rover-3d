#!/usr/bin/env python3
"""Render clay before/after Cycles spot previews for selected candidates + QC metrics + ASCII.

Usage: python3 scripts/batch_spot_preview.py <member:asset> [<member:asset> ...]
Appends results to audits/spot_previews.json and audits/spot_previews_ascii.txt.
"""
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..'))
SWARM = os.path.abspath(os.path.join(ROOT, '..'))
REPO = os.path.abspath(os.path.join(SWARM, '..', '..'))
os.environ['PYTHONHASHSEED'] = '0'
sys.path.insert(0, HERE)
import preview_qc  # noqa: E402

OUTJ = os.path.join(ROOT, 'audits', 'spot_previews.json')
OUTA = os.path.join(ROOT, 'audits', 'spot_previews_ascii.txt')
res = json.load(open(OUTJ)) if os.path.isfile(OUTJ) else {}
ascii_parts = []


def find_base(asset):
    p = os.path.join(REPO, 'public', 'assets', asset + '.glb')
    if os.path.isfile(p):
        return p
    h = glob.glob(os.path.join(REPO, 'docs', 'GDD-assets', '**', asset + '.glb'), recursive=True)
    return h[0] if h else None


for arg in sys.argv[1:]:
    if ':' in arg:
        mem, asset = arg.split(':', 1)
    else:
        mem, asset = None, arg
    cand = os.path.join(SWARM, mem, 'out', asset + '.glb') if mem else None
    if not cand or not os.path.isfile(cand):
        cands = glob.glob(os.path.join(SWARM, 'm*', 'out', asset + '.glb'))
        if not cands:
            print('SKIP no candidate', arg); continue
        cand = cands[0]
        mem = cand.split(os.sep)[-3]
    base = find_base(asset)
    views = [v for v in os.environ.get('SPOT_VIEWS', 'threeq,front').split(',') if v]
    preview_qc.run_render(asset, cand, views, clay=True)
    rec = {}
    for v in views:
        bp = os.path.join(ROOT, 'previews', '%s_before_%s.png' % (asset, v))
        ap = os.path.join(ROOT, 'previews', '%s_after_%s.png' % (asset, v))
        if os.path.isfile(bp) and os.path.isfile(ap):
            b = preview_qc.load_rgb(bp); a = preview_qc.load_rgb(ap)
            rec[v] = preview_qc.metrics(b, a)
            ascii_parts.append('===== %s (%s) %s BEFORE (clay) =====\n%s\n' % (asset, mem, v, preview_qc.ascii_thumb(bp, 72, 30)))
            ascii_parts.append('===== %s (%s) %s AFTER (clay) =====\n%s\n' % (asset, mem, v, preview_qc.ascii_thumb(ap, 72, 30)))
    res['%s:%s' % (mem, asset)] = rec
    json.dump(res, open(OUTJ, 'w'), indent=1)
    with open(OUTA, 'a') as f:
        f.write(''.join(ascii_parts))
    ascii_parts = []
    print('SPOT', mem, asset, json.dumps(rec))
print('BATCH_SPOT_DONE')
