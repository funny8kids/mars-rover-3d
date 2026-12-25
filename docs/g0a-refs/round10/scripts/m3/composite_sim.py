#!/usr/bin/env python3
"""m3 — CPU composite simulation of the v2 sheet + near bolt over the R9 baseline frames.

Replicates the sheet fragment shader (value-noise fbm, four-stroke pulse peak) and the bolt
vertex/fragment shader (camera-facing ribbons, core+halo, uFlash peak) in numpy, adds the result
linearly onto the R9 photo-view PNGs, and reports how visible the lightning is on the real frames
(including the storm frame with the dust wall, which the additive lightning draws over).

This is NOT a WebGL capture (m3 may not launch Chrome); it is a numeric visibility check on the
R9 baseline pixels + the exact R10 shader math. Writes audits/composite_sim.json + previews/sim_*.png
(sRGB delta composites for inspection).
"""
import json, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(ROOT, '../../..'))
PREV = os.path.join(REPO, 'docs/g0a-refs/round9/previews')
FINAL = os.path.join(REPO, 'docs/g0a-refs/round9/audits/final_shots')
W, H = 1280, 720

def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)

def fract(x): return x - np.floor(x)

# --- sheet shader (numeric twin of SHEET_FS) ---
def hash21(px, py):
    px = fract(px * 123.34); py = fract(py * 456.21)
    d = px * (px + 45.32) + py * (py + 45.32)
    px = px + d; py = py + d
    return fract(px * py)

def vnoise(px, py):
    ix = np.floor(px); iy = np.floor(py)
    fx = px - ix; fy = py - iy
    fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy)
    a = hash21(ix, iy); b = hash21(ix + 1, iy); c = hash21(ix, iy + 1); d = hash21(ix + 1, iy + 1)
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy

def fbm2(px, py):
    return vnoise(px, py) * 0.62 + vnoise(px * 2.13 + 7.7, py * 2.13 + 3.1) * 0.38

def sheet_shader(u, v, seed, t, pulse, amp):
    qx = u * 2 - 1; qy = v * 2 - 1
    rad = np.sqrt(qx * qx + qy * qy * 1.25)
    mask = 1.0 - smoothstep(0.50, 1.0, rad)
    mask = mask * mask * (3 - 2 * mask)
    edge = (smoothstep(0.0, 0.08, u) * (1 - smoothstep(0.92, 1.0, u))
            * smoothstep(0.0, 0.10, v) * (1 - smoothstep(0.90, 1.0, v)))
    px = u * 4.6 + seed * 3.1 + t * 0.085
    py = v * 2.4 - seed * 1.7 - t * 0.040
    warp = fbm2(px * 1.35 + 3.7, py * 1.35 + t * 0.05)
    n = fbm2(px + warp * 0.9, py + warp * 0.35)
    vein = smoothstep(0.52, 0.88, n)
    vein2 = smoothstep(0.44, 0.80, fbm2(px * 2.1 + 11.3, py * 2.1 + 5.9))
    core = np.exp(-(qx * qx * 1.4 + qy * qy * 2.2))
    body = 0.26 + 0.74 * n * n
    a = mask * edge * (body * 0.55 + vein * 0.70 + vein2 * 0.22) * (0.52 + 0.48 * core)
    m = np.clip(vein * 0.9 + core * 0.35, 0, 1)
    col = np.stack([0.40 + (0.80 - 0.40) * m, 0.52 + (0.90 - 0.52) * m, 0.94 + (1.0 - 0.94) * m], axis=-1)
    m2 = (1 - mask) * 0.30 + 0.10 * (1 - n)
    col = col * (1 - m2[..., None]) + np.array([0.70, 0.56, 1.0]) * m2[..., None]
    return col * (a * pulse * amp * 0.55)[..., None]

def basis(fwd):
    fwd = np.asarray(fwd, float); fwd = fwd / np.linalg.norm(fwd)
    right = np.cross(fwd, [0.0, 1.0, 0.0]); right /= np.linalg.norm(right)
    up = np.cross(right, fwd); up /= np.linalg.norm(up)
    return fwd, right, up

def srgb_to_lin(c): return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def lin_to_srgb(c): return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(np.clip(c, 0, None), 1 / 2.4) - 0.055)

def project(pts, cam_pos, fwd, right, up, tanV, tanH):
    d = pts - cam_pos
    z = d @ fwd
    x = (d @ right) / np.maximum(z, 1e-6) / tanH
    y = (d @ up) / np.maximum(z, 1e-6) / tanV
    return x, y, z

