#!/usr/bin/env python3
"""sim_preview.py (R9 v2) — deterministic CPU evaluation of sky_holo.js v2's four fragment shaders.

This is NOT a WebGL capture (the VM has no GPU/browser). It reads audits/preview_state.json (the
exact uniforms the real module writes for each scripted moment), casts camera rays through the
same geometry (annulus plane / sphere / banner plane / rune disc) and evaluates the same GLSL math
in float64 (hash21, aaLine, all ring/tick/glyph/arc/node formulas) — then composites the additive
HDR result over a stylised night-sky backdrop (sky.js night gradient + stars + horizon glow + a
spire silhouette only for context), with a tonal approximation of the game's post chain:
ACES filmic (three's fit, exposure 1.03+0.08) + a two-scale gaussian stand-in for the bloom pass
(threshold 0.42, strength 0.48*(1-0.35), hi tier at night). v2 adds the show layer (uShow/uShowT/
uShowPh, show-only pattern terms) evaluated exactly as in the GLSL; *_night views are the R8
baseline (uShow=0), *_show / *_mid views are setShow(1|0.5, phase).

Usage: PYTHONHASHSEED=0 python3 scripts/sim_preview.py [--out ../previews]
"""
import hashlib
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
OUT = os.path.join(ROOT, 'previews')
for i, a in enumerate(sys.argv):
    if a == '--out' and i + 1 < len(sys.argv):
        OUT = sys.argv[i + 1]
os.makedirs(OUT, exist_ok=True)

STATE = json.load(open(os.path.join(ROOT, 'audits', 'preview_state.json')))
W, H = STATE['output']['width'], STATE['output']['height']
FOV = math.radians(STATE['output']['fov'])
EXPOSURE = STATE['output']['exposure']
BLOOM = STATE['output']['bloom']
FOCAL = (H * 0.5) / math.tan(FOV * 0.5)
FONT_PATH = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
FONT_CJK = '/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf'

CYAN = np.array([0.06, 0.78, 1.0])
MAG = np.array([1.0, 0.10, 0.68])
AMBER = np.array([1.0, 0.46, 0.08])
WHITE = np.array([0.84, 0.95, 1.0])


# ── GLSL helpers (identical formulas) ─────────────────────────────────────────────────────────
def fract(x):
    return x - np.floor(x)


def step(edge, x):
    return (x >= edge).astype(np.float64)


def sstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def mix(a, b, t):
    return a * (1.0 - t) + b * t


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


def add(col, color, w):
    col += color[None, :] * w[:, None]


# ── 1. halo fragment ──────────────────────────────────────────────────────────────────────────
def halo_fs(lx, lz, vworld, vdist, u):
    r = np.hypot(lx, lz)
    a = np.arctan2(lz, lx)
    px = vdist / max(u['uFocal'] * u['uPR'], 1.0)
    fine = 0.45 + 0.55 * u['uDetail']
    t = u['uTime']
    st = u['uShowT']; sh = u['uShow']; sp = u['uShowPh']
    col = np.zeros((len(r), 3))
    ar = a + st * 0.11
    ar2 = a - st * 0.17

    inOuter = step(244.0, r) * step(r, 280.0)
    gd = 2.0943951
    ga = np.mod(ar - 0.55 + gd * 0.5, gd) - gd * 0.5
    gapMask = sstep(0.070, 0.095, np.abs(ga))
    rail = aa_line(np.abs(r - 278.5), 1.0, px) * 2.0 + aa_line(np.abs(r - 245.4), 0.8, px) * 1.4
    add(col, WHITE, rail * gapMask * inOuter)
    dashA = 0.5 + 0.5 * np.sin(ar * 24.0)
    add(col, CYAN, (0.09 + 0.07 * dashA) * inOuter * gapMask)

    tMinor = aa_line(np.abs(fract(ar * 19.098593 + 0.5) - 0.5) * 0.05235988 * r, 0.40, px)
    bandMinor = sstep(259.0, 263.0, r) * (1.0 - sstep(271.0, 275.0, r))
    add(col, WHITE, tMinor * bandMinor * 1.05 * gapMask * fine)

    tMajor = aa_line(np.abs(fract(ar * 3.8197186 + 0.5) - 0.5) * 0.26179939 * r, 0.65, px)
    bandMajor = sstep(249.0, 253.0, r) * (1.0 - sstep(275.0, 279.0, r))
    add(col, WHITE, tMajor * bandMajor * 1.65 * gapMask)

    sweep = np.power(0.5 + 0.5 * np.cos(ar - st * 0.45), 22.0)
    add(col, WHITE, sweep * inOuter * gapMask * 0.85)

    dash2 = sstep(-0.25, 0.25, np.sin(ar2 * 36.0))
    add(col, MAG, aa_line(np.abs(r - 211.4), 0.75, px) * 1.45 * (0.30 + 0.70 * dash2) * step(208.0, r))
    add(col, CYAN, aa_line(np.abs(r - 222.6), 0.75, px) * 1.45 * (0.30 + 0.70 * (1.0 - dash2)) * step(r, 226.0))

    inSym = step(156.0, r) * step(r, 198.0)
    add(col, CYAN, (aa_line(np.abs(r - 157.4), 0.65, px) * 1.25 + aa_line(np.abs(r - 196.6), 0.65, px) * 1.25) * step(154.0, r) * step(r, 200.0))

    cf = (ar2 + 3.14159265) * 5.72957795
    ci = np.floor(cf)
    cu = fract(cf)
    rowf = (r - 162.0) / 10.0
    ri = np.floor(rowf)
    rv = fract(rowf)
    rowOk = step(0.0, rowf) * step(rowf, 2.9999)

    qx = cu * 4.0
    qy = rv * 5.0
    qix = np.floor(qx)
    qiy = np.floor(qy)
    qfx = fract(qx)
    qfy = fract(qy)
    show_on = 1.0 if sh >= 0.001 else 0.0
    gph = math.floor(st * (0.45 + (1.55 - 0.45) * sh) + show_on * (17.0 + math.floor(sp * 4.0) * 5.0))
    bit = step(0.46, h21(ci * 7.31 + qix + gph * 1.37, ri * 5.17 + qiy + 0.5))
    ax = np.clip(px / np.maximum(0.04363 * r, 1.0), 0.05, 0.45)
    ay = np.clip(px / 2.0, 0.05, 0.45)
    bm = sstep(0.0, ax, qfx) * (1.0 - sstep(1.0 - ax, 1.0, qfx)) * sstep(0.0, ay, qfy) * (1.0 - sstep(1.0 - ay, 1.0, qfy))
    cellMask = (sstep(0.06, 0.16, cu) * (1.0 - sstep(0.84, 0.94, cu))
                * sstep(0.05, 0.15, rv) * (1.0 - sstep(0.85, 0.95, rv)))
    sym = bit * bm * cellMask * rowOk
    sm = step(0.5, h21(ci * 3.7 + 1.3, ri + 9.0))[:, None]
    symCol = CYAN[None, :] * (1.0 - sm) + MAG[None, :] * sm
    col += symCol * (sym * inSym * (0.55 + 0.45 * fine) * (0.80 + 0.30 * np.sin(t * 2.1 + ci * 0.7 + ri * 1.3)))[:, None]

    wr = fract(st * 0.28 + sp * 0.5)
    waveR = 132.0 + 148.0 * wr
    dwv = (r - waveR) / 5.5
    showWave = np.exp(-dwv * dwv) * (1.0 - wr)
    add(col, WHITE, showWave * sh * 1.1)

    glq = math.floor(t * 2.1)
    glitch = float(h21(np.array([glq]), np.array([37.0]))[0] <= 0.05 + 0.22 * u['uStorm'])
    glAng = (float(h21(np.array([glq]), np.array([5.0]))[0]) * 2.0 - 1.0) * 3.14159
    glBand = 1.0 - sstep(0.05, 0.11, np.abs(np.mod(a - glAng + 3.14159265, 6.2831853) - 3.14159265))
    drop = 1.0 - 0.5 * glitch * glBand
    fl = (0.86 + 0.14 * math.sin(t * 2.3) * math.sin(t * 0.61 + 1.7)) * (1.0 - 0.25 * u['uStorm'])
    dt = dusk_tint(u['uDusk'], u['uNight'])
    tint = mix(np.ones(3), np.array([1.15, 0.80, 0.86]), dt)
    col *= tint[None, :]
    return col * (u['uLevel'] * fl * drop * (1.0 + 0.6 * sh))[:, None]


