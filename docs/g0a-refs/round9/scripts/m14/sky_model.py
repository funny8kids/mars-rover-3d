#!/usr/bin/env python3
"""Analytic pieces of src/world/sky.js for the m14 offline tuning model.

Computes camera rays from shot9.mjs JSON (camera + rover + fov), evaluates the R8
horizon city-glow dome term exactly (10 lobes, vertical profile, light shafts,
night/dusk/storm gate), and exposes the lobe table so R9 weight/uGlowW choices can
be quantified without launching WebGL.
"""
from __future__ import annotations
import json, math
import numpy as np

# post.js / sky.js helpers
def clamp01(x): return np.clip(x, 0.0, 1.0)
def smoothstep(e0, e1, x):
    t = clamp01((x - e0) / (e1 - e0)); return t * t * (3.0 - 2.0 * t)

def h21(x, y):
    return np.modf(np.sin(x * 127.1 + y * 311.7) * 43758.5453)[0] % 1.0

def vn(x, y):
    xi = np.floor(x); yi = np.floor(y)
    xf = x - xi; yf = y - yi
    u = xf * xf * (3.0 - 2.0 * xf); v = yf * yf * (3.0 - 2.0 * yf)
    a = h21(xi, yi); b = h21(xi + 1.0, yi); c = h21(xi, yi + 1.0); d = h21(xi + 1.0, yi + 1.0)
    return (a * (1.0 - u) + b * u) * (1.0 - v) + (c * (1.0 - u) + d * u) * v

# R8 sky.js glow lobes: (name, color, az0 rad, width rad, weight)
R8_LOBES = [
    ('refinery',  (1.00, 0.42, 0.10), 0.30, 0.36, 0.715),
    ('gate',      (0.05, 0.82, 1.00), 1.26, 0.30, 0.676),
    ('new_amber', (1.00, 0.56, 0.16), 1.83, 0.24, 0.440),
    ('violet_a',  (0.45, 0.35, 1.00), 1.92, 0.26, 0.494),
    ('twin',      (1.00, 0.10, 0.62), 2.46, 0.38, 0.728),
    ('violet_b',  (0.55, 0.25, 1.00), 3.77, 0.34, 0.572),
    ('blue',      (0.20, 0.55, 1.00), 4.61, 0.30, 0.520),
    ('new_cyan',  (0.22, 0.86, 1.00), 4.97, 0.25, 0.440),
    ('rose',      (1.00, 0.26, 0.42), 5.32, 0.34, 0.572),
    ('amber_b',   (1.00, 0.50, 0.14), 6.02, 0.28, 0.520),
]

def glow_lobe(az, az0, w):
    da = (az - az0 + math.pi) % (2 * math.pi) - math.pi
    return np.exp(-(da * da) / (w * w))

R9_WEIGHTS = [0.529, 0.500, 0.229, 0.267, 0.539, 0.332, 0.291, 0.229, 0.332, 0.291]  # m6 out/sky.js v3

def glow_dome(d, sun_y, storm=0.0, time=0.0, weights=None, profile='r8'):
    """Exact R8 horizon glow-dome contribution (linear RGB) for direction array d[...,3].
    weights: optional iterable of 10 multipliers applied to R8 weights.
    height_scale: R8 gy/gt vertical profile scale (1.0 = R8)."""
    y = np.clip(d[..., 1], -1.0, 1.0)
    z = d[..., 2]; x = d[..., 0]
    sunHeight = sun_y
    twilight = smoothstep(-0.17, 0.11, sunHeight)
    duskF = twilight * (1.0 - smoothstep(0.08, 0.43, sunHeight))
    nightF = 1.0 - smoothstep(0.0, 0.22, sunHeight)
    gAct = np.clip(nightF * 0.90 + duskF * 0.50, 0.0, 1.15) * (1.0 - smoothstep(0.05, 0.65, storm))
    az = np.arctan2(z + 1e-8, x + 1e-8)
    # R8 vertical profile: main band y in [-0.03, 0.1885], tail 0.117..0.39
    # R9 (m6 sky v3): main top 0.1885->0.172, tail 0.39->0.345, gate y<0.345
    if profile == 'r9':
        gy = smoothstep(-0.03, 0.005, y) * (1.0 - smoothstep(0.054, 0.172, y))
        gt = (1.0 - smoothstep(0.143, 0.345, y)) * smoothstep(0.107, 0.148, y)
        top_gate = 0.345
    else:
        gy = smoothstep(-0.03, 0.005, y) * (1.0 - smoothstep(0.0585, 0.1885, y))
        gt = (1.0 - smoothstep(0.156, 0.39, y)) * smoothstep(0.117, 0.1625, y)
        top_gate = 0.39
    gsh = 0.55 + 0.45 * vn(az * 21.0, 1.7 + y * 9.0)
    gcol = np.zeros_like(d)
    for i, (name, col, az0, w, wt) in enumerate(R8_LOBES):
        wi = wt if weights is None else weights[i]
        gcol += np.array(col, dtype=np.float64) * glow_lobe(az, az0, w)[..., None] * wi
    mask = (y < top_gate)
    layer = gcol * ((gy + gt * 0.30) * gsh * gAct)[..., None]
    layer[~mask] = 0.0
    return layer.astype(np.float32)

def camera_rays(cam_pos, target, fov_deg, W, H):
    pos = np.array(cam_pos, dtype=np.float64); tgt = np.array(target, dtype=np.float64)
    f = tgt - pos; f /= np.linalg.norm(f)
    up = np.array([0.0, 1.0, 0.0])
    r = np.cross(f, up); r /= np.linalg.norm(r)
    u = np.cross(r, f)
    th = math.tan(math.radians(fov_deg) * 0.5)
    aspect = W / H
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float64)
    nx = ((xx + 0.5) / W) * 2.0 - 1.0
    ny = 1.0 - ((yy + 0.5) / H) * 2.0
    d = f[None, None, :] + r[None, None, :] * (nx * th * aspect)[..., None] + u[None, None, :] * (ny * th)[..., None]
    d /= np.linalg.norm(d, axis=-1, keepdims=True)
    return d.astype(np.float32)

def rays_from_shot_json(jpath, W=None, H=None):
    j = json.load(open(jpath))
    cam = j['info']['camera']; st = j['info']['state']
    W = W or j['width']; H = H or j['height']
    # photo camera looks at the rover pose lifted by 1.3 m (main.js updatePhotoCam)
    target = [st['pos'][0], st['pos'][1] + 1.3, st['pos'][2]]
    rays = camera_rays(cam['pos'], target, cam['fov'], W, H)
    env = j['info']['envState']
    return rays, env, j

def lobe_table():
    rows = []
    for name, col, az0, w, wt in R8_LOBES:
        rows.append({'name': name, 'az_deg': round(math.degrees(az0), 1), 'width_deg': round(math.degrees(w), 1),
                     'r8_weight': wt, 'color': col})
    return rows

if __name__ == '__main__':
    import sys
    rays, env, j = rays_from_shot_json(sys.argv[1])
    layer = glow_dome(rays, env['sunDir'][1], env.get('stormF', 0.0), j['info']['skyUniforms']['uTime'])
    print('rays shape', rays.shape, 'glow mean', layer.mean((0,1)), 'max', layer.max((0,1)),
          'mean lum', float((layer @ np.array([0.2126,0.7152,0.0722])).mean()))
    print('horizon y (ray y max/min):', rays[...,1].max(), rays[...,1].min())
    print(json.dumps(lobe_table(), indent=1))
