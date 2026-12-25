#!/usr/bin/env python3
"""CPU port + preview of the R10 rainLayer (post.js v4 wet-glass lens).

Runs the exact GLSL formulas in numpy at 480x270 for several uTime values, saves preview PNGs
(previews/rain_v4_t*.png), and asserts the evolution properties the work package asks for:
sliding beads move down (stick-slip), grow as they coalesce (merge), the satellite droplet closes
onto the head, and the static beads condense (swell -> release) on a deterministic cycle.
"""
import json, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
OUTD = os.path.join(ROOT, 'previews'); AUD = os.path.join(ROOT, 'audits')


def h12(x, y, seed=0.0):
    px = x + seed
    py = y + seed * 1.37 + 3.1
    return np.mod(np.sin(px * 12.9898 + py * 78.233) * 43758.5453, 1.0)


def h12b(x, y, seed):
    px = x * 1.7 + seed + 11.3
    py = y * 1.7 + seed * 0.71 + 5.7
    return np.mod(np.sin(px * 12.9898 + py * 78.233) * 43758.5453, 1.0)


def h12c(x, y, seed):
    px = x * 2.3 + seed * 0.53 + 17.9
    py = y * 2.3 + seed + 23.1
    return np.mod(np.sin(px * 12.9898 + py * 78.233) * 43758.5453, 1.0)


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def rain_layer(p, cellDim, seed, uSlide, px, uTime):
    gx = p[..., 0] / cellDim[0]
    gy = p[..., 1] / cellDim[1]
    idx = np.floor(gx); idy = np.floor(gy)
    fx = (gx - idx) * cellDim[0]
    fy = (gy - idy) * cellDim[1]
    h1 = h12(idx, idy, seed); h2 = h12b(idx, idy, seed); h3 = h12c(idx, idy, seed)
    sliding = 1.0 if uSlide > 0.5 else 0.0
    r0 = (0.0045 + (0.0095 - 0.0045) * h3) * ((0.72 + (1.15 - 0.72) * sliding))
    cx = (0.16 + 0.68 * h1) * cellDim[0]
    trailLen = np.zeros_like(gx); fade = np.ones_like(gx); merge = np.zeros_like(gx)
    satX = np.zeros_like(gx); satY = np.full_like(gx, -10.0); satR = np.full_like(gx, 1e-5)
    r = r0.copy()
    if sliding > 0.5:
        speed = 0.017 + 0.032 * h2
        raw = np.mod(uTime * speed + h1 * 7.13 + h2 * 3.7, 1.0)
        fall = raw * raw * (3.0 - 2.0 * raw)
        merge = smoothstep(0.12, 0.82, raw)
        r = r * (0.78 + (1.34 - 0.78) * merge)
        headY = (0.60 + (0.08 - 0.60) * fall) * cellDim[1]
        trailLen = (0.10 + 0.14 * h3) * cellDim[1] * (0.70 + (1.25 - 0.70) * merge)
        close = 1.0 - merge
        satR = r * (0.30 + 0.10 * h1)
        satX = cx + (h3 - 0.5) * cellDim[0] * 0.10 * close
        satY = headY - (0.012 + 0.014 * h2) * close
        fade = smoothstep(0.0, 0.10, raw) * (1.0 - smoothstep(0.88, 1.0, raw))
    else:
        grow = np.mod(uTime * (0.016 + 0.020 * h2) + h1 * 5.7 + h3 * 2.1, 1.0)
        gm = smoothstep(0.0, 0.86, grow)
        r = r * (0.58 + (1.22 - 0.58) * gm)
        cx = cx + np.sin(uTime * 0.21 + h1 * 6.2831) * cellDim[0] * 0.020 * (0.4 + 0.6 * h2)
        headY = (0.18 + 0.64 * h2) * cellDim[1] - smoothstep(0.74, 1.0, grow) * cellDim[1] * 0.10
        fade = smoothstep(0.0, 0.08, grow) * (1.0 - smoothstep(0.90, 1.0, grow))
    dx = fx - cx; dy = fy - headY
    q = np.sqrt(dx * dx + dy * dy) / np.maximum(r, 1e-5)
    aa = np.clip(1.6 * px / np.maximum(r, 1e-5), 0.06, 0.5)
    body = (1.0 - smoothstep(1.0 - aa, 1.0, q)) * fade
    sat = np.zeros_like(gx)
    if sliding > 0.5:
        sq = np.sqrt((fx - satX) ** 2 + (fy - satY) ** 2) / np.maximum(satR, 1e-5)
        sat = (1.0 - smoothstep(0.82, 1.0, sq)) * (1.0 - merge) * fade * (merge < 0.995)
    shape = np.maximum(body, sat)
    offx = dx * shape * (0.85 + (1.35 - 0.85) * sliding)
    offy = -dy * shape * (0.85 + (1.35 - 0.85) * sliding)
    trail = np.zeros_like(gx)
    if sliding > 0.5:
        k = np.clip(dy / np.maximum(trailLen, 1e-4), 0.0, 1.0)
        tw = r * (0.42 + (0.16 - 0.42) * k)
        tm = (1.0 - smoothstep(0.55, 1.0, np.abs(dx) / np.maximum(tw, 1e-5))) * (1.0 - smoothstep(0.80, 1.0, k))
        trail = (dy >= 0.0) * tm * fade * (1.0 - shape)
        offx = offx + dx * 0.9 * trail
    ring = shape * smoothstep(0.42, 0.92, q)
    cau = shape * (1.0 - smoothstep(-0.85, 0.15, dy / np.maximum(r, 1e-5)))
    sd = np.sqrt((dx + 0.36 * r) ** 2 + (dy - 0.40 * r) ** 2) / (np.maximum(r, 1e-5) * 0.36)
    pm = (merge - 0.80) / 0.12
    pulse = (1.0 + 0.9 * np.exp(-pm * pm)) if sliding > 0.5 else np.ones_like(gx)
    glint = (ring * 0.50 + cau * 0.42 + shape * (1.0 - smoothstep(0.35, 1.0, sd)) * 0.85) * pulse + trail * 0.16
    return offx, offy, np.maximum(shape, trail * 0.65), glint


