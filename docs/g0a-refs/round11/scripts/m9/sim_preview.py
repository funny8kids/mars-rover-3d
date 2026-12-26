#!/usr/bin/env python3
"""CPU port of wet_ground.js v3's fragment shader (+ R10 v2 reference) for offline calibration.

Renders the additive wet-ground layer over a flat dark night terrain from
photo-camera poses (fov 55 deg, 16:9), following WET_FRAG (v3) line by line:
R9/R10 base terms, plus the R11 additions — ringGain (rings + wobble only),
showRefl (show pulse/tint gain), and the firework burst reflection (puddle
flood + burst column + world-cell glitter).  Reports layer / scene statistics:
  * v2 vs v3 parity at the R10 defaults (must be bit-identical),
  * R10 main tune (wetness .40 / refl 1.25 / ripple .40) vs R11 lever sweeps,
  * show frames A/B/C with/without burst + fireworkGain / showRefl sweeps.
Calibration aid only (strength, tint, brightness budget, clip risk) — NOT a
WebGL capture: the real render is taken by m13/m14/m16.

Deterministic: fixed poses, fixed uTime, no random state.
Outputs: previews/sim_v3_*.png, audits/shader_sim_stats.json
"""
import json
import math
import os
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PREV = os.path.join(ROOT, "previews")
AUD = os.path.join(ROOT, "audits")
os.makedirs(PREV, exist_ok=True)
os.makedirs(AUD, exist_ok=True)

LIGHTS = [
    ("spire",     -300.0, -700.0, (0.08, 0.78, 1.00), 1.12, 0.015),
    ("arco_a1",    720.0, -320.0, (0.06, 0.66, 1.00), 0.60, 0.018),
    ("holotower",  321.0,  459.0, (1.00, 0.12, 0.58), 0.80, 0.016),
    ("stadium",   -537.0, -310.0, (1.00, 0.12, 0.58), 0.68, 0.017),
    ("gate",       170.0,  520.0, (1.00, 0.50, 0.09), 0.86, 0.016),
    ("banner",    -520.0,  330.0, (1.00, 0.44, 0.08), 0.62, 0.017),
    ("pyramid",   -111.0,  630.0, (0.88, 0.93, 1.00), 0.72, 0.017),
    ("dome",       253.0, -780.0, (0.64, 0.84, 1.00), 0.64, 0.019),
]
SKYCOL = np.array([0.060, 0.120, 0.300])
DUSKCOL = np.array([0.320, 0.095, 0.130])
LIGHT_A = np.array([[l[1], l[2], l[4], l[5]] for l in LIGHTS], dtype=np.float64)
LIGHT_C = np.array([l[3] for l in LIGHTS], dtype=np.float64)
SHOW_TINTS = [(0.18, 0.80, 1.00), (1.00, 0.22, 0.68), (1.00, 0.88, 0.72)]

TUNE_DEFAULT = dict(wetness=1.0, refl=1.0, ripple=1.0, spread=1.0, segment=1.0, glint=1.0, showGain=1.0,
                    ringGain=1.0, showRefl=1.0, fireworkGain=1.0, autoBurst=0.0, preGlow=0.0)
TUNE_R9MAIN = dict(wetness=0.40, refl=1.25, ripple=0.30, spread=1.0, segment=1.0, glint=1.0, showGain=1.0)
TUNE_R10MAIN = dict(wetness=0.40, refl=1.25, ripple=0.40, spread=1.0, segment=1.0, glint=1.0, showGain=1.0,
                    ringGain=1.0, showRefl=1.0, fireworkGain=1.0, autoBurst=0.0, preGlow=0.0)
TUNE_R11 = dict(wetness=0.40, refl=1.25, ripple=0.40, spread=1.0, segment=1.0, glint=1.0, showGain=1.0,
                ringGain=0.55, showRefl=1.0, fireworkGain=1.0, autoBurst=0.0, preGlow=0.0)


def fract(x):
    return x - np.floor(x)


def hash12(px, py):
    p3x = fract(px * 0.1031)
    p3y = fract(py * 0.1031)
    p3z = fract(px * 0.1031)
    d = (p3x * (p3y + 33.33) + p3y * (p3z + 33.33) + p3z * (p3x + 33.33))
    p3x = p3x + d
    p3y = p3y + d
    p3z = p3z + d
    return fract((p3x + p3y) * p3z)