# ── 2. sphere fragment ────────────────────────────────────────────────────────────────────────
def node_glow(nx, ny, nz, dx, dy, dz, s):
    c = np.clip(nx * dx + ny * dy + nz * dz, -1.0, 1.0)
    dm = np.arccos(c) * 130.0
    return np.exp(-(dm * dm) / (s * s))


def sphere_fs(nx, ny, nz, vworld, vdist, face, campos, u):
    """Evaluates one sphere layer (front or back hemisphere). face = 1.0 front, 0.5 back."""
    px = vdist / max(u['uFocal'] * u['uPR'], 1.0)
    fine = 0.45 + 0.55 * u['uDetail']
    t = u['uTime']
    st = u['uShowT']; sh = u['uShow']; sp = u['uShowPh']
    lat = np.arcsin(np.clip(ny, -1.0, 1.0))
    lon = np.arctan2(nz, nx) + st * 0.06
    cl = np.maximum(np.cos(lat), 0.001)

    uLat = lat * 3.8197186
    dLat = np.abs(fract(uLat + 0.5) - 0.5) * 0.26179939 * 130.0
    latLine = aa_line(dLat, 0.55, px) * sstep(0.06, 0.30, cl)
    uLon = lon * 3.8197186
    dLon = np.abs(fract(uLon + 0.5) - 0.5) * 0.26179939 * 130.0 * cl
    lonLine = aa_line(dLon, 0.55, px) * sstep(0.04, 0.22, cl) * fine

    vx = campos[0] - vworld[:, 0]
    vy = campos[1] - vworld[:, 1]
    vz = campos[2] - vworld[:, 2]
    vl = np.sqrt(vx * vx + vy * vy + vz * vz)
    vx, vy, vz = vx / vl, vy / vl, vz / vl
    ndv = np.abs(nx * vx + ny * vy + nz * vz)
    rim = np.power(1.0 - ndv, 2.6)
    fc = face

    col = np.zeros((len(px), 3))
    add(col, CYAN, (latLine * 0.90 + lonLine * 0.60) * fc)
    add(col, CYAN, rim * 1.05 * fc)
    add(col, WHITE, np.power(rim, 4.0) * 0.85 * fc)
    add(col, np.array([0.02, 0.09, 0.16]), (0.22 + rim) * fc)

    ca, sa = math.cos(st * 0.11), math.sin(st * 0.11)
    rx = ca * nx + sa * nz
    ry = ny
    rz = -sa * nx + ca * nz

    # arc 1: white
    k1 = (0.35, 0.78, 0.52)
    kl = math.sqrt(sum(v * v for v in k1)); k1 = tuple(v / kl for v in k1)
    d1 = np.abs(rx * k1[0] + ry * k1[1] + rz * k1[2]) * 130.0
    t1l = math.hypot(k1[1], -k1[0]); t1x, t1y = k1[1] / t1l, -k1[0] / t1l
    a1 = rx * t1x + ry * t1y
    w1 = sstep(-0.30, -0.12, a1) * (1.0 - sstep(0.35, 0.55, a1))
    dash1 = 0.55 + 0.45 * np.sin(a1 * 22.0 - st * 2.6)
    add(col, WHITE, aa_line(d1, 0.85, px) * w1 * dash1 * 1.55 * fc)

    k2 = (-0.62, 0.30, 0.72)
    kl = math.sqrt(sum(v * v for v in k2)); k2 = tuple(v / kl for v in k2)
    d2 = np.abs(rx * k2[0] + ry * k2[1] + rz * k2[2]) * 130.0
    t2l = math.hypot(k2[1], -k2[0]); t2x, t2y = k2[1] / t2l, -k2[0] / t2l
    a2 = rx * t2x + ry * t2y
    w2 = sstep(0.10, 0.25, a2) * (1.0 - sstep(0.60, 0.80, a2))
    dash2 = 0.55 + 0.45 * np.sin(a2 * 19.0 + st * 2.1)
    add(col, AMBER, aa_line(d2, 0.85, px) * w2 * dash2 * 1.45 * fc)

    k3 = (0.10, -0.86, 0.50)
    kl = math.sqrt(sum(v * v for v in k3)); k3 = tuple(v / kl for v in k3)
    d3 = np.abs(rx * k3[0] + ry * k3[1] + rz * k3[2]) * 130.0
    t3l = math.hypot(k3[1], -k3[0]); t3x, t3y = k3[1] / t3l, -k3[0] / t3l
    a3 = rx * t3x + ry * t3y
    w3 = sstep(-0.75, -0.55, a3) * (1.0 - sstep(-0.15, 0.05, a3))
    dash3 = 0.55 + 0.45 * np.sin(a3 * 24.0 - st * 3.0)
    add(col, MAG, aa_line(d3, 0.85, px) * w3 * dash3 * 1.35 * fc)

    # show-only data arcs: k4 cyan, k5 white (terms x sh; 0 at baseline)
    cs, ss = math.cos(st * 0.23 + sp * 6.2831853), math.sin(st * 0.23 + sp * 6.2831853)
    rx2 = cs * nx + ss * nz
    ry2 = ny
    rz2 = -ss * nx + cs * nz
    k4 = (0.70, -0.45, 0.55)
    kl = math.sqrt(sum(v * v for v in k4)); k4 = tuple(v / kl for v in k4)
    d4 = np.abs(rx2 * k4[0] + ry2 * k4[1] + rz2 * k4[2]) * 130.0
    t4l = math.hypot(k4[1], -k4[0]); t4x, t4y = k4[1] / t4l, -k4[0] / t4l
    a4 = rx2 * t4x + ry2 * t4y
    w4 = sstep(-0.85, -0.70, a4) * (1.0 - sstep(0.55, 0.70, a4))
    dash4 = 0.55 + 0.45 * np.sin(a4 * 26.0 - st * 4.2)
    add(col, CYAN, aa_line(d4, 0.9, px) * w4 * dash4 * 1.50 * sh * fc)
    k5 = (-0.30, -0.60, 0.74)
    kl = math.sqrt(sum(v * v for v in k5)); k5 = tuple(v / kl for v in k5)
    d5 = np.abs(rx2 * k5[0] + ry2 * k5[1] + rz2 * k5[2]) * 130.0
    t5l = math.hypot(k5[1], -k5[0]); t5x, t5y = k5[1] / t5l, -k5[0] / t5l
    a5 = rx2 * t5x + ry2 * t5y
    w5 = sstep(-0.45, -0.30, a5) * (1.0 - sstep(0.50, 0.65, a5))
    dash5 = 0.55 + 0.45 * np.sin(a5 * 21.0 + st * 3.6)
    add(col, WHITE, aa_line(d5, 0.9, px) * w5 * dash5 * 1.45 * sh * fc)

    s = np.maximum(2.0, px * 1.6)
    nodes = [
        ((0.80, 0.42, 0.42), 1.7, 0.0), ((-0.60, 0.55, 0.58), 2.3, 1.4),
        ((0.15, -0.68, 0.72), 1.3, 2.7), ((0.55, -0.20, -0.81), 1.9, 4.1),
        ((-0.75, -0.35, 0.56), 2.6, 5.3), ((0.10, 0.90, -0.42), 1.5, 0.6),
    ]
    nd = np.zeros_like(px)
    for (d, fq, ph) in nodes:
        dl = math.sqrt(sum(v * v for v in d))
        nd += node_glow(nx, ny, nz, d[0] / dl, d[1] / dl, d[2] / dl, s) * (0.62 + 0.38 * np.sin(t * fq + ph))
    add(col, CYAN, nd * 1.5 * (1.0 + 0.8 * sh) * fc)
    add(col, WHITE, np.power(np.minimum(nd, 1.0), 6.0) * 1.6 * (1.0 + 0.6 * sh) * fc)

    sweep = np.exp(-np.power((fract(st * 0.09) * 2.8 - 1.4 - ny) * 5.5, 2.0))
    add(col, CYAN, sweep * (latLine + lonLine) * 0.75 * fc)

    fl = (0.88 + 0.12 * math.sin(t * 2.1) * math.sin(t * 0.57 + 2.2)) * (1.0 - 0.25 * u['uStorm'])
    dt = dusk_tint(u['uDusk'], u['uNight'])
    tint = mix(np.ones(3), np.array([1.12, 0.80, 0.86]), dt)
    col *= tint[None, :]
    return col * (u['uLevel'] * fl * (1.0 + 0.6 * sh))


