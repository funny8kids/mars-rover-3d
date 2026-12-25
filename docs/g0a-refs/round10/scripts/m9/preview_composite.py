#!/usr/bin/env python3
"""preview_composite.py — CPU/numeric preview of sky_holo.js v3's two new low-altitude bodies
(lowring + band) composited over the real R9 baseline screenshots.

Pipeline (deterministic, no browser):
  1. scripts/zbuf_dump.mjs rasterised the real R9 megacity (std, 510,184 tris) depth buffers at
     1280×720 for the photo cameras (audits/zbuf_<view>_photo.f32, NDC z).
  2. This script casts the same perspective rays per pixel, intersects the lowring plane (y=190,
     r 840..960) and the band cylinder (r=1400, y 220..360), depth-tests with the z-buffer, and
     evaluates the exact LOWRING_FS / BAND_FS formulas (float64 numpy) with the uniforms the
     module would write (uFocal, uDetail=0.55 std, uSHOW etc.).
  3. Composites additively over docs/g0a-refs/round9/previews/r9_<view>.png with a three.js-style
     ACES filmic + gamma 2.2 approximation and a gaussian bloom stand-in (sigma 6 px, 0.55 gain).
  4. Cross-checks the numpy shader against an independent literal JS transcription
     (scripts/shader_cpu_ref.mjs) on 720 deterministic sample points -> audits/cpu_parity.json.

Outputs: previews/m9_holo_<view>_<night|showC>.png, previews/m9_holo_hub_showA.png,
         previews/m9_holo_sheet.png, audits/preview_composite.json, audits/cpu_parity.json.
"""
import json
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..'))
REPO = os.path.abspath(os.path.join(ROOT, '..', '..', '..'))
OUT = os.path.join(ROOT, 'previews')
AUD = os.path.join(ROOT, 'audits')
os.makedirs(OUT, exist_ok=True)
os.makedirs(AUD, exist_ok=True)

CYAN = np.array([0.06, 0.78, 1.0])
MAG = np.array([1.0, 0.10, 0.68])
WHITE = np.array([0.84, 0.95, 1.0])
AMBER = np.array([1.0, 0.46, 0.08])

# ── GLSL helpers (identical formulas) ─────────────────────────────────────────────────────────
def fract(x):
    return x - np.floor(x)

def step(edge, x):
    r = np.asarray(x, dtype=np.float64) >= np.asarray(edge, dtype=np.float64)
    return float(r) if r.ndim == 0 else r.astype(np.float64)

def sstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)

def mix(a, b, t):
    return a * (1.0 - t) + b * t

def clampv(x, a, b):
    return np.minimum(b, np.maximum(a, x))

def h21(px, py):
    px = fract(px * 123.34)
    py = fract(py * 345.45)
    d = px * (px + 34.345) + py * (py + 34.345)
    px = px + d
    py = py + d
    return fract(px * py)

def aa_line(d, hw, px):
    w = np.maximum(hw, px * 0.72)
    return 1.0 - sstep(w - px, w + px, d)

def dusk_tint(dusk, night):
    return 0.55 * dusk * (1.0 - 0.6 * night)

def prog_main(p):
    pA = 1.0 - step(0.5, p)
    pB = step(0.5, p) * (1.0 - step(1.5, p))
    pC = step(1.5, p)
    return (CYAN[None, :] * pA[:, None] + MAG[None, :] * pB[:, None] + np.array([0.98, 0.94, 0.86])[None, :] * pC[:, None])

def prog_accent(p):
    pA = 1.0 - step(0.5, p)
    pB = step(0.5, p) * (1.0 - step(1.5, p))
    pC = step(1.5, p)
    return (WHITE[None, :] * pA[:, None] + CYAN[None, :] * pB[:, None] + np.array([1.0, 0.52, 0.10])[None, :] * pC[:, None])

def add(col, color, w):
    w = np.asarray(w, dtype=np.float64)
    if w.ndim == 0:
        w = np.full(col.shape[0], float(w))
    color = np.asarray(color, dtype=np.float64)
    if color.ndim == 1:
        color = color[None, :]
    col += color * w[:, None]

def fin_tint(col, u):
    dt = dusk_tint(u['uDusk'], u['uNight'])
    tint = np.array([mix(1.0, 1.15, dt), mix(1.0, 0.80, dt), mix(1.0, 0.86, dt)], dtype=np.float64)
    return col * tint[None, :]

