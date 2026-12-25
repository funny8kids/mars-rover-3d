#!/usr/bin/env python3
"""Sensitivity table for the R10 post v4 tuners (uWarmW / uToneW / uToeW) on the six R9 night
previews, using the exact grade_v4 mirror. Writes audits/sensitivity_v4.json + .md."""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grade_model as gm, grade_v4 as g4, predict_v4 as pv, metrics_lite as ml

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
names = pv.VIEWS
cache = {}
for n in names + ['r9_storm']:
    img = pv.load(n); H, W, _ = img.shape
    hdr = gm.aces_inverse(gm.srgb_to_linear(img.reshape(-1, 3)), pv.EXPOSURE[n])
    night, storm = pv.STATE.get(n, (1.0, 0.0))
    ct, wa = g4.tone_weight(night, storm), g4.warm_amount(night, storm)
    ca = gm.grade_r9(hdr, cybertone=ct)
    cp = gm.invert_grade(gm.grade_r9, ca, cybertone=ct)
    cache[n] = (H, W, hdr, ca, cp, ct, wa, night)

def evaluate(warm_w=1.0, tone_w=1.0, toe_w=1.0):
    agg = {k: 0.0 for k in ('br', 'median', 'mean', 'cyan', 'magenta', 'dark', 'clip_any')}
    hub_dark = 0.0
    for n in names:
        H, W, hdr, ca, cp, ct, wa, night = cache[n]
        new = g4.grade_r10(cp, ct, wa, warm_w, tone_w, toe_w, night=night)
        out = gm.linear_to_srgb(gm.aces_forward(hdr * (new / np.maximum(ca, 1e-6)), pv.EXPOSURE[n])).reshape(H, W, 3)
        m = ml.metrics(out)
        if n == 'r9_hub': hub_dark = m['dark']
        for k in agg: agg[k] += m[k] / len(names)
    agg['hub_dark'] = hub_dark
    H, W, hdr, ca, cp, ct, wa, night = cache['r9_storm']
    new = g4.grade_r10(cp, ct, wa, warm_w, tone_w, toe_w, night=night)
    out = gm.linear_to_srgb(gm.aces_forward(hdr * (new / np.maximum(ca, 1e-6)), pv.EXPOSURE['r9_storm'])).reshape(H, W, 3)
    ms = ml.metrics(out)
    agg['storm_median'] = ms['median']; agg['storm_br'] = ms['br']; agg['storm_mag'] = ms['magenta']
    return agg

rows = []
def row(axis, value, **kw):
    a = evaluate(**kw)
    r = dict(axis=axis, value=value, **{k: round(float(v), 4) for k, v in a.items()})
    rows.append(r)
    print('%-6s %5s  B/R %.3f  med %.2f  mean %.2f  cyan %.1f  mag %.2f  dark %.2f  hubDark %.2f  clip %.2f  stormMed %.2f' % (
        axis, value, a['br'], a['median'], a['mean'], a['cyan'], a['magenta'], a['dark'], a['hub_dark'], a['clip_any'], a['storm_median']))

for v in (0.0, 0.5, 1.0, 1.5, 2.0): row('uWarmW', v, warm_w=v)
for v in (0.0, 0.5, 1.0, 1.5, 2.0): row('uToneW', v, tone_w=v)
for v in (0.0, 0.5, 1.0, 2.0): row('uToeW', v, toe_w=v)

os.makedirs(os.path.join(ROOT, 'audits'), exist_ok=True)
with open(os.path.join(ROOT, 'audits', 'sensitivity_v4.json'), 'w') as f:
    json.dump({'model': 'grade_v4.py exact mirror on R9 previews', 'rows': rows}, f, indent=1)
md = ['# post.js v4 tuner sensitivity (CPU linear-ACES model on the six R9 night previews)', '',
      '| knob | value | B/R | median | mean | cyan% | magenta% | dark% | hub dark% | clip% | storm median |',
      '|---|---|---|---|---|---|---|---|---|---|---|']
for r in rows:
    md.append('| %s | %s | %.3f | %.2f | %.2f | %.1f | %.2f | %.2f | %.2f | %.2f | %.2f |' % (
        r['axis'], r['value'], r['br'], r['median'], r['mean'], r['cyan'], r['magenta'], r['dark'],
        r['hub_dark'], r['clip_any'], r['storm_median']))
open(os.path.join(ROOT, 'audits', 'sensitivity_v4.md'), 'w').write('\n'.join(md) + '\n')