# ── 3. banner fragment ────────────────────────────────────────────────────────────────────────
def glyph_block(qx, qy, idx, idy, aax, aay):
    gx = qx * 5.0
    gy = qy * 7.0
    gix = np.floor(gx)
    giy = np.floor(gy)
    gfx = fract(gx)
    gfy = fract(gy)
    bit = step(0.44, h21(idx * 9.13 + gix, idy * 9.13 + giy))
    mx = sstep(0.0, aax, gfx) * (1.0 - sstep(1.0 - aax, 1.0, gfx))
    my = sstep(0.0, aay, gfy) * (1.0 - sstep(1.0 - aay, 1.0, gfy))
    return bit * mx * my


def banner_fs(x, y, px, u):
    t = u['uTime']
    st = u['uShowT']; sh = u['uShow']; sp = u['uShowPh']
    fine = 0.45 + 0.55 * u['uDetail']
    col = np.zeros((len(x), 3))

    gq = math.floor(t * 2.7)
    gh = float(h21(np.array([gq]), np.array([11.0]))[0])
    gy = (float(h21(np.array([gq]), np.array([3.0]))[0]) * 2.0 - 1.0) * 170.0
    band = float(gh <= 0.10 + 0.22 * u['uStorm']) * (1.0 - sstep(4.0, 9.0, np.abs(y - gy)))
    x = x + band * (float(h21(np.array([gq]), np.array([5.0]))[0]) * 18.0 - 9.0)

    borderV = aa_line(np.abs(np.abs(x) - 73.2), 0.9, px) * (1.0 - sstep(186.5, 188.5, np.abs(y)))
    borderH = aa_line(np.abs(np.abs(y) - 186.8), 0.9, px) * (1.0 - sstep(72.0, 74.5, np.abs(x)))
    add(col, CYAN, (borderV + borderH) * 1.55)
    innerV = aa_line(np.abs(np.abs(x) - 70.6), 0.45, px) * (1.0 - sstep(183.5, 185.0, np.abs(y)))
    innerH = aa_line(np.abs(np.abs(y) - 184.2), 0.45, px) * (1.0 - sstep(69.5, 71.5, np.abs(x)))
    add(col, MAG, (innerV + innerH) * 0.85)

    hx = (x + 68.0) / 22.66667
    hcol = np.floor(hx)
    hu = fract(hx)
    hIn = step(0.0, hx) * step(hx, 5.9999) * step(150.0, y) * step(y, 178.0)
    hv = (y - 150.0) / 28.0
    hg = glyph_block(0.12 + 0.76 * hu, 0.12 + 0.76 * hv, hcol,
                     71.0 + math.floor(st * (0.7 + (1.9 - 0.7) * sh) + (13.0 if sh >= 0.001 else 0.0)),
                     np.clip(px / 3.44, 0.04, 0.45), np.clip(px / 3.04, 0.04, 0.45))
    hcol3 = WHITE * 0.65 + CYAN * 0.35
    add(col, hcol3, hg * hIn * 1.55 * (0.65 + 0.35 * fine))
    add(col, CYAN, aa_line(np.abs(y - 147.4), 0.9, px) * (1.0 - sstep(70.0, 72.0, np.abs(x))) * 1.6)
    ht = np.abs(fract((x + 68.0) / 5.666667 + 0.5) - 0.5) * 5.666667
    add(col, WHITE, aa_line(ht, 0.35, px) * step(180.2, y) * step(y, 183.4) * step(-68.0, x) * step(x, 68.0) * 0.9 * fine)

    yb = y - st * 11.0
    bx = (x + 68.0) / 27.2
    bcol = np.floor(bx)
    bu = fract(bx)
    by = (yb + 6000.0) / 24.0
    brow = np.floor(by)
    bv = fract(by)
    bodyIn = (sstep(-72.0, -69.0, y) * (1.0 - sstep(139.0, 142.0, y))
              * step(0.0, bx) * step(bx, 4.9999))
    gb = glyph_block(0.12 + 0.76 * bu, 0.12 + 0.76 * bv, bcol + 13.0, brow + 5.0,
                     np.clip(px / 4.13, 0.04, 0.45), np.clip(px / 2.60, 0.04, 0.45))
    ch = h21(bcol + 3.1, brow + 7.7)
    s55 = step(0.55, ch)[:, None]
    gcol = CYAN[None, :] * (1.0 - s55) + WHITE[None, :] * s55
    s88 = step(0.88, h21(bcol + 9.3, brow + 1.1))[:, None]
    gcol = gcol * (1.0 - s88) + MAG[None, :] * s88
    s94 = step(0.94, h21(bcol +5.7, brow + 4.4))[:, None]
    gcol = gcol * (1.0 - s94) + AMBER[None, :] * s94
    gbr = 0.55 + 0.65 * ch + 0.9 * step(0.93, ch)
    col += gcol * (gb * bodyIn * gbr * fine * (0.70 + 0.30 * np.sin(t * 1.6 + ch * 9.0)))[:, None]

    # progress ring
    pcx = x + 30.0
    pcy = y + 124.0
    pr = np.hypot(pcx, pcy)
    pang = np.arctan2(pcy, pcx)
    pa = fract((1.5707963 - pang) / 6.2831853)
    prog = fract(st * 0.043 + 0.08 + sp * 0.25)
    arcOn = 1.0 - sstep(prog - 0.008, prog + 0.008, pa)
    ringBand = step(27.0, pr) * step(pr, 35.0)
    add(col, CYAN, ringBand * (0.16 + 1.35 * arcOn))
    add(col, WHITE, ringBand * aa_line(np.abs(pa - prog) * 6.2831853 * pr, 2.2, px) * 0.9)
    add(col, CYAN, (aa_line(np.abs(pr - 27.0), 0.5, px) + aa_line(np.abs(pr - 35.0), 0.5, px)) * 1.15)
    pt = np.abs(fract(pa * 24.0 + 0.5) - 0.5) * (6.2831853 / 24.0) * pr
    add(col, WHITE, aa_line(pt, 0.35, px) * step(36.5, pr) * step(pr, 39.5) * 0.9 * fine)
    add(col, WHITE, np.exp(-pr * pr / 42.0) * 1.25)
    add(col, CYAN, aa_line(np.abs(pr - 12.0), 0.5, px) * 0.9)

    # signal bars
    bxf = (x - 8.0) / 5.5
    bi = np.floor(bxf)
    buu = fract(bxf)
    barsIn = step(0.0, bxf) * step(bxf, 10.9999) * step(-180.0, y) * step(y, -84.0)
    barW = sstep(0.14, 0.32, buu) * (1.0 - sstep(0.68, 0.86, buu))
    bh = 10.0 + 66.0 * np.power(np.abs(np.sin(st * 1.9 + bi * 0.83)), 1.5) * (0.45 + 0.55 * h21(bi, np.full_like(bi, math.floor(st * 2.5))))
    hgt = y + 178.0
    barTop = 1.0 - sstep(bh - np.maximum(1.2, px * 0.8), bh + px * 0.8, hgt)
    bar = barW * sstep(0.0, px, hgt) * barTop * barsIn
    sb = step(0.5, np.mod(bi, 2.0))[:, None]
    barCol = AMBER[None, :] * (1.0 - sb) + CYAN[None, :] * sb
    col += barCol * (bar * 1.35 * fine)[:, None]
    col += barCol * (barW * sstep(0.0, px, hgt) * step(hgt, 76.0) * barsIn * 0.05)[:, None]

    showY = fract(st * 0.17 + sp) * 420.0 - 210.0
    dsy = (y - showY) * 0.15
    showBand = np.exp(-dsy * dsy) * (1.0 - sstep(72.0, 75.0, np.abs(x)))
    add(col, CYAN, showBand * sh * 0.55)

    add(col, CYAN, aa_line(np.abs(y + 181.4), 0.6, px) * (1.0 - sstep(70.0, 72.0, np.abs(x))) * 1.0)

    nz = step(0.55, h21(np.floor(x * 0.8), np.floor(y * 1.1) + gq))
    mixed = col * 0.30 + WHITE[None, :] * (0.35 + 0.45 * nz)[:, None]
    col = col * (1.0 - band * 0.75)[:, None] + mixed * (band * 0.75)[:, None]

    fl = 0.86 + 0.14 * math.sin(t * 6.3) * math.sin(t * 1.7 + 0.4)
    fl *= 1.0 - 0.32 * float(h21(np.array([math.floor(t * 5.0)]), np.array([29.0]))[0] <= 0.055)
    fl *= 1.0 - 0.22 * u['uStorm']
    dt = dusk_tint(u['uDusk'], u['uNight'])
    tint = mix(np.ones(3), np.array([1.15, 0.80, 0.86]), dt)
    col *= tint[None, :]
    return col * (u['uLevel'] * fl * (1.0 + 0.6 * sh))


