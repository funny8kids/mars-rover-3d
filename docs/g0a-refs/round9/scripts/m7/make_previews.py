#!/usr/bin/env python3
"""m7 (R9) preview sheets generated from audits/environment_numeric_table.json (deterministic).

Writes previews/:
  fog_before_after.png      FogExp2 fog fraction vs distance, R8 -> R9 (night / dusk / day)
  palette_before_after.png  night / dusk / day colour swatches before vs after (sRGB hex)
  lights_before_after.png   full-night light rig bars before vs after
  tune_flash.png            R9 tune knob responses + flash response curve / fog colour ramp
"""
import json, os, math
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
MEMBER = os.path.dirname(HERE)
aud = json.load(open(os.path.join(MEMBER, 'audits', 'environment_numeric_table.json')))
prev = os.path.join(MEMBER, 'previews')
os.makedirs(prev, exist_ok=True)

rows = {round(r['dayT'], 4): r for r in aud['sweep']}
anchors = {(a['label'], a['dayT']): a for a in aud['anchors']}
pal = aud['palette']['night']
fills = aud['fillChecks']
tune = {t['label']: t for t in aud['tuneTable']}
flash = aud['flashTable']

# ── 1. fog fraction vs distance, before vs after (0..1200 m) ────────────────────────────────
fig, ax = plt.subplots(figsize=(9.6, 5.4), dpi=130)
d = [i * 2 for i in range(0, 601)]
def frac(rho, dist): return 1 - math.exp(-((dist * rho) ** 2))
sets = [('night', 0.02, '#2f3f9e'), ('dusk', 0.74, '#b0477a'), ('day', 0.313, '#c08a35')]
for label, dayT, col in sets:
    a = anchors[(label, dayT)]
    ax.plot(d, [frac(a['beforeRho'], x) * 100 for x in d], '--', color=col, lw=1.6, alpha=0.85,
            label=f'{label} R8   rho={a["beforeRho"]:.5f}')
    ax.plot(d, [frac(a['afterRho'], x) * 100 for x in d], '-', color=col, lw=2.6,
            label=f'{label} R9   rho={a["afterRho"]:.5f}')
for x in (110, 500, 820, 1100):
    ax.axvline(x, color='#666666', lw=0.8, ls=':', alpha=0.7)
an = anchors[('night', 0.02)]
ax.plot([500, 820, 1100], [an['fog500'], an['fog820'], an['fog1100']], 'o', color='#2f3f9e', ms=5)
for x, y in [(500, an['fog500']), (820, an['fog820']), (1100, an['fog1100'])]:
    ax.annotate(f'{y:.1f}%', xy=(x, y), xytext=(x - 34, y + 6), color='#2f3f9e', fontsize=9, fontweight='bold')
ax.axhline(72.0, color='#c0392b', lw=0.9, ls='-.', alpha=0.8)
ax.annotate('WP cap 72 % @1100 m -> rho 0.001026', xy=(880, 72.0), xytext=(560, 66.0), color='#c0392b', fontsize=8.5)
ax.annotate(f'night R9: 500 m {an["fog500"]}% / 820 m {an["fog820"]}% / 1100 m {an["fog1100"]}%', xy=(820, an['fog820']),
            xytext=(470, 14), arrowprops=dict(arrowstyle='->', color='#2f3f9e'), color='#2f3f9e', fontsize=9, fontweight='bold')
ad = anchors[('day', 0.313)]
ax.annotate(f'day R9: 110 m {ad["fog110"]}% (unchanged)', xy=(110, ad['fog110']), xytext=(150, 22),
            arrowprops=dict(arrowstyle='->', color='#c08a35'), color='#9a6a20', fontsize=9, fontweight='bold')
ax.set_xlim(0, 1200); ax.set_ylim(0, 101)
ax.set_xlabel('distance from camera (m)'); ax.set_ylabel('FogExp2 fog fraction 1 - exp(-(d*rho)^2)  (%)')
ax.set_title('m7 R9 environment.js — fog fraction R8 vs R9 (FogExp2, 110/500/820/1100 m marked)')
ax.grid(alpha=0.25); ax.legend(fontsize=8, loc='lower right', ncol=1)
fig.tight_layout(); fig.savefig(os.path.join(prev, 'fog_before_after.png')); plt.close(fig)

