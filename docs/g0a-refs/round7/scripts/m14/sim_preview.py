#!/usr/bin/env python3
"""sim_preview.py — schematic (CPU) simulation of neon_weather.js shaders.

Reads audits/attributes_hi.json (the exact deterministic GPU buffers that
neon_weather.js builds) and evaluates the same vertex/fragment math as the GLSL
on a pinhole camera, composited over a stylised night-city backdrop drawn only
for context. This is NOT a WebGL capture — it is a deterministic illustration
of what the rain / embers / floor-mist contribute at night, dusk and in a storm.

Usage: PYTHONHASHSEED=0 python3 scripts/sim_preview.py [--out ../previews]
"""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
A = np.array
OUT = os.path.join(HERE, '..', 'previews')
for i, a in enumerate(sys.argv):
    if a == '--out' and i + 1 < len(sys.argv):
        OUT = sys.argv[i + 1]
os.makedirs(OUT, exist_ok=True)

W, H = 1280, 720
FOV = math.radians(55.0)
FOCAL = (H * 0.5) / math.tan(FOV * 0.5)
CAM = A([-22.0, 6.0, -33.6])
TGT = A([-190.0, 46.0, -520.0])
FWD = TGT - CAM; FWD /= np.linalg.norm(FWD)
RIGHT = np.cross(FWD, A([0.0, 1.0, 0.0])); RIGHT /= np.linalg.norm(RIGHT)
UP = np.cross(RIGHT, FWD)

data = json.load(open(os.path.join(HERE, '..', 'audits', 'attributes_hi.json')))
RAIN, EMB, MIST = data['rain'], data['embers'], data['mist']

def fract(x): return x - np.floor(x)
def clamp01(x): return np.clip(x, 0.0, 1.0)
def sstep(a, b, x):
    t = clamp01((x - a) / (b - a)); return t * t * (3.0 - 2.0 * t)

def hash21(px, py):
    px = fract(px * 127.1); py = fract(py * 311.7)
    d = px * (px + 34.23) + py * (py + 34.23)
    px = px + d; py = py + d
    return fract(px * py)

def vnoise(x, y):
    ix = np.floor(x); iy = np.floor(y)
    fx = x - ix; fy = y - iy
    fx = fx * fx * (3.0 - 2.0 * fx); fy = fy * fy * (3.0 - 2.0 * fy)
    a = hash21(ix, iy); b = hash21(ix + 1.0, iy)
    c = hash21(ix, iy + 1.0); d = hash21(ix + 1.0, iy + 1.0)
    return (a * (1.0 - fx) + b * fx) * (1.0 - fy) + (c * (1.0 - fx) + d * fx) * fy

def project(p):
    """world point(s) -> (screen x, screen y, depth)"""
    v = p - CAM
    x = v @ RIGHT; y = v @ UP; z = v @ FWD
    return W * 0.5 + x / z * FOCAL, H * 0.5 - y / z * FOCAL, z