# ── LOWRING_FS (numpy mirror of the GLSL / shader_cpu_ref.mjs) ─────────────────────────────────
def lowring_fs(r, a, vDist, u):
    n = r.shape[0]
    px = vDist / np.maximum(u['uFocal'] * u['uPR'], 1.0)
    fine = 0.45 + 0.55 * u['uDetail']
    col = np.zeros((n, 3))
    pB = step(0.5, u['uShowProg']) * (1.0 - step(1.5, u['uShowProg']))
    pC = step(1.5, u['uShowProg'])
    _pg = np.atleast_1d(np.asarray(u['uShowProg'], dtype=np.float64)).ravel()[:1]
    pm = prog_main(_pg)[0]
    pa = prog_accent(_pg)[0]
    mainCol = CYAN * (1.0 - u['uShow']) + pm * u['uShow']
    accCol = WHITE * (1.0 - u['uShow']) + pa * u['uShow']
    ar = a + u['uShowT'] * 0.075
    ar2 = a - u['uShowT'] * 0.11
    add(col, accCol, aa_line(np.abs(r - 955.0), 1.7, px) * 1.95)
    add(col, mainCol, aa_line(np.abs(r - 845.0), 1.5, px) * 1.65)
    midRail = aa_line(np.abs(r - 886.0), 0.9, px) + aa_line(np.abs(r - 914.0), 0.9, px)
    add(col, mix(mainCol, accCol, 0.55), midRail * 0.62 * fine)
    segN = 72.0 + 24.0 * pB * u['uShow'] + 48.0 * pC * u['uShow']
    sa = (ar + 3.14159265) / 6.2831853 * segN
    si = np.floor(sa); sf = fract(sa)
    segOn = sstep(0.05, 0.14, sf) * (1.0 - sstep(0.86, 0.95, sf))
    bandIn = sstep(848.0, 858.0, r) * (1.0 - sstep(942.0, 952.0, r))
    add(col, mainCol, segOn * bandIn * 0.22)
    showOn = step(0.001, u['uShow'])
    gph = np.floor(u['uShowT'] * mix(0.35, 1.35, u['uShow']) + showOn * (17.0 + np.floor(u['uShowPh'] * 4.0) * 5.0 + u['uShowProg'] * 11.0))
    rowf = (r - 858.0) / 42.0; ri = np.floor(rowf); rv = fract(rowf)
    rowOk = step(0.0, rowf) * step(rowf, 1.9999)
    qx = sf * 4.0; qy = rv * 2.0; qix = np.floor(qx); qiy = np.floor(qy); qfx = fract(qx); qfy = fract(qy)
    bit = step(0.48, h21(si * 7.31 + qix + gph * 1.37, ri * 5.17 + qiy + 0.5))
    cellW = (6.2831853 / segN) * r * 0.25
    ax = clampv(px / np.maximum(cellW * 0.62, 1.0), 0.05, 0.45)
    ay = clampv(px / (42.0 * 0.5 * 0.62), 0.05, 0.45)
    bmx = sstep(0.0, ax, qfx) * (1.0 - sstep(1.0 - ax, 1.0, qfx))
    bmy = sstep(0.0, ay, qfy) * (1.0 - sstep(1.0 - ay, 1.0, qfy))
    inner = step(0.12, qfx) * step(qfx, 0.88) * step(0.12, qfy) * step(qfy, 0.88)
    sym = bit * bmx * bmy * inner * rowOk * segOn
    _hb = h21(si * 3.7 + 1.3 + u['uShowProg'] * 2.0, ri + 9.0)
    symCol = accCol * (1.0 - step(0.5, _hb))[:, None] + mainCol * step(0.5, _hb)[:, None]
    add(col, symCol, sym * (0.55 + 0.45 * fine) * (0.75 + 0.35 * np.sin(u['uTime'] * 2.0 + si * 0.7 + ri * 1.3)))
    tickBand = sstep(944.0, 948.0, r) * (1.0 - sstep(954.0, 958.0, r))
    tMinor = aa_line(np.abs(fract(ar * 28.64789 + 0.5) - 0.5) * 0.034906585 * r, 0.55, px)
    add(col, accCol, tMinor * tickBand * 0.85 * fine)
    majorBand = sstep(934.0, 940.0, r) * (1.0 - sstep(954.0, 958.0, r))
    tMajor = aa_line(np.abs(fract(ar * 3.8197186 + 0.5) - 0.5) * 0.26179939 * r, 0.9, px)
    add(col, WHITE, tMajor * majorBand * 1.15)
    dash2 = sstep(-0.25, 0.25, np.sin(ar2 * 24.0))
    add(col, mainCol, aa_line(np.abs(r - 858.0), 0.85, px) * 1.15 * (0.28 + 0.72 * dash2) * 0.85)
    add(col, CYAN, aa_line(np.abs(r - 868.0), 0.7, px) * 1.05 * (0.22 + 0.78 * (1.0 - dash2)) * 0.75)
    sweep = np.power(0.5 + 0.5 * np.cos(ar * 3.0 - u['uShowT'] * 0.5 + u['uShowProg'] * 2.0943951), 12.0)
    add(col, accCol, sweep * bandIn * 0.80)
    ign = np.power(0.5 + 0.5 * np.cos(a * 2.0 - u['uShowT'] * 1.2 + u['uShowPh'] * 6.2831853), 6.0)
    add(col, pm, ign * u['uShow'] * bandIn * 0.85)
    wr = fract(u['uShowT'] * 0.22 + u['uShowPh'])
    waveR = 840.0 + 120.0 * wr
    dwv = (r - waveR) / 7.0
    add(col, mix(WHITE, pm, 0.6), np.exp(-dwv * dwv) * (1.0 - wr) * u['uShow'] * 1.25)
    wr2 = fract(u['uShowT'] * 0.31 + u['uShowPh'] * 0.5)
    waveR2 = 840.0 + 120.0 * wr2
    dwv2 = (r - waveR2) / 5.0
    add(col, WHITE, np.exp(-dwv2 * dwv2) * (1.0 - wr2) * u['uShow'] * pC * 0.95)
    glq = np.floor(u['uTime'] * 2.1)
    glitch = step(h21(glq, 41.0), 0.05 + 0.22 * u['uStorm'])
    glAng = (h21(glq, 6.0) * 2.0 - 1.0) * 3.14159
    glBand = 1.0 - sstep(0.05, 0.11, np.abs(np.mod(a - glAng + 3.14159265, 6.2831853) - 3.14159265))
    drop = 1.0 - 0.5 * glitch * glBand
    fl = (0.86 + 0.14 * np.sin(u['uTime'] * 2.3) * np.sin(u['uTime'] * 0.61 + 1.7)) * (1.0 - 0.25 * u['uStorm'])
    col = fin_tint(col, u)
    k = u['uLevel'] * fl * drop * (1.0 + 0.6 * u['uShow'])
    return col * k[:, None]

