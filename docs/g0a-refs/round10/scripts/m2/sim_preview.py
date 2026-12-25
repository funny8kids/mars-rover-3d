#!/usr/bin/env python3
"""CPU port of wet_ground.js v2's fragment shader (+ R9 reference) for offline calibration.

Renders the additive wet-ground layer over a flat dark night terrain from
photo-camera poses (fov 55 deg, 16:9), following WET_FRAG line by line, and
reports layer / scene statistics plus an R9-vs-v2 delta at the R9 main.js tune
(wetness .40 / refl 1.25 / ripple .30).  Calibration aid only (streak width,
puddle coverage, brightness budget, sparkle fraction) — NOT a WebGL capture:
the real render is taken by m13/m14/m16.

Deterministic: fixed poses, fixed uTime, no random state.
Outputs: previews/sim_v2_*.png, audits/shader_sim_stats.json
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

TUNE_DEFAULT = dict(wetness=1.0, refl=1.0, ripple=1.0, spread=1.0, segment=1.0, glint=1.0, showGain=1.0)
TUNE_R9MAIN = dict(wetness=0.40, refl=1.25, ripple=0.30, spread=1.0, segment=1.0, glint=1.0, showGain=1.0)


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
          puddle_override=None):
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
        sh = min(1.0, max(0.0, show[0]))
        sph = min(1.0, max(0.0, show[1]))
        tint = np.array(SHOW_TINTS[int(show[2]) % 3])
        waveD = fract(sph - r * 0.010) - 0.5
        sWave = np.exp(-waveD * waveD * 49.0)
        sBeat = 0.5 + 0.5 * np.sin(sph * 12.5663706)
        sBoost = 0.28 + 0.26 * sBeat + 0.55 * sWave
        neon = neon * (1.0 + sh * sBoost)[:, None]
        neon = neon + tint[None, :] * (sh * (0.18 + 0.62 * sWave) * mirror * (0.05 + 0.92 * fresR) * radial * reflLvl * 0.16)[:, None]
    else:
        neon = refl * (mirror * (0.05 + 0.92 * fresR) * radial * reflLvl * 0.50)[:, None]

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
    return col, {"edge": edge, "puddle": puddle, "deep": deep, "damp": damp, "rip": rip,
                 "spark": spark, "neon": neon, "base": base, "sky": skyRefl, "rippleCol": ripCol}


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
    for key in ("neon", "rippleCol", "base", "sky"):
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
           ground_col=(0.008, 0.010, 0.016), v2=True, tune=None, show=(0.0, 0.0, 0), save=True):
    Px, Pz, valid, (dx, dy, dz) = ray_grid(cam, yaw_deg, pitch_deg, W, H, fov)
    col, dbg = shade(Px, Pz, cam, T, state, v2=v2, tune=tune, show=show)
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
    st.update({"v2": v2, "cam": list(cam), "yaw_deg": yaw_deg, "pitch_deg": pitch_deg,
               "state": list(state), "T": T, "tune": dict(tune) if tune else None, "show": list(show)})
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


def main():
    poses = [
        ("sim_v2_night_spire", (6.0, 6.5, 0.0), 247.0, -3.0, (1, 0, 0, 0), 3.7),
        ("sim_v2_night_gate", (6.0, 6.5, 0.0), 72.0, -3.0, (1, 0, 0, 0), 5.3),
        ("sim_v2_night_closeup", (0.0, 3.2, 0.0), 247.0, -24.0, (1, 0, 0, 0), 2.1),
        ("sim_v2_dusk", (6.0, 6.5, 0.0), 80.0, -4.0, (0.25, 1.0, 0.0, 0.0), 5.3),
        ("sim_v2_storm_night", (6.0, 6.5, 0.0), 247.0, -3.0, (1, 0, 0.8, 0.0), 3.7),
        ("sim_v2_show_spire", (6.0, 6.5, 0.0), 247.0, -3.0, (1, 0, 0, 0), 3.7),
    ]
    out = []
    for name, cam, yaw, pitch, state, T in poses:
        show = (0.95, 0.40, 1) if name.endswith("show_spire") else (0.0, 0.0, 0)
        st = render(name, cam, yaw, pitch, state, T, 480, 270, v2=True,
                    tune=TUNE_DEFAULT, show=show)
        out.append(st)
        l = st["layer_linear_lum"]
        print("%-22s layer mean=%.4f p99=%.4f max=%.4f active=%.3f puddle=%.3f rip=%.3f spark=%.3f B/R=%.2f | scene med=%.1f p99=%.1f max=%.1f" % (
            name, l["mean"], l["p99"], l["max"], l["active_frac"], l["puddle_frac"], l["ripple_frac"],
            l["sparkle_frac"], st["layer_blue_red"], st["scene_srgb_lum"]["median"],
            st["scene_srgb_lum"]["p99"], st["scene_srgb_lum"]["max"]))

    # R9-vs-v2 comparison at the R9 main.js tune {wetness .40, refl 1.25, ripple .30}
    comp = []
    for name, cam, yaw, pitch, state, T in poses[:5]:
        r9 = render(name + "_r9", cam, yaw, pitch, state, T, 480, 270, v2=False,
                    tune=TUNE_R9MAIN, save=False)
        v2r9tune = render(name + "_v2r9tune", cam, yaw, pitch, state, T, 480, 270, v2=True,
                          tune=TUNE_R9MAIN, save=False)
        r9["name"] = name
        v2r9tune["name"] = name
        comp.append({"pose": name, "r9_main_tune": r9, "v2_same_tune": v2r9tune})
        print("cmp %-22s R9 mean=%.4f p99=%.4f max=%.4f B/R=%.2f | v2@same tune mean=%.4f p99=%.4f max=%.4f B/R=%.2f | delta mean=%.2fx p99=%.2fx" % (
            name, r9["layer_linear_lum"]["mean"], r9["layer_linear_lum"]["p99"], r9["layer_linear_lum"]["max"],
            r9["layer_blue_red"], v2r9tune["layer_linear_lum"]["mean"], v2r9tune["layer_linear_lum"]["p99"],
            v2r9tune["layer_linear_lum"]["max"], v2r9tune["layer_blue_red"],
            v2r9tune["layer_linear_lum"]["mean"] / max(r9["layer_linear_lum"]["mean"], 1e-12),
            v2r9tune["layer_linear_lum"]["p99"] / max(r9["layer_linear_lum"]["p99"], 1e-12)))

    # side-by-side R9 (left) vs v2 (right) at the R9 main tune, spire pose, 640x360
    def panel(v2flag, tune):
        W, H = 640, 360
        Px, Pz, valid, (dx, dy, dz) = ray_grid((6.0, 6.5, 0.0), 247.0, -3.0, W, H, 55.0)
        col, _dbg = shade(Px, Pz, (6.0, 6.5, 0.0), 3.7, (1, 0, 0, 0), v2=v2flag, tune=tune)
        col = np.where(valid[:, :, None], col.reshape(H, W, 3), 0.0)
        rlen = np.sqrt(dx * dx + dy * dy + dz * dz)
        gcol = np.array([0.008, 0.010, 0.016])[None, None, :] * np.clip(
            0.55 + 0.45 * (-dy / np.maximum(rlen, 1e-6))[:, :, None], 0, 1)
        gcol = np.where(valid[:, :, None], gcol, 0.0)
        return (srgb(aces(gcol + col)) * 255.0 + 0.5).astype(np.uint8)
    try:
        a = panel(False, TUNE_R9MAIN)
        b = panel(True, TUNE_R9MAIN)
        Image.fromarray(np.concatenate([a, b], axis=1)).save(os.path.join(PREV, "sim_compare_spire_r9_vs_v2.png"))
    except Exception as e:  # pragma: no cover
        print("compare image skipped:", e)

    # quick tune sweep on the spire pose (module-level guidance for m14 integration)
    sweep = []
    for tune_name, tune in [
        ("default_1.0", TUNE_DEFAULT),
        ("integ_recommended", dict(wetness=0.40, refl=1.00, ripple=0.50, spread=1.0, segment=1.0, glint=1.0, showGain=1.0)),
        ("integ_soft", dict(wetness=0.40, refl=0.85, ripple=0.45, spread=1.0, segment=1.0, glint=1.0, showGain=1.0)),
        ("spread_1.25", dict(wetness=0.40, refl=1.00, ripple=0.50, spread=1.25, segment=1.0, glint=1.0, showGain=1.0)),
        ("segment_1.4", dict(wetness=0.40, refl=1.00, ripple=0.50, spread=1.0, segment=1.4, glint=1.0, showGain=1.0)),
        ("glint_1.6", dict(wetness=0.40, refl=1.00, ripple=0.50, spread=1.0, segment=1.0, glint=1.6, showGain=1.0)),
    ]:
        st = render("sim_v2_sweep_" + tune_name, (6.0, 6.5, 0.0), 247.0, -3.0, (1, 0, 0, 0), 3.7,
                    480, 270, v2=True, tune=tune, save=False)
        st["tune_name"] = tune_name
        sweep.append(st)
        print("sweep %-18s mean=%.4f p99=%.4f max=%.4f B/R=%.2f spark=%.4f" % (
            tune_name, st["layer_linear_lum"]["mean"], st["layer_linear_lum"]["p99"], st["layer_linear_lum"]["max"],
            st["layer_blue_red"], st["layer_linear_lum"]["sparkle_frac"]))

    with open(os.path.join(AUD, "shader_sim_stats.json"), "w", encoding="utf-8") as f:
        json.dump({"generated_by": "scripts/sim_preview.py", "module": "wet_ground.js v2",
                   "column_profile": column_profile(),
                   "poses": out, "r9_vs_v2_same_tune": comp, "tune_sweep": sweep}, f, indent=1)
    cp = column_profile()
    print("column profile: peak x%.2f (neutral) / x%.2f (hot), FWHM x%.2f, level@2w x%.2f, energy x%.2f" % (
        cp["neutral"]["peak_ratio"], cp["hot"]["peak_ratio"], cp["neutral"]["fwhm_ratio"],
        cp["neutral"]["edge_ratio"], cp["neutral"]["energy_r9"] and (cp["neutral"]["energy_v2"] / cp["neutral"]["energy_r9"])))
    print("wrote previews/sim_v2_*.png + audits/shader_sim_stats.json")


if __name__ == "__main__":
    main()
