import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grade_model as gm, grade_v4 as g4, predict_v4 as pv, metrics_lite as ml

names = pv.VIEWS
cache = {}
for n in names + ['r9_storm', 'r9_day', 'r9_dusk']:
    img = pv.load(n)
    H, W, _ = img.shape
    disp = gm.srgb_to_linear(img.reshape(-1, 3))
    hdr = gm.aces_inverse(disp, pv.EXPOSURE[n])
    night, storm = pv.STATE.get(n, (1.0, 0.0))
    ct, wa = g4.tone_weight(night, storm), g4.warm_amount(night, storm)
    ca = gm.grade_r9(hdr, cybertone=ct)
    cp = gm.invert_grade(gm.grade_r9, ca, cybertone=ct)
    cache[n] = (H, W, hdr, ca, cp, ct, wa)

for wb_g in [0.0025, -0.004, -0.008]:
    agg = {k: 0.0 for k in ('br', 'median', 'mean', 'cyan', 'magenta', 'dark')}
    for n in names:
        H, W, hdr, ca, cp, ct, wa = cache[n]
        new = g4.grade_r10(cp, ct, wa, wb_g=wb_g)
        out = gm.linear_to_srgb(gm.aces_forward(hdr * (new / np.maximum(ca, 1e-6)), pv.EXPOSURE[n])).reshape(H, W, 3)
        m = ml.metrics(out)
        for k in agg: agg[k] += m[k] / len(names)
    H, W, hdr, ca, cp, ct, wa = cache['r9_storm']
    new = g4.grade_r10(cp, ct, wa, wb_g=wb_g)
    out = gm.linear_to_srgb(gm.aces_forward(hdr * (new / np.maximum(ca, 1e-6)), pv.EXPOSURE['r9_storm'])).reshape(H, W, 3)
    ms = ml.metrics(out)
    print('wb_g %+.4f  six B/R %.3f med %.2f mean %.2f cyan %.1f mag %.2f dark %.2f | storm med %.2f mag %.1f' % (
        wb_g, agg['br'], agg['median'], agg['mean'], agg['cyan'], agg['magenta'], agg['dark'], ms['median'], ms['magenta']))
