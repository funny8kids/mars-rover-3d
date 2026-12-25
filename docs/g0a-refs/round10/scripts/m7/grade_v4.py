#!/usr/bin/env python3
"""Exact per-pixel numpy mirror of the R10 FINAL cyber block (post.js v4).

Mirrors every line of the tone block inside `if (uCyberTone > 0.001){ ... }` so the prediction
script and the selftest numeric table speak the same numbers as the shader. All inputs are linear
HDR (N,3); the caller supplies the derived uWarmAmt / uCyberTone and the tuner weights.
"""
import numpy as np


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def warm_amount(night, storm):
    """cyberWhiteBalanceAmount(night, storm) — mirrors out/post.js."""
    n = min(1.0, max(0.0, night))
    s = min(1.0, max(0.0, storm))
    return smoothstep(0.10, 0.80, n) * (1.0 - 0.60 * s)


def tone_weight(night, storm):
    """cyberToneWeight(night, storm) — mirrors out/post.js (R9 unchanged)."""
    n = min(1.0, max(0.0, night))
    s = min(1.0, max(0.0, storm))
    return (0.12 + 0.88 * smoothstep(0.02, 0.85, n)) * (1.0 - 0.30 * s)


def grade_r10(col, cybertone, warm_amt, warm_w=1.0, tone_w=1.0, toe_w=1.0, night=1.0, wb_r=0.040, wb_g=-0.008, wb_b=0.060):
    r, g, b = col[:, 0], col[:, 1], col[:, 2]
    cLum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    shW = 1.0 - smoothstep(0.015, 0.34, cLum)
    toeW = 1.0 - smoothstep(0.0, 0.10, cLum)
    hiW = smoothstep(0.30, 1.00, cLum)
    warmPix = np.clip((r - b) / (np.abs(r) + np.abs(b) + 0.06) + 0.5, 0.0, 1.0)
    magKeep = smoothstep(0.03, 0.18, np.minimum(r, b) - g)
    cyanPix = np.clip((g - r) / (g + r + 0.05), 0.0, 1.0)
    wb = warm_amt * max(0.0, min(2.0, warm_w)) * (1.0 - 0.90 * hiW) * (1.0 - 0.65 * magKeep)
    out = col.copy()
    out[:, 0] = r * (1.0 + wb_r * wb)
    out[:, 1] = g * (1.0 + wb_g * wb)
    out[:, 2] = b * (1.0 - wb_b * wb)
    cool = np.array([0.73, 1.015, 1.33])
    hot_a = np.array([1.19, 0.82, 1.24])
    hot_b = np.array([1.18, 0.98, 0.70])
    w = smoothstep(0.52, 0.92, warmPix)[:, None]
    hot = hot_a[None, :] * (1.0 - w) + hot_b[None, :] * w
    nightGate = float(smoothstep(0.08, 0.70, np.array(night)))
    cyanHi = (smoothstep(0.25, 0.65, cyanPix) * hiW * nightGate)[:, None]
    hot = hot * (1.0 - 0.95 * cyanHi) + np.array([1.01, 0.995, 1.03])[None, :] * (0.95 * cyanHi)
    coolW = 0.98 + (0.75 - 0.98) * nightGate
    ctint = 1.0 + (cool[None, :] - 1.0) * (coolW * shW * cybertone * max(0.0, min(2.0, tone_w)))[:, None]
    ctint *= 1.0 + (hot - 1.0) * (0.92 * hiW * cybertone)[:, None]
    out = out * ctint
    legacy = 1.0 - nightGate
    out[:, 0] += 0.0006 * shW * cybertone * legacy
    out[:, 1] += 0.0028 * shW * cybertone * legacy
    out[:, 2] += 0.0110 * shW * cybertone * legacy
    out[:, 1] += 0.0006 * toeW * cybertone * legacy
    out[:, 2] += 0.0030 * toeW * cybertone * legacy
    toeAmt = cybertone * nightGate * max(0.0, min(2.0, toe_w))
    out[:, 0] += 0.0120 * toeW * toeAmt
    out[:, 1] += 0.0108 * toeW * toeAmt
    out[:, 2] += 0.0078 * toeW * toeAmt
    return out