# ── 2. palette swatches before/after ─────────────────────────────────────────────────────────
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
font = ImageFont.truetype(FONT, 15); small = ImageFont.truetype(FONT, 12); title_f = ImageFont.truetype(FONT, 20)
cols = [('fogColor', 'fog'), ('sunColor', 'sun/moon'), ('hemiSky', 'hemi sky'), ('hemiGround', 'hemi ground'), ('ambColor', 'ambient')]
states = [('night dayT=0.02', 0.02), ('dusk dayT=0.75', 0.75), ('day dayT=0.313', 0.313)]
sw, sh, pad, lx, top = 150, 74, 12, 150, 44
W = lx + len(cols) * (sw + pad) + pad
H = top + len(states) * (2 * sh + pad * 3 + 26)
img = Image.new('RGB', (W, H), '#101018'); dr = ImageDraw.Draw(img)
dr.text((pad, 10), 'm7 R9 environment.js — before (R8) / after (R9) palette (sRGB hex)', font=title_f, fill='#e8e8f0')
for ci, (key, lab) in enumerate(cols):
    dr.text((lx + ci * (sw + pad), 26), lab, font=font, fill='#9aa0b8')
for si, (slab, dayT) in enumerate(states):
    y0 = top + si * (2 * sh + pad * 3 + 26)
    row = rows[round(dayT, 4)]
    dr.text((pad, y0 + 2), slab, font=font, fill='#e8e8f0')
    for bi, (tag, src) in enumerate([('R8', row['before']), ('R9', row['after'])]):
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

# ── 3. night light rig before/after bars ────────────────────────────────────────────────────
fig, ax = plt.subplots(figsize=(9.2, 4.6), dpi=130)
rn = rows[0.02]
labels = ['hemi', 'amb', 'fill (plain)', 'fillMagenta', 'fillCyan']
before = [rn['before']['hemiIntensity'], rn['before']['ambIntensity'], rn['before']['fillIntensity'], rn['before']['fillMagentaIntensity'], rn['before']['fillCyanIntensity']]
after = [rn['after']['hemiIntensity'], rn['after']['ambIntensity'], rn['after']['fillIntensity'], rn['after']['fillMagentaIntensity'], rn['after']['fillCyanIntensity']]
x = range(len(labels)); w = 0.36
b1 = ax.bar([i - w / 2 for i in x], before, w, color='#6b7295', label='R8 before')
b2 = ax.bar([i + w / 2 for i in x], after, w, color='#4fd6c6', label='R9 after')
for bars in (b1, b2):
    for r in bars:
        ax.text(r.get_x() + r.get_width() / 2, r.get_height() + 0.03, f'{r.get_height():.2f}', ha='center', fontsize=9)
for i in range(len(labels)):
    ratio = after[i] / before[i] if before[i] else 1.0
    ax.text(i, max(before[i], after[i]) + 0.16, f'x{ratio:.2f}', ha='center', fontsize=9, color='#2b6f66', fontweight='bold')
ax.set_xticks(list(x)); ax.set_xticklabels(labels)
ax.set_ylabel('intensity (full night, dayT 0.02)')
ax.set_ylim(0, 2.9)
ax.set_title('m7 R9 environment.js — night light rig R8 vs R9 (hemi x0.83, amb x0.67, fills x0.58)')
ax.grid(axis='y', alpha=0.25); ax.legend(fontsize=9)
fig.tight_layout(); fig.savefig(os.path.join(prev, 'lights_before_after.png')); plt.close(fig)

