#!/usr/bin/env python3
"""Predict R10 post grade effect on the real R9 preview images (CPU only; no Chrome)."""
import json, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grade_model as gm

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(ROOT, '..', '..', '..'))
PREV = os.path.join(REPO, 'docs/g0a-refs/round9/previews')
OUTD = os.path.join(ROOT, 'previews')

VIEWS = ['r9_start', 'r9_hub', 'r9_site_n', 'r9_site_s', 'r9_site_e', 'r9_site_w']
EXTRA = ['r9_storm', 'r9_dusk', 'r9_day', 'r9_show_hub', 'r9_bolt']

EXPOSURE = {
    'r9_start': 0.555, 'r9_hub': 0.555, 'r9_site_n': 0.555, 'r9_site_s': 0.555,
    'r9_site_e': 0.555, 'r9_site_w': 0.555, 'r9_storm': 0.555, 'r9_show_hub': 0.555,
    'r9_bolt': 0.555, 'r9_dusk': 0.984, 'r9_day': 0.99,
}


def load(name):
    p = os.path.join(PREV, name + '.png')
    a = np.asarray(Image.open(p).convert('RGB'), dtype=np.float32) / 255.0
    return a


def save(name, arr):
    os.makedirs(OUTD, exist_ok=True)
    a = np.clip(arr, 0, 1)
    Image.fromarray((a * 255.0 + 0.5).astype(np.uint8)).save(os.path.join(OUTD, name + '.png'))


def predict(name, new_grade, kw={}):
    img = load(name)
    H, W, _ = img.shape
    disp = gm.srgb_to_linear(img.reshape(-1, 3))
    hdr = gm.aces_inverse(disp, EXPOSURE[name])
    # R9 cyber grade strength per view: night views have uCyberTone=1, storm damped, day 0.12
    if name in ('r9_day',):
        ct = 0.12
    elif name == 'r9_dusk':
        ct = 0.12
    elif name == 'r9_storm':
        ct = 1.0 * (1 - 0.30)
    else:
        ct = 1.0
    col_after = gm.grade_r9(hdr, cybertone=ct)
    col_pre = gm.invert_grade(gm.grade_r9, col_after, cybertone=ct)
    ratio = new_grade(col_pre, cybertone=ct, name=name, **kw) / np.maximum(col_after, 1e-6)
    out_hdr = hdr * ratio
    out = gm.linear_to_srgb(gm.aces_forward(out_hdr, EXPOSURE[name]))
    return out.reshape(H, W, 3)


if __name__ == '__main__':
    # Baseline check: identity must reproduce the input exactly (sanity of the ACES round trip).
    img = load('r9_start')
    disp = gm.srgb_to_linear(img.reshape(-1, 3))
    hdr = gm.aces_inverse(disp, EXPOSURE['r9_start'])
    back = gm.linear_to_srgb(gm.aces_forward(hdr, EXPOSURE['r9_start'])).reshape(img.shape)
    print('roundtrip max abs err (8-bit levels):', float(np.abs(back - img).max() * 255),
          'mean:', float(np.abs(back - img).mean() * 255))


# ── candidate R10 grade (mirrors the planned FINAL v4 cyber block + white balance + toe lift) ────
def grade_v4(col, cybertone=1.0, name='', wb_amt=1.0, wb_w=1.0, tone_w=1.0, toe_w=1.0,
             wb_r=0.150, wb_g=0.005, wb_b=0.165, hi_protect=0.90, mag_protect=0.65,
             cool=(0.90, 1.012, 1.10), cool_w=0.90,
             hot_a=(1.16, 0.86, 1.20), hot_b=(1.16, 0.99, 0.74), hot_w=0.88,
             floor_toe=(0.0048, 0.0044, 0.0034), floor_sh=(0.0012, 0.0010, 0.0006)):
    if name == 'r9_storm':
        wb_amt = wb_amt * 0.55
    r, g, b = col[:, 0], col[:, 1], col[:, 2]
    cLum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    shW = 1.0 - gm.smoothstep(0.015, 0.34, cLum)
    toeW = 1.0 - gm.smoothstep(0.0, 0.10, cLum)
    hiW = gm.smoothstep(0.30, 1.00, cLum)
    warmPix = np.clip((r - b) / (np.abs(r) + np.abs(b) + 0.06) + 0.5, 0.0, 1.0)
    magKeep = gm.smoothstep(0.03, 0.18, np.minimum(r, b) - g)
    wb = wb_amt * wb_w * (1.0 - hi_protect * hiW) * (1.0 - mag_protect * magKeep)
    out = col.copy()
    out[:, 0] *= (1.0 + wb_r * wb)
    out[:, 1] *= (1.0 + wb_g * wb)
    out[:, 2] *= (1.0 - wb_b * wb)
    cool = np.array(cool); hot_a = np.array(hot_a); hot_b = np.array(hot_b)
    w = gm.smoothstep(0.52, 0.92, warmPix)[:, None]
    hot = hot_a[None, :] * (1 - w) + hot_b[None, :] * w
    ctint = (1.0 + (cool[None, :] - 1.0) * (cool_w * shW * cybertone * tone_w)[:, None])
    ctint *= (1.0 + (hot - 1.0) * (hot_w * hiW * cybertone * tone_w)[:, None])
    out = out * ctint
    out[:, 0] += floor_sh[0] * (shW * cybertone * toe_w)
    out[:, 1] += floor_sh[1] * (shW * cybertone * toe_w)
    out[:, 2] += floor_sh[2] * (shW * cybertone * toe_w)
    out[:, 0] += floor_toe[0] * (toeW * cybertone * toe_w)
    out[:, 1] += floor_toe[1] * (toeW * cybertone * toe_w)
    out[:, 2] += floor_toe[2] * (toeW * cybertone * toe_w)
    return out