def vnoise(px, py):
    ix = np.floor(px)
    iy = np.floor(py)
    fx = px - ix
    fy = py - iy
    ux = fx * fx * (3.0 - 2.0 * fx)
    uy = fy * fy * (3.0 - 2.0 * fy)
    a = hash12(ix, iy)
    b = hash12(ix + 1.0, iy)
    c = hash12(ix, iy + 1.0)
    d = hash12(ix + 1.0, iy + 1.0)
    return (a + (b - a) * ux) * (1.0 - uy) + (c + (d - c) * ux) * uy


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def ripple_layer_r9(px, py, t, cell, rmin, rmax, cycle, seed):
    qx = px / cell
    qy = py / cell
    idx = np.floor(qx)
    idy = np.floor(qy)
    fx = qx - idx - 0.5
    fy = qy - idy - 0.5
    h = hash12(idx + seed, idy + seed * 1.73 + 4.1)
    cx = (fract(h * 13.37) - 0.5) * 0.14
    cy = (fract(h * 7.91) - 0.5) * 0.14
    d = np.sqrt((fx - cx) ** 2 + (fy - cy) ** 2) * cell
    ph = fract(t / cycle + h)
    rad = rmin + (rmax - rmin) * ph
    wid = 0.055 + (0.022 - 0.055) * ph
    ad = np.abs(d - rad)
    ring = 1.0 - smoothstep(0.0, wid, ad)
    ring = ring * (1.0 - ph) * (1.0 - ph)
    ring = ring * smoothstep(0.0, 0.04, ph)
    glint = np.exp(-d * d * 420.0) * (1.0 - smoothstep(0.0, 0.09, ph))
    return ring + glint * 0.55


def ripple_layer_v2(px, py, t, cell, rmin, rmax, cycle, seed):
    qx = px / cell
    qy = py / cell
    idx = np.floor(qx)
    idy = np.floor(qy)
    fx = qx - idx - 0.5
    fy = qy - idy - 0.5
    h = hash12(idx + seed, idy + seed * 1.73 + 4.1)
    cx = (fract(h * 13.37) - 0.5) * 0.14
    cy = (fract(h * 7.91) - 0.5) * 0.14
    d = np.sqrt((fx - cx) ** 2 + (fy - cy) ** 2) * cell
    ph = fract(t / cycle + h)
    rad = rmin + (rmax - rmin) * ph
    wid = 0.050 + (0.020 - 0.050) * ph
    ring = 1.0 - smoothstep(0.0, wid, np.abs(d - rad))
    ring = ring * (1.0 - ph) * (1.0 - ph)
    ring = ring * smoothstep(0.0, 0.04, ph)
    rad2 = rad * 0.58
    ring2 = 1.0 - smoothstep(0.0, wid * 0.72, np.abs(d - rad2))
    q1 = 1.0 - ph
    ring2 = ring2 * q1 * q1 * q1
    ring2 = ring2 * smoothstep(0.05, 0.12, ph)
    glint = np.exp(-d * d * 330.0) * (1.0 - smoothstep(0.0, 0.095, ph))
    return ring + 0.42 * ring2 + glint * 0.62


def sparkle_layer(px, py, t, cell, cycle, seed):
    qx = px / cell
    qy = py / cell
    idx = np.floor(qx)
    idy = np.floor(qy)
    fx = qx - idx - 0.5
    fy = qy - idy - 0.5
    h = hash12(idx + seed, idy + seed * 2.17 + 9.3)
    cx = (fract(h * 17.13) - 0.5) * 0.46
    cy = (fract(h * 9.37) - 0.5) * 0.46
    d2x = (fx - cx) * cell
    d2y = (fy - cy) * cell
    d = np.sqrt(d2x * d2x + d2y * d2y)
    ph = fract(t / cycle + h * 11.7)
    q1 = 1.0 - ph
    q2 = q1 * q1
    flash = q2 * q2 * q1 * smoothstep(0.0, 0.055, ph)
    glow = np.exp(-d * d * 520.0)
    lx = 1.0 - smoothstep(0.0, 0.024, np.abs(d2y))
    lz = 1.0 - smoothstep(0.0, 0.024, np.abs(d2x))
    return glow * (0.55 + 0.85 * (lx + lz)) * flash