# ── context backdrop (not part of the module; only so the weather reads in situ) ──
def make_backdrop(state):
    rng = np.random.default_rng(20770414)
    img = np.zeros((H, W, 3), np.float32)
    ys = np.linspace(0, 1, H)[:, None, None]
    horizon = 0.5 + FOCAL * math.tan(math.asin(FWD[1])) / H  # pitch-shifted horizon
    # vertical sky gradient: deep indigo zenith -> violet -> horizon glow
    zen = A([0.006, 0.007, 0.028]); mid = A([0.030, 0.016, 0.070]); hor = A([0.110, 0.030, 0.115])
    t = np.clip(np.arange(H)[:, None] / (H * horizon), 0, 1).astype(np.float32)
    sky = zen[None, :] * (1 - t) ** 1.4 + mid[None, :] * (2.2 * t * (1 - t)) + hor[None, :] * t ** 3.2
    img[:] = sky[:, None, :] * (1.0 if state['nightF'] > 0.5 else 0.0 + 0.55) if False else sky[:, None, :]
    # horizon neon light domes (cyan / magenta / amber) — a hint of the city the weather falls over
    for az, col, wdt in [(-0.42, (0.10, 0.55, 0.66), 0.20), (0.05, (0.62, 0.10, 0.48), 0.24),
                         (0.38, (0.62, 0.30, 0.08), 0.16), (-0.15, (0.25, 0.12, 0.62), 0.18)]:
        # az is tangent of horizontal angle from forward; convert to screen column
        cxp = W * 0.5 + math.tan(az) * FOCAL
        xs = (np.arange(W) - cxp) / (wdt * W * 0.5)
        dome = np.exp(-xs * xs * 2.4)[None, :, None] * np.exp(-((np.arange(H)[:, None] - horizon * H) / (H * 0.085)) ** 2)[:, :, None]
        img += dome * A(col) * 0.55
    # stars
    n = 520
    sx = rng.integers(0, W, n); sy = rng.integers(0, int(H * horizon * 0.92), n)
    mag = rng.power(0.35, n) * 0.5 + 0.05
    tint = A([[0.8, 0.9, 1.0], [1.0, 0.85, 0.9], [0.7, 0.95, 1.0]])[rng.integers(0, 3, n)]
    for i in range(n):
        img[sy[i], sx[i]] += tint[i] * mag[i] * 0.8
    # horizon ground
    gy0 = int(horizon * H)
    gt = np.linspace(0, 1, H - gy0)[:, None, None]
    ground = A([0.020, 0.012, 0.030]) * (1 - gt) + A([0.004, 0.003, 0.009]) * gt
    img[gy0:] = ground
    # stylised skyline ring (r=820 m towers) + spire silhouette with neon strips
    pil = Image.fromarray((np.clip(img, 1, None) ** (1 / 2.2) * 255).astype(np.uint8), 'RGB')
    px = pil.load()
    def box(az0, az1, h_m, base_col, win_col):
        # silhouette rectangle on the ring at r=820 from camera: az given as tan(offset from forward)
        x0 = W * 0.5 + math.tan(az0) * FOCAL; x1 = W * 0.5 + math.tan(az1) * FOCAL
        el_top = math.atan2(h_m, 820.0)
        ytop = H * 0.5 - (FWD[1] + math.tan(el_top - 0)) * 0 + 0
        ytop = H * 0.5 - FOCAL * math.tan(el_top - math.asin(FWD[1]) * 0.0) * 1.0
        # horizon-based: screen y of a point at elevation el (relative to camera pitch)
        yh = H * 0.5 + FOCAL * (FWD[1] / FWD[0] if False else 0)
        y_h = horizon * H
        y_t = y_h - FOCAL * (h_m / 820.0) * 0.92
        xi0, xi1 = int(round(x0)), int(round(x1))
        yi0, yi1 = int(round(max(4, y_t))), int(round(y_h))
        if xi1 <= xi0 or yi1 <= yi0: return
        for yy in range(yi0, yi1):
            for xx in range(max(0, xi0), min(W, xi1)):
                f = 1.0 - 0.35 * (yy - yi0) / max(1, yi1 - yi0)
                px[xx, yy] = (int(255 * min(1, (base_col[0] * f) ** (1 / 2.2))), int(255 * min(1, (base_col[1] * f) ** (1 / 2.2))), int(255 * min(1, (base_col[2] * f) ** (1 / 2.2))))
        # window / neon strips
        cols = max(1, (xi1 - xi0) // 7)
        for k in range(cols):
            xx = xi0 + int((k + 0.5) * (xi1 - xi0) / cols)
            if 0 <= xx < W and rng.random() < 0.75:
                c = win_col if rng.random() < 0.7 else ((1.0, 0.45, 0.08) if rng.random() < 0.5 else (0.85, 0.92, 1.0))
                for yy in range(yi0 + 4, yi1 - 3, 5):
                    if rng.random() < 0.55 and yy < H:
                        px[xx, yy] = (int(255 * min(1, c[0] ** (1 / 2.2))), int(255 * min(1, c[1] ** (1 / 2.2))), int(255 * min(1, c[2] ** (1 / 2.2))))
    sky_rng = np.random.default_rng(77)
    for k in range(38):
        az = -0.52 + k * 0.030 + sky_rng.uniform(-0.008, 0.008)
        wd = sky_rng.uniform(0.010, 0.022)
        hm = sky_rng.uniform(95, 330) if k % 9 else sky_rng.uniform(330, 420)
        wc = [(0.05, 0.85, 1.0), (1.0, 0.15, 0.6), (1.0, 0.45, 0.08), (0.85, 0.92, 1.0)][k % 4]
        box(az, az + wd, hm, (0.012, 0.013, 0.022), wc)
    # the orbital spire (mega_spire at -300, -700): thin tapering silhouette + neon spine + crown beacon
    sx_ws = A([-300.0, 0.0, -700.0])
    sx0, sy0, sz0 = project(sx_ws)
    _, sy_top, _ = project(A([-300.0, 900.0, -700.0]))
    if sz0 > 50:
        wpx = max(8, int(56.0 / sz0 * FOCAL))
        y_top = int(max(0, sy_top)); y_bot = int(min(H, sy0))
        for yy in range(y_top, y_bot):
            f = (yy - y_top) / max(1, y_bot - y_top)
            half = int(wpx * (0.30 + 0.70 * f))
            for xx in range(max(0, int(sx0) - half), min(W, int(sx0) + half + 1)):
                px[xx, yy] = (int(255 * 0.012 ** (1 / 2.2)), int(255 * 0.014 ** (1 / 2.2)), int(255 * 0.026 ** (1 / 2.2)))
        for yy in range(y_top, y_bot, 3):  # alternating cyan/magenta light bands
            c = (0.06, 0.92, 1.0) if (yy // 3) % 2 else (1.0, 0.10, 0.62)
            xx = int(sx0 + wpx * 0.18)
            for dx in (-1, 0, 1):
                if 0 <= xx + dx < W and 0 <= yy < H:
                    px[xx + dx, yy] = (int(255 * c[0] ** (1 / 2.2)), int(255 * c[1] ** (1 / 2.2)), int(255 * c[2] ** (1 / 2.2)))
        # crown ring + red beacon
        cy = project(A([-300.0, 820.0, -700.0]))[1]
        for ang in np.linspace(0, math.pi * 2, 60):
            xx = int(sx0 + math.cos(ang) * wpx * 2.4); yy = int(cy + math.sin(ang) * wpx * 0.6)
            if 0 <= xx < W and 0 <= yy < H: px[xx, yy] = (255, 200, 235)
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                xx = int(sx0) + dx; yy = int(max(2, sy_top)) + dy
                if 0 <= xx < W and 0 <= yy < H: px[xx, yy] = (255, 60, 40)
    # ringed gas giant (upper-left, ~22 deg up)
    pdir = A([-0.60, 0.28, -0.75]); pdir /= np.linalg.norm(pdir)
    pxc = float(pdir @ RIGHT); pyc = float(pdir @ UP); pzc = float(pdir @ FWD)
    if pzc > 0.2:
        cx = W * 0.5 + pxc / pzc * FOCAL; cy = H * 0.5 - pyc / pzc * FOCAL
        R = FOCAL * math.tan(math.radians(4.3))
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        dx = (xx - cx) / R; dy = (yy - cy) / R
        rr = np.sqrt(dx * dx + dy * dy)
        disc = rr < 1.0
        bands = 0.55 + 0.25 * np.sin(dx * 2.2 + np.sin(dx * 5.0) * 0.6) + 0.15 * np.sin(dx * 7.0 + 1.3)
        limb = np.sqrt(np.clip(1.0 - rr * rr, 0, 1))
        light = np.clip(0.35 + 0.65 * (-dx * 0.6 - dy * 0.35 + 0.45), 0, 1)
        pc = A([0.30, 0.34, 0.52])[None, None, :] * (bands * light * (0.35 + 0.65 * limb))[..., None]
        # ring: rotated ellipse, with a gap
        ang = math.radians(-18.0)
        rx = dx * math.cos(ang) - dy * math.sin(ang); ry = dx * math.sin(ang) + dy * math.cos(ang)
        re = np.sqrt((rx / 2.15) ** 2 + (ry / 0.52) ** 2)
        ring = np.exp(-((re - 1.0) / 0.11) ** 2) * (1.0 - 0.8 * np.exp(-((re - 0.78) / 0.035) ** 2))
        ring_a = 0.42 * ring
        front = ry > 0
        img2 = img
        img2 = np.where((disc & (rr > 0.97))[..., None], img2 * (1 - 0.35), img2)  # dark rim
        img2 = img2 * (1 - (disc * 0.92)[..., None]) + pc * (disc * 0.92)[..., None]
        img2 = img2 * (1 - (ring_a * (~front & (re < 1.25)))[..., None] * 0.7) + A([0.55, 0.48, 0.40]) * (ring_a * (~front & (re < 1.25)))[..., None]
        img2 = img2 * (1 - (ring_a * (front & (rr > 0.92)))[..., None]) + A([0.68, 0.58, 0.47]) * (ring_a * (front & (rr > 0.92)))[..., None]
        img = img2
    return np.clip(img, 0, None)

# ── weather simulation ──────────────────────────────────────────────────────
def levels(state):
    n, d, s, dy = state['nightF'], state['duskF'], state['stormF'], state['dayF']
    rain = max(n, d * 0.8) * (1 - 0.6 * s)
    ember = float(clamp01(n + d * 0.42 + dy * 0.035 + s * 0.16 * (1 - n)))
    mist = float(clamp01(n + d * 0.55 + s * 0.28)) * (1 - float(sstep(14, 42, CAM[1])))
    return rain, ember, mist

def stamp(buf, x, y, rad, col):
    x0 = max(0, int(math.floor(x - rad * 2.6))); x1 = min(W, int(math.ceil(x + rad * 2.6)) + 1)
    y0 = max(0, int(math.floor(y - rad * 2.6))); y1 = min(H, int(math.ceil(y + rad * 2.6)) + 1)
    if x1 <= x0 or y1 <= y0: return
    yy = np.arange(y0, y1)[:, None] + 0.5; xx = np.arange(x0, x1)[None, :] + 0.5
    w = np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2.0 * rad * rad + 1e-6))
    buf[y0:y1, x0:x1] += w[..., None] * col

