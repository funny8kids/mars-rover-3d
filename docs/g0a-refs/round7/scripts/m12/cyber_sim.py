#!/usr/bin/env python3
"""m12 numeric / visual simulation of the Round 7 cyberpunk post additions in out/post.js.

No browser or GPU is available in this VM, so this script ports the added FINAL + AnamorphicPass math
to numpy (ACES + sRGB OETF exactly as three r169 writes them) and runs it on deterministic synthetic
night and day HDR frames:

  * anamorphic streak: 2x2 downsample -> soft threshold at uAnaThreshold -> 4 horizontal Gaussian
    passes with steps 1.4/3.5/9/22 px at 960 half-width (sigma = 0.0501 of frame width) -> add * uAnaStrength
  * cyan/magenta split-tone (exact shader expression)
  * holographic scanline + holo noise (exact shader expression, amplitude <= 0.012)
  * the legacy base split grade / vignette / grain / exposure so before/after are comparable

Outputs audits/cyber_sim.json, previews/{night,day}_{before,after,compare}.png and
previews/streak_night.png. Exit 0/1 by verdict.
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


def clamp01(x):
    return np.clip(x, 0.0, 1.0)


def smoothstep(e0, e1, x):
    t = clamp01((x - e0) / (e1 - e0))
    return t * t * (3.0 - 2.0 * t)


def mix(a, b, t):
    return a + (b - a) * t


def h12(px, py):
    return np.mod(np.sin(px * 12.9898 + py * 78.233 + 1e-9) * 43758.5453, 1.0)


def curves(night, storm=0.0):
    """Mirror of the five exported look curves in out/post.js."""
    n, s = min(1.0, max(0.0, night)), min(1.0, max(0.0, storm))
    ana = mix(0.10, 0.35 + 0.25 * n, n) * (1 - 0.30 * s)
    ca = (0.0008 + 0.0012 * n) * float(smoothstep(0.02, 0.5, n))
    tone = mix(0.12, 1.0, float(smoothstep(0.02, 0.85, n))) * (1 - 0.30 * s)
    scan = 0.014 * float(smoothstep(0.10, 0.85, n)) * (1 - 0.35 * s)
    thr = mix(2.0, 0.8, float(smoothstep(0.0, 1.0, n))) * (1 + 0.25 * s)
    return {"ana": ana, "ca": ca, "tone": tone, "scan": scan, "thr": thr}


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
        # windows: windows HDR 1.2..3.2 in cyan / amber / magenta / white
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
        # dark lettering cut-outs so the sign reads as a sign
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
    # sun disc
    sky += np.array([14.0, 10.0, 6.0]) * np.exp(-((u - 0.24) / 0.018) ** 2 - ((v - 0.18) / 0.03) ** 2)[..., None]
    col[:] = sky
    horizon = int(0.52 * H)
    # sunlit sand / steel terrain: radiance up to ~2.4, with noise and a few specular glints
    ter = np.array([0.86, 0.50, 0.28])[None, None, :] * (0.55 + 0.85 * (1 - v))[..., None]
    ter = ter * (0.85 + 0.3 * rng.random((H, W, 1)))
    col[horizon:] = ter[horizon:]
    # dark hull panels + bright cream structures (the clip-sweep's 3.39 sunlit band)
    for i in range(18):
        bw, bh = int(rng.integers(30, 120)), int(rng.integers(14, 70))
        x0 = int(rng.integers(0, W - bw))
        y0 = horizon - int(rng.integers(-10, 40))
        bright = rng.random() < 0.4
        col[y0:y0 + bh, x0:x0 + bw] = (np.array([0.75, 0.74, 0.78]) if bright else np.array([0.14, 0.13, 0.12])) * (0.9 + 0.5 * rng.random())
    # specular glints
    for _ in range(60):
        gx, gy = int(rng.integers(0, W - 3)), int(rng.integers(horizon, H - 3))
        col[gy:gy + 2, gx:gx + 2] = np.array([3.4, 3.2, 2.9])
    return np.clip(col, 0.0, 16.0)


# ── shader math ports ───────────────────────────────────────────────────────────────────────────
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
    # four 9-tap Gaussian passes with sigma=2 tap units and steps BLUR_STEPS (at 960 px half-width).
    # Variances add: sigma_half = 2 * sqrt(sum(step^2)) scaled to this simulation's half-res width (480).
    sigma = 2.0 * math.sqrt(float((BLUR_STEPS ** 2).sum())) * (W / 2.0 / 960.0)
    half = horizontal_gauss(half, sigma)
    return np.repeat(np.repeat(half, 2, axis=0), 2, axis=1), sigma


def base_grade(col, night, exposure):
    """The legacy FINAL body (before the Round 7 additions): base split grade + vignette + grain."""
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


def cyber_tone(col, tone):
    lum = col @ LUMA
    sh = (1.0 - smoothstep(0.015, 0.30, lum)) * tone
    hi = (smoothstep(0.32, 1.05, lum) * tone)
    warm_px = clamp01((col[..., 0] - col[..., 2]) / (np.abs(col[..., 0]) + np.abs(col[..., 2]) + 0.06) + 0.5)
    cool = np.array([0.82, 1.01, 1.20])
    hot = mix(np.array([1.14, 0.88, 1.14])[None, None, :], np.array([1.16, 1.00, 0.78])[None, None, :], smoothstep(0.52, 0.92, warm_px)[..., None])
    t = mix(1.0, cool[None, None, :], (0.90 * sh)[..., None])
    t = t * mix(1.0, hot, (0.85 * hi)[..., None])
    out = col * t + np.array([0.0009, 0.0028, 0.0080]) * sh[..., None]
    return out, sh, hi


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
    return {
        "mean_srgb": round(float(lum.mean() * 255), 3),
        "p99_srgb": round(float(np.percentile(lum, 99) * 255), 2),
        "clip_frac": round(float((disp.max(axis=2) >= 0.985).mean()), 5),
        "mean_rgb": [round(float(disp[..., i].mean() * 255), 2) for i in range(3)],
    }


def to_u8(img):
    return (clamp01(img) * 255.0 + 0.5).astype(np.uint8)


def main():
    os.makedirs(AUDITS, exist_ok=True)
    os.makedirs(PREVIEWS, exist_ok=True)
    report = {"verdict": "PASS", "checks": [], "frames": {}}

    def check(name, cond, detail=""):
        report["checks"].append({"name": name, "ok": bool(cond), "detail": detail})
        if not cond:
            report["verdict"] = "FAIL"

    night_frame = make_night()
    day_frame = make_day()

    # ── night ──
    cn = curves(1.0, 0.0)
    night_base = base_grade(night_frame, 1.0, 1.11)
    streak_n, sigma_half = streak_texture(night_frame, cn["thr"])
    night_toned, sh_n, hi_n = cyber_tone(night_base, cn["tone"])
    night_ana = night_toned + streak_n * cn["ana"]
    night_scan, dark_n, add_n = scan_block(night_ana, cn["scan"])
    night_disp_before = srgb(aces(night_base, 1.11))
    night_disp_after = srgb(aces(night_scan, 1.11))
    before_n, after_n = stats(night_disp_before), stats(night_disp_after)

    # ── day ──
    cd = curves(0.0, 0.0)
    day_base = base_grade(day_frame, 0.0, 0.99)
    streak_d, _ = streak_texture(day_frame, cd["thr"])
    day_toned, sh_d, hi_d = cyber_tone(day_base, cd["tone"])
    day_ana = day_toned + streak_d * cd["ana"]
    day_scan, dark_d, add_d = scan_block(day_ana, cd["scan"])
    day_disp_before = srgb(aces(day_base, 0.99))
    day_disp_after = srgb(aces(day_scan, 0.99))
    before_d, after_d = stats(day_disp_before), stats(day_disp_after)

    # ── numbers ──
    an = {
        "curves": {k: round(v, 6) for k, v in cn.items()},
        "before": before_n, "after": after_n,
        "streak_mean_linear": round(float(streak_n.mean()), 5),
        "streak_max_linear": round(float(streak_n.max()), 4),
        "anamorphic_added_mean_linear": round(float((streak_n * cn["ana"]).mean()), 5),
        "anamorphic_added_max_linear": round(float((streak_n * cn["ana"]).max()), 4),
        "tone_shadow_weight_max": round(float(sh_n.max()), 4),
        "tone_high_weight_max": round(float(hi_n.max()), 4),
        "scan_dark_max_linear": round(float(dark_n.max()), 5),
        "scan_add_max_linear": round(float(add_n.max()), 5),
        "scan_worst_case_linear": round(float(dark_n.max() + add_n.max()), 5),
        "chromatic": {"day": round(curves(0, 0)["ca"], 6), "night": round(cn["ca"], 6),
                      "shift_px_at_1920_mid_edge": round(0.5 * (0.5 + 0.25 * 2.5) * cn["ca"] * 1920, 3),
                      "shift_px_at_1920_corner": round(0.5 * (0.5 + 0.5 * 2.5) * cn["ca"] * 1920, 3)},
        "blur_sigma_half_px_at_960": round(sigma_half * (960.0 / (W / 2.0)), 2),
        "blur_sigma_frac_width": round(sigma_half / (W / 2.0), 4),
    }
    ad = {
        "curves": {k: round(v, 6) for k, v in cd.items()},
        "before": before_d, "after": after_d,
        "streak_mean_linear": round(float(streak_d.mean()), 5),
        "streak_max_linear": round(float(streak_d.max()), 4),
        "anamorphic_added_mean_linear": round(float((streak_d * cd["ana"]).mean()), 5),
        "anamorphic_added_max_linear": round(float((streak_d * cd["ana"]).max()), 4),
        "scan_worst_case_linear": round(float(dark_d.max() + add_d.max()), 6),
    }
    report["frames"]["night"] = an
    report["frames"]["day"] = ad

    # ── assertions ──
    check("night anamorphic strength inside 0.35..0.60", 0.35 <= cn["ana"] <= 0.60, str(cn["ana"]))
    check("night CA amount inside 0.0008..0.002", 0.0008 <= cn["ca"] <= 0.002, str(cn["ca"]))
    check("night scan spend <= 0.015 linear", an["scan_worst_case_linear"] <= 0.015, str(an["scan_worst_case_linear"]))
    check("night streak reaches the frame (max added linear > 0.25)", an["anamorphic_added_max_linear"] > 0.25, str(an["anamorphic_added_max_linear"]))
    check("night streak is visible in the tone-mapped mean (after > before)", after_n["mean_srgb"] > before_n["mean_srgb"] + 0.05, f"{before_n['mean_srgb']} -> {after_n['mean_srgb']}")
    check("night frame does not blow out (clip_frac after <= before + 0.01)", after_n["clip_frac"] <= before_n["clip_frac"] + 0.01, f"{before_n['clip_frac']} -> {after_n['clip_frac']}")
    check("day anamorphic strength == 0.10", abs(cd["ana"] - 0.10) < 1e-9, str(cd["ana"]))
    check("day CA amount == 0", cd["ca"] == 0.0, str(cd["ca"]))
    check("day scan amount == 0", cd["scan"] == 0.0, str(cd["scan"]))
    check("day frame does not blow out (clip_frac delta <= 0.002)", after_d["clip_frac"] <= before_d["clip_frac"] + 0.002, f"{before_d['clip_frac']} -> {after_d['clip_frac']}")
    check("day mean luma shift <= 2.0 / 255", abs(after_d["mean_srgb"] - before_d["mean_srgb"]) <= 2.0, f"{before_d['mean_srgb']} -> {after_d['mean_srgb']}")

    # ── previews ──
    Image.fromarray(to_u8(night_disp_before)).save(os.path.join(PREVIEWS, "night_before.png"))
    Image.fromarray(to_u8(night_disp_after)).save(os.path.join(PREVIEWS, "night_after.png"))
    Image.fromarray(to_u8(day_disp_before)).save(os.path.join(PREVIEWS, "day_before.png"))
    Image.fromarray(to_u8(day_disp_after)).save(os.path.join(PREVIEWS, "day_after.png"))
    Image.fromarray(np.concatenate([to_u8(night_disp_before), to_u8(night_disp_after)], axis=1)).save(os.path.join(PREVIEWS, "night_compare.png"))
    Image.fromarray(np.concatenate([to_u8(day_disp_before), to_u8(day_disp_after)], axis=1)).save(os.path.join(PREVIEWS, "day_compare.png"))
    streak_vis = np.clip(streak_n * cn["ana"] * 1.6, 0, 1)
    Image.fromarray(to_u8(srgb(streak_vis))).save(os.path.join(PREVIEWS, "streak_night.png"))

    with open(os.path.join(AUDITS, "cyber_sim.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=1)
        f.write("\n")
    print(json.dumps(report, indent=1))
    return 0 if report["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
