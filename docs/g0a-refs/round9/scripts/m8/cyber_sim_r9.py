#!/usr/bin/env python3
"""m8 numeric / visual simulation of the Round 9 post.js v3 convergence (R8 chain vs R9 chain).

No browser or GPU is available in this VM (only m13/m14/m16 own Chrome), so this script ports the
FINAL + AnamorphicPass math to numpy (ACES + sRGB OETF exactly as three r169 writes them) and runs
the R8 chain and the R9 chain on the same deterministic synthetic night and day HDR frames:

  shared front end
    * approximate UnrealBloomPass: frame + strength * gaussian(max(frame - threshold, 0)) — the
      AnamorphicPass and FINAL both read the bloomed HDR frame in the real chain, so the sim does too
  R8 chain (before)
    * radial CA 0.0026, split-tone R8 vectors, anamorphic thr 0.55 / weight 0.80, blur steps
      1.4/3.5/9/22 (sigma 0.0501 of the frame width), starburst weight 0.62, no lens rain
  R9 chain (after)
    * radial CA 0.0020, split-tone R8 vectors (unchanged), anamorphic thr 0.95 / weight 0.48, blur
      steps 0.8/2/5/12.3 (sigma 0.0280), starburst weight 0.42, and the new wet-glass rain lens:
      12 sliding beads with trails (6x2 cells) + 16 static beads (8x2 cells), one extra tDiffuse
      refraction tap, cool-white glint, weight 0.55 clear night / 1.0 storm night
  shared back end
    * scanline + holo noise, vignette, grain, ACES, sRGB OETF

The rain lens is a vectorised numpy port of the FINAL `rainLayer` + `R9-RAIN` block (float64 hash
instead of GPU float32, so the beads sit in different cells than on the real GPU — only the
inventory / coverage / amplitude statistics are comparable).

Outputs audits/cyber_sim.json, previews/r9_*.png (R8 vs R9 night, day equality, rain layer
isolation and zoom, streak/star crop). Exit 0/1 by verdict.
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
AUDITS = os.path.join(ROOT, "audits")
PREVIEWS = os.path.join(ROOT, "previews")
W, H = 960, 540
LUMA = np.array([0.2126, 0.7152, 0.0722], dtype=np.float64)
ACES_IN = np.array([[0.59719, 0.35458, 0.04823],
                    [0.07600, 0.90834, 0.01566],
                    [0.02840, 0.13383, 0.83777]], dtype=np.float64)
ACES_OUT = np.array([[1.60475, -0.53108, -0.07367],
                     [-0.10208, 1.10813, -0.00605],
                     [-0.00327, -0.07276, 1.07602]], dtype=np.float64)
BLUR_STEPS = np.array([1.4, 3.5, 9.0, 22.0])  # half-res texels at a 960 px half-width

# ── curves: mirrored from out/post.js (selftest pins the JS side; curves_table.md prints them) ──
STEP = 0.0075            # STARBURST_STEP
TIME = 1.0               # uTime for the deterministic frame
NIGHT_TONE, NIGHT_SCAN, NIGHT_STAR_THR = 1.0, 0.014, 2.2
R8_ANA, R8_THR, R8_CA, R8_STAR = 0.80, 0.55, 0.0026, 0.62
R9_ANA, R9_THR, R9_CA, R9_STAR = 0.48, 0.95, 0.0020, 0.42
R9_W_ANA, R9_W_STAR, R9_W_RAIN = 1.0, 1.0, 1.0     # uAnaW / uStarW / uRainLensW defaults
R9_RAIN_CLEAR, R9_RAIN_STORM = 0.55, 1.0           # cyberRainLensAmount(1,0) / (1,1)
DAY_ANA, DAY_THR, DAY_TONE = 0.10, 2.0, 0.12
# FINAL rain-layer inventory (mirrors RAIN_LENS + the two rainLayer calls in FINAL)
RAIN_SLIDE = (6.0, 2.0, 3.7)     # cols, rows, seed
RAIN_STILL = (8.0, 2.0, 9.3)
BLUR_STEPS_R8 = np.array([1.4, 3.5, 9.0, 22.0])   # half-res texels at a 960 px half-width
BLUR_STEPS_R9 = np.array([0.8, 2.0, 5.0, 12.3])


def clamp01(x):
    return np.clip(x, 0.0, 1.0)


def smoothstep(e0, e1, x):
    t = clamp01((x - e0) / (e1 - e0))
    return t * t * (3.0 - 2.0 * t)


def mix(a, b, t):
    return a + (b - a) * t


def h12(px, py):
    return np.mod(np.sin(px * 12.9898 + py * 78.233 + 1e-9) * 43758.5453, 1.0)


# ── synthetic HDR frames ────────────────────────────────────────────────────────────────────────
def make_night():
    rng = np.random.default_rng(2077)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float64)
    v = yy / (H - 1)
    u = xx / (W - 1)
    col = np.zeros((H, W, 3))
    # indigo night sky, magenta/cyan horizon glow
    col[..., 0] = 0.004 + 0.030 * np.exp(-((v - 0.56) / 0.18) ** 2) * (0.4 + 0.6 * u)
    col[..., 1] = 0.007 + 0.036 * np.exp(-((v - 0.56) / 0.20) ** 2)
    col[..., 2] = 0.018 + 0.075 * np.exp(-((v - 0.56) / 0.17) ** 2) * (1.0 - 0.5 * u)
    glow1 = np.exp(-((v - 0.55) / 0.10) ** 2) * (0.3 + 0.7 * np.exp(-((u - 0.78) / 0.25) ** 2))
    col += glow1[..., None] * np.array([0.05, 0.008, 0.04])
    glow2 = np.exp(-((v - 0.56) / 0.12) ** 2) * np.exp(-((u - 0.2) / 0.28) ** 2)
    col += glow2[..., None] * np.array([0.006, 0.04, 0.05])
    # ground
    ground = v > 0.58
    col[ground] = col[ground] * 0.35 + np.array([0.006, 0.007, 0.011])
    # skyline silhouette blocks with sparse lit windows
    horizon = int(0.58 * H)
    for i in range(34):
        bw = int(rng.integers(14, 42))
        bh = int(rng.integers(40, 190))
        x0 = int(rng.integers(0, W - bw))
        y0 = horizon - bh
        col[y0:horizon, x0:x0 + bw] = np.array([0.010, 0.013, 0.024]) * (0.7 + 0.6 * rng.random())
        for _ in range(int(bw * bh / 90)):
            wx = x0 + int(rng.integers(1, max(2, bw - 2)))
            wy = y0 + int(rng.integers(2, max(3, bh - 2)))
            kind = rng.integers(0, 4)
            tint = np.array([[0.10, 1.9, 2.1], [2.1, 0.95, 0.14], [2.1, 0.22, 1.30], [1.6, 1.8, 2.0]][kind])
            col[wy:wy + 2, wx:wx + 2] = tint * (0.55 + 0.9 * rng.random())
    # bright neon billboards (HDR 4.5..5.2)
    signs = [
        (60, 120, 110, 34, np.array([1.0, 0.08, 0.62]) * 5.0),
        (300, 250, 150, 26, np.array([0.05, 0.92, 1.0]) * 5.0),
        (520, 170, 92, 44, np.array([1.0, 0.42, 0.05]) * 4.5),
        (690, 290, 170, 24, np.array([0.05, 0.92, 1.0]) * 5.0),
        (760, 130, 70, 52, np.array([1.0, 0.08, 0.62]) * 5.0),
        (410, 360, 120, 20, np.array([1.0, 0.42, 0.05]) * 4.5),
    ]
    for (x0, y0, bw, bh, c) in signs:
        col[y0:y0 + bh, x0:x0 + bw] = c
        for k in range(0, bw - 12, 18):
            col[y0 + bh // 3:y0 + 2 * bh // 3, x0 + 6 + k:x0 + 12 + k] *= 0.12
    # a few red beacons and white lamps
    for (x0, y0) in [(120, 60), (660, 80), (880, 250), (250, 180)]:
        col[y0:y0 + 3, x0:x0 + 3] = np.array([6.0, 0.30, 0.18])
    for (x0, y0) in [(40, 420), (480, 470), (900, 450), (350, 500)]:
        col[y0:y0 + 4, x0:x0 + 4] = np.array([5.0, 5.2, 5.6])
    return np.clip(col, 0.0, 8.0)


def make_day():
    rng = np.random.default_rng(42)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float64)
    v = yy / (H - 1)
    u = xx / (W - 1)
    col = np.zeros((H, W, 3))
    sky = np.array([0.95, 0.62, 0.42])[None, None, :] * (0.75 + 0.55 * v)[..., None]
    sky += np.array([0.55, 0.34, 0.18]) * np.exp(-((u - 0.24) / 0.10) ** 2 - ((v - 0.18) / 0.12) ** 2)[..., None]
    sky += np.array([14.0, 10.0, 6.0]) * np.exp(-((u - 0.24) / 0.018) ** 2 - ((v - 0.18) / 0.03) ** 2)[..., None]
    col[:] = sky
    horizon = int(0.52 * H)
    ter = np.array([0.86, 0.50, 0.28])[None, None, :] * (0.55 + 0.85 * (1 - v))[..., None]
    ter = ter * (0.85 + 0.3 * rng.random((H, W, 1)))
    col[horizon:] = ter[horizon:]
    for i in range(18):
        bw, bh = int(rng.integers(30, 120)), int(rng.integers(14, 70))
        x0 = int(rng.integers(0, W - bw))
        y0 = horizon - int(rng.integers(-10, 40))
        bright = rng.random() < 0.4
        col[y0:y0 + bh, x0:x0 + bw] = (np.array([0.75, 0.74, 0.78]) if bright else np.array([0.14, 0.13, 0.12])) * (0.9 + 0.5 * rng.random())
    for _ in range(60):
        gx, gy = int(rng.integers(0, W - 3)), int(rng.integers(horizon, H - 3))
        col[gy:gy + 2, gx:gx + 2] = np.array([3.4, 3.2, 2.9])
    return np.clip(col, 0.0, 16.0)


# ── shared front end: approximate UnrealBloomPass (frame + strength * blur(max(frame - thr, 0))) ──
def gaussian_blur(img, sigma):
    pad = int(math.ceil(sigma * 3)) + 1
    x = np.pad(img, ((pad, pad), (pad, pad), (0, 0)), mode="edge")
    for axis in (0, 1):
        n = x.shape[axis]
        f = np.fft.rfftfreq(n)
        g = np.exp(-2.0 * (np.pi * f * sigma) ** 2)
        shape = [1, 1, 1]
        shape[axis] = len(g)
        x = np.fft.irfft(np.fft.rfft(x, axis=axis) * g.reshape(shape), n=n, axis=axis)
    return x[pad:-pad, pad:-pad, :]


def bloom_approx(frame, thr, strength, sigma=10.0):
    hi = np.clip(frame - thr, 0.0, 24.0)
    return frame + strength * gaussian_blur(hi, sigma)


def shift_bilinear(img, dx, dy):
    """Sample img at (row + dy, col + dx) with bilinear interpolation and edge clamp."""
    h, w = img.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float64)
    sy = np.clip(yy + dy, 0.0, h - 1.0001)
    sx = np.clip(xx + dx, 0.0, w - 1.0001)
    y0 = np.floor(sy).astype(int); x0 = np.floor(sx).astype(int)
    fy = (sy - y0)[..., None]; fx = (sx - x0)[..., None]
    y1 = np.minimum(y0 + 1, h - 1); x1 = np.minimum(x0 + 1, w - 1)
    top = img[y0, x0] * (1 - fx) + img[y0, x1] * fx
    bot = img[y1, x0] * (1 - fx) + img[y1, x1] * fx
    return top * (1 - fy) + bot * fy


# ── shader math ports ───────────────────────────────────────────────────────────────────────────
def radial_ca(frame, ca_amt, storm=0.0):
    """FINAL: col.rb = (tDiffuse(uv+shift).r, tDiffuse(uv-shift).b), shift = fromCenter * caTot."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float64)
    uvy = 1.0 - (yy + 0.5) / H   # WebGL uv.y is up
    uvx = (xx + 0.5) / W
    fx = uvx - 0.5
    fy = uvy - 0.5
    r2 = fx * fx + fy * fy
    ca_tot = ca_amt * (0.5 + r2 * 2.5) * (1.0 - 0.35 * storm)
    sx = fx * ca_tot * W          # pixels; uv.x * W
    sy = -fy * ca_tot * H         # uv.y up -> array row down
    out = frame.copy()
    out[..., 0] = shift_bilinear(frame, sx, sy)[..., 0]
    out[..., 2] = shift_bilinear(frame, -sx, -sy)[..., 2]
    return out