def sim_rain(buf, state, t):
    lvl, _, _ = levels(state)
    if lvl <= 0.001: return 0
    R, Hh = RAIN['radius'], RAIN['height']
    base = A(RAIN['base']); vel = A(RAIN['vel']).reshape(-1, 3); par = A(RAIN['par']).reshape(-1, 4)
    n = RAIN['count']
    storm = state['stormF']; sw = A([state['stormWindX'], state['stormWindZ']], np.float32)
    wl = float(np.linalg.norm(sw)); sw = sw / wl if wl > 1e-4 else A([0.82, 0.57])
    bias = 1.8 * storm * sw
    v = vel[:n].copy(); v[:, 0] += bias[0]; v[:, 2] += bias[1]
    px = base[:n, 0] + v[:, 0] * t; pz = base[:n, 2] + v[:, 2] * t
    dx = np.mod(px - CAM[0] + R, 2 * R) - R; dz = np.mod(pz - CAM[2] + R, 2 * R) - R
    r2 = dx * dx + dz * dz; rad = np.sqrt(r2)
    edge = 1.0 - sstep(R * 0.76, R * 0.99, rad)
    yy = np.mod(base[:n, 1] + v[:, 1] * t, Hh)
    yFade = sstep(0.0, 4.0, yy) * (1.0 - sstep(Hh - 9.0, Hh, yy))
    keep = (r2 < R * R) & (edge > 0.001) & (yFade > 0.001)
    head = A(RAIN['colHead']); tail = A(RAIN['colTail']); warm = A(RAIN['colWarm'])
    night, dusk, day = state['nightF'], state['duskF'], state['dayF']
    drawn = 0
    for i in np.nonzero(keep)[0]:
        wp = A([CAM[0] + dx[i], CAM[1] + yy[i] - Hh * 0.12, CAM[2] + dz[i]])
        rel = wp - CAM
        mv = A([rel @ RIGHT, rel @ UP, rel @ FWD])
        dist = mv[2]
        if dist < 0.7: continue
        nearF = float(sstep(0.7, 2.4, dist)); farF = 1.0 - float(sstep(R * 0.80, R * 0.99, dist))
        vFade = float(edge[i] * yFade[i] * nearF * farF * lvl)
        if vFade <= 0.001: continue
        vdir = A([v[i] @ RIGHT, v[i] @ UP, v[i] @ FWD]); vdir /= np.linalg.norm(vdir)
        toCam = -mv / np.linalg.norm(mv)
        side = np.cross(vdir, toCam); sl = np.linalg.norm(side)
        if sl < 1e-4: continue
        side /= sl
        ln = par[i, 0]; wdt = max(par[i, 1], dist * 1.15 / FOCAL)
        bright = par[i, 2] * (0.8 + 0.2 * par[i, 3])
        ptail = mv + vdir * (-0.5 * ln); phead = mv + vdir * (0.5 * ln)
        if ptail[2] < 0.3 or phead[2] < 0.3: continue
        x0 = W * 0.5 + ptail[0] / ptail[2] * FOCAL; y0 = H * 0.5 - ptail[1] / ptail[2] * FOCAL
        x1 = W * 0.5 + phead[0] / phead[2] * FOCAL; y1 = H * 0.5 - phead[1] / phead[2] * FOCAL
        if max(x0, x1) < -30 or min(x0, x1) > W + 30 or max(y0, y1) < -30 or min(y0, y1) > H + 30: continue
        lpx = math.hypot(x1 - x0, y1 - y0)
        ns = int(min(26, max(3, lpx / 1.3)))
        step = lpx / ns
        for k in range(ns):
            u = (k + 0.5) / ns
            x = x0 + (x1 - x0) * u; y = y0 + (y1 - y0) * u
            core = 1.0
            ends = float(sstep(0.0, 0.14, u) * (1.0 - sstep(0.84, 1.0, u)))
            taper = 0.14 + 0.86 * u
            col = tail + (head - tail) * float(sstep(0.0, 0.8, u))
            col = col + (col * A([0.86, 0.97, 1.12]) - col) * night
            col = col + (A([1.0, 0.56, 0.42]) - col) * (dusk * 0.22)
            col = col + (warm - col) * (storm * 0.55)
            a = vFade * bright * core * ends * taper * (0.62 - 0.16 * storm) * (1.0 - 0.20 * day)
            stamp(buf, x, y, 0.72, col * (a * max(0.55, step) * 0.85))
        drawn += 1
    return drawn

