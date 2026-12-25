#!/usr/bin/env python3
"""clearance_r8_precheck.py — pre-check of the four sky holograms against the Round-8 GLBs
before m12's round8_plan.json lands (or as a second opinion after it does).

Reads the eight R8 GLBs straight from the sibling members' out/ directories and places them using
the geometry facts m12 posted on the board (direction d3, finding f3):
  rimwall   12 segs r=440 az 15+30k (a/b alternating), ry=-az-pi/2, sx = 2*440*sin15/228
  skyring   spans r=264 y=96 az 15+30k (sx = 2*264*sin15/136), piers r=264 az 15+30i i even
  pyramid   r=640 az=100, ry=faceCentre
  stadium   r=620 az=210, ry=faceCentre
  arch      r=600 az=254 (nudged), span tangent -> ry=-az-pi/2
  holotower r=560 az=160, ry=faceCentre
  megablocks: all 12 candidate azimuths [340,15,110,150,185,235,285,30,205,265,75,120] at r=540
              and r=650, worst-case megablock_f (640 m) for every slot
Kit nodes that are laid out side-by-side in the GLB (rimwall_b, skyring_pier, megablocks,
escort_a) are re-centred on their own XZ bounds before placement ("按节点名取用清零").
The moving flagship orbit is excluded; a static mothership probe at (-260, 430, 120) is tested.

Usage: PYTHONHASHSEED=0 python3 scripts/clearance_r8_precheck.py
"""
import importlib.util
import json
import math
import os
import sys

import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('clearance_check', os.path.join(HERE, 'clearance_check.py'))
cc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cc)

SIB = os.path.abspath(os.path.join(HERE, '..', '..'))  # .ultramath/smy2ic203
OUT = os.path.abspath(os.path.join(HERE, '..', 'audits', 'clearance_r8_precheck.json'))
R8 = {
    'rimwall': os.path.join(SIB, 'm1', 'out', 'mega_rimwall.glb'),
    'skyring': os.path.join(SIB, 'm2', 'out', 'mega_skyring.glb'),
    'pyramid': os.path.join(SIB, 'm3', 'out', 'mega_pyramid.glb'),
    'stadium': os.path.join(SIB, 'm4', 'out', 'mega_stadium.glb'),
    'megablocks': os.path.join(SIB, 'm5', 'out', 'mega_megablocks.glb'),
    'holotower': os.path.join(SIB, 'm6', 'out', 'mega_holotower.glb'),
    'flagship': os.path.join(SIB, 'm7', 'out', 'mega_flagship.glb'),
    'arch': os.path.join(SIB, 'm8', 'out', 'mega_arch.glb'),
}
DEG = math.pi / 180.0


def face_centre(x, z):
    return math.atan2(-x, -z)


def recenter_xz(pts):
    mn = pts.min(0)
    mx = pts.max(0)
    c = np.array([(mn[0] + mx[0]) * 0.5, 0.0, (mn[2] + mx[2]) * 0.5])
    return pts - c


def place(pts, x, y, z, ry, sx=1.0, sy=1.0, sz=1.0):
    c, s = math.cos(ry), math.sin(ry)
    X = pts[:, 0] * sx
    Y = pts[:, 1] * sy
    Z = pts[:, 2] * sz
    return np.stack([c * X + s * Z + x, Y + y, -s * X + c * Z + z], 1)