# ── BAND_FS ──────────────────────────────────────────────────────────────────────────────────
def band_fs(a, yl, vDist, u):
    n = a.shape[0]
    px = vDist / np.maximum(u['uFocal'] * u['uPR'], 1.0)
    fine = 0.45 + 0.55 * u['uDetail']
    col = np.zeros((n, 3))
    h = (yl + 70.0) * 0.007142857
    pB = step(0.5, u['uShowProg']) * (1.0 - step(1.5, u['uShowProg']))
    pC = step(1.5, u['uShowProg'])
    _pg = np.atleast_1d(np.asarray(u['uShowProg'], dtype=np.float64)).ravel()[:1]
    pm = prog_main(_pg)[0]
    pa = prog_accent(_pg)[0]
    mainCol = MAG * (1.0 - u['uShow']) + pm * u['uShow']
    accCol = CYAN * (1.0 - u['uShow']) + pa * u['uShow']
    cols = 60.0 + 30.0 * pB * u['uShow'] + 60.0 * pC * u['uShow']
    ca = (a + 3.14159265) / 6.2831853 * cols
    ci = np.floor(ca); cu = fract(ca)
    showOn = step(0.001, u['uShow'])
    gph = np.floor(u['uShowT'] * mix(0.25, 1.1, u['uShow']) + showOn * (13.0 + np.floor(u['uShowPh'] * 4.0) * 5.0 + u['uShowProg'] * 9.0))
    top0 = 0.34 + 0.66 * h21(ci * 3.17 + 1.0, 4.2)
    topS = 0.30 + 0.70 * h21(ci * 1.91 + gph * 1.37, 2.3)
    top = mix(top0, topS, showOn)
    colMask = sstep(0.07, 0.24, cu) * (1.0 - sstep(0.76, 0.93, cu))
    vfall = (1.0 - sstep(top - 0.18, top, h)) * (0.30 + 0.70 * (1.0 - h))
    stripe = 0.70 + 0.30 * np.sin(cu * 18.849556 + ci * 1.7 + u['uShowT'] * 0.55)
    add(col, mainCol, colMask * vfall * stripe * 0.95)
    add(col, accCol, aa_line(np.abs(yl + 68.0), 1.2, px) * 1.55)
    add(col, accCol, aa_line(np.abs(yl - 68.0), 1.2, px) * 1.25)
    sweep = np.power(0.5 + 0.5 * np.cos(a * 3.0 - u['uShowT'] * 0.40 + u['uShowProg'] * 1.5707963), 14.0)
    midBand = sstep(0.10, 0.30, h) * (1.0 - sstep(0.68, 0.90, h))
    add(col, mainCol, sweep * midBand * 0.75)
    add(col, accCol, sweep * sweep * sweep * midBand * u['uShow'] * 0.55)
    cells = 72.0
    ga = (a + 3.14159265) / 6.2831853 * cells
    gi = np.floor(ga); gu = fract(ga)
    gh = (h - 0.12) / 0.22
    gOk = step(0.0, gh) * step(gh, 0.9999)
    qx = gu * 3.0; qy = gh; qix = np.floor(qx); qiy = np.floor(qy); qfx = fract(qx); qfy = fract(qy)
    bit = step(0.50, h21(gi * 7.31 + qix + gph * 1.37, qiy + 3.3))
    cellW = (6.2831853 / cells) * 1400.0 / 3.0
    ax = clampv(px / np.maximum(cellW * 0.60, 1.0), 0.05, 0.45)
    ay = clampv(px / np.maximum(31.0 * 0.60, 1.0), 0.05, 0.45)
    bmx = sstep(0.0, ax, qfx) * (1.0 - sstep(1.0 - ax, 1.0, qfx))
    bmy = sstep(0.0, ay, qfy) * (1.0 - sstep(1.0 - ay, 1.0, qfy))
    inner = step(0.12, qfx) * step(qfx, 0.88) * step(0.12, qfy) * step(qfy, 0.88)
    bb = step(0.5, h21(gi * 2.7 + u['uShowProg'] * 3.0, 5.5))
    bcol = accCol * (1.0 - bb)[:, None] + mainCol * bb[:, None]
    add(col, bcol, bit * bmx * bmy * inner * gOk * (0.55 + 0.45 * fine) * (0.70 + 0.30 * np.sin(u['uTime'] * 1.7 + gi * 0.6)))
    uw = fract(u['uShowT'] * 0.16 + u['uShowPh'])
    waveY = -70.0 + 140.0 * uw
    dwy = (yl - waveY) / 11.0
    add(col, mix(WHITE, pm, 0.6), np.exp(-dwy * dwy) * u['uShow'] * 0.85)
    ign = np.power(0.5 + 0.5 * np.cos(a * 2.0 - u['uShowT'] * 0.9 + u['uShowPh'] * 6.2831853), 8.0)
    add(col, pm, ign * colMask * (0.30 + 0.70 * (1.0 - h)) * u['uShow'] * 1.10)
    gq = np.floor(u['uTime'] * 2.3)
    glitch = step(h21(gq, 47.0), 0.05 + 0.22 * u['uStorm'])
    glAng = (h21(gq, 8.0) * 2.0 - 1.0) * 3.14159
    glBand = 1.0 - sstep(0.05, 0.11, np.abs(np.mod(a - glAng + 3.14159265, 6.2831853) - 3.14159265))
    drop = 1.0 - 0.5 * glitch * glBand
    fl = (0.86 + 0.14 * np.sin(u['uTime'] * 2.1) * np.sin(u['uTime'] * 0.57 + 2.2)) * (1.0 - 0.25 * u['uStorm'])
    col = fin_tint(col, u)
    k = u['uLevel'] * fl * drop * (1.0 + 0.6 * u['uShow'])
    return col * k[:, None]

