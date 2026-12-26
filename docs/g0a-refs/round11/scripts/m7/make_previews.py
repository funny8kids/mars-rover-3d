#!/usr/bin/env python3
"""CPU-reference preview images for sky v5 (no WebGL / no Chrome).

  previews/pv_r10_{view}.png            R10 sky v4, 960x540 ACES+sRGB raw
  previews/pv_r11_{view}.png            v5, same camera/params
  previews/pv_r10_vs_r11_{view}.png     1920x540 left R10 | right v5
  previews/pv_r11_post_{view}.png / pv_r10_post_{view}.png   with the R10-post night approximation
  previews/pv_r11_sheet_start.png / _off.png  distant sheet lightning at its in-view peak (t=6.4)
  previews/pv_r11_show_{A,B,C}_hub.png  uShow=1 program palettes
  previews/pv_r11_halo.png / pv_r10_halo.png  moon view (isolated halo: uTopW=0,uSheetW=0 for v5)
  previews/pv_r11_day.png / pv_r11_dusk.png / pv_r11_storm.png  (bit-identical to R10)
  previews/pv_r11_ceil_cover_start.png  cloud-ceiling opacity debug (0-255 = ceilA)
"""
import os, sys, math, re, subprocess
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(ROOT, '..', '..', '..'))
sys.path.insert(0, HERE)
import skylib as A
import glsl2cpp
from tonemap import post_r10_night

PREV = os.path.join(ROOT, 'previews')
os.makedirs(PREV, exist_ok=True)
CPU = os.path.join(ROOT, 'audits', 'cpu')
BIN10 = os.path.join(CPU, 'sky_r10')
BIN5 = os.path.join(CPU, 'sky_v5')
EXT10 = {'uRain': 1.0, 'uCloud': 1.0, 'uDomeH': 1.0, 'uShowProg': 0.0, 'uHaloW': 1.0}
EXT5 = dict(EXT10); EXT5.update({'uTopW': 1.0, 'uSheetW': 1.0})
E10 = (1, 1, 1, 0, 1)
E5 = (1, 1, 1, 0, 1, 1, 1)
st = A.env_state(0.02); st['exposure'] = 0.555
W, H = 960, 540


def png(arr, path):
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(path)


def to_img(raw_lin, post=False):
    if post:
        return post_r10_night(raw_lin.astype(np.float64)).astype(np.float32)
    x = np.clip(raw_lin.astype(np.float64), 0, None)
    # ACES + sRGB (same curve as the CPU harness, exposure 0.555)
    e = 0.555 / 0.6
    r, g, b = x[..., 0] * e, x[..., 1] * e, x[..., 2] * e
    R = 0.59719 * r + 0.35458 * g + 0.04823 * b
    G = 0.07600 * r + 0.90834 * g + 0.01566 * b
    B = 0.02840 * r + 0.13383 * g + 0.83777 * b
    def aces(v): return (v * (v + 0.0245786) - 0.000090537) / (v * (0.983729 * v + 0.4329510) + 0.238081)
    R, G, B = aces(R), aces(G), aces(B)
    r = np.clip(1.60475 * R - 0.53108 * G - 0.07367 * B, 0, 1)
    g = np.clip(-0.10208 * R + 1.10813 * G - 0.00605 * B, 0, 1)
    b = np.clip(-0.00327 * R - 0.07276 * G + 1.07602 * B, 0, 1)
    out = np.stack([r, g, b], -1)
    srgb = np.where(out <= 0.0031308, 12.92 * out, 1.055 * np.power(np.maximum(out, 1e-9), 1 / 2.4) - 0.055)
    return (srgb * 255.0).astype(np.float32)


def run(binp, tag, view, extra, t=0.0, show=0.0, prog=0.0, glowW=0.70):
    yaw, pitch = A.view_cam(view)
    return A.run_bin(binp, tag, W, H, st, t=t, glowW=glowW, show=show, exposure=0.555,
                     extra=extra, yaw=yaw, pitch=pitch, fov=math.radians(55.05), aspect=1280 / 720)


# 1. six views R10 vs v5 (raw + post models + side-by-side)
for view in A.VIEWS:
    a = run(BIN10, 'pv10_' + view, view, E10)
    b = run(BIN5, 'pv11_' + view, view, E5)
    ia, ib = to_img(a), to_img(b)
    png(ia, os.path.join(PREV, f'pv_r10_{view}.png'))
    png(ib, os.path.join(PREV, f'pv_r11_{view}.png'))
    if view in ('start', 'hub', 'site_e'):
        png(np.concatenate([ia, ib], axis=1), os.path.join(PREV, f'pv_r10_vs_r11_{view}.png'))
        png(to_img(a, post=True), os.path.join(PREV, f'pv_r10_post_{view}.png'))
        png(to_img(b, post=True), os.path.join(PREV, f'pv_r11_post_{view}.png'))