def extract_streak(frame, thr):
    h2, w2 = H // 2, W // 2
    c = frame[:h2 * 2, :w2 * 2].reshape(h2, 2, w2, 2, 3).mean(axis=(1, 3))
    c = np.clip(c, 0.0, 8.0)
    lum = c @ LUMA
    k = smoothstep(thr, thr * 1.45 + 0.06, lum)
    hi = c * k[..., None]
    hl = hi @ LUMA
    tint = np.array([0.32, 0.74, 1.00])
    return tint[None, None, :] * (hl * 0.55)[..., None] + hi * 0.10


def horizontal_gauss(img, sigma_px):
    pad = int(math.ceil(sigma_px * 4))
    x = np.pad(img, ((0, 0), (pad, pad), (0, 0)), mode="edge")
    n = x.shape[1]
    f = np.fft.rfftfreq(n)
    g = np.exp(-2.0 * (np.pi * f * sigma_px) ** 2)
    y = np.fft.irfft(np.fft.rfft(x, axis=1) * g[None, :, None], n=n, axis=1)
    return y[:, pad:pad + img.shape[1], :]


def streak_texture(frame, thr, steps):
    half = extract_streak(frame, thr)
    # four 9-tap Gaussian passes: variance adds -> sigma_half=2*sqrt(sum(step^2)) scaled to W/2.
    sigma = 2.0 * math.sqrt(float((steps ** 2).sum())) * (W / 2.0 / 960.0)
    half = horizontal_gauss(half, sigma)
    return np.repeat(np.repeat(half, 2, axis=0), 2, axis=1), sigma


