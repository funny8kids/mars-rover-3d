#!/usr/bin/env python3
"""Offline environment-response model: fog density/colour + night lights on recovered linear beauty.

Given a recovered pre-bloom/pre-FINAL beauty frame (pipeline_model.decompose) and the same
camera rays used by the sky model, estimate:
  * a per-pixel baseline FogExp2 fraction f0 = 1 - exp(-(rho*d)^2) from camera rays
    (ground-plane depth below the horizon, rough-building depth above it, sky unprotected),
  * the upward-facing diffuse light basis from environment.js night intensities,
  * the new beauty after scaling fog density/colour and hemi/amb/fill light intensities.

All constants trace to src/world/environment.js R8. This is a single-view approximation;
the exact knobs are applied multiplicatively in linear space.
"""
from __future__ import annotations
import numpy as np
from scipy.ndimage import gaussian_filter
from pipeline_model import (NIGHT_FOG_R8, FOG_NIGHT_R8, NIGHT_SKY, NIGHT_GROUND, AMBIENT_COOL,
                            FILL_MAGENTA, FILL_CYAN, MOONLIGHT, lum, smoothstep, clamp01)

# R8 night light values (environment.js after its final night assignments)
R8_LIGHTS = {
    'hemi': {'intensity': 2.36, 'color': NIGHT_SKY},         # 1.40 + 0.96
    'amb':  {'intensity': 0.66, 'color': (NIGHT_FOG_R8 + (AMBIENT_COOL - NIGHT_FOG_R8) * 0.55)},
    'fillMagenta': {'intensity': 0.95, 'color': FILL_MAGENTA},
    'fillCyan': {'intensity': 0.72, 'color': FILL_CYAN},
    'moon': {'intensity': 1.655, 'color': np.array([0.582, 0.786, 0.963])},
    'legacyFill': {'intensity': 0.37, 'color': np.array([0.247, 0.319, 0.496])},
}
# Directional n.l averages for the upward-facing ground/plaza surfaces that dominate night frames
# fillMagenta: 110 / hypot(240,110); fillCyan: 85 / hypot(240,85); moon: sin(0.36+0.30)
NL = {'fillMagenta': 110.0 / (240.0**2 + 110.0**2)**0.5, 'fillCyan': 85.0 / (240.0**2 + 85.0**2)**0.5,
      'moon': 0.613, 'legacyFill': 0.333}

def light_basis_channel_fractions():
    """Per-channel share of each light in the upward-facing diffuse basis.
    Returns dict name -> [fracR, fracG, fracB]; sums over lights = 1 per channel."""
    vecs = {}
    vecs['hemi'] = R8_LIGHTS['hemi']['color'] * R8_LIGHTS['hemi']['intensity']
    vecs['amb'] = R8_LIGHTS['amb']['color'] * R8_LIGHTS['amb']['intensity']
    vecs['fillMagenta'] = R8_LIGHTS['fillMagenta']['color'] * R8_LIGHTS['fillMagenta']['intensity'] * NL['fillMagenta']
    vecs['fillCyan'] = R8_LIGHTS['fillCyan']['color'] * R8_LIGHTS['fillCyan']['intensity'] * NL['fillCyan']
    vecs['moon'] = R8_LIGHTS['moon']['color'] * R8_LIGHTS['moon']['intensity'] * NL['moon']
    vecs['legacyFill'] = R8_LIGHTS['legacyFill']['color'] * R8_LIGHTS['legacyFill']['intensity'] * NL['legacyFill']
    total = sum(vecs.values())
    return {k: np.asarray(v / total, dtype=np.float32) for k, v in vecs.items()}, vecs, total

def light_scale_per_channel(hemi=1.0, amb=1.0, fill=1.0, moon=1.0, legacy=1.0, hemi_color=1.0):
    """Per-channel multiplicative factor for diffuse beauty when light intensities change.
    `fill` scales both fillMagenta and fillCyan (the sweep wrapper does both together).
    `hemi_color` scales NIGHT_SKY (R9 proposes ~0.75x)."""
    fr, vecs, total = light_basis_channel_fractions()
    out = np.ones(3, dtype=np.float32)
    for k, vec in vecs.items():
        s = 1.0
        if k == 'hemi':
            s = hemi * hemi_color
        elif k == 'amb': s = amb
        elif k in ('fillMagenta', 'fillCyan'): s = fill
        elif k == 'moon': s = moon
        elif k == 'legacyFill': s = legacy
        out += (s - 1.0) * fr[k]
    return out

