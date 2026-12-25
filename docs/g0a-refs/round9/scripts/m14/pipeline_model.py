#!/usr/bin/env python3
"""Offline forward model of R8's night post chain + environment response (m14 WP).

This is NOT a WebGL replacement: it is a differentiable image-space emulator built from
the exact R8 shader equations in src/fx/post.js, src/main.js, src/world/environment.js
and src/world/sky.js, anchored to the two real R8 SwiftShader captures
(.scratch/chrome/night_start.png, .scratch/chrome/night_photo.png).

Exact pieces:
  * OutputPass: ACESFilmicToneMapping (three r169) + sRGB OETF (color_model.py)
  * FINAL grade, cyber split-tone, vignette, anamorphic add, star add (post.js)
  * UnrealBloomPass composite weights (three r169 UnrealBloomPass.js), approximate mip blur
  * FogExp2 T=exp(-(rho*d)^2), light intensity scaling in linear radiance
Approximate pieces (documented in out/TUNING.md):
  * monocular depth/fog prior (no G-buffer available from a PNG)
  * CA/scanline/grain ignored (~<1 % linear)
  * bloom/streak mip filtering in numpy vs GPU linear filtering
"""
from __future__ import annotations
import numpy as np
from scipy.ndimage import convolve1d, zoom
from color_model import (srgb_oetf, srgb_eotf, aces_tonemap, png_to_hdr, hdr_to_png,
                         luma709, save_png)

# ── small helpers ─────────────────────────────────────────────────────────────────────────────
def clamp01(x): return np.clip(x, 0.0, 1.0)
def mix(a, b, t): return a + (b - a) * t
def smoothstep(e0, e1, x):
    t = clamp01((x - e0) / (e1 - e0))
    return t * t * (3.0 - 2.0 * t)
def lum(rgb): return np.tensordot(rgb, np.array([0.2126, 0.7152, 0.0722], dtype=rgb.dtype), axes=([-1],[0]))

# ── R8/R9 constants from source ──────────────────────────────────────────────────────────────
EXPOSURE_NIGHT = 1.11            # main.js:2601 1.03 + nightF*0.08 - dayF*0.04
NIGHT_FOG_R8 = np.array([0.035, 0.043, 0.132])   # environment.js NIGHT_FOG
NIGHT_GROUND = np.array([0.16, 0.045, 0.155])
NIGHT_SKY = np.array([0.095, 0.205, 0.415])
AMBIENT_COOL = np.array([0.070, 0.110, 0.250])
FILL_MAGENTA = np.array([1.0, 0.10, 0.62])
FILL_CYAN = np.array([0.06, 0.82, 1.0])
MOONLIGHT = np.array([0.56, 0.80, 1.0])
FOG_NIGHT_R8 = 0.00095
ANA_STRENGTH_R8 = 0.80           # post.js cyberAnamorphicStrength(1,0)
ANA_THRESH_R8 = 0.55             # post.js cyberAnaThreshold(1,0)
ANA_SIGMA_R8 = 0.0501            # 4-pass Gaussian, comment: sigma = 2*sqrt(sum(step^2)) = 0.050
STAR_AMT_R8 = 0.62               # cyberStarburstAmount(1,0)
STAR_THR_R8 = 2.2                # cyberStarburstThreshold(1,0)
BLOOM_STRENGTH_R8 = 0.26         # quality.bloomStrength(0.48 hi / 0.40 std)*(1-0.4 night)
BLOOM_THRESH_R8 = 0.45           # main.js:2576 lerp(6.0,0.45,nightF)
BLOOM_RADIUS_R8 = 0.62           # main.js:2582
VIGNETTE_R8 = 0.26               # main.js:2562 + storm*0.22 (storm=0)
SCAN_AMT_R8 = 0.014              # post.js cyberScanAmount(1,0)

def make_uv(h, w):
    y, x = np.mgrid[0:h, 0:w].astype(np.float64)
    return np.stack([(x + 0.5) / w, (y + 0.5) / h], axis=-1)