def starburst_add(frame, star_amt, star_thr, step_px):
    """R8 starburst block, exact port. Two taps of the bloomed frame at +-step_px on UV-y only."""
    if star_amt <= 1e-4:
        return np.zeros_like(frame)
    s_up = shift_bilinear(frame, 0.0, -step_px)   # uv + sOff  (uv.y up -> row - step)
    s_dn = shift_bilinear(frame, 0.0, +step_px)   # uv - sOff
    l_up = s_up @ LUMA
    l_dn = s_dn @ LUMA
    k_up = smoothstep(star_thr, star_thr * 1.55 + 0.10, l_up)
    k_dn = smoothstep(star_thr, star_thr * 1.55 + 0.10, l_dn)
    s_sum = l_up * k_up + l_dn * k_dn
    s_hi = s_up * k_up[..., None] + s_dn * k_dn[..., None]
    tint = np.array([0.72, 0.88, 1.00])
    return (s_hi * 0.22 + tint[None, None, :] * (s_sum * 0.16)[..., None]) * star_amt


def base_grade(col, night, exposure):
    """The legacy FINAL body that wraps every cyber addition: base split grade + vignette + grain."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float64)
    uvx, uvy = (xx + 0.5) / W, (yy + 0.5) / H
    lum = col @ LUMA
    toe = 1.0 - smoothstep(0.02, 0.28, lum)
    warm = mix(np.array([1.06, 1.0, 0.94]), np.array([0.98, 1.0, 1.035]), night)
    cold = mix(np.array([0.77, 0.975, 1.15]), np.array([0.9, 1.0, 1.02]), night)
    mixfac = warm[None, None, :] * (1 - toe[..., None]) + cold[None, None, :] * toe[..., None]
    split = np.maximum(mix(lum[..., None], col, 1.065), 0.0) * mixfac
    split = split + np.array([0.0018, 0.0042, 0.0075]) * toe[..., None]
    out = split
    r2 = (uvx - 0.5) ** 2 + (uvy - 0.5) ** 2
    out = out * np.clip(1.0 - r2 * 0.26 * mix(1.45, 0.85, night), 0.0, 1.5)[..., None]
    g = h12(uvx * W, uvy * H) - 0.5
    out = out + (g * 0.008 * (0.06 + 0.54 * clamp01(lum * 2.4)))[..., None]
    return out


def cyber_tone_r7(col, tone):
    lum = col @ LUMA
    sh = (1.0 - smoothstep(0.015, 0.30, lum)) * tone
    hi = (smoothstep(0.32, 1.05, lum) * tone)
    warm_px = clamp01((col[..., 0] - col[..., 2]) / (np.abs(col[..., 0]) + np.abs(col[..., 2]) + 0.06) + 0.5)
    cool = np.array([0.82, 1.01, 1.20])
    hot = mix(np.array([1.14, 0.88, 1.14])[None, None, :], np.array([1.16, 1.00, 0.78])[None, None, :], smoothstep(0.52, 0.92, warm_px)[..., None])
    t = mix(1.0, cool[None, None, :], (0.90 * sh)[..., None])
    t = t * mix(1.0, hot, (0.85 * hi)[..., None])
    return col * t + np.array([0.0009, 0.0028, 0.0080]) * sh[..., None]


def cyber_tone_r8(col, tone):
    lum = col @ LUMA
    sh = (1.0 - smoothstep(0.015, 0.34, lum)) * tone
    toe = (1.0 - smoothstep(0.0, 0.10, lum)) * tone
    hi = (smoothstep(0.30, 1.00, lum) * tone)
    warm_px = clamp01((col[..., 0] - col[..., 2]) / (np.abs(col[..., 0]) + np.abs(col[..., 2]) + 0.06) + 0.5)
    cool = np.array([0.73, 1.015, 1.33])
    hot = mix(np.array([1.19, 0.82, 1.24])[None, None, :], np.array([1.18, 0.98, 0.70])[None, None, :], smoothstep(0.52, 0.92, warm_px)[..., None])
    t = mix(1.0, cool[None, None, :], (0.98 * sh)[..., None])
    t = t * mix(1.0, hot, (0.92 * hi)[..., None])
    out = col * t
    out = out + np.array([0.0006, 0.0028, 0.0110]) * sh[..., None]
    out = out + np.array([0.0000, 0.0006, 0.0030]) * toe[..., None]
    return out


def scan_block(col, scan_amt, time=1.0):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float64)
    uvx, uvy = (xx + 0.5) / W, (yy + 0.5) / H
    sl = 0.5 + 0.5 * np.sin(uvy * H * 1.5708 + time * 7.0)
    roll = 0.62 + 0.38 * np.sin(uvy * 17.0 - time * 1.6)
    holo = h12(np.floor(uvy * 240.0), np.floor((uvx + time * 0.11) * 48.0)) - 0.5
    dark = scan_amt * 0.72 * sl * roll
    add = holo * scan_amt * 0.28
    out = col * (1.0 - dark[..., None]) + add[..., None]
    return out, np.abs(dark), np.abs(add)


def aces(c, exposure):
    c = c * (exposure / 0.6)
    c = c @ ACES_IN.T
    a = c * (c + 0.0245786) - 0.000090537
    b = c * (0.983729 * c + 0.4329510) + 0.238081
    c = a / b
    c = c @ ACES_OUT.T
    return clamp01(c)


def srgb(x):
    x = clamp01(x)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(x, 1.0 / 2.4) - 0.055)


def stats(disp):
    lum = disp @ LUMA
    dark = lum < 0.12
    return {
        "mean_srgb": round(float(lum.mean() * 255), 3),
        "p99_srgb": round(float(np.percentile(lum, 99) * 255), 2),
        "clip_frac": round(float((disp.max(axis=2) >= 0.985).mean()), 5),
        "mean_rgb": [round(float(disp[..., i].mean() * 255), 2) for i in range(3)],
        "shadow_frac": round(float(dark.mean()), 4),
        "shadow_mean_rgb": [round(float(disp[..., i][dark].mean() * 255), 2) for i in range(3)] if dark.any() else None,
        "shadow_b_over_r": round(float(disp[..., 2][dark].mean() / max(1e-6, disp[..., 0][dark].mean())), 3) if dark.any() else None,
    }


def to_u8(img):
    return (clamp01(img) * 255.0 + 0.5).astype(np.uint8)


def h12_vec(px, py):
    """GLSL h12() vectorised: fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453)."""
    return np.mod(np.sin(px * 12.9898 + py * 78.233) * 43758.5453, 1.0)


def rain_layer(p, cell_dim, seed, slide, px_y):
    """Exact numpy port of FINAL rainLayer(): returns (off_x, off_y, mask, glint) per pixel."""
    gx = p[..., 0] / cell_dim[0]
    gy = p[..., 1] / cell_dim[1]
    idx = np.floor(gx)
    idy = np.floor(gy)
    fx = (gx - idx) * cell_dim[0]
    fy = (gy - idy) * cell_dim[1]
    h1 = h12_vec(idx + seed, idy + seed * 1.37 + 3.1)
    h2 = h12_vec(idx * 1.7 + seed + 11.3, idy * 1.7 + seed * 0.71 + 5.7)
    h3 = h12_vec(idx * 2.3 + seed * 0.53 + 17.9, idy * 2.3 + seed + 23.1)
    sliding = 1.0 if slide > 0.5 else 0.0
    r = mix(0.0045, 0.0095, h3) * mix(0.72, 1.15, sliding)
    cx = (0.16 + 0.68 * h1) * cell_dim[0]
    if sliding > 0.5:
        speed = 0.016 + 0.030 * h2
        fall = np.mod(TIME * speed + h1 * 7.13 + h2 * 3.7, 1.0)
        head_y = mix(0.60, 0.08, fall) * cell_dim[1]
        trail_len = (0.10 + 0.14 * h3) * cell_dim[1]
        fade = smoothstep(0.0, 0.10, fall) * (1.0 - smoothstep(0.88, 1.0, fall))
    else:
        head_y = (0.18 + 0.64 * h2) * cell_dim[1]
        trail_len = np.zeros_like(head_y)
        fade = np.ones_like(head_y)
    dx = fx - cx
    dy = fy - head_y
    q = np.sqrt(dx * dx + dy * dy) / r
    aa = np.clip(1.6 * px_y / r, 0.06, 0.5)
    body = (1.0 - smoothstep(1.0 - aa, 1.0, q)) * fade
    off_x = dx * body * mix(0.85, 1.35, sliding)
    off_y = -dy * body * mix(0.85, 1.35, sliding)
    trail = np.zeros_like(body)
    if sliding > 0.5:
        k = np.clip(dy / np.maximum(trail_len, 0.0001), 0.0, 1.0)
        tw = r * mix(0.42, 0.16, k)
        tm = (1.0 - smoothstep(0.55, 1.0, np.abs(dx) / np.maximum(tw, 0.00001))) * (1.0 - smoothstep(0.80, 1.0, k))
        trail = np.where(dy >= 0.0, tm * fade * (1.0 - body), 0.0)
        off_x = off_x + dx * 0.9 * trail
    ring = body * smoothstep(0.42, 0.92, q)
    cau = body * (1.0 - smoothstep(-0.85, 0.15, dy / np.maximum(r, 0.00001)))
    sd = np.sqrt((dx + 0.36 * r) ** 2 + (dy - 0.40 * r) ** 2) / (r * 0.36)
    glint = ring * 0.50 + cau * 0.42 + body * (1.0 - smoothstep(0.35, 1.0, sd)) * 0.85 + trail * 0.16
    return off_x, off_y, np.maximum(body, trail * 0.65), glint


def _visible_cells(p, mask, cell_dim, thr=0.02):
    hit = mask > thr
    if not hit.any():
        return 0
    ids = np.floor(p[..., 0] / cell_dim[0])[hit] * 1000.0 + np.floor(p[..., 1] / cell_dim[1])[hit]
    return int(np.unique(ids).size)


def rain_lens(col, frame_bloomed, rain_amt, w=1.0):
    """FINAL R9-RAIN block port. Returns (col_out, info). No-op when rain_amt * clamp(w,0,2) <= 0.001."""
    amt = rain_amt * min(max(w, 0.0), 2.0)
    if amt <= 0.001:
        return col, {"weight": round(float(rain_amt), 4), "w": round(float(w), 4),
                     "touched_frac": 0.0, "sliding_visible": 0, "static_visible": 0,
                     "mean_abs_delta_srgb255": 0.0, "max_abs_delta_srgb255": 0.0,
                     "mean_added_linear": 0.0}
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float64)
    uvx = (xx + 0.5) / W
    uvy = 1.0 - (yy + 0.5) / H
    asp = W / H
    p = np.stack([uvx * asp, uvy], axis=-1)
    px = 1.0 / H
    slide_dim = (asp / RAIN_SLIDE[0], 1.0 / RAIN_SLIDE[1])
    still_dim = (asp / RAIN_STILL[0], 1.0 / RAIN_STILL[1])
    s_ox, s_oy, s_m, s_g = rain_layer(p, slide_dim, RAIN_SLIDE[2], 1.0, px)
    t_ox, t_oy, t_m, t_g = rain_layer(p, still_dim, RAIN_STILL[2], 0.0, px)
    off_x = s_ox + t_ox
    off_y = s_oy + t_oy
    rmask = np.maximum(s_m, t_m)
    rglint = s_g + t_g
    touched = rmask > 0.002
    dx_px = (off_x / asp) * W
    dy_px = -off_y * H
    sample = shift_bilinear(frame_bloomed, dx_px, dy_px)
    kmix = np.clip(rmask * amt * 0.80, 0.0, 0.72)
    out = col * (1.0 - kmix[..., None]) + sample * kmix[..., None]
    out = out + np.array([0.60, 0.78, 1.00])[None, None, :] * (rglint * amt * 0.085)[..., None]
    # "restrained" is measured on the display-referred result of the same frame with/without rain.
    d = np.abs(out - col)
    info = {
        "weight": round(float(rain_amt), 4), "w": round(float(w), 4),
        "touched_frac": round(float(touched.mean()), 5),
        "sliding_visible": _visible_cells(p, s_m, slide_dim),
        "static_visible": _visible_cells(p, t_m, still_dim),
        "mean_added_linear": round(float((out - col).mean()), 5),
        "max_added_linear": round(float((out - col).max()), 4),
        "mean_mask": round(float(rmask.mean()), 5),
    }
    return out, info


def chain(frame_bloomed, night, exposure, *, ana, thr, ca, tone_fn, tone, star=0.0, star_thr=2.2,
          scan=0.0, storm=0.0, steps, rain=0.0, rain_w=1.0):
    col = radial_ca(frame_bloomed, ca, storm)
    rain_info = None
    if rain > 0.0:
        col, rain_info = rain_lens(col, frame_bloomed, rain, rain_w)
    col = base_grade(col, night, exposure)
    col = tone_fn(col, tone)
    streak, sig = streak_texture(frame_bloomed, thr, steps)
    col = col + streak * ana
    star_add = starburst_add(frame_bloomed, star, star_thr, STEP * frame_bloomed.shape[0]) if star > 0 else np.zeros_like(col)
    col = col + star_add
    col, dark, add = scan_block(col, scan)
    disp = srgb(aces(col, exposure))
    return disp, {"streak": streak, "star_add": star_add, "scan_dark": dark, "scan_add": add,
                  "rain": rain_info, "streak_sigma_px": sig}


def main():
    os.makedirs(AUDITS, exist_ok=True)
    os.makedirs(PREVIEWS, exist_ok=True)
    report = {"verdict": "PASS", "checks": [], "frames": {}}

    def check(name, cond, detail=""):
        report["checks"].append({"name": name, "ok": bool(cond), "detail": detail})
        if not cond:
            report["verdict"] = "FAIL"

    night_scene = make_night()
    day_scene = make_day()
    night_bloom = bloom_approx(night_scene, 0.42, 0.30, sigma=10.0)
    day_bloom = bloom_approx(day_scene, 6.0, 0.40, sigma=10.0)

    # ── isolated starburst unit tests (portable threshold / tap checks, R9 weight 0.42) ──
    th, tw = 400, 200
    test_frame = np.zeros((th, tw, 3))
    core = np.array([2.0, 4.6, 5.0])   # lum = 4.73 > 2.2
    test_frame[198:203, 98:103] = core
    add_r9 = starburst_add(test_frame, R9_STAR, 2.2, 3.0)
    add_r8 = starburst_add(test_frame, R8_STAR, 2.2, 3.0)
    rows_hit = np.where(add_r9[:, 100, 0] > 1e-6)[0]
    cols_hit = np.where(add_r9[200, :, 0] > 1e-6)[0]
    dim_frame = test_frame * (2.0 / 4.076)
    add_dim = starburst_add(dim_frame, R9_STAR, 2.2, 3.0)
    mid_frame = test_frame * (2.3 / 4.076)
    add_mid = starburst_add(mid_frame, R9_STAR, 2.2, 3.0)
    report["unit_starburst"] = {
        "core_lum": round(float(core @ LUMA), 3), "step_px": 3.0,
        "rows_with_spike": [int(r) for r in rows_hit], "cols_with_spike": [int(c) for c in cols_hit],
        "peak_add_rgb_r9": [round(float(x), 4) for x in add_r9.reshape(-1, 3).max(axis=0)],
        "peak_add_rgb_r8": [round(float(x), 4) for x in add_r8.reshape(-1, 3).max(axis=0)],
        "r9_over_r8_peak": round(float(add_r9.max() / add_r8.max()), 4),
        "dim_core_lum": 2.0, "dim_core_peak_add": round(float(add_dim.max()), 6),
        "mid_core_lum": 2.3, "mid_core_peak_add": round(float(add_mid.max()), 5),
    }
    expect_rows = [195, 196, 197, 198, 199, 201, 202, 203, 204, 205]
    check("unit: two vertical taps hit exactly the core shifted -/+ 3 px (rows 195-199 and 201-205), no centre row, no columns",
          [int(r) for r in rows_hit] == expect_rows and len(cols_hit) == 0,
          f"rows={[int(r) for r in rows_hit]} cols={[int(c) for c in cols_hit]}")
    check("unit: R9 starburst weight 0.42 / R8 0.62 = 0.6774 peak ratio",
          abs(report["unit_starburst"]["r9_over_r8_peak"] - 0.42 / 0.62) < 2e-3,
          str(report["unit_starburst"]["r9_over_r8_peak"]))
    check("unit: core with lum 2.0 (< 2.2) throws no spike", float(add_dim.max()) == 0.0, str(float(add_dim.max())))
    check("unit: core with lum 2.3 (> 2.2) throws a soft-knee spike", 0.0 < float(add_mid.max()) < float(add_r9.max()), f"{float(add_mid.max()):.5f}")
    check("unit: weight 0 (day) adds nothing", float(starburst_add(test_frame, 0.0, 2.2, 3.0).max()) == 0.0)

    # ── night: R8 chain vs R9 chain (same bloomed frame) ──
    r8_n_disp, r8_n = chain(night_bloom, 1.0, 1.11, ana=R8_ANA, thr=R8_THR, ca=R8_CA, tone_fn=cyber_tone_r8,
                            tone=NIGHT_TONE, star=R8_STAR, star_thr=NIGHT_STAR_THR, scan=NIGHT_SCAN,
                            steps=BLUR_STEPS_R8)
    r9_n_disp, r9_n = chain(night_bloom, 1.0, 1.11, ana=R9_ANA * R9_W_ANA, thr=R9_THR, ca=R9_CA, tone_fn=cyber_tone_r8,
                            tone=NIGHT_TONE, star=R9_STAR * R9_W_STAR, star_thr=NIGHT_STAR_THR, scan=NIGHT_SCAN,
                            steps=BLUR_STEPS_R9, rain=R9_RAIN_CLEAR, rain_w=R9_W_RAIN)
    r9_norain_disp, _ = chain(night_bloom, 1.0, 1.11, ana=R9_ANA * R9_W_ANA, thr=R9_THR, ca=R9_CA, tone_fn=cyber_tone_r8,
                              tone=NIGHT_TONE, star=R9_STAR * R9_W_STAR, star_thr=NIGHT_STAR_THR, scan=NIGHT_SCAN,
                              steps=BLUR_STEPS_R9, rain=0.0)
    r9s_disp, r9s_n = chain(night_bloom, 1.0, 1.11, ana=R9_ANA * R9_W_ANA, thr=R9_THR, ca=R9_CA, tone_fn=cyber_tone_r8,
                            tone=NIGHT_TONE, star=R9_STAR * R9_W_STAR, star_thr=NIGHT_STAR_THR, scan=NIGHT_SCAN,
                            steps=BLUR_STEPS_R9, rain=R9_RAIN_STORM, rain_w=R9_W_RAIN)
    s_r8_n, s_r9_n = stats(r8_n_disp), stats(r9_n_disp)
    s_r9_norain = stats(r9_norain_disp)

    def streak_metrics(res, weight, steps):
        return {
            "mean_linear": round(float(res["streak"].mean()), 5),
            "max_linear": round(float(res["streak"].max()), 4),
            "added_mean_linear": round(float((res["streak"] * weight).mean()), 5),
            "added_max_linear": round(float((res["streak"] * weight).max()), 4),
            "sigma_px_half_at_960": round(2.0 * math.sqrt(float((steps ** 2).sum())), 2),
            "sigma_frac_width": round(2.0 * math.sqrt(float((steps ** 2).sum())) / 960.0, 5),
        }

    star8 = r8_n["star_add"]; star9 = r9_n["star_add"]
    report["frames"]["night"] = {
        "curves": {"r8": {"ana": R8_ANA, "thr": R8_THR, "ca": R8_CA, "star": R8_STAR},
                   "r9": {"ana": R9_ANA, "thr": R9_THR, "ca": R9_CA, "star": R9_STAR,
                          "rain": R9_RAIN_CLEAR, "uAnaW": R9_W_ANA, "uStarW": R9_W_STAR, "uRainLensW": R9_W_RAIN}},
        "r8": s_r8_n, "r9": s_r9_n, "r9_no_rain": s_r9_norain,
        "streak": {"r8": streak_metrics(r8_n, R8_ANA, BLUR_STEPS_R8), "r9": streak_metrics(r9_n, R9_ANA, BLUR_STEPS_R9)},
        "starburst_added": {
            "r8_mean_linear": round(float(star8.mean()), 5), "r9_mean_linear": round(float(star9.mean()), 5),
            "r8_max_linear": round(float(star8.max()), 4), "r9_max_linear": round(float(star9.max()), 4),
            "mean_ratio": round(float(star9.mean() / max(star8.mean(), 1e-12)), 4),
            "max_ratio": round(float(star9.max() / max(star8.max(), 1e-12)), 4),
            "r9_pixel_frac": round(float((star9.max(axis=2) > 1e-5).mean()), 5),
        },
        "rain": {
            "clear": r9_n["rain"],
            "storm": r9s_n["rain"],
            "mean_abs_delta_srgb255": round(float(np.abs(r9_n_disp - r9_norain_disp).mean() * 255.0), 4),
            "max_abs_delta_srgb255": round(float(np.abs(r9_n_disp - r9_norain_disp).max() * 255.0), 3),
            "mean_srgb_delta_255": round(float(s_r9_n["mean_srgb"] - s_r9_norain["mean_srgb"]), 4),
        },
        "scan_worst_case_linear": round(float(r9_n["scan_dark"].max() + r9_n["scan_add"].max()), 5),
    }

    # ── day: R8 chain vs R9 chain (both day weights; the wet-glass block stays off by day) ──
    r8_d_disp, r8_d = chain(day_bloom, 0.0, 0.99, ana=DAY_ANA, thr=DAY_THR, ca=0.0, tone_fn=cyber_tone_r8,
                            tone=DAY_TONE, star=0.0, scan=0.0, steps=BLUR_STEPS_R8)
    r9_d_disp, r9_d = chain(day_bloom, 0.0, 0.99, ana=DAY_ANA, thr=DAY_THR, ca=0.0, tone_fn=cyber_tone_r8,
                            tone=DAY_TONE, star=0.0, scan=0.0, steps=BLUR_STEPS_R9, rain=0.0)
    s_r8_d, s_r9_d = stats(r8_d_disp), stats(r9_d_disp)
    day_abs = np.abs(r8_d_disp - r9_d_disp) * 255.0
    day_max_diff = float(day_abs.max())
    day_mean_abs = float(day_abs.mean())
    day_changed_frac = float((day_abs.max(axis=2) > 0.5).mean())
    report["frames"]["day"] = {
        "curves": {"ana": DAY_ANA, "thr": DAY_THR, "ca": 0.0, "tone": DAY_TONE, "scan": 0.0, "star": 0.0, "rain": 0.0},
        "r8": s_r8_d, "r9": s_r9_d,
        "max_abs_diff_255": round(day_max_diff, 4),
        "mean_abs_diff_255": round(day_mean_abs, 4),
        "changed_frac_gt_0p5": round(day_changed_frac, 5),
        "mean_delta_255": round(s_r9_d["mean_srgb"] - s_r8_d["mean_srgb"], 4),
    }

    # ── assertions ──
    n = report["frames"]["night"]
    check("night: R9 anamorphic weight = 0.48 (R8 0.80) and threshold = 0.95 (R8 0.55)",
          abs(R9_ANA - 0.48) < 1e-9 and abs(R9_THR - 0.95) < 1e-9, f"{R9_ANA}/{R9_THR}")
    check("night: R9 blur sigma 0.0280 of width (R8 0.0501); half-res sigma 26.9 px @960",
          abs(n["streak"]["r9"]["sigma_frac_width"] - 0.02802) < 0.0005 and
          abs(n["streak"]["r8"]["sigma_frac_width"] - 0.05014) < 0.0005,
          f"R8 {n['streak']['r8']['sigma_frac_width']} -> R9 {n['streak']['r9']['sigma_frac_width']}")
    check("night: R9 anamorphic energy is much lower than R8 (mean added < 0.62x R8)",
          n["streak"]["r9"]["added_mean_linear"] < n["streak"]["r8"]["added_mean_linear"] * 0.62,
          f"R8 {n['streak']['r8']['added_mean_linear']} -> R9 {n['streak']['r9']['added_mean_linear']} ({n['streak']['r9']['added_mean_linear']/n['streak']['r8']['added_mean_linear']:.3f}x)")
    check("night: R9 anamorphic peak added < R8 peak added (thin + dimmer bar)",
          n["streak"]["r9"]["added_max_linear"] < n["streak"]["r8"]["added_max_linear"],
          f"R8 {n['streak']['r8']['added_max_linear']} -> R9 {n['streak']['r9']['added_max_linear']}")
    check("night: CA = 0.0020 (R8 0.0026)", abs(R9_CA - 0.0020) < 1e-9)
    check("night: R9 starburst peak ratio vs R8 in 0.65..0.70 (weight 0.42/0.62)",
          0.65 <= n["starburst_added"]["max_ratio"] <= 0.70, str(n["starburst_added"]["max_ratio"]))
    check("night: R9 starburst stays local (< 12 % of pixels touched)",
          0.0 < n["starburst_added"]["r9_pixel_frac"] < 0.12, str(n["starburst_added"]["r9_pixel_frac"]))
    check("night: R9 frame is not brighter than R8 (mean sRGB)", s_r9_n["mean_srgb"] <= s_r8_n["mean_srgb"],
          f"R8 {s_r8_n['mean_srgb']} -> R9 {s_r9_n['mean_srgb']}")
    check("night: R9 frame does not blow out (clip_frac <= R8 + 0.002)", s_r9_n["clip_frac"] <= s_r8_n["clip_frac"] + 0.002,
          f"R8 {s_r8_n['clip_frac']} -> R9 {s_r9_n['clip_frac']}")
    rain = report["frames"]["night"]["rain"]
    check("rain: clear-night lens touches 0.2..8 % of pixels (restrained bead area)", 0.002 <= rain["clear"]["touched_frac"] <= 0.08, str(rain["clear"]["touched_frac"]))
    check("rain: 18..28 drops visible at t=1.0 (12 sliding + 16 static inventory)",
          18 <= rain["clear"]["sliding_visible"] + rain["clear"]["static_visible"] <= 28,
          f"sliding {rain['clear']['sliding_visible']} + static {rain['clear']['static_visible']}")
    check("rain: restrained on the night frame (mean |delta| < 1.5 / 255)",
          rain["mean_abs_delta_srgb255"] < 1.5, f"{rain['mean_abs_delta_srgb255']} /255")
    storm_over_clear = rain["storm"]["max_added_linear"] / max(rain["clear"]["max_added_linear"], 1e-12)
    check("rain: storm-night weight 1.0 / clear-night 0.55 = 1.818x refracted/glint amplitude",
          1.6 <= storm_over_clear <= 2.0,
          f"max added linear clear {rain['clear']['max_added_linear']} -> storm {rain['storm']['max_added_linear']} ({storm_over_clear:.3f}x)")
    check("day: R9 chain stays within 0.25/255 of R8 on average (all day weights untouched, rain off; only the 0.10 anamorphic trickle bar gets narrower)",
          report["frames"]["day"]["mean_abs_diff_255"] <= 0.25 and report["frames"]["day"]["changed_frac_gt_0p5"] <= 0.02,
          f"mean |diff| {report['frames']['day']['mean_abs_diff_255']}/255, changed {report['frames']['day']['changed_frac_gt_0p5']*100:.2f}% (max {day_max_diff:.2f})")
    check("night: scan worst-case spend <= 0.015 linear", n["scan_worst_case_linear"] <= 0.015, str(n["scan_worst_case_linear"]))

    # ── previews ──
    def save(name, arr_u8):
        Image.fromarray(arr_u8).save(os.path.join(PREVIEWS, name))

    save("r9_night_r8.png", to_u8(r8_n_disp))
    save("r9_night_v3.png", to_u8(r9_n_disp))
    save("r9_night_norain.png", to_u8(r9_norain_disp))
    save("r9_night_compare.png", np.concatenate([to_u8(r8_n_disp), to_u8(r9_n_disp)], axis=1))
    save("r9_night_stormrain.png", to_u8(r9s_disp))
    save("r9_day_compare.png", np.concatenate([to_u8(r8_d_disp), to_u8(r9_d_disp)], axis=1))
    # rain-only display-referred delta (amplified x6 so the beads/trails read on black)
    rain_delta = np.abs(r9_n_disp - r9_norain_disp) * 6.0
    save("r9_rain_delta_x6.png", to_u8(rain_delta))
    # zoom on the region with the most rain-lens pixels: R9 no-rain | R9 with rain, 3x nearest
    diff_mask = np.abs(r9_n_disp - r9_norain_disp).max(axis=2) > 1e-4
    if diff_mask.any():
        ys, xs = np.where(diff_mask)
        cy, cx = int(np.median(ys)), int(np.median(xs))
    else:
        cy, cx = H // 2, W // 2
    y0, y1 = max(0, cy - 80), min(H, cy + 80)
    x0, x1 = max(0, cx - 120), min(W, cx + 120)
    zoom = 3
    def up(img):
        return np.repeat(np.repeat(img, zoom, axis=0), zoom, axis=1)
    c_no = up(to_u8(r9_norain_disp[y0:y1, x0:x1]))
    c_yes = up(to_u8(r9_n_disp[y0:y1, x0:x1]))
    gap = np.zeros((c_no.shape[0], 8, 3), dtype=np.uint8)
    save("r9_rain_zoom.png", np.concatenate([c_no, gap, c_yes], axis=1))
    # anamorphic / star crop around the cyan billboard at (300..450, 250..276): R8 | R9, 3x
    cy2, cx2 = 265, 375
    y0, y1 = cy2 - 60, cy2 + 60
    x0, x1 = cx2 - 100, cx2 + 100
    crop8 = up(to_u8(r8_n_disp[y0:y1, x0:x1]))
    crop9 = up(to_u8(r9_n_disp[y0:y1, x0:x1]))
    gap2 = np.zeros((crop8.shape[0], 8, 3), dtype=np.uint8)
    save("r9_streak_zoom.png", np.concatenate([crop8, gap2, crop9], axis=1))
    # isolated R9 streak + star layers (linear, tonemapped) for the report
    layer = np.clip(r9_n["streak"] * R9_ANA * 1.8 + r9_n["star_add"] * 1.5, 0, 1)
    save("r9_streak_star_night.png", to_u8(srgb(layer)))

    with open(os.path.join(AUDITS, "cyber_sim.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=1)
        f.write("\n")
    print(json.dumps(report, indent=1))
    return 0 if report["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