# ── 4. tune knobs + flash response ──────────────────────────────────────────────────────────
fig, axes = plt.subplots(1, 3, figsize=(14.6, 4.6), dpi=130)
# (a) tune knobs: night hemi vs nightHemi, amb vs nightAmb, fills vs fillScale
ax = axes[0]
xs = [0, 0.5, 0.6, 1.0, 1.5]
ax.plot(xs, [1.40 + 0.55 * v for v in xs], '-o', color='#4fd6c6', label='hemi = 1.40 + 0.55*nightHemi')
ax.plot(xs, [0.16 + 0.28 * v for v in xs], '-s', color='#b06ad8', label='amb = 0.16 + 0.28*nightAmb')
ax.plot(xs, [0.55 * v for v in xs], '-^', color='#e0705a', label='fillMagenta = 0.55*fillScale')
ax.plot(xs, [0.42 * v for v in xs], '-v', color='#5a9be0', label='fillCyan = 0.42*fillScale')
ax.axvline(1.0, color='#666', lw=0.8, ls=':')
ax.set_xlabel('tune knob value'); ax.set_ylabel('full-night intensity')
ax.set_title('tune{} knobs (night, dayT 0.02)')
ax.grid(alpha=0.25); ax.legend(fontsize=7, loc='upper left')
# (b) fogScale -> rho and 1100 m fog fraction
ax = axes[1]
labels2 = ['0.85', '0.976', '1.0', '1.15', '1.3']
rhos = [tune['fogScale 0.85'], tune['fogScale 0.976'], tune['default'], tune['fogScale 1.15'], tune['fogScale 1.3']]
f1100 = [r['fog1100'] for r in rhos]
bars = ax.bar(labels2, f1100, color=['#6b7295', '#4fd6c6', '#4fd6c6', '#e0a15a', '#d9544d'])
for b, v in zip(bars, f1100):
    ax.text(b.get_x() + b.get_width() / 2, v + 1.0, f'{v:.1f}%', ha='center', fontsize=8.5)
ax.axhline(72.0, color='#c0392b', lw=0.9, ls='-.')
ax.axhline(66.45, color='#6b7295', lw=0.8, ls=':')
ax.text(-0.4, 73.2, 'WP cap 72 %', color='#c0392b', fontsize=8)
ax.text(-0.4, 63.6, 'R8 66.4 %', color='#6b7295', fontsize=8)
ax.set_ylim(0, 100)
ax.set_xlabel('tune.fogScale'); ax.set_ylabel('night fog fraction @1100 m (%)')
ax.set_title('fogScale -> 1100 m fog (rho 0.00105 base)')
ax.grid(axis='y', alpha=0.25)
# (c) flash response
ax = axes[2]
fs = [f['flash'] for f in flash]
ax.plot(fs, [f['hemi'] for f in flash], '-o', color='#4fd6c6', label='hemi')
ax.plot(fs, [f['amb'] for f in flash], '-s', color='#b06ad8', label='amb')
ax.plot(fs, [f['mag'] for f in flash], '-^', color='#e0705a', label='fillMagenta')
ax.plot(fs, [f['cyan'] for f in flash], '-v', color='#5a9be0', label='fillCyan')
ax.plot(fs, [f['fill'] for f in flash], '-d', color='#888', label='fill (plain)')
ax2 = ax.twinx()
ax2.plot(fs, [f['fogLinear'][2] for f in flash], '--', color='#f0d060', label='fog.color.b')
ax2.plot(fs, [f['fogLinear'][0] for f in flash], '--', color='#f0a060', label='fog.color.r')
ax2.set_ylabel('fog colour linear channel'); ax2.set_ylim(0, 0.65)
ax.set_xlabel('env.flash (external, 0..1)'); ax.set_ylabel('intensity')
ax.set_title('flash -> lights x(1+0.8f), fog lerp 0.5f -> cool white')
h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
ax.legend(h1 + h2, l1 + l2, fontsize=7, loc='upper left')
ax.grid(alpha=0.25)
fig.tight_layout(); fig.savefig(os.path.join(prev, 'tune_flash.png')); plt.close(fig)

print('wrote previews/fog_before_after.png, previews/palette_before_after.png, previews/lights_before_after.png, previews/tune_flash.png')
