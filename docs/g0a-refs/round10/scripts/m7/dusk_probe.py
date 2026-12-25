import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grade_model as gm, grade_v4 as g4, predict_v4 as pv, metrics_lite as ml

for name in ['r9_day', 'r9_dusk']:
    img = pv.load(name); H, W, _ = img.shape
    hdr = gm.aces_inverse(gm.srgb_to_linear(img.reshape(-1, 3)), pv.EXPOSURE[name])
    night, storm = 0.0, 0.0
    ct, wa = g4.tone_weight(night, storm), g4.warm_amount(night, storm)
    ca = gm.grade_r9(hdr, cybertone=ct)
    cp = gm.invert_grade(gm.grade_r9, ca, cybertone=ct)
    ref = ml.metrics(img)
    print(name, 'ref  br %.3f med %.2f cyan %.2f mag %.2f' % (ref['br'], ref['median'], ref['cyan'], ref['magenta']))
    for tag, kw in [('default', {}), ('toe0', dict(toe_w=0.0)), ('tone0', dict(tone_w=0.0)),
                    ('toe0+tone0', dict(toe_w=0.0, tone_w=0.0))]:
        new = g4.grade_r10(cp, ct, wa, **kw)
        out = gm.linear_to_srgb(gm.aces_forward(hdr * (new / np.maximum(ca, 1e-6)), pv.EXPOSURE[name])).reshape(H, W, 3)
        m = ml.metrics(out)
        print('  %-10s br %.3f med %.2f cyan %.2f mag %.2f' % (tag, m['br'], m['median'], m['cyan'], m['magenta']))
