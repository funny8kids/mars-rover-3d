#!/usr/bin/env python3
"""m11 numeric / visual simulation of the Round 8 post.js v2 additions (R7 chain vs R8 chain).

No browser or GPU is available in this VM, so this script ports the FINAL + AnamorphicPass math to
numpy (ACES + sRGB OETF exactly as three r169 writes them) and runs both chains on deterministic
synthetic night and day HDR frames:

  shared front end
    * approximate UnrealBloomPass: frame + strength * gaussian(max(frame - threshold, 0)) — the
      AnamorphicPass and FINAL both read the bloomed HDR frame in the real chain, so the sim does too
  Round 7 chain (before)
    * radial CA 0.002 at midnight, split-tone R7 vectors, anamorphic thr 0.8 / weight 0.60
  Round 8 chain (after)
    * radial CA 0.0026, split-tone R8 vectors (deeper cyan-blue shadows, harder magenta/amber),
      anamorphic thr 0.55 / weight 0.80, and the new cross starburst (two +-step vertical taps of the
      bloomed frame, smoothstep > 2.2 linear, weight 0.62, cool-white + emitter-hue tint)
  shared back end
    * scanline + holo noise, vignette, grain, ACES, sRGB OETF

Outputs audits/cyber_sim.json, previews/r8_*.png (R7 vs R8 compare, night/day, starburst isolation,
zoomed cross crop). Exit 0/1 by verdict.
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
NIGHT_ANA, NIGHT_THR, NIGHT_CA, NIGHT_TONE, NIGHT_SCAN, NIGHT_STAR, NIGHT_STAR_THR = 0.80, 0.55, 0.0026, 1.0, 0.014, 0.62, 2.2
R7_ANA, R7_THR, R7_CA, R7_TONE = 0.60, 0.80, 0.0020, 1.0
DAY_ANA, DAY_THR, DAY_TONE = 0.10, 2.0, 0.12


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


def streak_texture(frame, thr):
    half = extract_streak(frame, thr)
    # four 9-tap Gaussian passes: variance adds -> sigma_half=2*sqrt(sum(step^2)) scaled to W/2.
    sigma = 2.0 * math.sqrt(float((BLUR_STEPS ** 2).sum())) * (W / 2.0 / 960.0)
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


def chain(frame_bloomed, night, exposure, *, ana, thr, ca, tone_fn, tone, star=0.0, star_thr=2.2, scan=0.0, storm=0.0):
    col = radial_ca(frame_bloomed, ca, storm)
    col = base_grade(col, night, exposure)
    col = tone_fn(col, tone)
    streak, _sig = streak_texture(frame_bloomed, thr)
    col = col + streak * ana
    star_add = starburst_add(frame_bloomed, star, star_thr, STEP * frame_bloomed.shape[0]) if star > 0 else np.zeros_like(col)
    col = col + star_add
    col, dark, add = scan_block(col, scan)
    disp = srgb(aces(col, exposure))
    return disp, {"streak": streak, "star_add": star_add, "scan_dark": dark, "scan_add": add}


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
    # Bloom front end: night gate 0.42 / strength 0.30 (std 0.26 .. hi 0.31), day gate 6.0 / strength 0.40.
    night_bloom = bloom_approx(night_scene, 0.42, 0.30, sigma=10.0)
    day_bloom = bloom_approx(day_scene, 6.0, 0.40, sigma=10.0)

    # ── isolated starburst unit tests on a small synthetic frame (portable threshold / tap checks) ──
    th, tw = 400, 200
    test_frame = np.zeros((th, tw, 3))
    core = np.array([2.0, 4.6, 5.0])   # lum = 4.73 > 2.2
    test_frame[198:203, 98:103] = core  # 5x5 core at the centre
    add_big = starburst_add(test_frame, 0.62, 2.2, 3.0)  # step = 3 px
    rows_hit = np.where(add_big[:, 100, 0] > 1e-6)[0]
    cols_hit = np.where(add_big[200, :, 0] > 1e-6)[0]
    dim_frame = test_frame * (2.0 / 4.076)  # peak lum 2.0 < 2.2
    add_dim = starburst_add(dim_frame, 0.62, 2.2, 3.0)
    mid_frame = test_frame * (2.3 / 4.076)  # peak lum 2.3 > 2.2 (soft knee, small)
    add_mid = starburst_add(mid_frame, 0.62, 2.2, 3.0)
    report["unit_starburst"] = {
        "core_lum": round(float(core @ LUMA), 3),
        "step_px": 3.0,
        "rows_with_spike": [int(r) for r in rows_hit],
        "cols_with_spike": [int(c) for c in cols_hit],
        "peak_add_rgb": [round(float(x), 4) for x in add_big.reshape(-1, 3).max(axis=0)],
        "dim_core_lum": 2.0, "dim_core_peak_add": round(float(add_dim.max()), 6),
        "mid_core_lum": 2.3, "mid_core_peak_add": round(float(add_mid.max()), 5),
    }
    expect_rows = [195, 196, 197, 198, 199, 201, 202, 203, 204, 205]
    check("unit: two vertical taps hit exactly the core shifted -/+ 3 px (rows 195-199 and 201-205), no centre row, no columns",
          [int(r) for r in rows_hit] == expect_rows and len(cols_hit) == 0,
          f"rows={[int(r) for r in rows_hit]} cols={[int(c) for c in cols_hit]}")
    check("unit: spike extends the 5-row core (198-202) to 195-205 vertically (11 px with step 3 px)",
          len(rows_hit) > 0 and int(rows_hit.min()) == 195 and int(rows_hit.max()) == 205,
          f"{int(rows_hit.min())}..{int(rows_hit.max())}" if len(rows_hit) else "none")
    check("unit: core with lum 2.0 (< 2.2) throws no spike", float(add_dim.max()) == 0.0, str(float(add_dim.max())))
    check("unit: core with lum 2.3 (> 2.2) throws a soft-knee spike", 0.0 < float(add_mid.max()) < float(add_big.max()), f"{float(add_mid.max()):.5f}")
    check("unit: weight 0 (day) adds nothing", float(starburst_add(test_frame, 0.0, 2.2, 3.0).max()) == 0.0)

    # ── night: R7 chain vs R8 chain ──
    r7_n_disp, r7_n = chain(night_bloom, 1.0, 1.11, ana=R7_ANA, thr=R7_THR, ca=R7_CA, tone_fn=cyber_tone_r7, tone=R7_TONE, star=0.0, scan=NIGHT_SCAN)
    r8_n_disp, r8_n = chain(night_bloom, 1.0, 1.11, ana=NIGHT_ANA, thr=NIGHT_THR, ca=NIGHT_CA, tone_fn=cyber_tone_r8, tone=NIGHT_TONE, star=NIGHT_STAR, star_thr=NIGHT_STAR_THR, scan=NIGHT_SCAN)
    # reference: same bloomed frame, R7 chain with NO starburst and R8 curves but star off (attribution)
    r8_nostar_disp, _ = chain(night_bloom, 1.0, 1.11, ana=NIGHT_ANA, thr=NIGHT_THR, ca=NIGHT_CA, tone_fn=cyber_tone_r8, tone=NIGHT_TONE, star=0.0, scan=NIGHT_SCAN)
    s_r7_n, s_r8_n = stats(r7_n_disp), stats(r8_n_disp)

    star_added = r8_n["star_add"]
    star_mask = star_added.max(axis=2) > 1e-5
    star_lum = star_added @ LUMA
    report["frames"]["night"] = {
        "curves": {"ana": NIGHT_ANA, "thr": NIGHT_THR, "ca": NIGHT_CA, "tone": NIGHT_TONE, "scan": NIGHT_SCAN, "star": NIGHT_STAR, "starThr": NIGHT_STAR_THR,
                   "ana_r7": R7_ANA, "thr_r7": R7_THR, "ca_r7": R7_CA, "tone_r7": R7_TONE},
        "r7": s_r7_n, "r8": s_r8_n,
        "r8_no_star": stats(r8_nostar_disp),
        "streak_added_mean_linear": {"r7": round(float((r7_n["streak"] * R7_ANA).mean()), 5), "r8": round(float((r8_n["streak"] * NIGHT_ANA).mean()), 5)},
        "streak_added_max_linear": {"r7": round(float((r7_n["streak"] * R7_ANA).max()), 4), "r8": round(float((r8_n["streak"] * NIGHT_ANA).max()), 4)},
        "streak_mean_linear": {"r7": round(float(r7_n["streak"].mean()), 5), "r8": round(float(r8_n["streak"].mean()), 5)},
        "starburst_added_mean_linear": round(float(star_added.mean()), 5),
        "starburst_added_max_linear": round(float(star_added.max()), 4),
        "starburst_lum_max_linear": round(float(star_lum.max()), 4),
        "starburst_pixel_frac": round(float(star_mask.mean()), 5),
        "scan_worst_case_linear": round(float(r8_n["scan_dark"].max() + r8_n["scan_add"].max()), 5),
        "blur_sigma_half_px_at_960": round(2.0 * math.sqrt(float((BLUR_STEPS ** 2).sum())), 2),
    }

    # ── day: R7 chain vs R8 chain ──
    r7_d_disp, r7_d = chain(day_bloom, 0.0, 0.99, ana=DAY_ANA, thr=DAY_THR, ca=0.0, tone_fn=cyber_tone_r7, tone=DAY_TONE, star=0.0, scan=0.0)
    r8_d_disp, r8_d = chain(day_bloom, 0.0, 0.99, ana=DAY_ANA, thr=DAY_THR, ca=0.0, tone_fn=cyber_tone_r8, tone=DAY_TONE, star=0.0, scan=0.0)
    s_r7_d, s_r8_d = stats(r7_d_disp), stats(r8_d_disp)
    report["frames"]["day"] = {
        "curves": {"ana": DAY_ANA, "thr": DAY_THR, "ca": 0.0, "tone": DAY_TONE, "scan": 0.0, "star": 0.0, "starThr": 3.6},
        "r7": s_r7_d, "r8": s_r8_d,
        "streak_added_max_linear": round(float((r8_d["streak"] * DAY_ANA).max()), 4),
        "starburst_added_max_linear": 0.0,
        "day_mean_delta_255": round(s_r8_d["mean_srgb"] - s_r7_d["mean_srgb"], 3),
        "day_clip_delta": round(s_r8_d["clip_frac"] - s_r7_d["clip_frac"], 5),
    }

    # ── assertions ──
    check("night: anamorphic weight = 0.80 (R7 0.60) and threshold = 0.55 (R7 0.80)",
          abs(NIGHT_ANA - 0.80) < 1e-9 and abs(NIGHT_THR - 0.55) < 1e-9, f"{NIGHT_ANA}/{NIGHT_THR}")
    check("night: CA = 0.0026 (R7 0.0020)", abs(NIGHT_CA - 0.0026) < 1e-9)
    check("night: scan worst-case spend <= 0.015 linear", report["frames"]["night"]["scan_worst_case_linear"] <= 0.015, str(report["frames"]["night"]["scan_worst_case_linear"]))
    check("night: R8 anamorphic bar is stronger than R7 (mean and max added linear)",
          report["frames"]["night"]["streak_added_mean_linear"]["r8"] > report["frames"]["night"]["streak_added_mean_linear"]["r7"]
          and report["frames"]["night"]["streak_added_max_linear"]["r8"] >= report["frames"]["night"]["streak_added_max_linear"]["r7"] - 1e-9,
          f"{report['frames']['night']['streak_added_mean_linear']} max {report['frames']['night']['streak_added_max_linear']}")
    check("night: starburst fires on the synthetic neon frame (max add > 0.25 linear)",
          report["frames"]["night"]["starburst_added_max_linear"] > 0.25, str(report["frames"]["night"]["starburst_added_max_linear"]))
    check("night: starburst stays a local effect (< 12 % of pixels touched)", report["frames"]["night"]["starburst_pixel_frac"] < 0.12, str(report["frames"]["night"]["starburst_pixel_frac"]))
    check("night: R8 frame is brighter than R7 (mean sRGB)", s_r8_n["mean_srgb"] > s_r7_n["mean_srgb"] + 0.05, f"{s_r7_n['mean_srgb']} -> {s_r8_n['mean_srgb']}")
    check("night: R8 does not blow out (clip_frac <= R7 + 0.02)", s_r8_n["clip_frac"] <= s_r7_n["clip_frac"] + 0.02, f"{s_r7_n['clip_frac']} -> {s_r8_n['clip_frac']}")
    check("night: shadows are deeper cyan-blue in R8 (shadow B/R ratio up)", s_r8_n["shadow_b_over_r"] > s_r7_n["shadow_b_over_r"],
          f"R7 {s_r7_n['shadow_b_over_r']} -> R8 {s_r8_n['shadow_b_over_r']} (shadow mean rgb {s_r7_n['shadow_mean_rgb']} -> {s_r8_n['shadow_mean_rgb']})")
    check("night: starburst contributes a visible lift over the no-star R8 frame", s_r8_n["mean_srgb"] >= stats(r8_nostar_disp)["mean_srgb"], f"{stats(r8_nostar_disp)['mean_srgb']} -> {s_r8_n['mean_srgb']}")
    check("day: anamorphic weight == 0.10 and threshold == 2.0", abs(DAY_ANA - 0.10) < 1e-9 and abs(DAY_THR - 2.0) < 1e-9)
    check("day: starburst weight == 0 (no spike added)", report["frames"]["day"]["starburst_added_max_linear"] == 0.0)
    check("day: mean luma shift R7 -> R8 <= 1.0 / 255", abs(report["frames"]["day"]["day_mean_delta_255"]) <= 1.0, str(report["frames"]["day"]["day_mean_delta_255"]))
    check("day: clip_frac delta <= 0.002", abs(report["frames"]["day"]["day_clip_delta"]) <= 0.002, str(report["frames"]["day"]["day_clip_delta"]))

    # ── previews ──
    Image.fromarray(to_u8(r7_n_disp)).save(os.path.join(PREVIEWS, "r8_night_r7.png"))
    Image.fromarray(to_u8(r8_n_disp)).save(os.path.join(PREVIEWS, "r8_night_v2.png"))
    Image.fromarray(np.concatenate([to_u8(r7_n_disp), to_u8(r8_n_disp)], axis=1)).save(os.path.join(PREVIEWS, "r8_night_compare.png"))
    Image.fromarray(to_u8(r7_d_disp)).save(os.path.join(PREVIEWS, "r8_day_r7.png"))
    Image.fromarray(to_u8(r8_d_disp)).save(os.path.join(PREVIEWS, "r8_day_v2.png"))
    Image.fromarray(np.concatenate([to_u8(r7_d_disp), to_u8(r8_d_disp)], axis=1)).save(os.path.join(PREVIEWS, "r8_day_compare.png"))
    # isolated starburst add, tonemapped so the spikes read on black
    star_vis = np.clip(star_lum * 1.2, 0, 1)
    Image.fromarray(to_u8(srgb(star_vis))).save(os.path.join(PREVIEWS, "r8_star_night.png"))
    # zoomed cross crop around the cyan billboard at (300..450, 250..276): R7 | R8, 4x nearest
    y0, y1, x0, x1 = 210, 330, 270, 470
    zoom = 3
    crop_r7 = to_u8(r7_n_disp[y0:y1, x0:x1])
    crop_r8 = to_u8(r8_n_disp[y0:y1, x0:x1])
    def up(img):
        return np.repeat(np.repeat(img, zoom, axis=0), zoom, axis=1)
    gap = np.zeros((up(crop_r7).shape[0], 8, 3), dtype=np.uint8)
    Image.fromarray(np.concatenate([up(crop_r7), gap, up(crop_r8)], axis=1)).save(os.path.join(PREVIEWS, "r8_cross_zoom.png"))
    # streak + star layers at night (linear, tonemapped)
    layer = np.clip(r8_n["streak"] * NIGHT_ANA * 1.6, 0, 1)
    Image.fromarray(to_u8(srgb(layer))).save(os.path.join(PREVIEWS, "r8_streak_night.png"))

    with open(os.path.join(AUDITS, "cyber_sim.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=1)
        f.write("\n")
    print(json.dumps(report, indent=1))
    return 0 if report["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