# ── 1. parity: numpy vs JS literal transcription ──────────────────────────────────────────────
def make_uniforms(fov, variant):
    pm5 = 1.0 / math.tan(math.radians(fov) / 2.0)
    focal = pm5 * 0.5 * 720.0
    base = dict(uFocal=focal, uPR=1.0, uDetail=0.55, uStorm=0.0, uNight=1.0, uDusk=0.0, uLevel=1.0)
    if variant == 'night':
        base.update(uTime=13.7, uShow=0.0, uShowT=13.7, uShowPh=0.0, uShowProg=0.0)
    elif variant == 'showC':
        base.update(uTime=18.5, uShow=1.0, uShowT=47.3, uShowPh=0.75, uShowProg=2.0)
    else:
        base.update(uTime=12.0, uShow=0.6, uShowT=20.0, uShowPh=0.25, uShowProg=1.0)
    return base

def parity_check():
    rng = np.random.RandomState(20260310)
    variants = ['night', 'showC', 'mid']
    inp = {'lowring': [], 'band': []}
    for v in variants:
        u = make_uniforms(55.0, v)
        for _ in range(120):
            r = float(rng.uniform(839.0, 961.0))
            a = float(rng.uniform(-math.pi, math.pi))
            vd = float(rng.uniform(700.0, 1700.0))
            inp['lowring'].append({'r': r, 'a': a, 'vDist': vd, 'u': u})
            yl = float(rng.uniform(-71.0, 71.0))
            inp['band'].append({'a': a, 'yl': yl, 'vDist': float(rng.uniform(1200.0, 2200.0)), 'u': u})
    pin = os.path.join(AUD, 'cpu_parity_in.json')
    pout = os.path.join(AUD, 'cpu_parity_out.json')
    json.dump(inp, open(pin, 'w'))
    subprocess.run([os.environ.get('NODE', 'node'), os.path.join(HERE, 'shader_cpu_ref.mjs'), pin, pout], check=True)
    js = json.load(open(pout))
    maxd = 0.0
    n = 0
    for i, p in enumerate(inp['lowring']):
        u = p['u']
        uu = {k: np.full(1, val) for k, val in u.items()}
        py = lowring_fs(np.array([p['r']]), np.array([p['a']]), np.array([p['vDist']]), uu)[0]
        jv = np.array(js['lowring'][i])
        maxd = max(maxd, float(np.max(np.abs(py - jv))))
        n += 3
    for i, p in enumerate(inp['band']):
        u = p['u']
        uu = {k: np.full(1, val) for k, val in u.items()}
        py = band_fs(np.array([p['a']]), np.array([p['yl']]), np.array([p['vDist']]), uu)[0]
        jv = np.array(js['band'][i])
        maxd = max(maxd, float(np.max(np.abs(py - jv))))
        n += 3
    res = {'points': len(inp['lowring']) + len(inp['band']), 'channels': n, 'maxAbsDiff': maxd, 'ok': maxd < 1e-9}
    json.dump(res, open(os.path.join(AUD, 'cpu_parity.json'), 'w'), indent=1)
    print('CPU parity (numpy vs JS ref):', res)
    assert res['ok']

