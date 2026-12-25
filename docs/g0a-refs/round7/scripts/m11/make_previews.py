#!/usr/bin/env python3
"""m11 preview sheets generated from audits/environment_numeric_table.json (deterministic)."""
import json, os, math
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)
aud = json.load(open(os.path.join(OUT, 'audits', 'environment_numeric_table.json')))
prev = os.path.join(OUT, 'previews')
os.makedirs(prev, exist_ok=True)

rows = {round(r['dayT'], 4): r for r in aud['sweep']}
anchors = {(a['label'], a['dayT']): a for a in aud['anchors']}

# ── 1. fog fraction vs distance, before vs after ──────────────────────────────
fig, ax = plt.subplots(figsize=(9.2, 5.2), dpi=130)
d = [i * 2 for i in range(0, 501)]  # 0..1000 m
def frac(rho, dist): return 1 - math.exp(-((dist * rho) ** 2))
sets = [('night', 0.02, '#2f3f9e'), ('dusk', 0.75, '#b0477a'), ('day', 0.313, '#c08a35')]
for label, dayT, col in sets:
    a = anchors[(label, dayT)]
    ax.plot(d, [frac(a['beforeRho'], x) * 100 for x in d], '--', color=col, lw=1.6, alpha=0.85, label=f'{label} BEFORE  rho={a["beforeRho"]:.5f}')
    ax.plot(d, [frac(a['afterRho'], x) * 100 for x in d], '-', color=col, lw=2.6, label=f'{label} AFTER  rho={a["afterRho"]:.5f}')
for x in (110, 500, 820):
    ax.axvline(x, color='#666666', lw=0.8, ls=':', alpha=0.7)
ax.axhspan(25, 35, color='#2f3f9e', alpha=0.07)
ax.axhspan(65, 75, color='#2f3f9e', alpha=0.07)
an = anchors[('night', 0.02)]
ax.annotate(f'night after: 500 m {an["fog500"]}% / 820 m {an["fog820"]}%', xy=(820, an['fog820']), xytext=(610, 40),
            arrowprops=dict(arrowstyle='->', color='#2f3f9e'), color='#2f3f9e', fontsize=9, fontweight='bold')
ad = anchors[('day', 0.313)]
ax.annotate(f'day after: 110 m {ad["fog110"]}%', xy=(110, ad['fog110']), xytext=(150, 22),
            arrowprops=dict(arrowstyle='->', color='#c08a35'), color='#9a6a20', fontsize=9, fontweight='bold')
ax.set_xlim(0, 1000); ax.set_ylim(0, 101)
ax.set_xlabel('distance from camera (m)'); ax.set_ylabel('FogExp2 fog fraction 1 - exp(-(d*rho)^2)  (%)')
ax.set_title('m11 environment.js — fog fraction before vs after (FogExp2)')
ax.grid(alpha=0.25); ax.legend(fontsize=8, loc='lower right', ncol=1)
fig.tight_layout(); fig.savefig(os.path.join(prev, 'fog_before_after.png')); plt.close(fig)

# ── 2. palette swatches before/after ─────────────────────────────────────────
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
font = ImageFont.truetype(FONT, 15); small = ImageFont.truetype(FONT, 12); title_f = ImageFont.truetype(FONT, 20)
cols = [('fogColor', 'fog'), ('sunColor', 'sun/moon'), ('hemiSky', 'hemi sky'), ('hemiGround', 'hemi ground'), ('ambColor', 'ambient')]
states = [('night dayT=0.02', 0.02), ('dusk dayT=0.75', 0.75), ('day dayT=0.313', 0.313)]
sw, sh, pad, lx, top = 150, 74, 12, 150, 44
W = lx + len(cols) * (sw + pad) + pad
H = top + len(states) * (2 * sh + pad * 3 + 26)
img = Image.new('RGB', (W, H), '#101018'); dr = ImageDraw.Draw(img)
dr.text((pad, 10), 'm11 environment.js — before / after palette (sRGB hex)', font=title_f, fill='#e8e8f0')
for ci, (key, lab) in enumerate(cols):
    dr.text((lx + ci * (sw + pad), 26), lab, font=font, fill='#9aa0b8')
for si, (slab, dayT) in enumerate(states):
    y0 = top + si * (2 * sh + pad * 3 + 26)
    row = rows[round(dayT, 4)]
    dr.text((pad, y0 + 2), slab, font=font, fill='#e8e8f0')
    for bi, (tag, src) in enumerate([('BEFORE', row['before']), ('AFTER', row['after'])]):
        y = y0 + 24 + bi * (sh + pad)
        dr.text((pad, y + sh // 2 - 8), tag, font=small, fill='#7f86a0' if bi == 0 else '#5fe0c0')
        for ci, (key, lab) in enumerate(cols):
            x = lx + ci * (sw + pad)
            hexv = src[key]
            dr.rectangle([x, y, x + sw, y + sh], fill=hexv, outline='#3a3f55')
            lum = sum(int(hexv[i:i+2], 16) for i in (1, 3, 5)) / 3
            dr.text((x + 8, y + 8), hexv, font=small, fill='#101018' if lum > 128 else '#f0f0f8')
            if key == 'fogColor':
                dr.text((x + 8, y + sh - 22), f'rho {src["fogDensity"]:.5f}', font=small, fill='#101018' if lum > 128 else '#f0f0f8')
img.save(os.path.join(prev, 'palette_before_after.png'))
print('wrote previews/fog_before_after.png, previews/palette_before_after.png')
