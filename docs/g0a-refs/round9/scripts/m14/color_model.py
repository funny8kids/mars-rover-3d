#!/usr/bin/env python3
"""Exact three.js r169 OutputPass transfer functions + inverse, for the m14 offline model.

Forward (OutputPass + WebGLRenderer ACESFilmicToneMapping):
    hdr_linear -> exposure*ACES -> sRGB OETF -> 8-bit PNG
The inverse recovers the pre-OutputPass linear HDR frame where it was not clipped.
Shader constants are copied from node_modules/three/build/three.module.js (r169):
  ACESInputMat / ACESOutputMat column-major in GLSL, RRTAndODTFit, sRGBTransferOETF,
  and renderer.toneMappingExposure = 1.03 + nightF*0.08 - dayF*0.04 (main.js:2601).
"""
from __future__ import annotations
import numpy as np
from pathlib import Path
from PIL import Image

# GLSL mat3 columns (three r169 tonemapping_pars_fragment): each vec3 is a column.
_ACES_IN_COLS = np.array([
    [0.59719, 0.35458, 0.04823],
    [0.07600, 0.90834, 0.01566],
    [0.02840, 0.13383, 0.83777],
], dtype=np.float64)
_ACES_OUT_COLS = np.array([
    [ 1.60475, -0.53108, -0.07367],
    [-0.10208,  1.10813, -0.00605],
    [-0.00327, -0.07276,  1.07602],
], dtype=np.float64)
# np array rows above are the columns of the GLSL matrix -> already the row-major
# matrix that multiplies a column vector. Verify against the shader's known values below.
ACES_IN = _ACES_IN_COLS.copy()
ACES_OUT = _ACES_OUT_COLS.copy()
ACES_IN_INV = np.linalg.inv(ACES_IN)
ACES_OUT_INV = np.linalg.inv(ACES_OUT)

def srgb_oetf(c):
    c = np.clip(c, 0.0, None)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(np.maximum(c, 0.0), 0.41666) - 0.055)

def srgb_eotf(c):
    c = np.clip(c, 0.0, 1.0)
    return np.where(c <= 0.04045, c / 12.92, np.power((c + 0.055) / 1.055, 2.4))

def rrt_odt_fit(v):
    a = v * (v + 0.0245786) - 0.000090537
    b = v * (0.983729 * v + 0.4329510) + 0.238081
    return a / b

def rrt_odt_inv(z):
    # solve z*(0.983729*y^2 + 0.432951*y + 0.238081) = y^2 + 0.0245786*y - 0.000090537
    A = z * 0.983729 - 1.0
    B = z * 0.4329510 - 0.0245786
    C = z * 0.238081 + 0.000090537
    # positive root with the physical branch (A ~ -1, C>0 => one negative, one positive root)
    disc = B * B - 4.0 * A * C
    # avoid catastrophic cancellation: use stable formula
    sqrt_disc = np.sqrt(np.maximum(disc, 0.0))
    # roots (-B +/- sqrt)/(2A). Choose the positive one.
    r1 = (-B + sqrt_disc) / (2.0 * A)
    r2 = (-B - sqrt_disc) / (2.0 * A)
    # The physical root for z>=0 is the non-negative one. Where A ~ 0 fall back linear.
    out = np.where(A >= -1e-9, -C / np.where(np.abs(B) > 1e-9, B, -1e-9), r1)
    # for A<0, r2 is the positive root (since numerator -B - sqrt < 0 and 2A<0)
    out2 = np.where(r2 > 0, r2, np.where(r1 > 0, r1, 0.0))
    return np.where(A >= -1e-9, np.maximum(out, 0.0), out2)

def aces_tonemap(hdr, exposure=1.11):
    """Forward ACES + clamp, as OutputPass renders linear HDR (no sRGB OETF yet)."""
    x = np.asarray(hdr, dtype=np.float64) * (exposure / 0.6)
    y = x @ ACES_IN.T
    z = rrt_odt_fit(y)
    w = z @ ACES_OUT.T
    return np.clip(w, 0.0, 1.0)

def aces_inverse(display_linear, exposure=1.11, eps=1e-5, clip_cap=4.0):
    """Invert ACES from the clamped linear display result (after OutputPass tone map,
    before sRGB OETF). Values at the clip boundary are saturated; clamp target to 1-eps
    to obtain a lower bound. Returns (hdr, clipped_mask)."""
    w = np.asarray(display_linear, dtype=np.float64)
    clipped = (w.max(-1) >= 1.0 - 1e-6)
    wc = np.clip(w, 0.0, 1.0 - eps)
    z = wc @ ACES_OUT_INV.T
    y = rrt_odt_inv(np.clip(z, 0.0, 1.0 - 1e-7))
    x = y @ ACES_IN_INV.T
    # Keep signed channels: saturated display colours can map outside the non-negative
    # RGB cube in ACES input space; clipping them here breaks the forward roundtrip.
    hdr = x * (0.6 / exposure)
    if clip_cap is not None:
        sat = (w >= 1.0 - 1e-4)
        hdr = np.where(sat, np.maximum(hdr, clip_cap), hdr)
    return hdr, clipped

def hdr_to_png(hdr, exposure=1.11, quantize=True):
    """Forward path: pre-Output HDR -> ACES -> sRGB OETF -> float [0,1] or uint8."""
    lin = aces_tonemap(hdr, exposure)
    srgb = srgb_oetf(lin)
    if quantize:
        return np.clip(np.round(srgb * 255.0), 0, 255).astype(np.uint8)
    return np.clip(srgb, 0.0, 1.0)

def png_to_hdr(path, exposure=1.11):
    im = np.asarray(Image.open(path).convert('RGB'), dtype=np.float64) / 255.0
    lin = srgb_eotf(im)
    hdr, clipped = aces_inverse(lin, exposure)
    return hdr, clipped, im

def save_png(rgb_float_or_u8, path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    if rgb_float_or_u8.dtype != np.uint8:
        arr = np.clip(np.round(rgb_float_or_u8 * 255.0), 0, 255).astype(np.uint8)
    else:
        arr = rgb_float_or_u8
    Image.fromarray(arr, 'RGB').save(path)

def luma709(rgb):
    return 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]

if __name__ == '__main__':
    import sys, json
    # Self-check: forward(inverse(png)) reproduces baseline PNG inside 1 LSB except clipped pixels.
    for p in sys.argv[1:]:
        hdr, clipped, im = png_to_hdr(p)
        rec = hdr_to_png(hdr, quantize=False)
        err = np.abs(rec - im) * 255.0
        print(json.dumps({
            'file': p, 'clipped_frac': float(clipped.mean()),
            'roundtrip_mae_lsb': float(err.mean()),
            'roundtrip_p99_lsb': float(np.percentile(err, 99)),
            'roundtrip_max_lsb_nonclipped': float(err[~clipped].max()) if (~clipped).any() else 0.0,
            'hdr_p50': [float(v) for v in np.percentile(hdr, 50, axis=(0, 1))],
            'hdr_p95': [float(v) for v in np.percentile(hdr, 95, axis=(0, 1))],
            'hdr_max': [float(v) for v in hdr.max(axis=(0, 1))],
        }, indent=2))