def shade(px, py, cam, T, state, v2=True, tune=None, show=(0.0, 0.0, 0),
          puddle_override=None, v3=False, pre=0.0, preGlow=0.0, burst=None):
    """Exact port of WET_FRAG (v2 or R9 reference) at world (px, py) on y=0."""
    tn = dict(TUNE_DEFAULT)
    if tune:
        tn.update(tune)
    night, dusk, storm, day = state
    level = min(1.0, max(0.0, max(night, dusk * 0.80) * (1.0 - 0.90 * day)))
    uWet = tn["wetness"]; uRefl = tn["refl"]; uRip = tn["ripple"]
    cx, cy, cz = cam
    rx = px - cx
    rz = py - cz
    r = np.sqrt(rx * rx + rz * rz)
    edge = 1.0 - smoothstep(82.0, 102.0, r)
    tx = cx - px
    ty = cy
    tz = cz - py
    camDist = np.sqrt(tx * tx + ty * ty + tz * tz)
    ndv = np.clip(ty / np.maximum(camDist, 0.001), 0.0, 1.0)   # N=(0,1,0)
    graze = 1.0 - ndv
    g2 = graze * graze
    fres = g2 * g2
    fresR = 0.04 + 0.96 * fres

    wetLvl = level * (1.0 + 0.20 * storm) * uWet
    reflLvl = level * (1.0 - 0.30 * storm) * uRefl
    ripLvl = level * (1.0 - 0.55 * storm) * uRip

    f1 = vnoise(px * 0.043 + 11.3, py * 0.043 + 4.7)
    if v2:
        f2 = vnoise(px * 0.185 + 3.1, py * 0.118 + 27.4)
    else:
        f2 = vnoise(px * 0.155 + 3.1, py * 0.155 + 27.4)
    f3 = vnoise(px * 0.58 + 17.9, py * 0.58 + 8.2)
    pond = f1 * 0.56 + f2 * 0.30 + f3 * 0.14
    flatness = 1.0
    if v2:
        basin = smoothstep(0.455, 0.625, pond) * (0.30 + 0.70 * flatness)
        micro = smoothstep(0.685, 0.800, f3) * flatness * 0.62
        puddle = np.maximum(basin, micro)
        deep = np.maximum(smoothstep(0.53, 0.78, pond), smoothstep(0.77, 0.88, f3) * 0.55) * flatness
        damp = smoothstep(0.375, 0.455, pond) * (1.0 - smoothstep(0.455, 0.575, pond))
    else:
        puddle = smoothstep(0.455, 0.625, pond) * (0.30 + 0.70 * flatness)
        deep = smoothstep(0.53, 0.78, pond) * flatness
        damp = np.zeros_like(pond)
    if puddle_override is not None:
        puddle = puddle_override
    filmN = vnoise(px * 0.62 + 5.2, py * 0.62 + 9.1) * 0.62 + vnoise(px * 1.85 + 1.7, py * 1.85 + 6.4) * 0.38

    ripFade = (1.0 - smoothstep(16.0, 44.0, r)) * smoothstep(0.4, 1.8, r)
    if v2:
        rip = (ripple_layer_v2(px, py, T, 1.40, 0.10, 0.50, 0.40, 3.10) * 0.85
               + ripple_layer_v2(px, py, T, 2.15, 0.14, 0.68, 0.54, 17.70) * 0.95
               + ripple_layer_v2(px, py, T, 3.30, 0.18, 0.75, 0.72, 41.30) * 0.80) * ripFade
        if v3:
            rip = rip * tn.get("ringGain", 1.0)
        sparkFade = (1.0 - smoothstep(9.0, 26.0, r)) * smoothstep(0.3, 1.0, r)
        spark = sparkle_layer(px, py, T, 0.92, 0.31, 71.3) * sparkFade
        ripCol = (np.array([0.46, 0.74, 1.00])[None, :] * (rip * ripLvl * (0.30 + 0.70 * puddle) * 0.33)[:, None]
                  + np.array([0.74, 0.88, 1.00])[None, :] * (spark * ripLvl * tn["glint"] * (0.30 + 0.70 * puddle) * 0.70)[:, None])
    else:
        rip = (ripple_layer_r9(px, py, T, 1.40, 0.10, 0.50, 0.40, 3.10) * 0.85
               + ripple_layer_r9(px, py, T, 2.15, 0.14, 0.68, 0.54, 17.70) * 0.95
               + ripple_layer_r9(px, py, T, 3.30, 0.18, 0.75, 0.72, 41.30) * 0.80) * ripFade
        spark = np.zeros_like(rip)
        ripCol = np.array([0.46, 0.74, 1.00])[None, :] * (rip * ripLvl * (0.30 + 0.70 * puddle) * 0.30)[:, None]

    dirx = rx / np.maximum(r, 0.0001)
    dirz = rz / np.maximum(r, 0.0001)
    wob = (vnoise(px * 1.7 + 3.7, py * 1.7 + T * 0.85) - 0.5) * 0.020
    if v2:
        wob = wob + rip * 0.008
    radial = smoothstep(1.2, 10.0, r)
    refl = np.zeros((px.size, 3))
    spreadW = tn["spread"] if v2 else 1.0
    segAmt = tn["segment"] if v2 else 0.0
    for i in range(8):
        ax, az, strength, width = LIGHT_A[i]
        tolx = ax - cx
        tolz = az - cz
        ll = np.maximum(math.hypot(tolx, tolz), 1.0)
        ldx, ldz = tolx / ll, tolz / ll
        front = smoothstep(0.02, 0.40, dirx * ldx + dirz * ldz)
        th = dirx * ldz - dirz * ldx + wob
        if v2:
            x = th / max(width * 1.25 * spreadW, 0.004)
        else:
            x = th / max(width, 0.004)
        x2 = x * x
        core = np.exp(-x2)
        if v2:
            halo = np.exp(-x2 * 0.11)
            spec = core * core
            s1 = np.sin(r * 0.19 - T * 0.8 + i * 1.7)
            s2 = np.sin(r * 0.43 - T * 1.5 + i * 2.6 + th * 26.0)
            s3 = np.sin(r * 0.58 - T * 1.15 + i * 2.1 + th * 5.0)
            s4 = np.sin(r * 1.31 - T * 0.7 + i * 2.7)
            slow = 0.68 + 0.20 * s1 + 0.12 * s2
            win = smoothstep(-0.50, 0.30, s3 + 0.42 * s4)
            seg = slow * (1.0 - 0.45 * min(segAmt, 1.0)) + 0.55 * segAmt * win
            sp = np.maximum(0.0, s3)
            sparkN = sp * sp * sp
            prof = 0.50 * spec * (0.55 + 0.85 * sparkN) + 0.82 * core + 0.40 * halo
            refl += LIGHT_C[i][None, :] * (strength * front * seg * prof)[:, None]
        else:
            halo = np.exp(-x2 * 0.16)
            seg = 0.68 + 0.20 * np.sin(r * 0.19 - T * 0.8 + i * 1.7) + 0.12 * np.sin(r * 0.43 - T * 1.5 + i * 2.6 + th * 26.0)
            refl += LIGHT_C[i][None, :] * (strength * front * seg * (core + 0.30 * halo))[:, None]
    mirror = (0.10 + 0.90 * puddle) * (0.75 + 0.25 * deep)
    if v2:
        neon = refl * (mirror * (0.05 + 0.92 * fresR) * radial * reflLvl * 0.56)[:, None]
        sh0 = min(1.0, max(0.0, show[0]))
        if v3:
            if preGlow > 0.0 and pre > 0.0:
                sh0 = min(1.0, max(0.0, sh0 + pre * preGlow * (1.0 - sh0)))
            shr = sh0 * tn.get("showRefl", 1.0)
        else:
            shr = sh0
        sph = min(1.0, max(0.0, show[1]))
        tint = np.array(SHOW_TINTS[int(show[2]) % 3])
        waveD = fract(sph - r * 0.010) - 0.5
        sWave = np.exp(-waveD * waveD * 49.0)
        sBeat = 0.5 + 0.5 * np.sin(sph * 12.5663706)
        sBoost = 0.28 + 0.26 * sBeat + 0.55 * sWave
        neon = neon * (1.0 + shr * sBoost)[:, None]
        neon = neon + tint[None, :] * (shr * (0.18 + 0.62 * sWave) * mirror * (0.05 + 0.92 * fresR) * radial * reflLvl * 0.16)[:, None]
        burstcol = np.zeros_like(neon)
        if v3 and burst is not None:
            bst = min(1.0, max(0.0, burst["energy"])) * tn.get("fireworkGain", 1.0)
            if bst > 0.0005:
                btox = burst["x"] - cx
                btoz = burst["z"] - cz
                bll = np.maximum(np.hypot(btox, btoz), 1.0)
                bdirx, bdirz = btox / bll, btoz / bll
                bfront = smoothstep(-0.18, 0.42, dirx * bdirx + dirz * bdirz)
                bth = dirx * bdirz - dirz * bdirx + wob * 1.6
                bx = bth / max(0.16 * spreadW, 0.004)
                bx2 = bx * bx
                bcore = np.exp(-bx2)
                bhalo = np.exp(-bx2 * 0.085)
                bprof = 0.55 * bcore * bcore + 0.62 * bcore + 0.42 * bhalo
                bFres = 0.05 + 0.92 * fresR
                bBase = bst * mirror * bFres * radial * reflLvl
                btint = np.array(burst["tint"])
                burstcol = btint[None, :] * (bBase * (0.26 + 0.22 * deep + 0.30 * bfront * bprof))[:, None]
                gq_x = px / 2.4
                gq_z = py / 2.4
                gix = np.floor(gq_x)
                giz = np.floor(gq_z)
                gfx = gq_x - gix - 0.5
                gfz = gq_z - giz - 0.5
                gh = hash12(gix + 9.1, giz + 3.7)
                gcx = (fract(gh * 11.3) - 0.5) * 0.5
                gcz = (fract(gh * 7.1) - 0.5) * 0.5
                gdx = (gfx - gcx) * 2.4
                gdz = (gfz - gcz) * 2.4
                gd = np.sqrt(gdx * gdx + gdz * gdz)
                tw = 0.5 + 0.5 * np.sin(T * (4.0 + 7.0 * gh) + gh * 6.2831853)
                glit = np.exp(-gd * gd * 180.0) * tw * tw * tw
                burstcol = burstcol + btint[None, :] * (glit * bBase * (0.45 + 0.55 * deep) * 0.80)[:, None]
                neon = neon + burstcol
    else:
        neon = refl * (mirror * (0.05 + 0.92 * fresR) * radial * reflLvl * 0.50)[:, None]
        burstcol = np.zeros_like(neon)

    duskMix = min(1.0, max(0.0, dusk * (1.0 - night)))
    skyC = SKYCOL * (1 - duskMix) + DUSKCOL * duskMix
    sheen = (0.30 + 0.70 * filmN) * (0.55 + 0.45 * flatness) * (0.35 + 0.65 * fres)
    if v2:
        base = skyC[None, :] * (sheen * wetLvl * (1.0 - 0.55 * day) * (0.11 + 0.035 * damp))[:, None]
        dome = (0.35 + 0.65 * filmN) * (puddle * 0.55 + deep * 0.65 + damp * 0.12) * (0.30 + 0.70 * fres)
    else:
        base = skyC[None, :] * (sheen * wetLvl * (1.0 - 0.55 * day) * 0.11)[:, None]
        dome = (0.35 + 0.65 * filmN) * (puddle * 0.55 + deep * 0.65) * (0.30 + 0.70 * fres)
    skyRefl = skyC[None, :] * (dome * wetLvl * 0.42)[:, None]
    col = (neon + ripCol + base + skyRefl) * edge[:, None]
    dbg = {"edge": edge, "puddle": puddle, "deep": deep, "damp": damp, "rip": rip,
           "spark": spark, "neon": neon, "base": base, "sky": skyRefl, "rippleCol": ripCol}
    if v2:
        dbg["burst"] = burstcol
    return col, dbg