def main():
    dump = json.load(open(os.path.join(ROOT, 'audits/strike_dump.json')))
    pulse = 0.78      # sheet pulse near its main peak (0.7967 max at 240 Hz)
    uflash = 0.7788   # R9 main-stroke peak
    t = 0.30
    result = {'note': 'CPU additive composite of the exact R10 bolt/sheet shader math over R9 baseline PNGs; '
                      'env.flash scene lift (hemi/amb/fill x1.8, fog lerp) is NOT included, so real frames are brighter.',
              'pulse': pulse, 'uFlash': uflash, 'views': {}, 'storm': {}}
    os.makedirs(os.path.join(ROOT, 'previews'), exist_ok=True)
    jobs = [(v, f'r9_{v}.png') for v in ['start', 'hub', 'site_n', 'site_s', 'site_e', 'site_w']]
    jobs.append(('start', 'r9_storm.png'))   # storm frame uses the start camera
    for idx, (v, png) in enumerate(jobs):
        label = 'storm' if png.endswith('storm.png') else v
        d = dump[v]
        cam_pos = np.array(d['camera']['pos'], float)
        fwd_raw = np.array(d['camera']['target'], float) - cam_pos
        fwd, right, up = basis(fwd_raw)
        tanV = np.tan(np.radians(d['camera']['fov']) / 2); tanH = tanV * 16 / 9
        # pixel rays
        xs = (np.arange(W) + 0.5) / W * 2 - 1
        ys = 1 - (np.arange(H) + 0.5) / H * 2
        nx, ny = np.meshgrid(xs, ys)
        dx = fwd[0] + right[0] * nx * tanH + up[0] * ny * tanV
        dy = fwd[1] + right[1] * nx * tanH + up[1] * ny * tanV
        dz = fwd[2] + right[2] * nx * tanH + up[2] * ny * tanV
        ln = np.sqrt(dx * dx + dy * dy + dz * dz)
        dx /= ln; dy /= ln; dz /= ln
        el = np.arcsin(dy); az = np.arctan2(dz, dx)
        # ---- sheet ----
        s = d['sheet']
        da = az - s['bearing']
        da = (da + np.pi) % (2 * np.pi) - np.pi
        u = da / s['azHalf'] * 0.5 + 0.5
        vv = (el - s['elevLo']) / (s['elevHi'] - s['elevLo'])
        inside = (u >= 0) & (u <= 1) & (vv >= 0) & (vv <= 1) & (dx * fwd[0] + dy * fwd[1] + dz * fwd[2] > 0)
        lin_add = np.zeros((H, W, 3))
        if inside.any():
            col = sheet_shader(u[inside], vv[inside], s['seed'], t, pulse, s['amp'])
            lin_add[inside] += col
        # ---- bolt ----
        b = d['bolt']
        pos = np.array(b['pos'], float).reshape(-1, 3)
        tan = np.array(b['tan'], float).reshape(-1, 3)
        side = np.array(b['side'], float)
        par = np.array(b['par'], float).reshape(-1, 4)
        nV = len(pos)
        # vertex expansion (BOLT_VS)
        toCam = cam_pos[None, :] - pos
        sd = np.cross(tan, toCam)
        sl = np.linalg.norm(sd, axis=1, keepdims=True)
        sd = np.where(sl > 1e-4, sd / np.maximum(sl, 1e-9), np.array([1.0, 0.0, 0.0]))
        w = par[:, 0].copy()
        along = par[:, 1]; kind = par[:, 3]; bright = par[:, 2]
        taper = (0.62 + (1.12 - 0.62) * smoothstep(0.0, 0.10, along)) * (1 - 0.58 * smoothstep(0.72, 1.0, along))
        wob = 1 + 0.10 * np.sin(t * 73.0 + along * 41.0 + kind * 7.0)
        wp = pos + sd * (side * w * taper * wob)[:, None]
        px, py, pz = project(wp, cam_pos, fwd, right, up, tanV, tanH)
        sx = (px + 1) * 0.5 * W; sy = (1 - py) * 0.5 * H
        idx = np.array(b['idx'], int).reshape(-1, 3)
        # barycentric rasterization per triangle
        for tri in idx:
            i0, i1, i2 = tri
            if pz[i0] <= 0.01 or pz[i1] <= 0.01 or pz[i2] <= 0.01:
                continue
            x0, y0, x1, y1, x2, y2 = sx[i0], sy[i0], sx[i1], sy[i1], sx[i2], sy[i2]
            minx = int(max(0, np.floor(min(x0, x1, x2)))); maxx = int(min(W - 1, np.ceil(max(x0, x1, x2))))
            miny = int(max(0, np.floor(min(y0, y1, y2)))); maxy = int(min(H - 1, np.ceil(max(y0, y1, y2))))
            if maxx < minx or maxy < miny:
                continue
            den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
            if abs(den) < 1e-9:
                continue
            gx, gy = np.meshgrid(np.arange(minx, maxx + 1) + 0.5, np.arange(miny, maxy + 1) + 0.5)
            l0 = ((y1 - y2) * (gx - x2) + (x2 - x1) * (gy - y2)) / den
            l1 = ((y2 - y0) * (gx - x2) + (x0 - x2) * (gy - y2)) / den
            l2 = 1 - l0 - l1
            hit = (l0 >= -0.001) & (l1 >= -0.001) & (l2 >= -0.001)
            if not hit.any():
                continue
            # interpolate varyings
            across = l0 * side[i0] + l1 * side[i1] + l2 * side[i2]
            al = l0 * par[i0, 1] + l1 * par[i1, 1] + l2 * par[i2, 1]
            br = l0 * par[i0, 2] + l1 * par[i1, 2] + l2 * par[i2, 2]
            kd = l0 * par[i0, 3] + l1 * par[i1, 3] + l2 * par[i2, 3]
            ax = np.abs(across)
            core = np.exp(-ax * ax * 30.0); halo = np.exp(-ax * ax * 4.5)
            ends = smoothstep(0.0, 0.035, al) * (1 - smoothstep(0.90, 1.0, al))
            tcol = core * 1.15 + (1 - kd) * 0.20
            c = np.clip(tcol, 0, 1)
            col = np.array([0.46, 0.22, 1.0]) * (1 - c[..., None]) + np.array([0.62, 0.88, 1.0]) * c[..., None]
            wmix = (core * core * 0.75)[..., None]
            col = col * (1 - wmix) + np.array([1.0, 1.0, 1.0]) * wmix
            amp = (core * 1.45 + halo * 0.42) * br * ends * uflash
            sub = lin_add[miny:maxy + 1, minx:maxx + 1]
            add = col * (amp * hit)[..., None]
            sub += add
        # ---- composite in linear ----
        base = np.asarray(Image.open(os.path.join(PREV, png)).convert('RGB')).astype(np.float64) / 255.0
        bl = srgb_to_lin(base)
        comp = np.clip(bl + lin_add, 0, 1)
        cs = lin_to_srgb(comp)
        luma_b = base.mean(axis=2) * 255
        luma_a = cs.mean(axis=2) * 255
        delta = luma_a - luma_b
        # metrics over pixels touched by the lightning (lin_add > tiny) and the whole frame
        touched = lin_add.max(axis=2) > 0.01
        band = inside
        def stats(mask):
            if not mask.any():
                return None
            return {
                'px': int(mask.sum()),
                'meanLumaBefore': round(float(luma_b[mask].mean()), 1),
                'meanLumaAfter': round(float(luma_a[mask].mean()), 1),
                'deltaMean': round(float(delta[mask].mean()), 1),
                'deltaMax': round(float(delta[mask].max()), 1),
                'pctDeltaGe8': round(float((delta[mask] >= 8).mean() * 100), 1),
                'pctClipped': round(float((cs[mask].max(axis=1) >= 0.995).mean() * 100), 2),
            }
        whole = {
            'meanLumaBefore': round(float(luma_b.mean()), 1),
            'meanLumaAfter': round(float(luma_a.mean()), 1),
            'deltaMean': round(float(delta.mean()), 2),
            'pctPixelsDeltaGe8': round(float((delta >= 8).mean() * 100), 2),
            'pctPixelsClipped': round(float((cs.max(axis=2) >= 0.995).mean() * 100), 2),
        }
        rec = {'image': png, 'sheetBand': stats(band), 'boltTouched': stats(touched & ~band),
               'touchedAll': stats(touched), 'wholeFrame': whole}
        if label == 'storm':
            result['storm'] = rec
        else:
            result['views'][label] = rec
        outpng = os.path.join(ROOT, 'previews', f'sim_{label}.png')
        Image.fromarray((cs * 255).round().astype(np.uint8)).save(outpng)
    with open(os.path.join(ROOT, 'audits/composite_sim.json'), 'w') as f:
        json.dump(result, f, indent=1)
    for k, rec in list(result['views'].items()) + [('storm', result['storm'])]:
        w = rec['wholeFrame']; b = rec['sheetBand']; t2 = rec['touchedAll']
        print(f"{k:7s} whole +{w['deltaMean']:5.1f} luma, px>=8: {w['pctPixelsDeltaGe8']:4.1f}%, clipped {w['pctPixelsClipped']:.2f}% | "
              f"lightning px {t2['px']:6d}, delta mean {t2['deltaMean']:5.1f}, >=8: {t2['pctDeltaGe8']:5.1f}%, clip {t2['pctClipped']:.2f}%")
    return 0

if __name__ == '__main__':
    sys.exit(main())