# ── 4. rune fragment ──────────────────────────────────────────────────────────────────────────
def rune_fs(lx, lz, px, u):
    r = np.hypot(lx, lz)
    a = np.arctan2(lz, lx)
    t = u['uTime']
    st = u['uShowT']; sh = u['uShow']; sp = u['uShowPh']
    fine = 0.45 + 0.55 * u['uDetail']
    col = np.zeros((len(r), 3))
    ar = a + st * 0.12
    ar2 = a - st * 0.19

    add(col, CYAN, (aa_line(np.abs(r - 90.6), 0.65, px) + aa_line(np.abs(r - 95.4), 0.65, px)) * 1.65)
    t1 = aa_line(np.abs(fract(ar * 19.098593 + 0.5) - 0.5) * 0.05235988 * r, 0.30, px)
    add(col, WHITE, t1 * sstep(90.6, 91.3, r) * (1.0 - sstep(94.7, 95.4, r)) * 0.95 * fine)
    t2 = aa_line(np.abs(fract(ar * 3.8197186 + 0.5) - 0.5) * 0.26179939 * r, 0.42, px)
    add(col, WHITE, t2 * sstep(84.0, 85.0, r) * (1.0 - sstep(89.6, 90.6, r)) * 1.35)

    add(col, MAG, (aa_line(np.abs(r - 72.4), 0.55, px) + aa_line(np.abs(r - 87.6), 0.55, px)) * 1.15)
    cf = (ar2 + 3.14159265) * 3.8197186
    ci = np.floor(cf)
    cu = fract(cf)
    rowf = (r - 74.0) / 6.0
    ri = np.floor(rowf)
    rv = fract(rowf)
    rowOk = step(0.0, rowf) * step(rowf, 1.9999)
    qx = cu * 3.0
    qy = rv * 3.0
    qix = np.floor(qx)
    qiy = np.floor(qy)
    qfx = fract(qx)
    qfy = fract(qy)
    show_on = 1.0 if sh >= 0.001 else 0.0
    gph = math.floor(st * (0.40 + (1.50 - 0.40) * sh) + show_on * (17.0 + math.floor(sp * 4.0) * 5.0))
    hb = h21(ci * 5.73 + qix + gph * 1.11, ri * 3.31 + qiy + 0.7)
    ignite = 0.5 + 0.5 * np.sin(ar2 * 3.0 + sp * 6.2831853 - st * 1.4)
    bit = step(0.46 - 0.30 * sh * (0.35 + 0.65 * ignite), hb)
    ax = np.clip(px / np.maximum(0.08727 * r, 1.0), 0.05, 0.45)
    ay = np.clip(px / 2.0, 0.05, 0.45)
    bm = sstep(0.0, ax, qfx) * (1.0 - sstep(1.0 - ax, 1.0, qfx)) * sstep(0.0, ay, qfy) * (1.0 - sstep(1.0 - ay, 1.0, qfy))
    cellMask = (sstep(0.08, 0.20, cu) * (1.0 - sstep(0.80, 0.92, cu))
                * sstep(0.06, 0.16, rv) * (1.0 - sstep(0.84, 0.94, rv)))
    rune = bit * bm * cellMask * rowOk
    s50 = step(0.5, h21(ci * 2.1 + 4.0, ri + 2.0))[:, None]
    rcol = MAG[None, :] * (1.0 - s50) + CYAN[None, :] * s50
    wmix = (0.35 * sh * (0.4 + 0.6 * ignite))[:, None]
    rcol = rcol * (1.0 - wmix) + WHITE[None, :] * wmix
    col += rcol * (rune * (0.55 + 0.45 * fine) * (0.85 + 0.30 * np.sin(t * 2.0 + ci * 0.5 + ri * 1.7)))[:, None]

    dsh = sstep(-0.25, 0.25, np.sin(ar * 36.0))
    add(col, MAG, aa_line(np.abs(r - 62.0), 0.7, px) * 1.35 * (0.30 + 0.70 * dsh))

    rot = st * 0.22
    rot2 = -st * 0.22 + 1.0471976
    hex = np.zeros_like(r)
    for off in (0.0, 2.0943951, 4.1887902):
        hex += aa_line(np.abs(lx * math.cos(rot + off) + lz * math.sin(rot + off) - 27.0), 0.75, px)
        hex += aa_line(np.abs(lx * math.cos(rot2 + off) + lz * math.sin(rot2 + off) - 27.0), 0.75, px)
    hex *= 1.0 - sstep(54.0, 57.0, r)
    hexc = AMBER * 0.6 + WHITE * 0.4
    add(col, hexc, hex * 1.15 * (1.0 + 0.5 * sh))

    add(col, CYAN, (aa_line(np.abs(r - 24.6), 0.65, px) * 1.45 + aa_line(np.abs(r - 29.6), 0.55, px) * 1.05))
    t3 = aa_line(np.abs(fract(ar * 7.6394373 + 0.5) - 0.5) * 0.1308997 * r, 0.38, px)
    add(col, WHITE, t3 * sstep(24.6, 25.4, r) * (1.0 - sstep(28.8, 29.6, r)) * 1.0 * fine)
    add(col, WHITE, np.exp(-r * r / 70.0) * (1.25 + 0.50 * sh))
    add(col, CYAN, np.exp(-r * r / 900.0) * (0.40 + 0.20 * sh))

    sp = aa_line(np.abs(fract(ar * 0.95492966 + 0.5) - 0.5) * 0.1308997 * r, 0.45, px)
    add(col, CYAN, sp * sstep(62.5, 64.5, r) * (1.0 - sstep(70.0, 72.0, r)) * 0.75)

    pulse = np.power(np.maximum(0.0, np.sin((r - st * 14.0) * 0.28)), 12.0)
    add(col, CYAN, pulse * 0.30 * (1.0 - sstep(90.0, 96.0, r)))
    pulse2 = np.power(np.maximum(0.0, np.sin((r - st * 24.0) * 0.24)), 16.0)
    add(col, WHITE, pulse2 * 0.40 * sh * (1.0 - sstep(90.0, 96.0, r)))

    glq = math.floor(t * 1.9)
    glitch = float(h21(np.array([glq]), np.array([53.0]))[0] <= 0.05 + 0.22 * u['uStorm'])
    glAng = (float(h21(np.array([glq]), np.array([7.0]))[0]) * 2.0 - 1.0) * 3.14159
    glBand = 1.0 - sstep(0.10, 0.18, np.abs(np.mod(a - glAng + 3.14159265, 6.2831853) - 3.14159265))
    drop = 1.0 - 0.5 * glitch * glBand
    fl = (0.87 + 0.13 * math.sin(t * 2.6) * math.sin(t * 0.49 + 1.1)) * (1.0 - 0.25 * u['uStorm'])
    dt = dusk_tint(u['uDusk'], u['uNight'])
    tint = mix(np.ones(3), np.array([1.15, 0.80, 0.86]), dt)
    col *= tint[None, :]
    return col * (u['uLevel'] * fl * drop * (1.0 + 0.6 * sh))[:, None]