def main():
    missing = [k for k, p in R8.items() if not os.path.exists(p)]
    if missing:
        print('missing R8 GLBs:', missing)
        sys.exit(2)
    nodes = {k: cc.load_glb_nodes(p) for k, p in R8.items()}
    city = []  # (label, points)
    # R7 static points (from the official plan) for combined clearance
    entries, tags = cc.collect_city()
    city.append(('round7-static', np.concatenate([e['points'] for e in entries if e['asset'] != 'mega_airships'], 0)))

    # rimwall ring: 12 chords r=440 az 15+30k
    sx_rim = 2 * 440 * math.sin(15 * DEG) / 228.0
    for k in range(12):
        az = (15 + 30 * k) * DEG
        x, z = 440 * math.cos(az), 440 * math.sin(az)
        node = 'rimwall_a' if k % 2 == 0 else 'rimwall_b'
        pts = nodes['rimwall'][node]
        if node == 'rimwall_b':
            pts = recenter_xz(pts)
        city.append((f'rimwall_{k:02d}_{node}', place(pts, x, 0.0, z, -az - math.pi / 2, sx_rim, 1.0, 1.0)))

    # skyring: spans + piers
    sx_sky = 2 * 264 * math.sin(15 * DEG) / 136.0
    for k in range(12):
        az = (15 + 30 * k) * DEG
        x, z = 264 * math.cos(az), 264 * math.sin(az)
        city.append((f'skyring_span_{k:02d}', place(nodes['skyring']['skyring_span'], x, 96.0, z, -az - math.pi / 2, sx_sky, 1.0, 1.0)))
    pier = recenter_xz(nodes['skyring']['skyring_pier'])
    for k in range(0, 12, 2):
        az = (15 + 30 * k) * DEG
        x, z = 264 * math.cos(az), 264 * math.sin(az)
        city.append((f'skyring_pier_{k:02d}', place(pier, x, 0.0, z, -az - math.pi / 2)))

    # whole-GLB landmarks
    for key, r, az_deg, tangent in [
        ('pyramid', 640, 100, False),
        ('stadium', 620, 210, False),
        ('arch', 600, 254, True),
        ('holotower', 560, 160, False),
    ]:
        az = az_deg * DEG
        x, z = r * math.cos(az), r * math.sin(az)
        ry = (-az - math.pi / 2) if tangent else face_centre(x, z)
        node = [k for k in nodes[key] if k != '_all'][0]
        city.append((f'{key}_{az_deg}', place(nodes[key][node], x, 0.0, z, ry)))

    # megablocks: 12 candidate slots, r=540 and r=650, worst-case 640 m 'megablock_f'
    mb_f = recenter_xz(nodes['megablocks']['megablock_f'])
    mb_e = recenter_xz(nodes['megablocks']['megablock_e'])
    slots = [340, 15, 110, 150, 185, 235, 285, 30, 205, 265, 75, 120]
    for az_deg in slots:
        for r in (540, 650):
            az = az_deg * DEG
            x, z = r * math.cos(az), r * math.sin(az)
            city.append((f'megablock_f@{r}_{az_deg}', place(mb_f, x, 0.0, z, face_centre(x, z))))
            city.append((f'megablock_e@{r}_{az_deg}', place(mb_e, x, 0.0, z, face_centre(x, z))))

    # static mothership probe (flagship static slot per m12 WP)
    ms = nodes['flagship']['mothership_a']
    city.append(('mothership_static', place(ms, -260.0, 430.0, 120.0, face_centre(-260, 120))))

    pts_all = np.concatenate([p for _, p in city], 0)
    owner = np.concatenate([np.full(len(p), k, dtype=np.int32) for k, (_, p) in enumerate(city)])
    tree = cKDTree(pts_all)
    samples = cc.hologram_samples()
    report = {'note': 'R8 precheck using m12 board f3 placement facts + sibling out/ GLBs; recentred kits (rimwall_b, skyring_pier, megablocks)', 'holograms': {}}
    for key, S in samples.items():
        dist, idx = tree.query(S, k=1)
        j = int(np.argmin(dist))
        near_owner = int(owner[idx[j]])
        # per-structure nearest distance via per-city nearest
        per = {}
        for k, (label, P) in enumerate(city):
            if label == 'round7-static':
                continue
            # cheap bounding-box prefilter before an exact query
            if (np.linalg.norm(P.min(0) - S.max(0)) > 400) and (np.linalg.norm(S.min(0) - P.max(0)) > 400):
                continue
            t = cKDTree(P)
            d = t.query(S, k=1)[0].min()
            if d < 200:
                per[label] = round(float(d), 1)
        report['holograms'][key] = {
            'minDistanceM': round(float(dist[j]), 2),
            'nearest': city[near_owner][0],
            'nearestSample': [round(float(v), 2) for v in S[j]],
            'nearestPoint': [round(float(v), 2) for v in pts_all[int(idx[j])]],
            'structuresWithin200m': dict(sorted(per.items(), key=lambda kv: kv[1])[:8]),
        }
        print(f"{key:7s} min={dist[j]:7.1f} m  nearest={city[near_owner][0]:24s} within200m={report['holograms'][key]['structuresWithin200m']}")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(report, open(OUT, 'w'), indent=2)
    print('wrote', OUT)


if __name__ == '__main__':
    main()