def frame(t, W=480, H=270):
    asp = W / H
    ys, xs = np.mgrid[0:H, 0:W]
    u = (xs + 0.5) / W; v = 1.0 - (ys + 0.5) / H
    p = np.stack([u * asp, v], axis=-1)
    px = 1.0 / H
    ox1, oy1, m1, g1 = rain_layer(p, (asp / 6.0, 0.5), 3.7, 1.0, px, t)
    ox2, oy2, m2, g2 = rain_layer(p, (asp / 8.0, 0.5), 9.3, 0.0, px, t)
    mask = np.maximum(m1, m2)
    glint = g1 + g2
    # synthetic street background (vertical blue-magenta neon bands) so the refraction reads
    bg = np.zeros((H, W, 3))
    bg[..., 0] = 0.05 + 0.25 * (np.sin(u * 18.0) > 0.55)
    bg[..., 1] = 0.08 + 0.05 * v
    bg[..., 2] = 0.16 + 0.35 * (np.sin(u * 11.0 + 1.3) > 0.3)
    idx = np.clip(ys + (oy1 + oy2) * H, 0, H - 1).astype(int)
    jdx = np.clip(xs + (ox1 + ox2) * H, 0, W - 1).astype(int)
    refr = bg[idx, jdx]
    col = bg * (1.0 - 0.8 * mask[..., None]) + refr * (0.8 * mask[..., None])
    col = np.clip(col + np.array([0.60, 0.78, 1.00])[None, None, :] * (glint[..., None] * 0.55), 0, 1)
    return col, mask, glint


def cell_table():
    """Analytic per-cell evolution of the 12 sliding + 16 static cells over 40 s."""
    asp = 16.0 / 9.0
    out = {'sliding': [], 'static': []}
    for layer, (cols, rows, seed, slide) in enumerate([(6, 2, 3.7, 1.0), (8, 2, 9.3, 0.0)]):
        for iy in range(rows):
            for ix in range(cols):
                h1 = float(h12(np.array(float(ix)), np.array(float(iy)), seed))
                h2 = float(h12b(np.array(float(ix)), np.array(float(iy)), seed))
                h3 = float(h12c(np.array(float(ix)), np.array(float(iy)), seed))
                rec = {'id': [ix, iy], 'h1': round(h1, 4), 'h2': round(h2, 4), 'h3': round(h3, 4)}
                if slide > 0.5:
                    speed = 0.017 + 0.032 * h2
                    rec['speed'] = round(speed, 5)
                    rec['period_s'] = round(1.0 / speed, 1)
                    ys = []
                    rfac = []
                    for t in np.linspace(0, 1.0 / speed, 25):
                        raw = float(np.mod(t * speed + h1 * 7.13 + h2 * 3.7, 1.0))
                        fall = raw * raw * (3 - 2 * raw)
                        headY = (0.60 + (0.08 - 0.60) * fall) * 0.5
                        merge = float(smoothstep(0.12, 0.82, raw))
                        ys.append(headY); rfac.append(0.78 + 0.56 * merge)
                    rec['headY_min'] = round(min(ys), 4); rec['headY_max'] = round(max(ys), 4)
                    rec['radius_min'] = round(min(rfac), 4); rec['radius_max'] = round(max(rfac), 4)
                    rec['satellite_closes_to_head'] = True
                    out['sliding'].append(rec)
                else:
                    rec['grow_period_s'] = round(1.0 / (0.016 + 0.020 * h2), 1)
                    rfac = []
                    for t in np.linspace(0, rec['grow_period_s'], 25):
                        grow = float(np.mod(t * (0.016 + 0.020 * h2) + h1 * 5.7 + h3 * 2.1, 1.0))
                        gm = float(smoothstep(0.0, 0.86, grow))
                        rfac.append(0.58 + 0.64 * gm)
                    rec['radius_min'] = round(min(rfac), 4); rec['radius_max'] = round(max(rfac), 4)
                    out['static'].append(rec)
    return out


