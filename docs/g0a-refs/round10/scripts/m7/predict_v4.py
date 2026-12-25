#!/usr/bin/env python3
"""Predict the R10 post v4 cyber grade on the real R9 preview images (CPU; no Chrome).

For every R9 preview: invert sRGB -> inverse three.js ACES -> invert the R9 cyber grade -> apply the
R10 grade_v4 block -> re-apply the per-pixel grade ratio -> ACES -> sRGB. Saves predicted PNGs and a
stats JSON. The model only covers the FINAL cyber block (white balance, split closure, toe lift);
rain/lightning/streak layers are temporal/conditional and are validated separately.
"""
import json, os, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grade_model as gm
import grade_v4 as g4
import metrics_lite as ml

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(ROOT, '..', '..', '..'))
PREV = os.path.join(REPO, 'docs/g0a-refs/round9/previews')
OUTD = os.path.join(ROOT, 'previews')

# nightF / stormF per view as the real shots were taken (qa_all_r9: nightF=1, stormF=0.943 storm)
VIEWS = ['r9_start', 'r9_hub', 'r9_site_n', 'r9_site_s', 'r9_site_e', 'r9_site_w']
EXTRA = ['r9_storm', 'r9_dusk', 'r9_day', 'r9_show_hub', 'r9_bolt']
EXPOSURE = {
    'r9_start': 0.555, 'r9_hub': 0.555, 'r9_site_n': 0.555, 'r9_site_s': 0.555,
    'r9_site_e': 0.555, 'r9_site_w': 0.555, 'r9_storm': 0.555, 'r9_show_hub': 0.555,
    'r9_bolt': 0.555, 'r9_dusk': 0.984, 'r9_day': 0.99,
}
STATE = {
    'r9_storm': (1.0, 0.943), 'r9_dusk': (0.0, 0.0), 'r9_day': (0.0, 0.0),
}


def load(name):
    return np.asarray(Image.open(os.path.join(PREV, name + '.png')).convert('RGB'), dtype=np.float32) / 255.0


def save(name, arr):
    os.makedirs(OUTD, exist_ok=True)
    Image.fromarray((np.clip(arr, 0, 1) * 255.0 + 0.5).astype(np.uint8)).save(os.path.join(OUTD, name + '.png'))


def predict(name, warm_w=1.0, tone_w=1.0, toe_w=1.0):
    img = load(name)
    H, W, _ = img.shape
    disp = gm.srgb_to_linear(img.reshape(-1, 3))
    hdr = gm.aces_inverse(disp, EXPOSURE[name])
    night, storm = STATE.get(name, (1.0, 0.0))
    ct = g4.tone_weight(night, storm)
    wa = g4.warm_amount(night, storm)
    col_after = gm.grade_r9(hdr, cybertone=ct)
    col_pre = gm.invert_grade(gm.grade_r9, col_after, cybertone=ct)
    new_after = g4.grade_r10(col_pre, ct, wa, warm_w, tone_w, toe_w, night=night)
    ratio = new_after / np.maximum(col_after, 1e-6)
    out = gm.linear_to_srgb(gm.aces_forward(hdr * ratio, EXPOSURE[name])).reshape(H, W, 3)
    return img, out


def main():
    stats = {'tool': 'predict_v4.py', 'views': {}, 'aggregate6': {}}
    # R9 reference metrics (straight from the preview files, cross-checks stats.py)
    for name in VIEWS + EXTRA:
        ref = load(name)
        m = ml.metrics(ref)
        stats['views'][name] = {'r9': m}
    agg_keys = ('br', 'median', 'mean', 'cyan', 'magenta', 'dark', 'clip_any')
    agg9 = {k: 0.0 for k in agg_keys}
    agg10 = {k: 0.0 for k in agg_keys}
    for name in VIEWS:
        ref, pred = predict(name)
        m9 = ml.metrics(ref)
        m10 = ml.metrics(pred)
        stats['views'][name]['r10_default'] = m10
        save('pred_v4_' + name.replace('r9_', ''), pred)
        for k in agg_keys:
            agg9[k] += m9[k] / len(VIEWS)
            agg10[k] += m10[k] / len(VIEWS)
    for name in EXTRA:
        ref, pred = predict(name)
        stats['views'][name]['r10_default'] = ml.metrics(pred)
        save('pred_v4_' + name.replace('r9_', ''), pred)
    stats['aggregate6'] = {'r9': agg9, 'r10_default': agg10}
    with open(os.path.join(ROOT, 'audits', 'pred_v4_stats.json'), 'w', encoding='utf-8') as f:
        json.dump(stats, f, indent=1)
    print('six-view R9        ', {k: round(v, 3) for k, v in agg9.items()})
    print('six-view R10 default', {k: round(v, 3) for k, v in agg10.items()})
    for name in VIEWS + ['r9_storm', 'r9_day', 'r9_dusk']:
        a, b = stats['views'][name]['r9'], stats['views'][name]['r10_default']
        print('%-11s B/R %.2f->%.2f  med %.1f->%.1f  cyan %.1f->%.1f  mag %.1f->%.1f  dark %.2f->%.2f  clip %.2f->%.2f' % (
            name.replace('r9_', ''), a['br'], b['br'], a['median'], b['median'], a['cyan'], b['cyan'],
            a['magenta'], b['magenta'], a['dark'], b['dark'], a['clip_any'], b['clip_any']))


if __name__ == '__main__':
    main()