def aces(x):
    x = np.maximum(x, 0.0)
    return np.clip((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0)


def srgb(x):
    x = np.clip(x, 0.0, 1.0)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(x, 1 / 2.4) - 0.055)


def ray_grid(cam, yaw_deg, pitch_deg, W, H, fov):
    yaw = math.radians(yaw_deg)
    pitch = math.radians(pitch_deg)
    fwd = np.array([math.sin(yaw) * math.cos(pitch), math.sin(pitch), math.cos(yaw) * math.cos(pitch)])
    fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, np.array([0.0, 1.0, 0.0]))
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    aspect = W / H
    th = math.tan(math.radians(fov) * 0.5)
    xs = ((np.arange(W) + 0.5) / W * 2 - 1) * th * aspect
    ys = (1 - (np.arange(H) + 0.5) / H * 2) * th
    X, Y = np.meshgrid(xs, ys)
    dx = fwd[0] + right[0] * X + up[0] * Y
    dy = fwd[1] + right[1] * X + up[1] * Y
    dz = fwd[2] + right[2] * X + up[2] * Y
    t = np.where(dy < -1e-5, -cam[1] / np.minimum(dy, -1e-5), np.inf)
    Px = cam[0] + dx * t
    Pz = cam[2] + dz * t
    valid = np.isfinite(t) & (t > 0.1) & (t < 1500.0)
    Px = np.where(valid, Px, 1e5).ravel()
    Pz = np.where(valid, Pz, 1e5).ravel()
    return Px, Pz, valid.reshape(H, W), (dx, dy, dz)