# ── 2. composite previews ─────────────────────────────────────────────────────────────────────
def srgb_to_linear(c):
    c = c.astype(np.float64)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)

def linear_to_srgb(c):
    c = np.clip(c, 0.0, 1.0)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1.0 / 2.4) - 0.055)

def aces_three(v):
    """three.js ACESFilmicToneMapping (RRTAndODTFit), vectorised."""
    M_in = np.array([[0.59719, 0.35458, 0.04823], [0.07600, 0.90834, 0.01566], [0.02840, 0.13383, 0.83777]])
    M_out = np.array([[1.60475, -0.53108, -0.07367], [-0.10208, 1.10813, -0.00605], [-0.00327, -0.07276, 1.07602]])
    v = np.asarray(v, dtype=np.float64) * (1.0 / 0.6)
    v = v @ M_in.T
    a = v * (v + 0.0245786) - 0.000090537
    b = v * (0.983729 * v + 0.4329510) + 0.238081
    v = a / b
    v = v @ M_out.T
    return np.clip(v, 0.0, 1.0)

def camera_basis(quat):
    x, y, z, w = quat
    xx, yy, zz = x * x, y * y, z * z
    xy, xz, yz = x * y, x * z, y * z
    wx, wy, wz = w * x, w * y, w * z
    m = np.array([
        [1 - 2 * (yy + zz), 2 * (xy - wz), 2 * (xz + wy)],
        [2 * (xy + wz), 1 - 2 * (xx + zz), 2 * (yz - wx)],
        [2 * (xz - wy), 2 * (yz + wx), 1 - 2 * (xx + yy)],
    ])
    right = m[:, 0]; up = m[:, 1]; back = m[:, 2]
    return right, up, -back