# 2. sheet lightning in the start view at its in-view peak (t=6.4) vs off
a_on = run(BIN5, 'pvs1', 'start', E5, t=6.4)
a_off = run(BIN5, 'pvs0', 'start', (1, 1, 1, 0, 1, 1, 0), t=6.4)
png(to_img(a_on), os.path.join(PREV, 'pv_r11_sheet_start.png'))
png(to_img(a_off), os.path.join(PREV, 'pv_r11_sheet_off.png'))

# 3. show programs A/B/C at hub (uShow=1, t=0.4)
for prog, name in ((0, 'A'), (1, 'B'), (2, 'C')):
    r = run(BIN5, 'pvshow' + name, 'hub', (1, 1, 1, prog, 1, 1, 1), t=0.4, show=1.0)
    png(to_img(r), os.path.join(PREV, f'pv_r11_show_{name}_hub.png'))

# 4. halo view (isolated: v5 uTopW=0, uSheetW=0)
moon = np.array(st['moon'])
yaw_m = math.atan2(moon[0], moon[2]); pitch_m = math.asin(moon[1])
ha = A.run_bin(BIN10, 'pvh10', 960, 540, st, t=1.0, glowW=0.70, exposure=0.555, extra=E10,
               yaw=yaw_m, pitch=pitch_m, fov=math.radians(70), aspect=1280 / 720)
hb = A.run_bin(BIN5, 'pvh5', 960, 540, st, t=1.0, glowW=0.70, exposure=0.555, extra=(1, 1, 1, 0, 1, 0, 0),
               yaw=yaw_m, pitch=pitch_m, fov=math.radians(70), aspect=1280 / 720)
png(to_img(ha), os.path.join(PREV, 'pv_r10_halo.png'))
png(to_img(hb), os.path.join(PREV, 'pv_r11_halo.png'))
png(np.concatenate([to_img(ha), to_img(hb)], axis=1), os.path.join(PREV, 'pv_r10_vs_r11_halo.png'))

# 5. day / dusk / storm (v5 == R10 bit-identical; one image each)
for label, dayT, storm in (('day', 0.42, 0.0), ('dusk', 0.740, 0.0), ('storm', 0.02, 1.0)):
    stx = A.env_state(dayT, storm=storm); stx['exposure'] = 1.0 if label != 'storm' else 0.555
    yaw, pitch = A.view_cam('start')
    r = A.run_bin(BIN5, 'pv' + label, W, H, stx, equi=False, glowW=0.70, exposure=stx['exposure'],
                  extra=E5, yaw=yaw, pitch=pitch, fov=math.radians(55.05), aspect=1280 / 720)
    # reuse to_img but with the state exposure
    x = np.clip(r.astype(np.float64), 0, None) * (stx['exposure'] / 0.555)
    png(to_img(x.astype(np.float32)), os.path.join(PREV, f'pv_r11_{label}.png'))

# 6. cloud-ceiling opacity debug (ceilA)
src = open(os.path.join(ROOT, 'out', 'sky.js')).read()
fs = re.search(r'const SKY_FS = `([\s\S]*?)`;', src).group(1)
dbg = fs.replace('gl_FragColor = vec4(sky, 1.0);', 'gl_FragColor = vec4(ceilA, ceilA, ceilA, 1.0);')
prelude = glsl2cpp.PRELUDE.replace('thread_local vec4 gl_FragColor;',
                                    ''.join('float %s=%sf;\n' % (k, v) for k, v in EXT5.items()) + 'thread_local vec4 gl_FragColor;')
harness = glsl2cpp.HARNESS.replace('  if(argc>23) uFlash=std::atof(argv[23]);\n',
    '  if(argc>23) uFlash=std::atof(argv[23]);\n' + ''.join('  if(argc>%d) %s=std::atof(argv[%d]);\n' % (24 + i, k, 24 + i) for i, k in enumerate(EXT5)))
dbg_cpp = os.path.join(CPU, 'pv_dbg_ceil.cpp'); dbg_bin = os.path.join(CPU, 'pv_dbg_ceil')
open(dbg_cpp, 'w').write(prelude + '\n' + glsl2cpp.transpile(dbg) + '\n' + harness)
subprocess.run(['/opt/math/bin/g++', '-O3', '-fopenmp', '-std=c++17', '-o', dbg_bin, dbg_cpp], check=True)
yaw, pitch = A.view_cam('start')
cv = A.run_bin(dbg_bin, 'pvcv', W, H, st, glowW=0.70, exposure=0.555, extra=E5, yaw=yaw, pitch=pitch,
               fov=math.radians(55.05), aspect=1280 / 720)[..., 0]
png(np.clip(cv * 255.0, 0, 255).astype(np.uint8)[..., None].repeat(3, -1), os.path.join(PREV, 'pv_r11_ceil_cover_start.png'))

print('previews written to', PREV)