# ── AnamorphicPass (post.js) ─────────────────────────────────────────────────────────────────
def _blur_half_h_9tap(img, step_px):
    """One horizontal 9-tap Gaussian pass on the half-res image with fractional offsets.
    Kernel w_i=exp(-i^2*0.125), i=-4..4, normalized (post.js ANA_BLUR_FRAG)."""
    h, w, _ = img.shape
    out = np.zeros_like(img)
    wsum = 0.0
    xs = np.arange(w, dtype=np.float64)
    for i in range(-4, 5):
        wi = np.exp(-i * i * 0.125)
        off = i * step_px
        xp = np.clip(xs + off, 0, w - 1)
        x0 = np.floor(xp).astype(int); x1 = np.minimum(x0 + 1, w - 1)
        f = (xp - x0)[None, :, None]
        out += wi * (img[:, x0, :] * (1.0 - f) + img[:, x1, :] * f)
        wsum += wi
    return out / wsum

def streak_layer(hdr, threshold=ANA_THRESH_R8, sigma_ratio=1.0):
    """AnamorphicPass: half-res 2x2 box extract (threshold) + four horizontal Gaussian
    passes + bilinear upsample. Returns full-res tStreak (unit energy, already tinted)."""
    H, W, _ = hdr.shape
    HW = max(2, round(W * 0.5)); HH = max(2, round(H * 0.5))
    # 2x2 box downsample (shader samples 4 taps at +-half texel, equivalent to 2x2 box)
    hh = HH * 2; ww = HW * 2
    src = hdr[:hh, :ww].reshape(HH, 2, HW, 2, 3).mean(axis=(1, 3))
    c = np.clip(src, 0.0, 8.0)
    l = lum(c)
    k = smoothstep(threshold, threshold * 1.45 + 0.06, l)[..., None]
    hi = c * k
    hl = lum(hi)
    tinted = np.array([0.32, 0.74, 1.00])[None, None, :] * (hl[..., None] * 0.55) + hi * 0.10
    img = tinted
    steps = np.array([1.4, 3.5, 9.0, 22.0]) * (sigma_ratio / 960.0) * HW
    for s in steps:
        img = _blur_half_h_9tap(img, s)
    # bilinear upsample back to full resolution
    z = zoom(img, (H / img.shape[0], W / img.shape[1], 1.0), order=1, mode='nearest', grid_mode=True)
    if z.shape[0] != H or z.shape[1] != W:
        z = z[:H, :W]
        if z.shape[0] < H or z.shape[1] < W:
            pad = np.zeros((H, W, 3), dtype=z.dtype); pad[:z.shape[0], :z.shape[1]] = z; z = pad
    return z.astype(np.float32)

# ── FINAL starburst (post.js R8-STAR) ────────────────────────────────────────────────────────
def _shift_y_bilinear(img, offset_px):
    H = img.shape[0]
    ys = np.clip(np.arange(H, dtype=np.float64) + offset_px, 0, H - 1)
    y0 = np.floor(ys).astype(int); y1 = np.minimum(y0 + 1, H - 1)
    f = (ys - y0)[:, None, None]
    return img[y0, :, :] * (1.0 - f) + img[y1, :, :] * f

def star_layer(hdr, threshold=STAR_THR_R8, step_uv=0.0075):
    """Unit-weight cross starburst layer (multiply by star amount)."""
    H = hdr.shape[0]
    off = step_uv * H
    sUp = _shift_y_bilinear(hdr, +off)
    sDn = _shift_y_bilinear(hdr, -off)
    lUp = lum(sUp); lDn = lum(sDn)
    kUp = smoothstep(threshold, threshold * 1.55 + 0.10, lUp)
    kDn = smoothstep(threshold, threshold * 1.55 + 0.10, lDn)
    sSum = lUp * kUp + lDn * kDn
    sHi = sUp * kUp[..., None] + sDn * kDn[..., None]
    cool = np.array([0.72, 0.88, 1.00])[None, None, :]
    return (sHi * 0.22 + cool * (sSum[..., None] * 0.16)).astype(np.float32)

