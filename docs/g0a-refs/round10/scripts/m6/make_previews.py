#!/usr/bin/env python3
"""Render the Round 10 sky v4 CPU reference previews (960x540, ACES+sRGB, no post chain —
the same ruler as the Round 9 m6 previews). Deterministic."""
import os, sys, math, subprocess
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(ROOT, '..', '..', '..'))
sys.path.insert(0, HERE)
import skylib as A
import glsl2cpp
BIN9 = os.path.join(REPO, '.ultramath', 'smy2mscs2', 'm6', 'audits', 'cpu', 'sky_r9')
BIN4 = os.path.join(ROOT, 'audits', 'cpu', 'sky_v4')
PREV = os.path.join(ROOT, 'previews'); os.makedirs(PREV, exist_ok=True)
st = A.env_state(0.02); st['exposure'] = 0.555
W, H = 960, 540


def shot(binp, name, view=None, extra=(1, 1, 1, 0, 1), glowW=0.85, show=0.0, flash=0.0, t=0.0, yawpitch=None, fov=55.05):
    if yawpitch is None:
        yaw, pitch = A.view_cam(view or 'start'); asp = 1280 / 720
    else:
        yaw, pitch = yawpitch; asp = 1280 / 720
    out = os.path.join(PREV, name)
    A.run_bin(binp, 'pv_' + name[:-4], W, H, st, t=t, glowW=glowW, show=show, flash=flash, exposure=0.555,
              extra=extra, yaw=yaw, pitch=pitch, fov=math.radians(fov), aspect=asp, keep_png=out)
    return out


for view in A.VIEWS:
    shot(BIN9, f'pv_r9_{view}.png', view=view, extra=())
    shot(BIN4, f'pv_r10_{view}.png', view=view, extra=(1, 1, 1, 0, 1))
for view in ('start', 'hub', 'site_e'):
    a = Image.open(os.path.join(PREV, f'pv_r9_{view}.png')); b = Image.open(os.path.join(PREV, f'pv_r10_{view}.png'))
    c = Image.new('RGB', (W * 2, H)); c.paste(a, (0, 0)); c.paste(b, (W, 0)); c.save(os.path.join(PREV, f'pv_r9_vs_r10_{view}.png'))
shot(BIN4, 'pv_r10_show_hub.png', view='hub', show=1.0, t=0.4)
shot(BIN4, 'pv_r10_show_progB_hub.png', view='hub', show=1.0, t=0.4, extra=(1, 1, 1, 1, 1))
shot(BIN4, 'pv_r10_show_progC_hub.png', view='hub', show=1.0, t=0.4, extra=(1, 1, 1, 2, 1))
shot(BIN4, 'pv_r10_flash_start.png', view='start', flash=1.0)
# moon halo view
moon = np.array(A.env_state(0.02)['moon'])
yaw_m = math.atan2(moon[0], moon[2]); pitch_m = math.asin(moon[1])
shot(BIN9, 'pv_r9_halo.png', extra=(), yawpitch=(yaw_m, pitch_m), fov=70)
shot(BIN4, 'pv_r10_halo.png', extra=(1, 1, 1, 0, 1), yawpitch=(yaw_m, pitch_m), fov=70)
shot(BIN4, 'pv_r10_halo_off.png', extra=(1, 1, 1, 0, 0), yawpitch=(yaw_m, pitch_m), fov=70)
a = Image.open(os.path.join(PREV, 'pv_r9_halo.png')); b = Image.open(os.path.join(PREV, 'pv_r10_halo.png'))
c = Image.new('RGB', (W * 2, H)); c.paste(a, (0, 0)); c.paste(b, (W, 0)); c.save(os.path.join(PREV, 'pv_r9_vs_r10_halo.png'))
# day/dusk/storm previews (v4) to document identity
for label, dayT, storm, expo in [('day', 0.42, 0.0, 1.0), ('dusk', 0.740, 0.0, 1.0), ('storm', 0.02, 1.0, 0.555)]:
    stx = A.env_state(dayT, storm=storm); stx['exposure'] = expo
    yaw, pitch = A.view_cam('start')
    A.run_bin(BIN4, 'pv_' + label, W, H, stx, glowW=0.85, exposure=expo, extra=(1, 1, 1, 0, 1),
              yaw=yaw, pitch=pitch, fov=math.radians(55.05), aspect=1280 / 720, keep_png=os.path.join(PREV, f'pv_r10_{label}.png'))
# cloud cover map (debug build from audit)
dbg_bin = os.path.join(ROOT, 'audits', 'tmp', 'dbg_cover')
yaw, pitch = A.view_cam('start')
cv = A.run_bin(dbg_bin, 'pv_cov', W, H, st, glowW=0.85, exposure=0.555, extra=(1, 1, 1, 0, 1),
               yaw=yaw, pitch=pitch, fov=math.radians(55.05), aspect=1280 / 720)[..., 0]
Image.fromarray(np.clip(cv * 255.0 + 0.5, 0, 255).astype(np.uint8)).save(os.path.join(PREV, 'pv_r10_cloud_cover_start.png'))
print('previews written:', len([f for f in os.listdir(PREV) if f.startswith(('pv_r9', 'pv_r10'))]))