def render_view(meta, buffer_rec, variant, exposure=0.55, bloom_sigma=6.0, bloom_gain=0.55):
    W, H = meta['W'], meta['H']
    zb = np.fromfile(os.path.join(AUD, buffer_rec['file']), dtype=np.float32).reshape(H, W).astype(np.float64)
    view = buffer_rec['view']
    fov = buffer_rec['fov']; aspect = buffer_rec['aspect']; near = buffer_rec['near']; far = buffer_rec['far']
    pos = np.array(buffer_rec['pos'], dtype=np.float64)
    right, up, fwd = camera_basis(buffer_rec['quat'])
    tanV = math.tan(math.radians(fov) / 2.0); tanH = tanV * aspect
    xs = (np.arange(W) + 0.5) / W * 2.0 - 1.0
    ys = 1.0 - (np.arange(H) + 0.5) / H * 2.0
    nx = xs[None, :] * tanH; ny = ys[:, None] * tanV
    dx = fwd[0] + nx * right[0] + ny * up[0]
    dy = fwd[1] + nx * right[1] + ny * up[1]
    dz = fwd[2] + nx * right[2] + ny * up[2]
    inv = 1.0 / np.sqrt(dx * dx + dy * dy + dz * dz)
    dx *= inv; dy *= inv; dz *= inv
    # projection constants (three PerspectiveCamera)
    pm5 = 1.0 / tanV
    e10 = -(far + near) / (far - near); e14 = -2.0 * far * near / (far - near)
    def ndc_z(vx, vy, vz):
        # camera-space z = dot(v, back) = -dot(v, fwd); w = -z_cam = dot(v, fwd)
        zc = -(vx * fwd[0] + vy * fwd[1] + vz * fwd[2])
        w = -zc
        return (e10 * zc + e14) / w
    u = make_uniforms(fov, variant)
    col = np.zeros((H, W, 3), dtype=np.float64)
    stats = {'view': view, 'variant': variant, 'fov': fov}
    # sample zbuf at exact pixel: our rasterizer pixel (px,py) covers [px,px+1)×[py,py+1) in 1280×720 -> zbuf same res
    yy, xx = np.mgrid[0:H, 0:W]
    for name in ('lowring', 'band'):
        if name == 'lowring':
            valid = dy > 1e-4
            t = np.where(valid, (190.0 - pos[1]) / np.where(valid, dy, 1.0), -1.0)
            Px = pos[0] + t * dx; Py = pos[1] + t * dy; Pz = pos[2] + t * dz
            rr = np.hypot(Px, Pz)
            hit = valid & (t > 0) & (rr >= 840.0) & (rr <= 960.0)
            zt = np.where(hit, ndc_z(Px - pos[0], Py - pos[1], Pz - pos[2]), 2.0)
            vis = hit & (zt <= zb + 2.5e-4)
            stats[name + 'Hits'] = int(hit.sum()); stats[name + 'Visible'] = int(vis.sum())
            if vis.any():
                idx = np.nonzero(vis)
                vDist = np.sqrt((Px[idx] - pos[0]) ** 2 + (Py[idx] - pos[1]) ** 2 + (Pz[idx] - pos[2]) ** 2)
                c = lowring_fs(rr[idx], np.arctan2(Pz[idx], Px[idx]), vDist, u)
                col[idx[0], idx[1], :] += c
        else:
            ox, oz = pos[0], pos[2]
            A = dx * dx + dz * dz
            B = 2.0 * (ox * dx + oz * dz)
            C = ox * ox + oz * oz - 1400.0 * 1400.0
            disc = B * B - 4.0 * A * C
            ok = disc > 0
            sq = np.sqrt(np.where(ok, disc, 0.0))
            den = 2.0 * np.where(A > 1e-9, A, 1.0)
            t1 = (-B - sq) / den
            t2 = (-B + sq) / den
            t = np.where(ok, np.where(t1 > 0, t1, t2), -1.0)
            Px = pos[0] + t * dx; Py = pos[1] + t * dy; Pz = pos[2] + t * dz
            hit = ok & (t > 0) & (Py >= 220.0) & (Py <= 360.0)
            zt = np.where(hit, ndc_z(Px - pos[0], Py - pos[1], Pz - pos[2]), 2.0)
            vis = hit & (zt <= zb + 2.5e-4)
            stats[name + 'Hits'] = int(hit.sum()); stats[name + 'Visible'] = int(vis.sum())
            if vis.any():
                idx = np.nonzero(vis)
                vDist = np.sqrt((Px[idx] - pos[0]) ** 2 + (Py[idx] - pos[1]) ** 2 + (Pz[idx] - pos[2]) ** 2)
                yl = Py[idx] - 290.0
                c = band_fs(np.arctan2(Px[idx], Pz[idx]), yl, vDist, u)
                col[idx[0], idx[1], :] += c
    # hydrate unused uniform keys for completeness
    stats['deltaSum'] = float(col.sum())
    stats['deltaMax'] = float(col.max()) if col.size else 0.0
    nz = np.nonzero(col.sum(axis=2) > 0)
    if len(nz[0]):
        stats['bbox'] = [int(nz[1].min()), int(nz[0].min()), int(nz[1].max()), int(nz[0].max())]
    # composite over the R9 baseline screenshot
    img_path = os.path.join(REPO, 'docs', 'g0a-refs', 'round9', 'previews', f'r9_{view}.png')
    img = np.asarray(Image.open(img_path).convert('RGB')).astype(np.float64) / 255.0
    if img.shape[0] != H or img.shape[1] != W:
        img = np.asarray(Image.fromarray((img * 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)).astype(np.float64) / 255.0
    lin = srgb_to_linear(img)
    lin_base = aces_three(lin * exposure)
    # bloom stand-in: gaussian blur of the additive HDR layer
    addbloom = np.zeros_like(col)
    for c in range(3):
        addbloom[:, :, c] = gaussian_filter(col[:, :, c], sigma=bloom_sigma, mode='nearest')
    lin_new = aces_three(np.maximum(lin + col + addbloom * bloom_gain, 0.0) * exposure)
    base_srgb = linear_to_srgb(lin_base)
    new_srgb = linear_to_srgb(lin_new)
    out = np.clip(img + (new_srgb - base_srgb), 0.0, 1.0)
    out8 = (out * 255.0 + 0.5).astype(np.uint8)
    return out8, stats

def main():
    parity_check()
    meta = json.load(open(os.path.join(AUD, 'zbuf_meta.json')))
    wanted = {('start', 'photo'), ('hub', 'photo'), ('site_e', 'photo'), ('site_w', 'photo')}
    recs = [b for b in meta['buffers'] if (b['view'], b['mode']) in wanted]
    report = {'exposure': 0.55, 'bloom': {'sigma': 6.0, 'gain': 0.55}, 'renders': {}}
    tiles = {}
    for rec in recs:
        for variant in ('night', 'showC'):
            out8, st = render_view(meta, rec, variant)
            fn = f'm9_holo_{rec["view"]}_{variant}.png'
            Image.fromarray(out8).save(os.path.join(OUT, fn))
            st['file'] = fn
            report['renders'][f'{rec["view"]}:{variant}'] = st
            tiles[(rec['view'], variant)] = Image.fromarray(out8)
            print(f'{fn}: hits lowring={st["lowringHits"]} vis={st["lowringVisible"]} band={st["bandHits"]} vis={st["bandVisible"]} deltaMax={st["deltaMax"]:.3f}')
    # hub showA for program comparison
    hub = [b for b in meta['buffers'] if b['view'] == 'hub' and b['mode'] == 'photo'][0]
    out8, st = render_view(meta, hub, 'showA')
    Image.fromarray(out8).save(os.path.join(OUT, 'm9_holo_hub_showA.png'))
    st['file'] = 'm9_holo_hub_showA.png'
    report['renders']['hub:showA'] = st
    tiles[('hub', 'showA')] = Image.fromarray(out8)
    # 2x4 contact sheet
    views_order = ['start', 'hub', 'site_e', 'site_w']
    TW, TH = 640, 360
    sheet = Image.new('RGB', (TW * 4, TH * 2), (0, 0, 0))
    for i, v in enumerate(views_order):
        for j, variant in enumerate(('night', 'showC')):
            im = tiles[(v, variant)].resize((TW, TH), Image.LANCZOS)
            sheet.paste(im, (i * TW, j * TH))
    sheet.save(os.path.join(OUT, 'm9_holo_sheet.png'))
    json.dump(report, open(os.path.join(AUD, 'preview_composite.json'), 'w'), indent=1)
    print('wrote', len(report['renders']), 'previews + sheet')

if __name__ == '__main__':
    main()