# ── camera / scene ────────────────────────────────────────────────────────────────────────────
def camera_basis(pos, target):
    pos = np.array(pos, dtype=np.float64)
    target = np.array(target, dtype=np.float64)
    z = pos - target
    z /= np.linalg.norm(z)
    x = np.cross(np.array([0.0, 1.0, 0.0]), z)
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    return pos, x, y, z


def ray_dirs(xs, ys, x, y, z):
    """xs (columns, width), ys (rows, height) = already-normalised camera-plane coords -> (H, W)."""
    cx = xs
    cy = ys
    dx = cy[:, None] * y[0] + cx[None, :] * x[0] - z[0]
    dy = cy[:, None] * y[1] + cx[None, :] * x[1] - z[1]
    dz = cy[:, None] * y[2] + cx[None, :] * x[2] - z[2]
    inv = 1.0 / np.sqrt(dx * dx + dy * dy + dz * dz)
    return dx * inv, dy * inv, dz * inv


def project_point(P, pos, x, y, z):
    v = np.array(P, dtype=np.float64) - pos
    zc = v @ (-z)  # forward
    xc = v @ x
    yc = v @ y
    if zc <= 0.01:
        return None
    return W * 0.5 + xc / zc * FOCAL, H * 0.5 - yc / zc * FOCAL, zc