def sim_embers(buf, state, t):
    _, lvl, _ = levels(state)
    if lvl <= 0.0005: return 0
    R, Hh = EMB['radius'], EMB['height']
    pos = A(EMB['pos']).reshape(-1, 3); colr = A(EMB['col']).reshape(-1, 3); par = A(EMB['par']).reshape(-1, 4)
    n = EMB['count']
    ph = par[:n, 1] * 6.2831853
    cx = np.sin(t * 0.41 + ph) * 2.1 + np.sin(t * 0.93 + ph * 2.3) * 0.85
    cz = np.cos(t * 0.37 + ph * 1.7) * 2.1 + np.cos(t * 0.81 + ph * 3.1) * 0.85
    dx = np.mod(pos[:n, 0] + cx - CAM[0] + R, 2 * R) - R
    dz = np.mod(pos[:n, 2] + cz - CAM[2] + R, 2 * R) - R
    rr = np.sqrt(dx * dx + dz * dz)
    edge = 1.0 - sstep(R * 0.68, R * 0.97, rr)
    yy = np.mod(pos[:n, 1] + par[:n, 2] * t, Hh)
    yFade = sstep(0.0, 3.0, yy) * (1.0 - sstep(Hh - 4.0, Hh, yy))
    night, dusk, day, storm = state['nightF'], state['duskF'], state['dayF'], state['stormF']
    drawn = 0
    for i in range(n):
        wp = A([CAM[0] + dx[i], CAM[1] + yy[i] - 9.0, CAM[2] + dz[i]])
        rel = wp - CAM
        vx = rel @ RIGHT; vy = rel @ UP; vz = rel @ FWD
        if vz < 0.3: continue
        dist = max(vz, 0.25)
        pxsz = min(48.0, max(1.0, par[i, 0] * (FOCAL / dist)))
        tw = 0.55 + 0.45 * math.sin(t * par[i, 3] + ph[i] * 5.0)
        nearF = float(sstep(1.2, 4.0, dist)); farF = 1.0 - float(sstep(R * 0.68, R * 0.97, dist))
        vAlpha = float(edge[i] * yFade[i] * nearF * farF * tw * lvl)
        if vAlpha <= 0.0008: continue
        c = colr[i].copy()
        c = c + (A([1.0, 0.30, 0.08]) - c) * (dusk * 0.35)
        c = c + (A([0.62, 0.60, 0.58]) - c) * (day * 0.75)
        c = c + (c * A([1.05, 0.86, 0.72]) - c) * (storm * 0.5)
        c = c * (0.78 + 0.22 * night)
        sx = W * 0.5 + vx / vz * FOCAL; sy = H * 0.5 - vy / vz * FOCAL
        radpx = max(0.6, pxsz * 0.5)
        x0 = max(0, int(sx - radpx - 1)); x1 = min(W, int(sx + radpx + 2))
        y0 = max(0, int(sy - radpx - 1)); y1 = min(H, int(sy + radpx + 2))
        if x1 <= x0 or y1 <= y0: continue
        yw = np.arange(y0, y1)[:, None] + 0.5; xw = np.arange(x0, x1)[None, :] + 0.5
        dd = np.sqrt((xw - sx) ** 2 + (yw - sy) ** 2) / radpx
        inside = dd <= 1.0
        halo = np.clip(1.0 - dd, 0, 1) ** 2
        core = 1.0 - sstep(0.0, 0.42, dd)
        a = (halo * 0.62 + core * 0.5) * vAlpha * inside
        buf[y0:y1, x0:x1] += a[..., None] * c
        drawn += 1
    return drawn

