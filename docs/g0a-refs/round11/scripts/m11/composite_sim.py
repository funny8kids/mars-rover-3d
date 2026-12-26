#!/usr/bin/env python3
"""m11 (R11) — CPU additive composite of the v3 / legacy-R10 lightning shaders over the R10
preview frames (docs/g0a-refs/round10/previews/r10_*.png).

Numeric twin of BOLT_VS/BOLT_FS and SHEET_VS/SHEET_FS (incl. v3 uBoost/uHalo/uHit) at the
--shot=bolt capture age (12 ms, flash 0.7866). Adds the lightning linearly onto the R10 frame,
masked by the rasterised outpost-station silhouettes and the 57 std-megacity OBBs (only
occluders closer than the strike radius hide it). NOT a WebGL capture; env.flash scene lift
(hemi/amb/fill + fog lerp) and post lightning glare are NOT included, so real frames are
brighter — the metric is a conservative lower bound on visible lightning.
"""
import json, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(ROOT, '../../..'))
PREV = os.path.join(REPO, 'docs/g0a-refs/round10/previews')
W, H = 1280, 720
SMW, SMH = 320, 180

def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)

def fract(x): return x - np.floor(x)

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

def sheet_shader(u, v, seed, t, pulse, amp, hit):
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
    flare = core * core * hit * amp * 0.36
    return col * (a * pulse * amp * 0.55 + flare)[..., None]

def basis(fwd):
    fwd = np.asarray(fwd, float); fwd = fwd / np.linalg.norm(fwd)
    right = np.cross(fwd, [0.0, 1.0, 0.0]); right /= np.linalg.norm(right)
    up = np.cross(right, fwd); up /= np.linalg.norm(up)
    return fwd, right, up

def srgb_to_lin(c): return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def lin_to_srgb(c): return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(np.clip(c, 0, None), 1 / 2.4) - 0.055)

def occluded_mask(dirs, cam_pos, maxd, occluders):
    """dirs (N,3) unit world directions from cam_pos; True where an OBB is hit closer than maxd."""
    N = dirs.shape[0]
    occ = np.zeros(N, dtype=bool)
    if N == 0: return occ
    cx, cy, cz = cam_pos
    for b in occluders:
        e = b['inv']; mn = b['min']; mx = b['max']
        lx = e[0] * cx + e[4] * cy + e[8] * cz + e[12]
        ly = e[1] * cx + e[5] * cy + e[9] * cz + e[13]
        lz = e[2] * cx + e[6] * cy + e[10] * cz + e[14]
        ddx = e[0] * dirs[:, 0] + e[4] * dirs[:, 1] + e[8] * dirs[:, 2]
        ddy = e[1] * dirs[:, 0] + e[5] * dirs[:, 1] + e[9] * dirs[:, 2]
        ddz = e[2] * dirs[:, 0] + e[6] * dirs[:, 1] + e[10] * dirs[:, 2]
        tmin = np.zeros(N); tmax = np.full(N, 1e9); ok = np.ones(N, dtype=bool)
        for (lo, hi, o, d) in ((mn[0], mx[0], lx, ddx), (mn[1], mx[1], ly, ddy), (mn[2], mx[2], lz, ddz)):
            par = np.abs(d) < 1e-12
            inside = (o >= lo) & (o <= hi)
            ok &= (~par) | inside
            t1 = (lo - o) / np.where(par, 1.0, d)
            t2 = (hi - o) / np.where(par, 1.0, d)
            tlo = np.minimum(t1, t2); thi = np.maximum(t1, t2)
            tmin = np.where(par, tmin, np.maximum(tmin, tlo))
            tmax = np.where(par, tmax, np.minimum(tmax, thi))
            ok &= tmin <= tmax
        occ |= ok & (tmin > 0.1) & (tmin < maxd - 2.0)
    return occ

def load_pgm(path):
    buf = open(path, 'rb').read()
    # P5\n320 180\n255\n
    parts = buf.split(b'\n', 3)
    data = parts[3]
    return np.frombuffer(data, dtype=np.uint8).reshape(SMH, SMW) > 0

