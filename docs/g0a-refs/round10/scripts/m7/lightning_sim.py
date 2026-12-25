#!/usr/bin/env python3
"""CPU preview + numeric check of the R10 lightning glare block (post.js v4).

No Chrome: takes an R9 night preview, inverts ACES to linear HDR, approximates the half-res streak
buffer (R9 extraction + horizontal Gaussian sigma 0.0280 frame width), then applies the exact R10
lightning block from out/post.js at uLightning = 0 / 0.5 / 1.0 and re-tonemaps. Writes previews and
audits/lightning_sim.json.
"""
import json, os, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grade_model as gm
import metrics_lite as ml

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(ROOT, '..', '..', '..'))
PREV = os.path.join(REPO, 'docs/g0a-refs/round9/previews')
OUTD = os.path.join(ROOT, 'previews'); AUD = os.path.join(ROOT, 'audits')
E = 0.555


def load(name):
    a = np.asarray(Image.open(os.path.join(PREV, name + '.png')).convert('RGB'), dtype=np.float32) / 255.0
    return a


def gauss_blur_x(img, sigma):
    """Separable horizontal Gaussian on an (H,W,3) array."""
    W = img.shape[1]
    rad = int(np.ceil(sigma * 3.5))
    xs = np.arange(-rad, rad + 1, dtype=np.float32)
    k = np.exp(-0.5 * (xs / sigma) ** 2); k /= k.sum()
    pad = np.pad(img, ((0, 0), (rad, rad), (0, 0)), mode='edge')
    out = np.zeros_like(img)
    for i, w in enumerate(k):
        out += pad[:, i:i + W, :] * w
    return out


def approx_streak(hdr, W):
    """R9 ANA_EXTRACT_FRAG on the HDR frame + horizontal blur (sigma 0.0280 * W)."""
    c = np.minimum(np.maximum(hdr, 0.0), 8.0)
    lum = c @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    thr = 0.95
    def ss(a, b, x):
        t = np.clip((x - a) / (b - a), 0.0, 1.0); return t * t * (3 - 2 * t)
    k = ss(thr, thr * 1.45 + 0.06, lum)[..., None]
    hi = c * k
    hl = hi @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    tinted = np.array([0.32, 0.74, 1.00], dtype=np.float32)[None, None, :] * (hl[..., None] * 0.55) + hi * 0.10
    return gauss_blur_x(tinted, 0.0280 * W)


def lightning_add(hdr, shape, light_amt, streak=None):
    if light_amt <= 0.001:
        return np.zeros_like(hdr)
    H, W = shape
    if streak is None:
        streak = approx_streak(hdr, W).reshape(H, W, 3)
    else:
        streak = streak.reshape(H, W, 3)
    # the streak texture is bound at half res; sample at uv +/- 0.012 on UV-y (y up -> rows down)
    step = int(round(0.012 * H))
    up = np.roll(streak, -step, axis=0); up[-step:, :, :] = streak[-1:, :, :]
    dn = np.roll(streak, step, axis=0); dn[:step, :, :] = streak[:1, :, :]
    lGlare = np.minimum(0.5 * streak + 0.25 * (up + dn), 2.5)
    lLum = np.minimum(lGlare @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32), 1.5)
    uvx = (np.arange(W, dtype=np.float32) + 0.5) / W
    uvy = 1.0 - (np.arange(H, dtype=np.float32) + 0.5) / H
    aspect = W / H
    lcx = (uvx[None, :] - 0.5) * aspect
    lcy = (uvy[:, None] - 0.5)
    def ss(a, b, x):
        t = np.clip((x - a) / (b - a), 0.0, 1.0); return t * t * (3 - 2 * t)
    lRad = 1.0 - ss(0.18, 1.10, np.sqrt(lcx ** 2 + lcy ** 2))
    lSky = ss(0.20, 0.95, uvy[:, None] * np.ones((1, W), dtype=np.float32))
    add = lGlare * (0.22 * light_amt)
    add += np.array([0.78, 0.90, 1.03], dtype=np.float32)[None, None, :] * (
        light_amt * (0.005 + 0.015 * lSky[..., None] + 0.020 * lRad[..., None] + 0.010 * lLum[..., None]))
    return add.reshape(-1, 3)


def run(view):
    img = load(view)
    H, W, _ = img.shape
    hdr = gm.aces_inverse(gm.srgb_to_linear(img.reshape(-1, 3)), E)
    streak = approx_streak(hdr.reshape(H, W, 3), W)
    res = {}
    base = img
    for L in (0.0, 0.5, 1.0):
        out_hdr = hdr + lightning_add(hdr, (H, W), L, streak=streak)
        out = gm.linear_to_srgb(gm.aces_forward(out_hdr, E)).reshape(H, W, 3)
        if L in (0.0, 1.0):
            Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)).save(
                os.path.join(OUTD, 'pred_v4_%s_glare%d.png' % (view.replace('r9_', ''), int(L))))
        m = ml.metrics(out)
        d = np.abs(out - base) * 255.0
        res['L%.1f' % L] = {
            'mean': round(m['mean'], 2), 'median': round(m['median'], 2), 'clip_any': round(m['clip_any'], 3),
            'max_delta_255': round(float(d.max()), 1), 'mean_delta_255': round(float(d.mean()), 3),
            'top_delta_255': round(float(d[:H // 3].mean()), 3),
            'bottom_delta_255': round(float(d[2 * H // 3:].mean()), 3),
        }
    return res


def main():
    os.makedirs(OUTD, exist_ok=True); os.makedirs(AUD, exist_ok=True)
    out = {'tool': 'lightning_sim.py', 'views': {}}
    for view in ('r9_bolt', 'r9_start', 'r9_hub'):
        out['views'][view] = run(view)
    # diff x4 image for bolt: show the added glare field
    img = load('r9_bolt'); H, W, _ = img.shape
    hdr = gm.aces_inverse(gm.srgb_to_linear(img.reshape(-1, 3)), E)
    streak = approx_streak(hdr.reshape(H, W, 3), W)
    out0 = gm.linear_to_srgb(gm.aces_forward(hdr, E)).reshape(H, W, 3)
    out1 = gm.linear_to_srgb(gm.aces_forward(hdr + lightning_add(hdr, (H, W), 1.0, streak=streak), E)).reshape(H, W, 3)
    diff = np.clip((out1 - out0) * 4.0, 0, 1)
    Image.fromarray((diff * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUTD, 'pred_v4_bolt_glare_diff_x4.png'))
    b = out['views']['r9_bolt']
    ok = (abs(b['L0.0']['mean_delta_255']) < 1e-6 and b['L0.0']['clip_any'] < 0.7
          and b['L1.0']['top_delta_255'] > 2.0 and b['L1.0']['mean_delta_255'] > 1.0
          and b['L1.0']['clip_any'] < 1.2 and b['L1.0']['max_delta_255'] < 120)
    out['verdict'] = 'PASS' if ok else 'FAIL'
    with open(os.path.join(AUD, 'lightning_sim.json'), 'w') as f:
        json.dump(out, f, indent=1)
    print(json.dumps(out, indent=1))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