def roughness_map(beauty):
    """Local edge density on a lightly smoothed luminance, 0..1 near geometry/skyline edges."""
    l = lum(beauty).astype(np.float32)
    ls = gaussian_filter(l, sigma=1.2)
    gy, gx = np.gradient(ls)
    g = np.hypot(gx, gy)
    return g

def fog_fraction_map(beauty, rays, cam_y, rho=FOG_NIGHT_R8, ground_y=0.55):
    """Baseline FogExp2 fraction per pixel (1 - transmittance).
    - rays[...,1] < 0: flat ground plane at y=ground_y, depth = (cam_y-ground_y)/(-ray.y)
    - rays[...,1] >= 0: rough skyline geometry at 650 m; smooth pixels treated as sky (f=0).
    """
    H, W = beauty.shape[:2]
    ry = rays[..., 1]
    hcam = max(0.2, cam_y - ground_y)
    # below horizon: ground-plane depth
    depth_ground = np.where(ry < -0.008, hcam / np.maximum(-ry, 0.008), 600.0)
    depth_ground = np.clip(depth_ground, 3.0, 2500.0)
    f_ground = 1.0 - np.exp(-(rho * depth_ground) ** 2)
    # above horizon: rough geometry mask at 650 m, smooth = sky
    g = roughness_map(beauty)
    rough = smoothstep(0.004, 0.028, g)
    f_geom = 1.0 - np.exp(-(rho * 650.0) ** 2)
    f_above = rough * f_geom
    # near horizon (-0.008..0.02) blend from ground depth to above rule using ray y
    blend = smoothstep(-0.008, 0.02, ry)
    f = np.where(ry < 0.0, f_ground, f_above)
    f = f * (1.0 - blend) + f_above * blend
    # never fog the extremely bright emissive cores more than geometry; clamp to 0.55
    f = np.clip(f, 0.0, 0.55).astype(np.float32)
    return f, g

def env_transform(beauty, rays, cam_y, *, fog_scale=1.0, fog_color_mul=1.0,
                  hemi=1.0, amb=1.0, fill=1.0, moon=1.0, legacy=1.0, hemi_color=1.0,
                  fog_rho=FOG_NIGHT_R8, fmap_cache=None):
    """Apply fog density/colour and light intensity multipliers to linear beauty."""
    if (fog_scale == 1.0 and fog_color_mul == 1.0 and hemi == 1.0 and amb == 1.0
            and fill == 1.0 and moon == 1.0 and legacy == 1.0 and hemi_color == 1.0):
        return beauty.copy()
    f0, g = fog_fraction_map(beauty, rays, cam_y, rho=fog_rho) if fmap_cache is None else fmap_cache
    F0 = NIGHT_FOG_R8
    S = np.where(f0[..., None] > 1e-5, (beauty - F0[None, None, :] * f0[..., None]) / np.maximum(1.0 - f0[..., None], 1e-4), beauty)
    # negative components can only appear on clipped/saturated pixels; keep them tiny
    S = np.maximum(S, 0.0)
    # diffuse light response: exclude emissive cores (bright) and near-black sky base
    l = lum(beauty)
    emissive = smoothstep(0.55, 1.5, l)
    mesh_light = smoothstep(0.025, 0.10, l) * (1.0 - emissive)
    fac = light_scale_per_channel(hemi=hemi, amb=amb, fill=fill, moon=moon, legacy=legacy, hemi_color=hemi_color)
    # per-channel scale = 1 - mesh_light*(1 - fac_c)
    scale = 1.0 - mesh_light[..., None] * (1.0 - fac[None, None, :])
    S_new = S * scale
    T0 = 1.0 - f0
    T1 = np.power(np.maximum(T0, 0.0), fog_scale * fog_scale)
    f1 = 1.0 - T1
    F1 = F0 * (np.asarray(fog_color_mul, dtype=np.float32) if np.ndim(fog_color_mul) else fog_color_mul)
    out = S_new * (1.0 - f1[..., None]) + F1[None, None, :] * f1[..., None]
    return out.astype(np.float32)