def sim_mist(buf, state, t):
    _, _, lvl = levels(state)
    if lvl <= 0.001: return 0
    xs = (np.arange(W, dtype=np.float32) + 0.5 - W * 0.5) / FOCAL
    ys = -(np.arange(H, dtype=np.float32) + 0.5 - H * 0.5) / FOCAL
    dxw = xs[None, :] * RIGHT[0] + ys[:, None] * UP[0] + FWD[0]
    dyw = xs[None, :] * RIGHT[1] + ys[:, None] * UP[1] + FWD[1]
    dzw = xs[None, :] * RIGHT[2] + ys[:, None] * UP[2] + FWD[2]
    down = dyw < -0.02
    Acol = A(MIST['colA']); Bcol = A(MIST['colB']); Wcol = A(MIST['colWarm'])
    tints = [0.16, 0.80, 0.46]; phases = [0.13, 0.57, 0.91]
    night, dusk, day, storm = state['nightF'], state['duskF'], state['dayF'], state['stormF']
    for si, yp in enumerate(MIST['heights']):
        s = (yp - CAM[1]) / dyw
        wx = CAM[0] + s * dxw; wz = CAM[2] + s * dzw
        lx = s * dxw; lz = s * dzw
        rr = np.sqrt(lx * lx + lz * lz)
        mask = down & (s > 0.5) & (rr < 80.0)
        if not mask.any(): continue
        rx = rr[mask]; wxm = wx[mask]; wzm = wz[mask]
        edge = 1.0 - sstep(46.0, 80.0, rx)
        ph = phases[si]
        qx = wxm * 0.031 + ph * 17.0; qz = wzm * 0.031 + ph * 17.0
        tt = t * 0.055
        n1 = vnoise(qx + tt, qz + tt * 0.63)
        n2 = vnoise(qx * 2.17 - tt * 1.3 + 11.3, qz * 2.17 - tt * 0.8 + 11.3)
        nn = n1 * 0.62 + n2 * 0.38
        wisp = sstep(0.40, 0.78, nn)
        breathe = 0.55 + 0.45 * math.sin(t * 0.23 + ph * 6.2831853)
        a = edge * wisp * breathe
        col = Acol + (Bcol - Acol) * float(sstep(0.15, 0.85, tints[si]))
        col = col + (col * A([0.82, 0.94, 1.12]) - col) * night
        col = col + (A([0.86, 0.36, 0.44]) - col) * (dusk * 0.32)
        col = col + (col * A([0.72, 0.70, 0.68]) - col) * day
        col = col + (Wcol - col) * (storm * 0.6)
        sub = np.zeros_like(buf)
        tmp = (col[None, :] * (a * lvl * 0.30)[:, None]).astype(np.float32)
        sub[mask] = tmp
        buf += sub
    return 3

