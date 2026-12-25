import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grade_model as gm, grade_v4 as g4, predict_v4 as pv, metrics_lite as ml
names = pv.VIEWS
cache = {}
for n in names + ['r9_storm']:
    img = pv.load(n); H, W, _ = img.shape
    hdr = gm.aces_inverse(gm.srgb_to_linear(img.reshape(-1, 3)), pv.EXPOSURE[n])
    night, storm = pv.STATE.get(n, (1.0, 0.0))
    ct, wa = g4.tone_weight(night, storm), g4.warm_amount(night, storm)
    ca = gm.grade_r9(hdr, cybertone=ct)
    cp = gm.invert_grade(gm.grade_r9, ca, cybertone=ct)
    cache[n] = (H, W, hdr, ca, cp, ct, wa)

def run(tag, sh, toe):
    # temporarily scale floors by wrapping grade: apply grade with zero floors then add scaled floors
    agg = {k: 0.0 for k in ('br', 'median', 'mean', 'cyan', 'magenta', 'dark')}
    darks = {}
    for n in names + ['r9_storm']:
        H, W, hdr, ca, cp, ct, wa = cache[n]
        new = g4.grade_r10(cp, ct, wa, wb_g=-0.008)
        # remove default floors and add scaled ones (exact, floors are additive after ctint)
        r, g, b = cp[:, 0], cp[:, 1], cp[:, 2]
        cLum = 0.2126*r + 0.7152*g + 0.0722*b
        shW = 1.0 - g4.smoothstep(0.015, 0.34, cLum)
        toeW = 1.0 - g4.smoothstep(0.0, 0.10, cLum)
        new[:, 0] -= 0.0020 * shW * ct + 0.0075 * toeW * ct
        new[:, 1] -= 0.0022 * shW * ct + 0.0068 * toeW * ct
        new[:, 2] -= 0.0028 * shW * ct + 0.0050 * toeW * ct
        new[:, 0] += sh[0] * shW * ct + toe[0] * toeW * ct
        new[:, 1] += sh[1] * shW * ct + toe[1] * toeW * ct
        new[:, 2] += sh[2] * shW * ct + toe[2] * toeW * ct
        out = gm.linear_to_srgb(gm.aces_forward(hdr * (new / np.maximum(ca, 1e-6)), pv.EXPOSURE[n])).reshape(H, W, 3)
        m = ml.metrics(out)
        if n != 'r9_storm':
            for k in agg: agg[k] += m[k] / len(names)
        else:
            agg['storm_med'] = m['median']; agg['storm_dark'] = m['dark']
        darks[n] = m['dark']
    print('%-18s B/R %.3f med %.2f mean %.2f cyan %.1f mag %.2f dark %.2f | storm med %.2f dark %.2f | hub dark %.2f' % (
        tag, agg['br'], agg['median'], agg['mean'], agg['cyan'], agg['magenta'], agg['dark'],
        agg['storm_med'], agg['storm_dark'], darks['r9_hub']))

run('toe0.009+sh0.0006', (0.0006,0.0006,0.0006), (0.0090,0.0082,0.0060))
run('toe0.010+sh0', (0,0,0), (0.0100,0.0090,0.0065))
run('toe0.012+sh0', (0,0,0), (0.0120,0.0108,0.0078))
run('toe0.009+sh0.0012warm', (0.0012,0.0010,0.0008), (0.0090,0.0082,0.0060))
run('toe0.011+sh0.0008', (0.0008,0.0008,0.0008), (0.0110,0.0100,0.0072))