def stats_of(col, valid, dbg, name, scene_lin=None):
    H, W = valid.shape
    vm = valid.reshape(-1)
    l = col.reshape(-1, 3)
    lum = l @ np.array([0.2126, 0.7152, 0.0722])
    active = lum > 1e-5
    if scene_lin is None:
        scene_lin = col
    img = srgb(aces(scene_lin))
    img255 = img * 255.0
    lum_srgb = img255 @ np.array([0.2126, 0.7152, 0.0722])
    lmean = l.mean(axis=0)
    lv = l[vm]
    lmean_v = lv.mean(axis=0)
    lum_v = lum[vm]
    ground_puddle = float((dbg["puddle"][vm] > 0.5).mean())
    ground_micro = float((((dbg["puddle"][vm] > 0.15) & (dbg["puddle"][vm] <= 0.5)).mean()))
    ground_rip = float((dbg["rip"][vm] > 0.1).mean())
    ground_spark = float((dbg["spark"][vm] > 0.05).mean()) if "spark" in dbg else 0.0
    wlum = np.array([0.2126, 0.7152, 0.0722])
    comp = {}
    for key in ("neon", "rippleCol", "base", "sky", "burst"):
        if key in dbg:
            cv = dbg[key][vm] if dbg[key].ndim == 2 else dbg[key].reshape(-1, 3)[vm]
            comp[key + "_mean_lum"] = float((cv @ wlum).mean())
            comp[key + "_max_lum"] = float((cv @ wlum).max())
    return {
        "layer_components": comp,
        "name": name,
        "layer_linear_lum": {
            "mean": float(lum.mean()), "p95": float(np.percentile(lum, 95)), "p99": float(np.percentile(lum, 99)),
            "max": float(lum.max()), "active_frac": float(active.mean()),
            "valid_frac": float(vm.mean()),
            "puddle_frac": ground_puddle, "micro_frac": ground_micro,
            "ripple_frac": ground_rip, "sparkle_frac": ground_spark,
        },
        "layer_mean_rgb": [float(lmean[0]), float(lmean[1]), float(lmean[2])],
        "layer_mean_rgb_valid": [float(lmean_v[0]), float(lmean_v[1]), float(lmean_v[2])],
        "layer_blue_red": float(lmean_v[2] / max(lmean_v[0], 1e-9)),
        "layer_peak_rgb": [float(l[:, c].max()) for c in range(3)],
        "scene_srgb_lum": {
            "mean": float(lum_srgb.mean()), "median": float(np.median(lum_srgb)),
            "p95": float(np.percentile(lum_srgb, 95)), "p99": float(np.percentile(lum_srgb, 99)),
            "max": float(lum_srgb.max()), "clip_frac_over_250": float((lum_srgb > 250).mean()),
        },
    }