def main():
    dump = json.load(open(os.path.join(ROOT, 'audits/strike_dump.json')))
    occluders = json.load(open(os.path.join(ROOT, 'audits/occluders.json')))
    masks = {}
    for v in ['start', 'hub', 'site_n', 'site_s', 'site_e', 'site_w', 'chase_start', 'chase_hub']:
        masks[v] = load_pgm(os.path.join(ROOT, 'audits', f'station_mask_{v}.pgm'))
    jobs = [(v, f'r10_{v}.png', v) for v in ['start', 'hub', 'site_n', 'site_s', 'site_e', 'site_w', 'chase_start', 'chase_hub']]
    jobs.append(('storm', 'r10_storm_start.png', 'start'))
    t = 0.012   # shot10 --shot=bolt capture age (flash 0.7866)
    result = {'note': 'CPU additive composite of the exact v3/R10 bolt+sheet shader math over the R10 '
                      'preview PNGs at age 12 ms; station silhouettes + megacity OBBs (closer than the strike '
                      'radius) occlude; env.flash scene lift / post glare NOT included (real frames brighter).',
              'age': t, 'views': {}, 'storm': {}}
    os.makedirs(os.path.join(ROOT, 'previews'), exist_ok=True)
    xs = (np.arange(W) + 0.5) / W * 2 - 1
    ys = 1 - (np.arange(H) + 0.5) / H * 2
    nx, ny = np.meshgrid(xs, ys)
    for mode in ['v3', 'r10']:
        for (view, png, maskview) in jobs:
            d = dump[maskview]['modes'][mode]
            cam = dump[maskview]['camera']
            cam_pos = np.array(cam['pos'], float)
            fwd, right, up = basis(np.array(cam['target'], float) - cam_pos)
            tanV = np.tan(np.radians(cam['fov']) / 2); tanH = tanV * 16 / 9
            dx = fwd[0] + right[0] * nx * tanH + up[0] * ny * tanV
            dy = fwd[1] + right[1] * nx * tanH + up[1] * ny * tanV
            dz = fwd[2] + right[2] * nx * tanH + up[2] * ny * tanV
            ln = np.sqrt(dx * dx + dy * dy + dz * dz)
            dx /= ln; dy /= ln; dz /= ln
            el = np.arcsin(dy); az = np.arctan2(dz, dx)
            # occlusion mask per pixel direction (station + OBB)
            station = np.repeat(np.repeat(masks[maskview], H // SMH, axis=0), W // SMW, axis=1)
            lin_add = np.zeros((H, W, 3))
            touched_raw = np.zeros((H, W), dtype=bool)
            # ---- sheet ----
            s = d['sheet']
            da = (az - s['bearing'] + np.pi) % (2 * np.pi) - np.pi
            u = da / s['azHalf'] * 0.5 + 0.5
            vv = (el - s['elevLo']) / (s['elevHi'] - s['elevLo'])
            inside = (u >= 0) & (u <= 1) & (vv >= 0) & (vv <= 1) & (dx * fwd[0] + dy * fwd[1] + dz * fwd[2] > 0)
            sheet_ok = np.zeros((H, W), dtype=bool)
            if inside.any():
                col = sheet_shader(u[inside], vv[inside], s['seed'], t, s['pulse'], s['amp'], s['hit'])
                lin_add[inside] += col
                touched_raw |= inside
                dirs = np.stack([dx[inside], dy[inside], dz[inside]], axis=1)
                occ = occluded_mask(dirs, cam_pos, s['radius'], occluders)
                st = station[inside]
                sheet_ok[inside] = ~(occ | st)
                lin_add[inside] *= (~(occ | st))[:, None]
            # ---- bolt ----
            b = d['bolt']
            pos = np.array(b['pos'], float).reshape(-1, 3)
            tan = np.array(b['tan'], float).reshape(-1, 3)
            side = np.array(b['side'], float)
            par = np.array(b['par'], float).reshape(-1, 4)
            toCam = cam_pos[None, :] - pos
            sd = np.cross(tan, toCam)
            sl = np.linalg.norm(sd, axis=1, keepdims=True)
            sd = np.where(sl > 1e-4, sd / np.maximum(sl, 1e-9), np.array([1.0, 0.0, 0.0]))
            w = par[:, 0].copy()
            along = par[:, 1]; kind = par[:, 3]; bright = par[:, 2]
            taper = (0.62 + (1.12 - 0.62) * smoothstep(0.0, 0.10, along)) * (1 - 0.58 * smoothstep(0.72, 1.0, along))
            wob = 1 + 0.10 * np.sin(t * 73.0 + along * 41.0 + kind * 7.0)
            wp = pos + sd * (side * w * taper * wob)[:, None]
            dd = wp - cam_pos
            pz = dd @ fwd
            px = (dd @ right) / np.maximum(pz, 1e-6) / tanH
            py = (dd @ up) / np.maximum(pz, 1e-6) / tanV
            sx = (px + 1) * 0.5 * W; sy = (1 - py) * 0.5 * H
            idx = np.array(b['idx'], int).reshape(-1, 3)
            bolt_add = np.zeros((H, W, 3))
            bolt_touch = np.zeros((H, W), dtype=bool)
            uflash = b['uFlash']; uboost = b['uBoost']; uhalo = b['uHalo']
            for tri in idx:
                i0, i1, i2 = tri
                if pz[i0] <= 0.01 or pz[i1] <= 0.01 or pz[i2] <= 0.01:
                    continue
                x0, y0, x1, y1, x2, y2 = sx[i0], sy[i0], sx[i1], sy[i1], sx[i2], sy[i2]
                minx = int(max(0, np.floor(min(x0, x1, x2)))); maxx = int(min(W - 1, np.ceil(max(x0, x1, x2))))
                miny = int(max(0, np.floor(min(y0, y1, y2)))); maxy = int(min(H - 1, np.ceil(max(y0, y1, y2))))
                if maxx < minx or maxy < miny: continue
                den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
                if abs(den) < 1e-9: continue
                gx, gy = np.meshgrid(np.arange(minx, maxx + 1) + 0.5, np.arange(miny, maxy + 1) + 0.5)
                l0 = ((y1 - y2) * (gx - x2) + (x2 - x1) * (gy - y2)) / den
                l1 = ((y2 - y0) * (gx - x2) + (x0 - x2) * (gy - y2)) / den
                l2 = 1 - l0 - l1
                hit = (l0 >= -0.001) & (l1 >= -0.001) & (l2 >= -0.001)
                if not hit.any(): continue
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
                amp = (core * 1.45 + halo * 0.42 * uhalo) * br * ends * uflash * uboost
                add = col * (amp * hit)[..., None]
                bolt_add[miny:maxy + 1, minx:maxx + 1] += add
                bolt_touch[miny:maxy + 1, minx:maxx + 1] |= hit & (amp > 0.002)
            # bolt occlusion at the strike radius (OBB closer than r, station silhouette)
            bi = np.where(bolt_touch & (bolt_add.max(axis=2) > 0.002))
            if len(bi[0]):
                dirs = np.stack([dx[bi], dy[bi], dz[bi]], axis=1)
                occ = occluded_mask(dirs, cam_pos, d['counts']['r'], occluders)
                st = station[bi]
                keep = ~(occ | st)
                bolt_add[bi] *= keep[:, None]
                bolt_keep = np.zeros((H, W), dtype=bool); bolt_keep[bi] = keep
            else:
                bolt_keep = np.zeros((H, W), dtype=bool)
            lin_add += bolt_add
            # ---- composite ----
            base = np.asarray(Image.open(os.path.join(PREV, png)).convert('RGB')).astype(np.float64) / 255.0
            bl = srgb_to_lin(base)
            comp = np.clip(bl + lin_add, 0, 1)
            cs = lin_to_srgb(comp)
            luma_b = base.mean(axis=2) * 255
            luma_a = cs.mean(axis=2) * 255
            delta = luma_a - luma_b
            touched = lin_add.max(axis=2) > 0.01
            raw_touched = touched_raw | (bolt_add.max(axis=2) > 0.01) | (bolt_touch & (bolt_keep))
            raw_px = int((touched_raw | bolt_touch).sum())
            vis_px = int(touched.sum())
            def stats(mask):
                if not mask.any(): return None
                return {'px': int(mask.sum()), 'meanLumaBefore': round(float(luma_b[mask].mean()), 1),
                        'meanLumaAfter': round(float(luma_a[mask].mean()), 1),
                        'deltaMean': round(float(delta[mask].mean()), 1),
                        'deltaMax': round(float(delta[mask].max()), 1),
                        'pctDeltaGe8': round(float((delta[mask] >= 8).mean() * 100), 1),
                        'pctClipped': round(float((cs[mask].max(axis=1) >= 0.995).mean() * 100), 2)}
            rec = {'image': png, 'mode': mode, 'geometricPx': raw_px, 'visiblePx': vis_px,
                   'visibleSharePct': round(vis_px / max(1, raw_px) * 100, 1),
                   'boltVisiblePx': int((bolt_add.max(axis=2) > 0.01).sum()),
                   'sheetVisiblePx': int((inside & sheet_ok & (lin_add.max(axis=2) > 0.01)).sum()),
                   'lightning': stats(touched),
                   'wholeFrame': {'meanLumaBefore': round(float(luma_b.mean()), 1),
                                  'meanLumaAfter': round(float(luma_a.mean()), 1),
                                  'deltaMean': round(float(delta.mean()), 2),
                                  'pctPixelsDeltaGe8': round(float((delta >= 8).mean() * 100), 2),
                                  'pctPixelsClipped': round(float((cs.max(axis=2) >= 0.995).mean() * 100), 2)}}
            key = 'storm' if view == 'storm' else view
            bucket = result['storm'] if key == 'storm' else result['views'].setdefault(key, {})
            bucket[mode] = rec
            outpng = os.path.join(ROOT, 'previews', f'sim_{key}_{mode}.png')
            Image.fromarray((cs * 255).round().astype(np.uint8)).save(outpng)
    with open(os.path.join(ROOT, 'audits/composite_sim.json'), 'w') as f:
        json.dump(result, f, indent=1)
    print('view       mode  geomPx visPx  share%  boltPx | light dMean  >=8%  clip% | whole +dMean >=8%  clip%')
    for key in list(result['views'].keys()) + ['storm']:
        for mode in ['v3', 'r10']:
            rec = (result['storm'] if key == 'storm' else result['views'][key]).get(mode)
            if not rec: continue
            l = rec['lightning'] or {}
            w = rec['wholeFrame']
            print(f"{key:10s} {mode:4s} {rec['geometricPx']:6d} {rec['visiblePx']:6d} {rec['visibleSharePct']:6.1f} {rec['boltVisiblePx']:6d} | "
                  f"{l.get('deltaMean', 0):5.1f} {l.get('pctDeltaGe8', 0):5.1f} {l.get('pctClipped', 0):5.2f} | "
                  f"+{w['deltaMean']:5.2f} {w['pctPixelsDeltaGe8']:5.2f} {w['pctPixelsClipped']:5.2f}")
    return 0

if __name__ == '__main__':
    sys.exit(main())