def make_backdrop(pos, x, y, z, rng, spire_for_halo=False):
    xs = (np.arange(W) + 0.5 - W * 0.5) / FOCAL
    ys = -(np.arange(H) + 0.5 - H * 0.5) / FOCAL
    dx, dy, dz = ray_dirs(xs, ys, x, y, z)

    # sky.js night gradient (dayF = 0, twilight = 0, duskF = 0)
    zen = np.array([0.001, 0.004, 0.013])
    hor = np.array([0.042, 0.076, 0.113])
    mid = np.array([0.009, 0.024, 0.054])
    yy = np.clip(dy, -1.0, 1.0)
    t1 = sstep(0.038, 0.34, yy)[..., None]
    t2 = sstep(0.185, 0.75, yy)[..., None]
    t3 = (1.0 - sstep(-0.16, 0.0, yy))[..., None]
    sky = hor[None, None, :] * (1 - t1) + mid[None, None, :] * t1
    sky = sky * (1 - t2) + zen[None, None, :] * t2
    sky = sky * (1 - t3) + (hor * 0.48)[None, None, :] * t3

    # azimuthal city-glow lobes near the horizon (stylised: amber / cyan / magenta)
    az = np.arctan2(dx, -dz)  # 0 = north (-Z), positive east (+X)
    for az0, col, w, amp in [(-0.5, (0.55, 0.30, 0.10), 0.22, 0.35), (0.3, (0.10, 0.45, 0.55), 0.25, 0.30),
                             (1.4, (0.50, 0.10, 0.40), 0.20, 0.28), (-2.2, (0.10, 0.35, 0.60), 0.25, 0.30),
                             (2.6, (0.55, 0.28, 0.08), 0.20, 0.26)]:
        da = np.mod(az - az0 + math.pi, 2 * math.pi) - math.pi
        lobe = np.exp(-(da * da) / (w * w)) * np.exp(-((yy - 0.02) / 0.085) ** 2)
        sky = sky + lobe[..., None] * np.array(col)[None, None, :] * amp

    # stars: deterministic RNG directions, splatted as 1px gaussian
    nstar = 900
    for _ in range(nstar):
        u1 = rng.random(); u2 = rng.random()
        el = math.asin(0.02 + 0.98 * u1)  # upper hemisphere-ish
        azi = u2 * 2 * math.pi
        sd = np.array([math.sin(azi) * math.cos(el), math.sin(el), -math.cos(azi) * math.cos(el)])
        sp = project_point(pos + sd * 3000.0, pos, x, y, z)
        if sp is None:
            continue
        sx, sy, _ = sp
        if 1 <= sx < W - 1 and 1 <= sy < H - 1:
            ix, iy = int(sx), int(sy)
            b = 0.03 + 0.25 * rng.random() ** 3
            tint = np.array([0.85, 0.92, 1.0]) if rng.random() > 0.25 else np.array([1.0, 0.82, 0.62])
            sky[iy, ix] += tint * b
            for ox, oy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                sky[iy + oy, ix + ox] += tint * b * 0.22

    # ground: below the horizon a flat dark plain with a faint horizon haze
    gmask = sstep(0.006, -0.01, yy)
    ground = np.array([0.010, 0.009, 0.014]) + np.array([0.012, 0.016, 0.026]) * np.exp(-np.abs(yy) * 18.0)[..., None]
    sky = sky * (1 - gmask[..., None]) + ground * gmask[..., None]

    # optional spire silhouette (context for halo views): tapered body + mast, painted dark
    if spire_for_halo:
        msk = Image.new('L', (W, H), 0)
        d = ImageDraw.Draw(msk)
        def pr(P):
            q = project_point(P, pos, x, y, z)
            return (q[0], q[1]) if q else None
        pts = []
        for sgn in (-1, 1):
            q = pr([-300 + sgn * 95.0, 0.0, -700.0])
            if q: pts.append(q)
        for sgn in (1, -1):
            q = pr([-300 + sgn * 18.0, 820.0, -700.0])
            if q: pts.append(q)
        if len(pts) == 4:
            d.polygon(pts, fill=255)
        for sgn in (-1, 1):
            a = pr([-300 + sgn * 2.6, 820.0, -700.0])
            b = pr([-300 + sgn * 1.8, 2200.0, -700.0])
            if a and b:
                d.line([a, b], fill=255, width=2)
        m = np.asarray(msk, dtype=np.float64) / 255.0
        sky = sky * (1 - m[..., None] * 0.92) + np.array([0.006, 0.006, 0.010]) * (m[..., None] * 0.92)
    return sky, (dx, dy, dz)


# ── ACES + bloom approximation (three's ACESFilmicToneMapping fit) ────────────────────────────
ACES_IN = np.array([[0.59719, 0.35458, 0.04823],
                    [0.07600, 0.90834, 0.01566],
                    [0.02840, 0.13383, 0.83777]])
ACES_OUT = np.array([[1.60475, -0.53108, -0.07367],
                     [-0.10208, 1.10813, -0.00605],
                     [-0.00327, -0.07276, 1.07602]])


def aces_tonemap(c):
    v = c @ ACES_IN.T * EXPOSURE
    a = v * (v + 0.0245786) - 0.000090537
    b = v * (0.983729 * v + 0.4329510) + 0.238081
    v = a / b
    v = np.clip(v @ ACES_OUT.T, 0.0, 1.0)
    return v


def srgb(c):
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(np.maximum(c, 0.0), 1.0 / 2.4) - 0.055)


def gauss_fft(arr, sigma):
    """Separable gaussian via FFT over axes (0,1) of an (H, W, C) array."""
    h, w = arr.shape[:2]
    ky = np.fft.fftfreq(h)[:, None, None]
    kx = np.fft.rfftfreq(w)[None, :, None]
    g = np.exp(-2.0 * (math.pi ** 2) * (sigma ** 2) * (kx ** 2 + ky ** 2))
    return np.fft.irfft2(np.fft.rfft2(arr, axes=(0, 1)) * g, s=(h, w), axes=(0, 1))


def finish(img_linear):
    """Linear HDR scene -> bloom approximation -> ACES -> sRGB uint8."""
    br = np.maximum(img_linear - BLOOM['threshold'], 0.0)
    if br.max() > 0:
        b1 = gauss_fft(br, 4.0)
        b2 = gauss_fft(br, 16.0)
        bloom = (b1 * 0.55 + b2 * 0.45) * BLOOM['strength']
    else:
        bloom = 0.0
    hdr = img_linear + bloom
    out = srgb(aces_tonemap(hdr.reshape(-1, 3))).reshape(H, W, 3)
    return np.clip(out * 255.0 + 0.5, 0, 255).astype(np.uint8)