def render(name, cam, yaw_deg, pitch_deg, state=(1, 0, 0, 0), T=3.7, W=480, H=270, fov=55.0,
           ground_col=(0.008, 0.010, 0.016), v2=True, tune=None, show=(0.0, 0.0, 0), save=True,
           v3=False, pre=0.0, preGlow=0.0, burst=None):
    Px, Pz, valid, (dx, dy, dz) = ray_grid(cam, yaw_deg, pitch_deg, W, H, fov)
    col, dbg = shade(Px, Pz, cam, T, state, v2=v2, tune=tune, show=show, v3=v3, pre=pre,
                     preGlow=preGlow, burst=burst)
    col = col.reshape(H, W, 3)
    col = np.where(valid[:, :, None], col, 0.0)
    rlen = np.sqrt(dx * dx + dy * dy + dz * dz)
    gcol = np.array(ground_col)[None, None, :] * np.clip(
        0.55 + 0.45 * (-dy / np.maximum(rlen, 1e-6))[:, :, None], 0, 1)
    gcol = np.where(valid[:, :, None], gcol, 0.0)
    scene_lin = gcol + col
    img = (srgb(aces(scene_lin)) * 255.0 + 0.5).astype(np.uint8)
    if save:
        Image.fromarray(img).save(os.path.join(PREV, name + ".png"))
    st = stats_of(col, valid, dbg, name, scene_lin=scene_lin)
    st.update({"v2": v2, "v3": v3, "cam": list(cam), "yaw_deg": yaw_deg, "pitch_deg": pitch_deg,
               "state": list(state), "T": T, "tune": dict(tune) if tune else None, "show": list(show),
               "pre": pre, "preGlow": preGlow, "burst": dict(burst) if burst else None})
    return st


def column_profile():
    """Analytic angular profile of one reflection column: R9 vs v2 (per base width)."""
    x = np.linspace(0.0, 4.0, 4001)
    x2 = x * x
    core = np.exp(-x2)
    halo9 = np.exp(-x2 * 0.16)
    halo2 = np.exp(-x2 * 0.11)
    spec = core * core
    # sparkN varies 0..1 along the column; report the neutral (time-average ~0.10) and hot (1.0) cases
    out = {}
    for label, sparkN in (("neutral", 0.10), ("hot", 1.0)):
        p9 = core + 0.30 * halo9
        p2 = 0.50 * spec * (0.55 + 0.85 * sparkN) + 0.82 * core + 0.40 * halo2
        def half_width(p):
            half = p[0] * 0.5
            idx = np.argmax(p < half)
            return float(x[idx])
        hw9 = half_width(p9)
        hw2 = half_width(p2) * 1.25            # v2 core is 1.25× wider than the R9 width w
        # wide-halo level at x=2 (in R9 w units -> v2 x' = x/1.25)
        edge9 = float(p9[2000])
        edge2 = float(np.interp(2.0 / 1.25, x, p2))
        out[label] = {
            "peak_r9": float(p9[0]), "peak_v2": float(p2[0]), "peak_ratio": float(p2[0] / p9[0]),
            "half_width_r9_deg_per_w": float(hw9), "half_width_v2_deg_per_w": float(hw2),
            "fwhm_ratio": float(hw2 / hw9),
            "level_at_2w_r9": edge9, "level_at_2w_v2": edge2, "edge_ratio": float(edge2 / edge9),
            "energy_r9": float(np.trapezoid(p9, x)), "energy_v2": float(np.trapezoid(p2, x) / 1.25),
        }
    out["note"] = "units: x = angular offset / (base anchor width, rad); v2 uses width*1.25*spread"
    return out



def auto_burst_at(t, phase, prog, mult=1.0, level=1.0):
    """Python mirror of the JS tune.autoBurst envelope (see wet_ground.js applyShowUniforms)."""
    per = 0.62 if prog == 1 else (1.30 if prog == 2 else 0.95)
    c = t / per
    k = math.floor(c)
    u = c - k
    att = u / 0.05 if u < 0.05 else 1.0
    d = 1.0 - u
    stg = 0.5 + 0.5 * min(1.0, phase / 0.75)
    e = att * d * d * d * stg * mult * level
    return min(1.0, max(0.0, e)), k


