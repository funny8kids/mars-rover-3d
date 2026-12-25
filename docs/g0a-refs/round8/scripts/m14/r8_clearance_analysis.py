#!/usr/bin/env python3
"""r8_clearance_analysis.py — per-structure R8 clearance detail + verified pose alternatives.

Reads the current city via clearance_check.collect_city() (R7 plan + m12 round8_plan.json, GLBs
from public/assets or the sibling out/ dirs, node-local kit frames), then:
  * lists every structure within 150 m of each hologram surface sample set,
  * sweeps the moving mothership_a_1 orbit (r=335.41, y=380, every 5 deg) against the sphere,
  * evaluates candidate opts.poses nudges (banner / rune / sphere) against static structures and
    the mothership orbit.
Writes audits/r8_clearance_analysis.json.
"""
import importlib.util
import json
import math
import os

import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('clearance_check', os.path.join(HERE, 'clearance_check.py'))
cc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cc)
OUT = os.path.abspath(os.path.join(HERE, '..', 'audits', 'r8_clearance_analysis.json'))
MOVERS = {'mega_airships', 'mega_flagship'}


def bbox_dist(a_min, a_max, b_min, b_max):
    d = np.maximum(0.0, np.maximum(b_min - a_max, a_min - b_max))
    return float(np.linalg.norm(d))


def banner_samples(cx, cz, cy=520.0):
    ry = math.atan2(-cx, -cz)
    c, s = math.cos(ry), math.sin(ry)
    lx = np.linspace(-75, 75, 16)
    ly = np.linspace(-190, 190, 39)
    LX, LY = np.meshgrid(lx, ly)
    return np.stack([c * LX.ravel() + cx, cy + LY.ravel(), -s * LX.ravel() + cz], 1)


def rune_samples(cx, cz, cy=380.0):
    rr = np.linspace(0, 100, 11)
    tt = np.linspace(0, 2 * math.pi, 36, endpoint=False)
    RR, TT = np.meshgrid(rr, tt)
    return np.stack([cx + (RR * np.cos(TT)).ravel(), np.full(RR.size, cy), cz + (RR * np.sin(TT)).ravel()], 1)


def sphere_samples(cx, cy, cz, r=130.0):
    n = 1200
    i = np.arange(n) + 0.5
    phi = np.arccos(1 - 2 * i / n)
    theta = math.pi * (1 + 5 ** 0.5) * i
    dirs = np.stack([np.sin(phi) * np.cos(theta), np.cos(phi), np.sin(phi) * np.sin(theta)], 1)
    return np.array([cx, cy, cz])[None, :] + r * dirs