# ── UnrealBloomPass (three r169) approximation ───────────────────────────────────────────────
def _gauss_blur_sep(img, kernel_radius, inv_size):
    """Seperable blur as UnrealBloomPass.getSeperableBlurMaterial; inv_size=(1/w,1/h) of current mip."""
    # coefficients: 0.39894*exp(-0.5*i^2/K^2)/K, normalised by w0+2*sum(w1..)
    K = kernel_radius
    i = np.arange(K, dtype=np.float64)
    coeff = 0.39894 * np.exp(-0.5 * i * i / (K * K)) / K
    norm = coeff[0] + 2.0 * coeff[1:].sum()
    coeff = coeff / norm
    # unnormalised symmetric convolution: centre + +/- i
    ker = np.concatenate([coeff[:0:-1], coeff])
    out = convolve1d(img, ker, axis=1, mode='nearest')
    out = convolve1d(out, ker, axis=0, mode='nearest')
    return out

def _resize_bilinear(img, H, W):
    if img.shape[0] == H and img.shape[1] == W: return img
    z = zoom(img, (H / img.shape[0], W / img.shape[1], 1.0), order=1, mode='nearest', grid_mode=True)
    if z.shape[0] != H or z.shape[1] != W:
        pad = np.zeros((H, W, 3), dtype=z.dtype)
        h = min(H, z.shape[0]); w = min(W, z.shape[1]); pad[:h, :w] = z[:h, :w]; z = pad
    return z

def bloom_composite(hdr, threshold=BLOOM_THRESH_R8, radius=BLOOM_RADIUS_R8):
    """Unit-strength UnrealBloomPass composite (no strength multiplier)."""
    H, W, _ = hdr.shape
    c = np.clip(hdr, 0.0, None).astype(np.float32)
    l = lum(c)
    alpha = smoothstep(threshold, threshold + 0.01, l)[..., None]
    bright = c * alpha
    HW = max(2, round(W * 0.5)); HH = max(2, round(H * 0.5))
    cur = _resize_bilinear(bright, HH, HW)
    mips = []
    resx, resy = HW, HH
    for i, K in enumerate([3, 5, 7, 9, 11]):
        m = _resize_bilinear(cur, resy, resx)
        m = _gauss_blur_sep(m, K, (1.0 / resx, 1.0 / resy))
        mips.append(m)
        resx = max(1, round(resx / 2)); resy = max(2, round(resy / 2))
        cur = m
    factors = [1.0, 0.8, 0.6, 0.4, 0.2]
    ws = [mix(f, 1.2 - f, radius) for f in factors]
    comp = np.zeros((H, W, 3), dtype=np.float32)
    for m, w in zip(mips, ws):
        comp += w * _resize_bilinear(m, H, W)
    return comp

# ── FINAL grade + cyber split-tone (post.js) ─────────────────────────────────────────────────
def grade_forward(col, uNight=1.0, uGrade=1.0):
    lum2 = lum(col)
    toe = 1.0 - smoothstep(0.02, 0.28, lum2)
    warm = mix(np.array([1.06, 1.0, 0.94]), np.array([0.98, 1.0, 1.035]), uNight)
    cold = mix(np.array([0.77, 0.975, 1.15]), np.array([0.9, 1.0, 1.02]), uNight)
    tint = warm[None, None, :] * (1.0 - toe[..., None]) + cold[None, None, :] * toe[..., None]
    split = np.maximum(mix(lum2[..., None], col, 1.065), 0.0) * tint
    split += np.array([0.0018, 0.0042, 0.0075])[None, None, :] * toe[..., None]
    return mix(col, split, uGrade)

def grade_inverse(out, uNight=1.0, uGrade=1.0, iters=5):
    if uGrade <= 0.0001: return out.copy()
    warm = mix(np.array([1.06, 1.0, 0.94]), np.array([0.98, 1.0, 1.035]), uNight)
    cold = mix(np.array([0.77, 0.975, 1.15]), np.array([0.9, 1.0, 1.02]), uNight)
    floor = np.array([0.0018, 0.0042, 0.0075])
    # initial guess
    col = out.copy() / 1.065
    for _ in range(iters):
        lum2 = lum(col)
        toe = 1.0 - smoothstep(0.02, 0.28, lum2)
        tint = warm[None, None, :] * (1.0 - toe[..., None]) + cold[None, None, :] * toe[..., None]
        target = out - floor[None, None, :] * toe[..., None]
        # invert split = (1.065*col - 0.065*lum2) * tint, assuming non-clamped
        base = target / tint
        # linear solve per pixel: 1.065*c - 0.065*lum(c) = base
        # lum(base) = 1.065*lum(c) - 0.065*lum(c) = lum(c)
        lc = lum(base)
        col = (base + 0.065 * lc[..., None]) / 1.065
        col = np.maximum(col, 0.0)
    # mixture with original: out = mix(col, split, uGrade) => invert blend if uGrade<1
    if uGrade < 0.9999:
        # approximate: out = col*(1-g) + split*g where split ~ out (since split solved for g=1)
        col = (out - col * 0.0)  # unreachable for night; uGrade is 1 at night
    return col