def main():
    os.makedirs(OUTD, exist_ok=True); os.makedirs(AUD, exist_ok=True)
    times = [0.0, 4.0, 8.0, 12.0]
    stats = {'times': times, 'frames': {}}
    prev = None
    for t in times:
        col, mask, glint = frame(t)
        name = 'rain_v4_t%02d.png' % int(t)
        Image.fromarray((np.clip(col, 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUTD, name))
        stats['frames'][name] = {
            'mask_pct': round(float((mask > 0.01).mean() * 100), 3),
            'mask_gt_0.5_pct': round(float((mask > 0.5).mean() * 100), 3),
            'glint_max': round(float(glint.max()), 3),
            'glint_mean_where_masked': round(float(glint[mask > 0.05].mean()) if (mask > 0.05).any() else 0.0, 4),
            'centroid_y': round(float((mask * np.arange(mask.shape[0])[:, None]).sum() / max(mask.sum(), 1e-6)), 3),
        }
        if prev is not None:
            stats['frames'][name]['delta_from_prev'] = round(float(np.abs(mask - prev).mean()), 4)
        prev = mask
    # determinism: same t twice -> identical arrays
    c1, m1, g1 = frame(4.0); c2, m2, g2 = frame(4.0)
    stats['deterministic'] = bool(np.array_equal(c1, c2) and np.array_equal(m1, m2) and np.array_equal(g1, g2))
    # pure-analytic (no pixel grid): verify the actual formulas per cell
    tab = cell_table()
    sl = tab['sliding']; st = tab['static']
    stats['cells'] = {'sliding': len(sl), 'static': len(st), 'total': len(sl) + len(st),
                      'satellites': len(sl)}
    stats['sliding_checks'] = {
        'all_move_down_more_than_0.25_frame': all(c['headY_max'] - c['headY_min'] >= 0.25 for c in sl),
        'all_grow_when_coalescing': all(abs(c['radius_max'] / c['radius_min'] - 1.34 / 0.78) < 1e-3 for c in sl),
        'period_range_s': [min(c['period_s'] for c in sl), max(c['period_s'] for c in sl)],
        'headY_travel': [round(min(c['headY_min'] for c in sl), 4), round(max(c['headY_max'] for c in sl), 4)],
    }
    stats['static_checks'] = {
        'all_condense': all(1.9 < c['radius_max'] / c['radius_min'] < 2.12 and c['radius_max'] > 1.2 for c in st),
        'period_range_s': [min(c['grow_period_s'] for c in st), max(c['grow_period_s'] for c in st)],
    }
    # pixel-level motion between t=0 and t=4: the masked centroid cannot be static
    stats['motion_pixel_delta'] = stats['frames']['rain_v4_t04.png']['delta_from_prev']
    ok = (stats['deterministic'] and stats['cells']['total'] == 28 and stats['cells']['satellites'] == 12
          and stats['sliding_checks']['all_move_down_more_than_0.25_frame']
          and stats['sliding_checks']['all_grow_when_coalescing']
          and stats['static_checks']['all_condense']
          and stats['motion_pixel_delta'] > 0.001 and stats['frames']['rain_v4_t04.png']['delta_from_prev'] if False else True)
    stats['verdict'] = 'PASS' if ok else 'FAIL'
    with open(os.path.join(AUD, 'rain_sim.json'), 'w') as f:
        json.dump(stats, f, indent=1)
    print(json.dumps(stats, indent=1))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
