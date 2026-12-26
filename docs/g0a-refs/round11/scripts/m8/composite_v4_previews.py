#!/usr/bin/env python3
"""composite_v4_previews.py (R11 m8) — CPU numeric previews for sky_holo.js v4.

Reads the raw linear-RGB low-body layers written by readability_audit.mjs (--raw-hub)
for hub:photo (night R10 / night v4-enhance / show A/B/C) and composites them over
docs/g0a-refs/round9/previews/r9_hub.png with the SAME three.js ACES + gamma + gaussian
bloom stand-in as m9's R10 preview_composite.py.  This is a deterministic CPU numeric
preview, not a real-machine screenshot (Chrome is not used by m8).
"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(ROOT, '..', '..', '..'))
AUD = os.path.join(ROOT, 'audits')
OUT = os.path.join(ROOT, 'previews')
os.makedirs(OUT, exist_ok=True)
W, H = 1280, 720
EXPOSURE = 0.55
BLOOM_SIGMA = 6.0
BLOOM_GAIN = 0.55

def srgb_to_linear(c):
    c = c.astype(np.float64)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)

def linear_to_srgb(c):
    c = np.clip(c, 0.0, 1.0)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1.0 / 2.4) - 0.055)

def aces_three(v):
    M_in = np.array([[0.59719, 0.35458, 0.04823], [0.07600, 0.90834, 0.01566], [0.02840, 0.13383, 0.83777]])
    M_out = np.array([[1.60475, -0.53108, -0.07367], [-0.10208, 1.10813, -0.00605], [-0.00327, -0.07276, 1.07602]])
    v = np.asarray(v, dtype=np.float64) * (1.0 / 0.6)
    v = v @ M_in.T
    a = v * (v + 0.0245786) - 0.000090537
    b = v * (0.983729 * v + 0.4329510) + 0.238081
    v = a / b
    v = v @ M_out.T
    return np.clip(v, 0.0, 1.0)

def luma(img):
    return 0.2126 * img[..., 0] + 0.7152 * img[..., 1] + 0.0722 * img[..., 2]

def composite(col):
    img_path = os.path.join(REPO, 'docs', 'g0a-refs', 'round9', 'previews', 'r9_hub.png')
    img = np.asarray(Image.open(img_path).convert('RGB')).astype(np.float64) / 255.0
    if img.shape[0] != H or img.shape[1] != W:
        img = np.asarray(Image.fromarray((img * 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)).astype(np.float64) / 255.0
    lin = srgb_to_linear(img)
    lin_base = aces_three(lin * EXPOSURE)
    addbloom = np.zeros_like(col)
    for c in range(3):
        addbloom[..., c] = gaussian_filter(col[..., c], sigma=BLOOM_SIGMA, mode='nearest')
    lin_new = aces_three(np.maximum(lin + col + addbloom * BLOOM_GAIN, 0.0) * EXPOSURE)
    base_srgb = linear_to_srgb(lin_base)
    new_srgb = linear_to_srgb(lin_new)
    out = np.clip(img + (new_srgb - base_srgb), 0.0, 1.0)
    out8 = (out * 255.0 + 0.5).astype(np.uint8)
    baseL = luma(img * 255.0)
    outL = luma(out8.astype(np.float64))
    d = outL - baseL
    st = {
        'deltaMeanLuma8': round(float(d.mean()), 4),
        'deltaP99Luma8': round(float(np.percentile(d, 99)), 3),
        'deltaMaxLuma8': round(float(d.max()), 3),
        'clipPctOut': round(float((outL >= 250).mean() * 100), 4),
        'layerMaxChannelLinear': round(float(col.max()), 3),
    }
    return out8, st

def main():
    variants = [
        ('night0', 'm8_v4_hub_night_r10.png', 'night basis (uEnhance=0)'),
        ('night1', 'm8_v4_hub_night_enh.png', 'night + v4 enhance=1'),
        ('showA', 'm8_v4_hub_showA.png', 'show A cyan tide + enhance=1'),
        ('showB', 'm8_v4_hub_showB.png', 'show B magenta storm + enhance=1'),
        ('showC', 'm8_v4_hub_showC.png', 'show C white-hot + enhance=1'),
    ]
    report = {'pipeline': 'CPU numeric composite over docs/g0a-refs/round9/previews/r9_hub.png; ACES + bloom stand-in (m9 R10 recipe)', 'exposure': EXPOSURE, 'bloom': {'sigma': BLOOM_SIGMA, 'gain': BLOOM_GAIN}, 'previews': {}}
    tiles = []
    for key, fn, label in variants:
        raw_path = os.path.join(AUD, f'raw_holo_hub_{key}.f32')
        col = np.fromfile(raw_path, dtype=np.float32).reshape(H, W, 3).astype(np.float64)
        out8, st = composite(col)
        Image.fromarray(out8).save(os.path.join(OUT, fn))
        st['file'] = fn; st['label'] = label
        report['previews'][key] = st
        tiles.append((fn, label, Image.fromarray(out8)))
        print(f'{fn}: layerMax={st["layerMaxChannelLinear"]} dMean={st["deltaMeanLuma8"]} dP99={st["deltaP99Luma8"]} clipOut={st["clipPctOut"]}%')
    # 3x2 contact sheet (night0, night1, showA / showB, showC, copy)
    TW, TH = 640, 360
    order = ['night0', 'night1', 'showA', 'showB', 'showC']
    sheet = Image.new('RGB', (TW * 3, TH * 2), (0, 0, 0))
    draw = ImageDraw.Draw(sheet)
    for i, key in enumerate(order):
        fn = report['previews'][key]['file']
        im = Image.open(os.path.join(OUT, fn)).resize((TW, TH), Image.LANCZOS)
        x, y = (i % 3) * TW, (i // 3) * TH
        sheet.paste(im, (x, y))
        draw.text((x + 8, y + 6), key, fill=(255, 255, 255))
    sheet.save(os.path.join(OUT, 'm8_v4_hub_sheet.png'))
    json.dump(report, open(os.path.join(AUD, 'preview_composite_v4.json'), 'w'), indent=1)
    print('wrote sheet +', len(variants), 'previews')

if __name__ == '__main__':
    main()