# ── per-view render ───────────────────────────────────────────────────────────────────────────
def render_view(view):
    pos, x, y, z = camera_basis(view['pos'], view['target'])
    rng = np.random.default_rng(0x5C1A0)
    is_halo = view['holo'] == 'halo'
    bg, _ = make_backdrop(pos, x, y, z, rng, spire_for_halo=is_halo)
    img = bg.copy()
    u = view['uniforms']
    holo = view['holo']

    # projected bounding sphere -> sub-window
    if holo == 'halo':
        center, brad = np.array([-300.0, 1080.0, -700.0]), 292.0
    elif holo == 'sphere':
        center, brad = np.array([80.0, 560.0, -330.0]), 140.0
    elif holo == 'banner':
        center, brad = np.array([-520.0, 520.0, 330.0]), 215.0
    else:
        center, brad = np.array([170.0, 380.0, 520.0]), 108.0
    sp = project_point(center, pos, x, y, z)
    stats = {'id': view['id'], 'holo': holo, 'level': u['uLevel'], 'visible': view['visible'],
             'pixels': 0, 'maxLinear': 0.0, 'p99': 0.0, 'mean': 0.0, 'overThreshold': 0}
    if sp is None or u['uLevel'] <= 0.0 or not view['visible']:
        return finish(img), stats

    cx, cy, zc = sp
    rpx = brad / zc * FOCAL
    x0 = max(0, int(math.floor(cx - rpx))); x1 = min(W, int(math.ceil(cx + rpx)) + 1)
    y0 = max(0, int(math.floor(cy - rpx))); y1 = min(H, int(math.ceil(cy + rpx)) + 1)
    if x1 <= x0 or y1 <= y0:
        return finish(img), stats

    xs = (np.arange(x0, x1) + 0.5 - W * 0.5) / FOCAL
    ys = -(np.arange(y0, y1) + 0.5 - H * 0.5) / FOCAL
    dx, dy, dz = ray_dirs(xs, ys, x, y, z)  # shape (nh, nw)
    shape = dx.shape
    dxf, dyf, dzf = dx.reshape(-1), dy.reshape(-1), dz.reshape(-1)
    npx = dxf.size
    contrib = np.zeros((npx, 3))

    if holo in ('halo', 'rune'):
        plane_y = 1080.0 if holo == 'halo' else 380.0
        with np.errstate(divide='ignore', invalid='ignore'):
            t = (plane_y - pos[1]) / dyf
        hit = (t > 0) & np.isfinite(t)
        tt = np.where(hit, t, 1.0)
        hx = pos[0] + tt * dxf
        hz = pos[2] + tt * dzf
        hy = np.full(npx, plane_y)
        if holo == 'halo':
            lx = hx + 300.0
            lz = hz + 700.0
            rr = np.hypot(lx, lz)
            mask = hit & (rr >= 132.0) & (rr <= 280.0)
        else:
            lx = hx - 170.0
            lz = hz - 520.0
            rr = np.hypot(lx, lz)
            mask = hit & (rr <= 100.0)
        if mask.any():
            idx = np.nonzero(mask)[0]
            vw = np.stack([hx[idx], hy[idx], hz[idx]], 1)
            if holo == 'halo':
                c = halo_fs(lx[idx], lz[idx], vw, tt[idx], u)
            else:
                c = rune_fs(lx[idx], lz[idx], tt[idx] / max(u['uFocal'] * u['uPR'], 1.0), u)
            contrib[idx] = c
    elif holo == 'banner':
        ry = math.atan2(520.0, -330.0)
        n = np.array([math.sin(ry), 0.0, math.cos(ry)])
        tv = np.array([math.cos(ry), 0.0, -math.sin(ry)])
        Q = np.array([-520.0, 520.0, 330.0])
        denom = dxf * n[0] + dyf * n[1] + dzf * n[2]
        with np.errstate(divide='ignore', invalid='ignore'):
            t = ((Q - pos) @ n) / denom
        hit = (t > 0) & np.isfinite(t) & (np.abs(denom) > 1e-9)
        tt = np.where(hit, t, 1.0)
        Px = pos[0] + tt * dxf; Py = pos[1] + tt * dyf; Pz = pos[2] + tt * dzf
        lx = (Px - Q[0]) * tv[0] + (Pz - Q[2]) * tv[2]
        ly = Py - Q[1]
        mask = hit & (np.abs(lx) <= 75.0) & (np.abs(ly) <= 190.0)
        if mask.any():
            idx = np.nonzero(mask)[0]
            pxm = tt[idx] / max(u['uFocal'] * u['uPR'], 1.0)
            contrib[idx] = banner_fs(lx[idx], ly[idx], pxm, u)
    else:  # sphere — two layers (front face 1.0, back face 0.5), additive
        C = pos
        S = np.array([80.0, 560.0, -330.0])
        oc = C - S
        b = dxf * oc[0] + dyf * oc[1] + dzf * oc[2]
        c0 = oc @ oc - 130.0 * 130.0
        disc = b * b - c0
        inside = disc > 0.0
        if inside.any():
            idx = np.nonzero(inside)[0]
            sq = np.sqrt(disc[idx])
            t0 = -b[idx] - sq
            t1 = -b[idx] + sq
            for tl, face in ((t0, 1.0), (t1, 0.5)):
                ok = tl > 0.0
                if not ok.any():
                    continue
                ii = idx[ok]
                t_ = tl[ok]
                Px = C[0] + t_ * dxf[ii]; Py = C[1] + t_ * dyf[ii]; Pz = C[2] + t_ * dzf[ii]
                nx = (Px - S[0]) / 130.0; ny = (Py - S[1]) / 130.0; nz = (Pz - S[2]) / 130.0
                vw = np.stack([Px, Py, Pz], 1)
                contrib[ii] += sphere_fs(nx, ny, nz, vw, t_, face, pos, u)

    contrib = contrib.reshape(shape[0], shape[1], 3)
    img[y0:y1, x0:x1] += contrib
    tot = contrib.reshape(-1, 3)
    lum = tot.sum(1)
    nz_mask = lum > 1e-5
    stats['pixels'] = int(nz_mask.sum())
    if nz_mask.any():
        stats['maxLinear'] = float(lum.max())
        stats['p99'] = float(np.percentile(lum[nz_mask], 99))
        stats['mean'] = float(lum[nz_mask].mean())
        stats['overThreshold'] = int((lum > BLOOM['threshold']).sum())
    return finish(img), stats


def label(im, text, sub=None):
    d = ImageDraw.Draw(im)
    try:
        f = ImageFont.truetype(FONT_PATH, 22)
        fs = ImageFont.truetype(FONT_PATH, 14)
    except Exception:
        f = fs = ImageFont.load_default()
    tw = d.textlength(text, font=f)
    d.rectangle([12, 12, 12 + tw + 20, 50], fill=(4, 6, 12))
    d.text((22, 17), text, font=f, fill=(225, 240, 255))
    if sub:
        sw = d.textlength(sub, font=fs)
        d.rectangle([12, 54, 12 + sw + 20, 78], fill=(4, 6, 12))
        d.text((22, 58), sub, font=fs, fill=(160, 200, 230))
    return im