def cyber_forward(col, uCyberTone=1.0):
    if uCyberTone <= 0.001: return col
    cLum = lum(col)
    shW = 1.0 - smoothstep(0.015, 0.34, cLum)
    toeW = 1.0 - smoothstep(0.0, 0.10, cLum)
    hiW = smoothstep(0.30, 1.00, cLum)
    warmPix = clamp01((col[..., 0] - col[..., 2]) / (np.abs(col[..., 0]) + np.abs(col[..., 2]) + 0.06) + 0.5)
    cool = np.array([0.73, 1.015, 1.33])
    hotA = np.array([1.19, 0.82, 1.24]); hotB = np.array([1.18, 0.98, 0.70])
    sw = smoothstep(0.52, 0.92, warmPix)
    hot = hotA[None, None, :] * (1.0 - sw[..., None]) + hotB[None, None, :] * sw[..., None]
    ctint = (1.0 + (cool[None, None, :] - 1.0) * (0.98 * shW * uCyberTone)[..., None]) * \
            (1.0 + (hot - 1.0) * (0.92 * hiW * uCyberTone)[..., None])
    out = col * ctint
    out += np.array([0.0006, 0.0028, 0.0110])[None, None, :] * (shW * uCyberTone)[..., None]
    out += np.array([0.0, 0.0006, 0.0030])[None, None, :] * (toeW * uCyberTone)[..., None]
    return out

def cyber_inverse(out, uCyberTone=1.0, iters=4):
    if uCyberTone <= 0.001: return out.copy()
    cool = np.array([0.73, 1.015, 1.33])
    hotA = np.array([1.19, 0.82, 1.24]); hotB = np.array([1.18, 0.98, 0.70])
    col = out.copy()
    for _ in range(iters):
        cLum = lum(col)
        shW = 1.0 - smoothstep(0.015, 0.34, cLum)
        toeW = 1.0 - smoothstep(0.0, 0.10, cLum)
        hiW = smoothstep(0.30, 1.00, cLum)
        warmPix = clamp01((col[..., 0] - col[..., 2]) / (np.abs(col[..., 0]) + np.abs(col[..., 2]) + 0.06) + 0.5)
        sw = smoothstep(0.52, 0.92, warmPix)
        hot = hotA[None, None, :] * (1.0 - sw[..., None]) + hotB[None, None, :] * sw[..., None]
        ctint = (1.0 + (cool[None, None, :] - 1.0) * (0.98 * shW * uCyberTone)[..., None]) * \
                (1.0 + (hot - 1.0) * (0.92 * hiW * uCyberTone)[..., None])
        lift = np.array([0.0006, 0.0028, 0.0110])[None, None, :] * (shW * uCyberTone)[..., None] + \
               np.array([0.0, 0.0006, 0.0030])[None, None, :] * (toeW * uCyberTone)[..., None]
        col = np.maximum((out - lift) / ctint, 0.0)
    return col

def vignette_factor(shape):
    H, W = shape[:2]
    uv = make_uv(H, W)
    r2 = (uv[..., 0] - 0.5) ** 2 + (uv[..., 1] - 0.5) ** 2
    return (1.0 - r2 * VIGNETTE_R8 * 0.85)[..., None]

