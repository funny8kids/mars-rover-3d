#!/usr/bin/env python3
"""Shared color model for m7 post.js v4 prediction.

Implements the exact three.js r169 ACESFilmicToneMapping + sRGB transfer (and inverse) so a final
8-bit preview can be converted back to an estimate of the pre-tone-map linear HDR frame, run
through the R9 cyber grade and a candidate R10 grade, and re-tonemapped. Used by predict_grade.py
and selftest numeric tables.
"""
import numpy as np

# three.js r169 ACESFilmicToneMapping matrices (column-major in GLSL -> rows here)
ACES_IN = np.array([
    [0.59719, 0.35458, 0.04823],
    [0.07600, 0.90834, 0.01566],
    [0.02840, 0.13383, 0.83777],
], dtype=np.float32)
ACES_OUT = np.array([
    [1.60475, -0.53108, -0.07367],
    [-0.10208, 1.10813, -0.00605],
    [-0.00327, -0.07276, 1.07602],
], dtype=np.float32)


def srgb_to_linear(u):
    u = np.clip(u, 0.0, 1.0)
    return np.where(u <= 0.04045, u / 12.92, ((u + 0.055) / 1.055) ** 2.4)


def linear_to_srgb(u):
    u = np.clip(u, 0.0, 1.0)
    return np.where(u <= 0.0031308, u * 12.92, 1.055 * np.power(u, 1.0 / 2.4) - 0.055)


def rrt_fit(v):
    return (v * (v + 0.0245786) - 0.000090537) / (v * (0.983729 * v + 0.4329510) + 0.238081)


def rrt_inv(y):
    """Analytic inverse of RRTAndODTFit on [0,1): positive root of the quadratic."""
    y = np.clip(y, 0.0, 1.0 / 0.983729 - 1e-6)
    A = 1.0 - 0.983729 * y
    B = 0.0245786 - 0.4329510 * y
    C = -0.000090537 - 0.238081 * y
    return (-B + np.sqrt(np.maximum(B * B - 4.0 * A * C, 0.0))) / (2.0 * A)


def aces_forward(rgb, exposure):
    """rgb: linear HDR (N,3). Returns display-linear [0,1] after ACES."""
    x = rgb * (exposure / 0.6)
    x = x @ ACES_IN.T
    x = rrt_fit(x)
    x = x @ ACES_OUT.T
    return np.clip(x, 0.0, 1.0)


def aces_inverse(disp, exposure):
    """disp: display-linear [0,1]. Returns estimated linear HDR pre-tonemap."""
    y = np.clip(disp, 0.0, 1.0 - 1e-7)
    # invert output matrix: ACES_OUT * fit = y
    v = y @ np.linalg.inv(ACES_OUT).T
    v = np.clip(v, rrt_fit(0.0), rrt_fit(64.0))
    f = rrt_inv(v)
    x = f @ np.linalg.inv(ACES_IN).T
    return x * (0.6 / exposure)


# ── R9 cyber grade (mirrors FINAL shader exactly, per pixel) ─────────────────────────────────────
def grade_r9(col, night=1.0, storm=0.0, cybertone=1.0):
    """col: (N,3) linear HDR after base split (uGrade=1). Returns col after the R9 cyber block."""
    r, g, b = col[:, 0], col[:, 1], col[:, 2]
    cLum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    shW = 1.0 - smoothstep(0.015, 0.34, cLum)
    toeW = 1.0 - smoothstep(0.0, 0.10, cLum)
    hiW = smoothstep(0.30, 1.00, cLum)
    warmPix = np.clip((r - b) / (np.abs(r) + np.abs(b) + 0.06) + 0.5, 0.0, 1.0)
    cool = np.array([0.73, 1.015, 1.33])
    hotA = np.array([1.19, 0.82, 1.24])
    hotB = np.array([1.18, 0.98, 0.70])
    w = smoothstep(0.52, 0.92, warmPix)[:, None]
    hot = hotA[None, :] * (1 - w) + hotB[None, :] * w
    ctint = (1.0 + (cool[None, :] - 1.0) * (0.98 * shW * cybertone)[:, None])
    ctint *= (1.0 + (hot - 1.0) * (0.92 * hiW * cybertone)[:, None])
    out = col * ctint
    out[:, 0] += 0.0006 * (shW * cybertone)
    out[:, 1] += 0.0028 * (shW * cybertone)
    out[:, 2] += 0.0110 * (shW * cybertone)
    out[:, 1] += 0.0006 * (toeW * cybertone)
    out[:, 2] += 0.0030 * (toeW * cybertone)
    return out


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def invert_grade(old_fn, col_after, **kw):
    """Fixed-point inverse of a multiplicative+additive grade: find col_pre with old_fn(col_pre)=col_after."""
    x = col_after.copy()
    for _ in range(7):
        y = old_fn(x, **kw)
        x = x * (col_after / np.maximum(y, 1e-6))
    return x