if __name__ == '__main__':
    fr, vecs, total = light_basis_channel_fractions()
    print('light total vector', np.round(total, 4), 'lum', round(float(lum(total)),4))
    for k, v in vecs.items():
        print(f'  {k:12s} vec={np.round(v,4)} shareR/G/B={np.round(fr[k],3)}')
    for f in [0.5,0.6,0.7,0.75,0.8,0.85,1.0,1.15,1.3]:
        print('fog_scale', f, 'T500', round(float(np.exp(-(0.00095*f*500)**2)),3),
              'T820', round(float(np.exp(-(0.00095*f*820)**2)),3),
              'T1100', round(float(np.exp(-(0.00095*f*1100)**2)),3))

# ── Horizon sky-glow dome response (R8 → R9 weights / uGlowW) ────────────────────────────────
from sky_model import glow_dome, R9_WEIGHTS, R8_LOBES

def sky_base_color(rays):
    """Non-glow night sky base colour from sky.js (zen/hor/mid blend) for sun below horizon."""
    y = rays[..., 1]
    zen = np.array([0.001, 0.004, 0.013]); hor = np.array([0.042, 0.076, 0.113]); mid = np.array([0.009, 0.024, 0.054])
    s1 = smoothstep(0.038, 0.34, y)[..., None]
    s2 = smoothstep(0.185, 0.75, y)[..., None]
    s3 = smoothstep(-0.16, 0.0, y)[..., None]
    sky = hor[None, None, :] * (1.0 - s1) + mid[None, None, :] * s1
    sky = sky * (1.0 - s2) + zen[None, None, :] * s2
    sky = sky * (1.0 - s3) + (hor * 0.48)[None, None, :] * s3
    return sky.astype(np.float32)

def sky_visibility_mask(beauty, rays, glow_r8, cos_lo=0.85, cos_hi=0.96, rough_hi=0.42):
    """Soft mask (0..1) for pixels where the sky dome (not geometry) is visible.
    Uses colour agreement with base sky + R8 glow and low texture roughness."""
    expected = sky_base_color(rays) + glow_r8
    a = np.maximum(beauty, 0.0); b = np.maximum(expected, 0.0)
    cos = (a * b).sum(-1) / (np.linalg.norm(a, axis=-1) * np.linalg.norm(b, axis=-1) + 1e-6)
    g = roughness_map(beauty)
    gl = lum(glow_r8)
    mask = smoothstep(cos_lo, cos_hi, cos) * (1.0 - smoothstep(0.18, rough_hi, g)) * smoothstep(0.0008, 0.012, gl)
    return mask.astype(np.float32), cos, g

def glow_apply(beauty, rays, env, time, *, glow_mult=1.0, lobes=None, profile='r8', mask_cache=None):
    """Return beauty with the horizon glow dome replaced by the requested weight table/profile
    and multiplied by `glow_mult` (the R9 uGlowW analogue). Geometry pixels are untouched."""
    g8 = glow_dome(rays, env['sunDir'][1], env.get('stormF', 0.0), time, profile='r8')
    if lobes is None and profile == 'r8':
        gnew = g8
    else:
        gnew = glow_dome(rays, env['sunDir'][1], env.get('stormF', 0.0), time,
                         weights=lobes, profile=profile)
    if glow_mult != 1.0:
        gnew = gnew * glow_mult
    if mask_cache is None:
        mask, _, _ = sky_visibility_mask(beauty, rays, g8)
    else:
        mask = mask_cache
    return (beauty + (gnew - g8) * mask[..., None]).astype(np.float32), mask, g8, gnew

def r9_glow_profile():
    return {'lobes': R9_WEIGHTS, 'profile': 'r9'}