def blur(arr, radius):
    im = Image.fromarray(np.clip(arr * 48.0, 0, 255).astype(np.uint8), 'RGB')
    return np.asarray(im.filter(ImageFilter.GaussianBlur(radius=radius)), dtype=np.float32) / 48.0

def render(name, state, t):
    bg = make_backdrop(state)
    wbuf = np.zeros((H, W, 3), np.float32)
    rbuf = np.zeros_like(wbuf); ebuf = np.zeros_like(wbuf); mbuf = np.zeros_like(wbuf)
    nr = sim_rain(rbuf, state, t)
    ne = sim_embers(ebuf, state, t)
    nm = sim_mist(mbuf, state, t)
    wbuf = rbuf + ebuf + mbuf
    def lum(a): return a @ A([0.2126, 0.7152, 0.0722])
    for tag, b in (('rain', rbuf), ('embers', ebuf), ('mist', mbuf), ('all', wbuf)):
        l = lum(b)
        print(f"    {tag:6s} mean={l.mean():.5f} p99={np.percentile(l,99):.4f} max={l.max():.3f} px>0.02: {(l>0.02).mean()*100:.2f}% px>0.08: {(l>0.08).mean()*100:.2f}%")
    glow = blur(wbuf, 5) * 0.42 + blur(wbuf, 16) * 0.22
    hdr = bg + wbuf + glow
    out = 1.0 - np.exp(-hdr * 1.25)
    out = np.clip(out, 0, 1) ** (1 / 2.2)
    path = os.path.join(OUT, name)
    Image.fromarray((out * 255).astype(np.uint8), 'RGB').save(path)
    print(f"{name}: rain streaks={nr} embers={ne} mist sheets={nm} -> {path}")

STATES = {
    'neon_weather_night_sim.png': (dict(nightF=1, duskF=0, stormF=0, dayF=0, stormWindX=1, stormWindZ=0), 13.7),
    'neon_weather_dusk_sim.png': (dict(nightF=0, duskF=1, stormF=0, dayF=0, stormWindX=1, stormWindZ=0), 13.7),
    'neon_weather_storm_sim.png': (dict(nightF=1, duskF=0, stormF=1, dayF=0, stormWindX=1, stormWindZ=0), 13.7),
}
for name, (st, t) in STATES.items():
    render(name, st, t)