def auto_burst_table():
    out = {}
    for prog, key in ((0, "A"), (1, "B"), (2, "C")):
        seq = []
        for i in range(240):
            t = 20.0 + i * 0.02
            e, k = auto_burst_at(t, 0.5, prog, 1.0, 0.8)
            seq.append(e)
        peaks = []
        cur = 0.0
        for e in seq:
            if e > cur:
                cur = e
            elif cur > 0.05 and e < cur * 0.5:
                peaks.append(cur)
                cur = 0.0
        out[key] = dict(peak=max(seq), floor=min(seq), mean=sum(seq) / len(seq),
                        burst_period=0.62 if prog == 1 else (1.30 if prog == 2 else 0.95),
                        n_peaks=len(peaks))
    return out


def main():
    poses = [
        ("spire", (6.0, 6.5, 0.0), 247.0, -3.0, (1, 0, 0, 0), 3.7),
        ("gate", (6.0, 6.5, 0.0), 72.0, -3.0, (1, 0, 0, 0), 5.3),
        ("closeup", (0.0, 3.2, 0.0), 247.0, -24.0, (1, 0, 0, 0), 2.1),
        ("dusk", (6.0, 6.5, 0.0), 80.0, -4.0, (0.25, 1.0, 0.0, 0.0), 5.3),
        ("storm", (6.0, 6.5, 0.0), 247.0, -3.0, (1, 0, 0.8, 0.0), 3.7),
    ]
    result = {"generated_by": "scripts/sim_preview.py", "module": "wet_ground.js v3",
              "note": "CPU port of WET_FRAG v3 over flat dark ground — calibration only, NOT a WebGL capture"}

    # ── 1. v2 (R10 reference port) vs v3 at R10 defaults: must be bit-identical ──────────────
    parity = []
    for name, cam, yaw, pitch, state, T in poses:
        Px, Pz, valid, _ = ray_grid(cam, yaw, pitch, 240, 135, 55.0)
        c2, _d2 = shade(Px, Pz, cam, T, state, v2=True, tune=TUNE_DEFAULT, show=(0.0, 0.0, 0))
        c3, _d3 = shade(Px, Pz, cam, T, state, v2=True, v3=True, tune=TUNE_DEFAULT, show=(0.0, 0.0, 0))
        diff = float(np.abs(c2 - c3).max())
        parity.append(dict(pose=name, max_abs_diff=diff))
        print("parity %-10s max|v3-v2| = %.3e" % (name, diff))
    result["v2_v3_parity_r10_defaults"] = parity
    result["v2_v3_parity_max_abs_diff"] = max(p["max_abs_diff"] for p in parity)

    # ── 2. R10 main tune baseline (v3, R11 keys neutral) at the photo poses ──────────────────
    base = []
    for name, cam, yaw, pitch, state, T in poses:
        st = render("sim_v3_base_" + name, cam, yaw, pitch, state, T, 480, 270, v2=True,
                    v3=True, tune=TUNE_R10MAIN, save=False)
        base.append(st)
        l = st["layer_linear_lum"]; comp = st["layer_components"]
        print("base %-10s mean=%.4f p99=%.4f max=%.4f B/R=%.2f rip=%.4f spark=%.4f rippleCol=%.5f" % (
            name, l["mean"], l["p99"], l["max"], st["layer_blue_red"], l["ripple_frac"], l["sparkle_frac"],
            comp.get("rippleCol_mean_lum", 0.0)))
    result["r10_main_tune_baseline"] = base

    # ── 3. ringGain sweep (rings + ring wobble only; sparkle untouched) ───────────────────────
    sweep = []
    for rg in (1.0, 0.7, 0.55, 0.4, 0.0):
        tn = dict(TUNE_R10MAIN); tn["ringGain"] = rg
        st = render("sim_v3_ring_%s" % rg, (6.0, 6.5, 0.0), 247.0, -3.0, (1, 0, 0, 0), 3.7, 480, 270,
                    v2=True, v3=True, tune=tn, save=False)
        st["ringGain"] = rg
        sweep.append(st)
        l = st["layer_linear_lum"]; comp = st["layer_components"]
        print("ringGain %-4s layer mean=%.4f max=%.4f B/R=%.3f rippleCol=%.5f spark=%.5f rip_frac=%.4f" % (
            rg, l["mean"], l["max"], st["layer_blue_red"], comp.get("rippleCol_mean_lum", 0.0),
            comp.get("rippleCol_max_lum", 0.0), l["ripple_frac"]))
    result["ring_gain_sweep"] = sweep

    # ── 4. show frames A/B/C: R10 showRefl 1 vs showRefl 1.8 vs + burst (fireworkGain sweep) ──
    show_rows = []
    # Pick, once, the WET_GROUND_BURST_ANCHORS entry closest to the spire-pose view direction
    # (camera (6,6.5,0), yaw 247 deg -> dir (-0.92, -0.39)) so the preview shows the burst
    # column aligned in frame; the puddle flood / glitter are camera-independent.
    _cam = (6.0, 0.0)
    _dir = (math.sin(math.radians(247.0)), math.cos(math.radians(247.0)))
    _cands = [(-300.0, -700.0), (321.0, 459.0), (-537.0, -310.0), (170.0, 520.0)]
    _best = max(_cands, key=lambda B: (_dir[0] * (B[0] - _cam[0]) + _dir[1] * (B[1] - _cam[1])) /
                                    math.hypot(B[0] - _cam[0], B[1] - _cam[1]))
    look = {0: _best, 1: _best, 2: _best}
    for prog, key in ((0, "A"), (1, "B"), (2, "C")):
        tint = SHOW_TINTS[prog]
        ax, az = look[prog]
        variants = [
            ("r10_show", TUNE_R10MAIN, None),
            ("showRefl1.8", {**TUNE_R10MAIN, "showRefl": 1.8}, None),
            ("showRefl1.8_burst0.8", {**TUNE_R10MAIN, "showRefl": 1.8}, 0.8),
            ("burst0.8_fw1.6", {**TUNE_R10MAIN, "fireworkGain": 1.6}, 0.8),
            ("burst1.0_fw1.0", TUNE_R10MAIN, 1.0),
            ("r11_reco", {**TUNE_R10MAIN, "ringGain": 0.55, "showRefl": 1.6}, 0.6),
        ]
        for label, tn, be in variants:
            burst = None if be is None else {"energy": be, "x": ax, "z": az, "tint": tint}
            save = (label in ("r10_show", "showRefl1.8", "showRefl1.8_burst0.8"))
            is_show = label != "r10_show"
            st = render("sim_v3_show_%s_%s" % (key, label), (6.0, 6.5, 0.0), 247.0, -3.0, (1, 0, 0, 0), 3.7,
                        480, 270, v2=True, v3=True, tune=tn, show=(0.95, 0.40, prog),
                        burst=burst, save=False)
            st.update({"program": key, "variant": label, "burst_energy": be})
            show_rows.append(st)
            l = st["layer_linear_lum"]; comp = st["layer_components"]; sc = st["scene_srgb_lum"]
            print("show %s %-22s layer mean=%.4f p99=%.4f max=%.4f neon=%.5f burst=%.5f scene med=%.1f max=%.1f clip=%.4f%%" % (
                key, label, l["mean"], l["p99"], l["max"], comp.get("neon_mean_lum", 0.0),
                comp.get("burst_mean_lum", 0.0), sc["median"], sc["max"], sc["clip_frac_over_250"] * 100.0))
    result["show_frames"] = show_rows

    # ── 5. autoBurst envelope table (JS mirror) ──────────────────────────────────────────────
    result["auto_burst_envelopes"] = auto_burst_table()
    print("autoBurst:", json.dumps(result["auto_burst_envelopes"]))

    # ── 6. previews (CPU calibration, NOT WebGL) ─────────────────────────────────────────────
    def save_view(name, pose_name, show=(0.0, 0.0, 0), pre=0.0, preGlow=0.0, burst=None, tune=None):
        pose = next(p for p in poses if p[0] == pose_name)
        _, cam, yaw, pitch, state, T = pose
        render(name, cam, yaw, pitch, state, T, 640, 360, v2=True, v3=True,
               tune=tune or TUNE_R10MAIN, show=show, pre=pre, preGlow=preGlow, burst=burst, save=True)

    for prog, key in ((0, "A"), (1, "B"), (2, "C")):
        tint = SHOW_TINTS[prog]
        ax, az = look[prog]
        save_view("sim_v3_show_%s_burst" % key, "spire", show=(0.95, 0.40, prog),
                  burst={"energy": 0.8, "x": ax, "z": az, "tint": tint},
                  tune={**TUNE_R10MAIN, "showRefl": 1.8})
    save_view("sim_v3_show_A_plain", "spire", show=(0.95, 0.40, 0), tune=TUNE_R10MAIN)
    save_view("sim_v3_ring_on", "spire", tune=TUNE_R10MAIN)
    save_view("sim_v3_ring_off", "spire", tune={**TUNE_R10MAIN, "ringGain": 0.0})
    save_view("sim_v3_preGlow_C", "spire", show=(0.0, 0.0, 2), pre=0.6, preGlow=1.5,
              tune={**TUNE_R10MAIN, "preGlow": 1.5})

    with open(os.path.join(AUD, "shader_sim_stats.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, indent=1)
    print("wrote previews/sim_v3_*.png + audits/shader_sim_stats.json")



if __name__ == "__main__":
    main()