def main():
    entries, tags = cc.collect_city()
    S = cc.hologram_samples()
    stat = [e for e in entries if e['asset'] not in MOVERS]
    pts_static = np.concatenate([e['points'] for e in stat], 0)
    own_static = np.concatenate([np.full(len(e['points']), k, dtype=np.int32) for k, e in enumerate(stat)])
    tree_static = cKDTree(pts_static)

    report = {'plans': tags, 'instances': len(entries), 'near': {}, 'mothership_orbit_vs_sphere': {}, 'candidate_poses': {}}

    for hk, pts in S.items():
        pmin, pmax = pts.min(0), pts.max(0)
        rows = []
        for e in entries:
            P = e['points']
            if bbox_dist(pmin, pmax, P.min(0), P.max(0)) > 150:
                continue
            d = float(cKDTree(P).query(pts, k=1)[0].min())
            if d < 150:
                rows.append({'dist': round(d, 1), 'name': e['name'], 'asset': e['asset'], 'node': e['node'], 'round': e['round']})
        rows.sort(key=lambda r: r['dist'])
        # de-duplicate the same instance repeated across round7/round8 plans (same name+asset)
        seen = set()
        uniq = []
        for r in rows:
            key = (r['name'], r['asset'], r['node'])
            if key in seen:
                continue
            seen.add(key)
            uniq.append(r)
        report['near'][hk] = uniq

    # moving mothership orbit vs the sphere (r=335.41, y=380, every 5 deg)
    nd = cc.load_glb_nodes(os.path.join(cc.SIB, 'm7', 'out', 'mega_flagship.glb'))
    ship = nd['mothership_a']
    C = np.array([80.0, 560.0, -330.0])
    orbit = []
    for deg in range(0, 360, 5):
        th = math.radians(deg)
        x, z = 335.41 * math.cos(th), 335.41 * math.sin(th)
        ry = math.atan2(-math.sin(th), math.cos(th))
        c, s = math.cos(ry), math.sin(ry)
        X, Y, Z = ship[:, 0], ship[:, 1], ship[:, 2]
        W = np.stack([c * X + s * Z + x, Y + 380.0, -s * X + c * Z + z], 1)
        d = np.linalg.norm(W - C, axis=1)
        orbit.append((deg, float(d.min()), int((d < 130.0).sum())))
    worst = min(orbit, key=lambda o: o[1])
    hits = [o for o in orbit if o[2] > 0]
    # arc length of the intersecting orbit: consecutive 5-deg steps with hits -> approx range
    hit_degs = [o[0] for o in hits]
    report['mothership_orbit_vs_sphere'] = {
        'orbitRadius': 335.41, 'orbitY': 380.0, 'sphereCenter': [80, 560, -330], 'sphereRadius': 130.0,
        'closestApproachCenterM': round(worst[1], 1), 'minSurfaceClearanceM': round(worst[1] - 130.0, 1),
        'closestAtOrbitDeg': worst[0],
        'samplesWithShipVerticesInsideSphere': len(hits), 'orbitDegSamples': len(orbit),
        'hitAzimuthRangeDeg': [min(hit_degs), max(hit_degs)] if hit_degs else None,
        'maxVerticesInside': max(o[2] for o in orbit),
    }

    # candidate pose nudges (static clearance + mothership clearance)
    def static_min(pts):
        d, idx = tree_static.query(pts, k=1)
        j = int(np.argmin(d))
        return round(float(d.min()), 1), stat[int(own_static[idx[j]])]['name']

    cand = {}
    b = {}
    for cx, cz in [(-520, 330), (-504, 355), (-490, 330)]:
        d, who = static_min(banner_samples(cx, cz))
        b[f'{cx},{cz}'] = {'minStaticM': d, 'nearest': who}
    cand['banner'] = b
    r = {}
    for scale in [1.0, 0.95, 0.92, 0.90, 0.87]:
        cx, cz = round(170 * scale, 1), round(520 * scale, 1)
        d, who = static_min(rune_samples(cx, cz))
        r[f'{cx},{cz}'] = {'minStaticM': d, 'nearest': who}
    cand['rune'] = r
    sp = {}
    for cy in [560, 600, 640, 650, 660]:
        d, who = static_min(sphere_samples(80, cy, -330))
        # mothership closest at this height
        best = 1e9
        for deg in range(0, 360, 10):
            th = math.radians(deg)
            x, z = 335.41 * math.cos(th), 335.41 * math.sin(th)
            ry = math.atan2(-math.sin(th), math.cos(th))
            c, s = math.cos(ry), math.sin(ry)
            X, Y, Z = ship[:, 0], ship[:, 1], ship[:, 2]
            W = np.stack([c * X + s * Z + x, Y + 380.0, -s * X + c * Z + z], 1)
            best = min(best, float(np.linalg.norm(W - np.array([80.0, cy, -330.0]), axis=1).min()))
        sp[f'y={cy}'] = {'minStaticM': d, 'nearest': who, 'minMothershipCenterM': round(best, 1),
                         'mothershipSurfaceClearanceM': round(best - 130.0, 1)}
    cand['sphere'] = sp
    report['candidate_poses'] = cand

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(report, open(OUT, 'w'), indent=2)
    print(json.dumps(report['mothership_orbit_vs_sphere'], indent=1))
    for hk, rows in report['near'].items():
        print(hk, [(r['dist'], r['name']) for r in rows[:6]])
    print('candidates', json.dumps(cand, indent=1)[:1200])
    print('wrote', OUT)


if __name__ == '__main__':
    main()