def main():
    views = {v['id']: v for v in STATE['views']}
    stats = []
    rendered = {}
    wanted = ['halo_night', 'sphere_night', 'banner_night', 'rune_night',
              'halo_show', 'sphere_show', 'banner_show', 'rune_show',
              'halo_mid', 'rune_mid', 'sphere_day']
    titles = {
        'halo_night': ('SKY HOLO 1/4  TONGTIAN HALO  Ø560 m @ (-300, 1080, -700)', 'v2 baseline uShow=0  level 1.00  —  CPU shader simulation, not a WebGL capture'),
        'sphere_night': ('SKY HOLO 2/4  SPHERE SCREEN  r=130 m @ (80, 560, -330)', 'v2 baseline uShow=0  level 1.00  —  CPU shader simulation, not a WebGL capture'),
        'banner_night': ('SKY HOLO 3/4  VERTICAL BANNER  150×380 m @ (-520, 520, 330)', 'v2 baseline uShow=0  level 1.00  —  CPU shader simulation, not a WebGL capture'),
        'rune_night': ('SKY HOLO 4/4  GATE RUNE CIRCLE  Ø200 m @ (170, 380, 520)', 'v2 baseline uShow=0  level 1.00  —  CPU shader simulation, not a WebGL capture'),
        'halo_show': ('HALO @ SHOW  setShow(1.0, phase 0.35)', 'brightness x1.6  spin/scan x2.8  glyph re-batch + wave ring  —  CPU simulation'),
        'sphere_show': ('SPHERE @ SHOW  setShow(1.0, phase 0.55)', 'brightness x1.6  orbit/dash x2.8  +2 show data arcs (cyan/white)  —  CPU simulation'),
        'banner_show': ('BANNER @ SHOW  setShow(1.0, phase 0.70)', 'brightness x1.6  scroll x2.8  header re-batch + scan band  —  CPU simulation'),
        'rune_show': ('RUNE @ SHOW  setShow(1.0, phase 0.85)', 'brightness x1.6  spin/pulse x2.8  rune ignition wave + 2nd pulse ring  —  CPU simulation'),
        'halo_mid': ('HALO @ SHOW 0.5  setShow(0.5, phase 0.20)', 'brightness x1.3  spin/scan x1.9  —  CPU simulation'),
        'rune_mid': ('RUNE @ SHOW 0.5  setShow(0.5, phase 0.20)', 'brightness x1.3  spin/pulse x1.9  runes partly ignited  —  CPU simulation'),
        'sphere_day': ('SPHERE @ DAY  level 0.00  (hidden, 0 draws)', 'nightF=duskF=0  —  CPU simulation'),
    }
    for vid in wanted:
        v = views[vid]
        im, st = render_view(v)
        pil = Image.fromarray(im)
        if vid in titles:
            label(pil, *titles[vid])
        path = os.path.join(OUT, f'holo_{vid}.png')
        pil.save(path)
        rendered[vid] = pil
        stats.append(st)
        print(f"{vid:14s} pixels={st['pixels']:6d} max={st['maxLinear']:.2f} p99={st['p99']:.2f} mean={st['mean']:.3f} >thr={st['overThreshold']}")

    # 2 x 2 night baseline contact sheet (R8 layout)
    sheet = Image.new('RGB', (W, H), (0, 0, 0))
    for k, vid in enumerate(['halo_night', 'sphere_night', 'banner_night', 'rune_night']):
        thumb = rendered[vid].resize((W // 2, H // 2), Image.LANCZOS)
        sheet.paste(thumb, ((k % 2) * (W // 2), (k // 2) * (H // 2)))
    sheet.save(os.path.join(OUT, 'sky_holo_sheet.png'))

    # 2 x 2 show-level-1 contact sheet
    sheet2 = Image.new('RGB', (W, H), (0, 0, 0))
    for k, vid in enumerate(['halo_show', 'sphere_show', 'banner_show', 'rune_show']):
        thumb = rendered[vid].resize((W // 2, H // 2), Image.LANCZOS)
        sheet2.paste(thumb, ((k % 2) * (W // 2), (k // 2) * (H // 2)))
    sheet2.save(os.path.join(OUT, 'sky_holo_v2_show_sheet.png'))

    # baseline (top) vs show 1.0 (bottom) comparison strip: 4 columns x 2 rows
    tw_, th_ = W // 4, (W // 4) * H // W
    fs = None
    try:
        fs = ImageFont.truetype(FONT_PATH, 13)
    except Exception:
        pass
    cmp_img = Image.new('RGB', (W, th_ * 2), (0, 0, 0))
    rows = [('baseline uShow=0', ['halo_night', 'sphere_night', 'banner_night', 'rune_night']),
            ('show 1.0 (phase .35/.55/.70/.85)', ['halo_show', 'sphere_show', 'banner_show', 'rune_show'])]
    for r, (rowcap, vids) in enumerate(rows):
        for k, vid in enumerate(vids):
            thumb = rendered[vid].resize((tw_, th_), Image.LANCZOS)
            dd = ImageDraw.Draw(thumb)
            if fs and k == 0:
                cw = dd.textlength(rowcap, font=fs)
                dd.rectangle([4, 4, 4 + cw + 10, 22], fill=(4, 6, 12))
                dd.text((9, 6), rowcap, font=fs, fill=(210, 235, 255))
            cmp_img.paste(thumb, (k * tw_, r * th_))
    cmp_img.save(os.path.join(OUT, 'sky_holo_v2_compare.png'))

    # level strip: baseline / show 0.5 / show 1.0 / day hidden
    strip = Image.new('RGB', (W, th_), (0, 0, 0))
    strip_caps = [('HALO baseline  uShow 0', 'halo_night'), ('HALO show 0.5  x1.3 / x1.9', 'halo_mid'),
                  ('HALO show 1.0  x1.6 / x2.8', 'halo_show'), ('SPHERE day  level 0.00 (hidden)', 'sphere_day')]
    for k, (cap, vid) in enumerate(strip_caps):
        thumb = rendered[vid].resize((tw_, th_), Image.LANCZOS)
        dd = ImageDraw.Draw(thumb)
        if fs:
            cw = dd.textlength(cap, font=fs)
            dd.rectangle([4, 4, 4 + cw + 10, 22], fill=(4, 6, 12))
            dd.text((9, 6), cap, font=fs, fill=(210, 235, 255))
        strip.paste(thumb, (k * tw_, 0))
    strip.save(os.path.join(OUT, 'sky_holo_v2_levels.png'))

    # deterministic digests
    def digest(vids):
        h = hashlib.sha256()
        for vid in vids:
            h.update(open(os.path.join(OUT, f'holo_{vid}.png'), 'rb').read())
        return h.hexdigest()
    d_base = digest(['halo_night', 'sphere_night', 'banner_night', 'rune_night'])
    d_show = digest(['halo_show', 'sphere_show', 'banner_show', 'rune_show'])
    json.dump({'sim_preview': 'sky_holo_v2',
               'note': 'CPU evaluation of GLSL v2 in float64; ACES+bloom approximated, not a WebGL capture',
               'digest_baseline_night': d_base, 'digest_show_night': d_show,
               'views': stats},
              open(os.path.join(ROOT, 'audits', 'sim_preview.json'), 'w'), indent=2)
    print('digest_baseline', d_base[:16], 'digest_show', d_show[:16], '->', os.path.join(OUT, 'sky_holo_v2_show_sheet.png'))


if __name__ == '__main__':
    main()