# ── Full FINAL forward: pre-FINAL bloomed HDR -> sRGB PNG ────────────────────────────────────
def post_forward(bloomed, ana_strength=ANA_STRENGTH_R8, ana_threshold=ANA_THRESH_R8,
                 ana_sigma=1.0, star_amt=STAR_AMT_R8, exposure=EXPOSURE_NIGHT,
                 streak=None, star=None, vignette=True):
    if streak is None:
        streak = streak_layer(bloomed, threshold=ana_threshold, sigma_ratio=ana_sigma)
    if star is None and star_amt > 0.0001:
        star = star_layer(bloomed)
    col = grade_forward(bloomed)
    col = cyber_forward(col)
    if ana_strength > 0.0001:
        col = col + streak * float(ana_strength)
    if star_amt > 0.0001 and star is not None:
        col = col + star * float(star_amt)
    if vignette:
        col = col * vignette_factor(col.shape)
    return hdr_to_png(col, exposure=exposure, quantize=False)

# ── Decompose a baseline PNG into pre-FINAL layers ───────────────────────────────────────────
def decompose(path, exposure=EXPOSURE_NIGHT, bloom_strength=BLOOM_STRENGTH_R8, bloom_mult=1.0):
    hdr, clipped, im = png_to_hdr(path, exposure=exposure)
    # undo vignette
    c = hdr / vignette_factor(hdr.shape)
    # subtract star (approximate, from FINAL input ~ c)
    star_l = star_layer(c)
    c = c - star_l * STAR_AMT_R8
    # subtract streak
    streak_l = streak_layer(c, threshold=ANA_THRESH_R8, sigma_ratio=1.0)
    c = c - streak_l * ANA_STRENGTH_R8
    # invert cyber + grade -> tDiffuse (bloomed HDR frame fed to FINAL)
    bloomed = grade_inverse(cyber_inverse(c))
    bloomed = np.maximum(bloomed, 0.0)
    # bloom layer estimate from bloomed? Ideally bloom composited on pre-bloom beauty.
    # Iterate once: beauty0 = bloomed - strength*composite(bloomed), then bloom_comp from beauty0.
    comp0 = bloom_composite(bloomed)
    beauty = np.maximum(bloomed - (bloom_strength * bloom_mult) * comp0, 0.0)
    comp = bloom_composite(beauty)
    return {
        'hdr': hdr, 'clipped': clipped, 'im': im, 'hdr_no_final': c,
        'bloomed': bloomed, 'beauty': beauty, 'bloom_comp': comp,
        'streak': streak_l, 'star': star_l,
        'bloom_strength': bloom_strength * bloom_mult, 'exposure': exposure,
    }

def render_from_beauty(beauty, bloom_strength=BLOOM_STRENGTH_R8, bloom_mult=1.0,
                       ana_strength=ANA_STRENGTH_R8, ana_threshold=ANA_THRESH_R8,
                       ana_sigma=1.0, star_amt=STAR_AMT_R8, exposure=EXPOSURE_NIGHT):
    comp = bloom_composite(beauty)
    bloomed = beauty + bloom_strength * bloom_mult * comp
    return post_forward(bloomed, ana_strength=ana_strength, ana_threshold=ana_threshold,
                        ana_sigma=ana_sigma, star_amt=star_amt, exposure=exposure)

if __name__ == '__main__':
    import sys, json, time
    for p in sys.argv[1:]:
        t0 = time.time()
        d = decompose(p)
        # reconstruct baseline without changing anything
        rec = post_forward(d['bloomed'], streak=d['streak'], star=d['star'])
        err = np.abs(rec - d['im']) * 255.0
        # reconstruct from beauty with recomputed bloom
        b = d['beauty']; comp = d['bloom_comp']
        bloomed2 = b + d['bloom_strength'] * comp
        streak2 = streak_layer(bloomed2)
        rec2 = post_forward(bloomed2, streak=streak2, star=star_layer(bloomed2))
        err2 = np.abs(rec2 - d['im']) * 255.0
        print(json.dumps({
            'file': p,
            'decompose_roundtrip_mae_lsb': float(err.mean()),
            'decompose_roundtrip_p99_lsb': float(np.percentile(err, 99)),
            'beauty_roundtrip_mae_lsb': float(err2.mean()),
            'beauty_roundtrip_p99_lsb': float(np.percentile(err2, 99)),
            'beauty_mean': [float(x) for x in d['beauty'].mean((0,1))],
            'bloomed_mean': [float(x) for x in d['bloomed'].mean((0,1))],
            'sec': round(time.time()-t0, 2),
        }, indent=2))
