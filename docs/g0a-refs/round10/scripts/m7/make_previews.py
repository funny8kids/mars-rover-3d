#!/usr/bin/env python3
"""Compose the R9 vs predicted-R10 comparison sheet and a B/R bar chart from the prediction outputs."""
import json, os, sys
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(ROOT, '..', '..', '..'))
PREV9 = os.path.join(REPO, 'docs/g0a-refs/round9/previews')
PREV = os.path.join(ROOT, 'previews')
views = ['start', 'hub', 'site_n']
tw, th = 640, 360
sheet = Image.new('RGB', (tw * 3, th * 2 + 2), (8, 8, 14))
dr = ImageDraw.Draw(sheet)
for i, v in enumerate(views):
    r9 = Image.open(os.path.join(PREV9, f'r9_{v}.png')).convert('RGB').resize((tw, th), Image.LANCZOS)
    r10 = Image.open(os.path.join(PREV, f'pred_v4_{v}.png')).convert('RGB').resize((tw, th), Image.LANCZOS)
    sheet.paste(r9, (i * tw, 0)); sheet.paste(r10, (i * tw, th + 2))
    dr.text((i * tw + 8, 6), f'R9 {v}', fill=(235, 240, 255))
    dr.text((i * tw + 8, th + 8), f'R10 predicted {v}', fill=(235, 240, 255))
sheet.save(os.path.join(PREV, 'pred_v4_compare.png'))

st = json.load(open(os.path.join(ROOT, 'audits', 'pred_v4_stats.json')))
views6 = ['r9_start', 'r9_hub', 'r9_site_n', 'r9_site_s', 'r9_site_e', 'r9_site_w']
W, H, pad = 900, 420, 60
im = Image.new('RGB', (W, H), (14, 14, 22)); d = ImageDraw.Draw(im)
d.text((pad, 10), 'B/R by view: R9 (red) vs R10 predicted (cyan) - target <= 2.1', fill=(230, 235, 245))
d.line([(pad, H - pad), (W - 20, H - pad)], fill=(90, 90, 110))
scale = (H - 2 * pad) / 4.0
for i, v in enumerate(views6):
    r9 = st['views'][v]['r9']['br']; r10 = st['views'][v]['r10_default']['br']
    x = pad + 30 + i * 130
    d.rectangle([x, H - pad - int(r9 * scale), x + 38, H - pad], fill=(220, 80, 90))
    d.rectangle([x + 44, H - pad - int(r10 * scale), x + 82, H - pad], fill=(80, 200, 230))
    d.text((x, H - pad + 6), v.replace('r9_', ''), fill=(220, 225, 240))
    d.text((x, H - pad - int(r9 * scale) - 14), f'{r9:.2f}', fill=(240, 160, 170))
    d.text((x + 40, H - pad - int(r10 * scale) - 14), f'{r10:.2f}', fill=(160, 230, 245))
ty = H - pad - int(2.1 * scale)
d.line([(pad, ty), (W - 20, ty)], fill=(255, 210, 90))
d.text((W - 120, ty - 14), 'target 2.1', fill=(255, 210, 90))
im.save(os.path.join(PREV, 'pred_v4_bars.png'))
print('wrote pred_v4_compare.png, pred_v4_bars.png')
