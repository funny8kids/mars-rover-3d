#!/usr/bin/env python3
"""CPU port of wet_ground.js's fragment shader for offline calibration (no WebGL needed).

Renders the additive wet-ground layer over a flat dark night terrain from a
photo-camera pose (fov 55 deg, 16:9), exactly following WET_FRAG's formulas,
and reports the layer's linear / display statistics.  This is a calibration
aid (streak width, puddle coverage, brightness budget), not a screenshot: the
real WebGL render is taken by m13/m14/m16.

Deterministic: fixed poses, fixed uTime, no random state.
Outputs: previews/sim_{spire,gate,closeup,topdown}.png, audits/shader_sim_stats.json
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


def ripple_layer(px, py, t, cell, rmin, rmax, cycle, seed):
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
    ring = 1.0 - np.clip((np.abs(d - rad) - 0.0) / wid, 0.0, 1.0) ** 2 * (3 - 2 * np.clip((np.abs(d - rad)) / wid, 0.0, 1.0))
    ring = ring * (1.0 - ph) * (1.0 - ph)
    x = np.clip(ph / 0.04, 0.0, 1.0)
    ring = ring * (x * x * (3 - 2 * x))
    gx = np.clip(ph / 0.09, 0.0, 1.0)
    glint = np.exp(-d * d * 420.0) * (1.0 - (gx * gx * (3 - 2 * gx)))
    return ring + glint * 0.55


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def shade(Px, Py, cam, T, state):
    """Exact port of WET_FRAG at world (Px, Py) on the y=0 ground plane."""
    night, dusk, storm, day = state
    level = min(1.0, max(0.0, max(night, dusk * 0.80) * (1.0 - 0.90 * day)))
    uWet = uRefl = uRip = 1.0
    cx, cy, cz = cam
    rx = Px - cx
    rz = Py - cz
    r = np.sqrt(rx * rx + rz * rz)
    edge = 1.0 - smoothstep(82.0, 102.0, r)
    tx = cx - Px
    ty = cy
    tz = cz - Py
    camDist = np.sqrt(tx * tx + ty * ty + tz * tz)
    ndv = np.clip(ty / np.maximum(camDist, 0.001), 0.0, 1.0)   # N=(0,1,0)
    graze = 1.0 - ndv
    g2 = graze * graze
    fres = g2 * g2
    fresR = 0.04 + 0.96 * fres

    wetLvl = level * (1.0 + 0.20 * storm) * uWet
    reflLvl = level * (1.0 - 0.30 * storm) * uRefl
    ripLvl = level * (1.0 - 0.55 * storm) * uRip

    px, py = Px, Py
    f1 = vnoise(px * 0.043 + 11.3, py * 0.043 + 4.7)
    f2 = vnoise(px * 0.155 + 3.1, py * 0.155 + 27.4)
    f3 = vnoise(px * 0.58 + 17.9, py * 0.58 + 8.2)
    pond = f1 * 0.56 + f2 * 0.30 + f3 * 0.14
    flatness = 1.0  # flat plane
    puddle = smoothstep(0.455, 0.625, pond) * (0.30 + 0.70 * flatness)
    deep = smoothstep(0.53, 0.78, pond) * flatness
    filmN = vnoise(px * 0.62 + 5.2, py * 0.62 + 9.1) * 0.62 + vnoise(px * 1.85 + 1.7, py * 1.85 + 6.4) * 0.38

    ripFade = (1.0 - smoothstep(16.0, 44.0, r)) * smoothstep(0.4, 1.8, r)
    rip = (ripple_layer(px, py, T, 1.40, 0.10, 0.50, 0.40, 3.10) * 0.85
           + ripple_layer(px, py, T, 2.15, 0.14, 0.68, 0.54, 17.70) * 0.95
           + ripple_layer(px, py, T, 3.30, 0.18, 0.75, 0.72, 41.30) * 0.80) * ripFade
    rippleCol = np.array([0.46, 0.74, 1.00])[None, :] * (rip * ripLvl * (0.30 + 0.70 * puddle) * 0.30)[:, None]

    dirx = rx / np.maximum(r, 0.0001)
    dirz = rz / np.maximum(r, 0.0001)
    wob = (vnoise(px * 1.7 + 3.7, py * 1.7 + T * 0.85) - 0.5) * 0.020
    radial = smoothstep(1.2, 10.0, r)
    refl = np.zeros((px.size, 3))
    for i in range(8):
        ax, az, strength, width = LIGHT_A[i]
        tolx = ax - cx
        tolz = az - cz
        ll = np.maximum(math.hypot(tolx, tolz), 1.0)
        ldx, ldz = tolx / ll, tolz / ll
        front = smoothstep(0.02, 0.40, dirx * ldx + dirz * ldz)
        th = dirx * ldz - dirz * ldx + wob
        x = th / max(width, 0.004)
        x2 = x * x
        core = np.exp(-x2)
        halo = np.exp(-x2 * 0.16)
        seg = 0.68 + 0.20 * np.sin(r * 0.19 - T * 0.8 + i * 1.7) + 0.12 * np.sin(r * 0.43 - T * 1.5 + i * 2.6 + th * 26.0)
        refl += LIGHT_C[i][None, :] * (strength * front * seg * (core + 0.30 * halo))[:, None]
    mirror = (0.10 + 0.90 * puddle) * (0.75 + 0.25 * deep)
    neon = refl * (mirror * (0.05 + 0.92 * fresR) * radial * reflLvl * 0.50)[:, None]

    duskMix = min(1.0, max(0.0, dusk * (1.0 - night)))
    skyC = SKYCOL * (1 - duskMix) + DUSKCOL * duskMix
    sheen = (0.30 + 0.70 * filmN) * (0.55 + 0.45 * flatness) * (0.35 + 0.65 * fres)
    base = skyC[None, :] * (sheen * wetLvl * (1.0 - 0.55 * day) * 0.11)[:, None]
    dome = (0.35 + 0.65 * filmN) * (puddle * 0.55 + deep * 0.65) * (0.30 + 0.70 * fres)
    skyRefl = skyC[None, :] * (dome * wetLvl * 0.42)[:, None]
    col = (neon + rippleCol + base + skyRefl) * edge[:, None]
    return col, {"edge": edge, "puddle": puddle, "rip": rip, "neon": neon, "base": base, "sky": skyRefl}


def aces(x):
    x = np.maximum(x, 0.0)
    return np.clip((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0)


def srgb(x):
    x = np.clip(x, 0.0, 1.0)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(x, 1 / 2.4) - 0.055)


def render(name, cam, yaw_deg, pitch_deg, state=(1, 0, 0, 0), T=3.7, W=480, H=270, fov=55.0, ground_col=(0.008, 0.010, 0.016)):
    yaw = math.radians(yaw_deg)
    pitch = math.radians(pitch_deg)
    # forward: +Z at yaw 0? use world azimuth: yaw measured from +Z toward +X (atan2(x,z))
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
    Px = np.where(valid, Px, 1e5)
    Pz = np.where(valid, Pz, 1e5)
    Px = Px.ravel()
    Pz = Pz.ravel()
    col, dbg = shade(Px, Pz, cam, T, state)
    col = col.reshape(H, W, 3)
    valid = valid.reshape(H, W)
    col = np.where(valid[:, :, None], col, 0.0)
    gcol = np.array(ground_col)[None, None, :] * np.clip(0.55 + 0.45 * (-dy / np.maximum(np.hypot(dx, np.hypot(dy, dz)), 1e-6))[:, :, None], 0, 1)
    gcol = np.where(valid[:, :, None], gcol, 0.0)
    scene_lin = gcol + col
    out_srgb = srgb(aces(scene_lin * 1.0))
    img = (out_srgb * 255.0 + 0.5).astype(np.uint8)
    Image.fromarray(img).save(os.path.join(PREV, name + ".png"))

    # stats on the layer itself (linear additive contribution)
    l = col.reshape(-1, 3)
    lum = l @ np.array([0.2126, 0.7152, 0.0722])
    active = lum > 1e-5
    srgb_img = out_srgb * 255.0
    lum_srgb = srgb_img @ np.array([0.2126, 0.7152, 0.0722])
    stats = {
        "name": name, "cam": list(cam), "yaw_deg": yaw_deg, "pitch_deg": pitch_deg, "state": list(state), "T": T,
        "layer_linear_lum": {
            "mean": float(lum.mean()), "p95": float(np.percentile(lum, 95)), "p99": float(np.percentile(lum, 99)),
            "max": float(lum.max()), "active_frac": float(active.mean()),
            "puddle_frac": float((dbg["puddle"] > 0.5).mean()),
            "ripple_frac": float((dbg["rip"] > 0.1).mean()),
        },
        "layer_peak_rgb": [float(l[:, c].max()) for c in range(3)],
        "layer_mean_rgb": [float(l[:, c].mean()) for c in range(3)],
        "scene_srgb_lum": {
            "mean": float(lum_srgb.mean()), "median": float(np.median(lum_srgb)),
            "p5": float(np.percentile(lum_srgb, 5)), "p95": float(np.percentile(lum_srgb, 95)),
            "p99": float(np.percentile(lum_srgb, 99)), "max": float(lum_srgb.max()),
            "clip_frac_over_250": float((lum_srgb > 250).mean()),
        },
        "note": "scene = flat dark night terrain (0.008,0.010,0.016 linear) + layer, ACES+sRGB; calibration approximation, not a WebGL capture",
    }
    return stats


def main():
    poses = [
        # look toward the spire/ascension halo (az 247 deg = atan2(-700,-300))
        ("sim_night_spire", (6.0, 6.5, 0.0), 247.0, -3.0, (1, 0, 0, 0), 3.7, 480, 270),
        # look toward the gate rune (170, 520) az 72 deg
        ("sim_night_gate", (6.0, 6.5, 0.0), 72.0, -3.0, (1, 0, 0, 0), 5.3, 480, 270),
        # low close-up over a puddle field: rings + short reflections
        ("sim_night_closeup", (0.0, 3.2, 0.0), 247.0, -24.0, (1, 0, 0, 0), 2.1, 480, 270),
        # dusk toward pyramid/holotower (az 80)
        ("sim_dusk", (6.0, 6.5, 0.0), 80.0, -4.0, (0.25, 1.0, 0.0, 0.0), 5.3, 480, 270),
        # storm night toward spire
        ("sim_storm_night", (6.0, 6.5, 0.0), 247.0, -3.0, (1, 0, 0.8, 0.0), 3.7, 480, 270),
    ]
    out = []
    for name, cam, yaw, pitch, state, T, W, H in poses:
        st = render(name, cam, yaw, pitch, state, T, W, H)
        out.append(st)
        print("%-18s layer mean=%.4f p99=%.4f max=%.4f active=%.2f puddle=%.2f | scene srgb median=%.1f p99=%.1f max=%.1f" % (
            name, st["layer_linear_lum"]["mean"], st["layer_linear_lum"]["p99"], st["layer_linear_lum"]["max"],
            st["layer_linear_lum"]["active_frac"], st["layer_linear_lum"]["puddle_frac"],
            st["scene_srgb_lum"]["median"], st["scene_srgb_lum"]["p99"], st["scene_srgb_lum"]["max"]))
    with open(os.path.join(AUD, "shader_sim_stats.json"), "w", encoding="utf-8") as f:
        json.dump({"generated_by": "scripts/sim_preview.py", "poses": out}, f, indent=1)
    print("wrote previews/sim_*.png + audits/shader_sim_stats.json")


if __name__ == "__main__":
    main()
