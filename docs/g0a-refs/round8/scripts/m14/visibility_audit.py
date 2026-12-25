#!/usr/bin/env python3
"""visibility_audit.py — when do the four sky holograms enter the six scorecard viewpoints?

Uses the same six eye points as docs/g0a-refs/round7/out/megacity_plan.json (eye height 3 m,
16:9, vertical FOV 60 deg, pitch 0 -> frame top at +30 deg elevation, horizontal half-FOV 45.7
deg). Each hologram is treated as its bounding sphere (halo r=280, sphere 130, banner 204.3,
rune 100); elevation/bearing are computed from the eye point. For `hub` (mode best_sector) all
12 azimuth sectors (30 deg step) are evaluated and the best is reported.

Writes audits/visibility.json.
"""
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
PLAN = os.path.join(ROOT, 'docs', 'g0a-refs', 'round7', 'out', 'megacity_plan.json')
OUT = os.path.join(HERE, '..', 'audits', 'visibility.json')

HOLOS = {
    'halo':   {'center': (-300.0, 1080.0, -700.0), 'radius': 280.0},
    'sphere': {'center': (80.0, 560.0, -330.0),   'radius': 130.0},
    'banner': {'center': (-520.0, 520.0, 330.0),  'radius': math.hypot(75.0, 190.0)},
    'rune':   {'center': (170.0, 380.0, 520.0),   'radius': 100.0},
}
VFOV_HALF = 30.0
HFOV_HALF = math.degrees(math.atan(math.tan(math.radians(VFOV_HALF)) * 16.0 / 9.0))


def az_deg(x, z):
    return math.degrees(math.atan2(z, x))


def measure(eye_x, eye_y, eye_z, fwd_deg, holo):
    cx, cy, cz = holo['center']
    r = holo['radius']
    dx, dz = cx - eye_x, cz - eye_z
    dy = cy - eye_y
    hdist = math.hypot(dx, dz)
    dist3 = math.sqrt(dx * dx + dy * dy + dz * dz)
    elev = math.degrees(math.atan2(dy, hdist))
    ang = math.degrees(math.asin(min(1.0, r / dist3)))
    brg = az_deg(dx, dz)
    delta = ((brg - fwd_deg + 180.0) % 360.0) - 180.0
    min_elev = elev - ang
    max_elev = elev + ang
    in_h = abs(delta) - ang < HFOV_HALF
    in_v = min_elev < VFOV_HALF and max_elev > -VFOV_HALF
    return {
        'centerElevDeg': round(elev, 1), 'angRadiusDeg': round(ang, 1),
        'bearingDeg': round(brg, 1), 'deltaDeg': round(delta, 1),
        'minElevDeg': round(min_elev, 1), 'maxElevDeg': round(max_elev, 1),
        'inFramePitch0': bool(in_h and in_v),
        'inHFov': bool(in_h),
        'lookUpToSeeDeg': round(max(0.0, min_elev - VFOV_HALF), 1),
        'distM': round(dist3, 0),
    }


def main():
    plan = json.load(open(PLAN))
    vps = plan['viewpoints']
    report = {'eyeHeightM': 3.0, 'vfovDeg': 60.0, 'hfovDeg': round(2 * HFOV_HALF, 1),
              'pitchDeg': 0.0, 'viewpoints': {}, 'holos': {k: v['center'] for k, v in HOLOS.items()}}
    for vp in vps:
        ex, ez, ey = vp['x'], vp['z'], vp['eye_y']
        if vp['mode'] == 'best_sector':
            sectors = []
            for k in range(12):
                fdeg = k * 30.0
                per = {hk: measure(ex, ey, ez, fdeg, h) for hk, h in HOLOS.items()}
                nvis = sum(1 for m in per.values() if m['inFramePitch0'])
                # score: number in frame, then highest visible top of frame coverage (smallest lookUp)
                score = (nvis, -min(m['lookUpToSeeDeg'] for m in per.values()))
                sectors.append({'fwdDeg': fdeg, 'nInFrame': nvis, 'per': per, 'score': score})
            best = max(sectors, key=lambda s: s['score'])
            report['viewpoints'][vp['name']] = {
                'x': ex, 'z': ez, 'eyeY': ey, 'mode': 'best_sector',
                'bestForwardDeg': best['fwdDeg'], 'nInFrame': best['nInFrame'],
                'per': best['per'],
                'sectorsWithAnyInFrame': [s['fwdDeg'] for s in sectors if s['nInFrame'] > 0],
            }
            print(f"== {vp['name']:7s} best fwd {best['fwdDeg']:5.1f} deg  inFrame={best['nInFrame']}  sectorsWithAny={[s['fwdDeg'] for s in sectors if s['nInFrame']>0]}")
            for hk, m in best['per'].items():
                print(f"   {hk:7s} elev {m['centerElevDeg']:5.1f} ±{m['angRadiusDeg']:4.1f} delta {m['deltaDeg']:+6.1f} minElev {m['minElevDeg']:5.1f} inFrame={m['inFramePitch0']} lookUp {m['lookUpToSeeDeg']:4.1f}")
        else:
            fdeg = vp['forward_deg']
            per = {hk: measure(ex, ey, ez, fdeg, h) for hk, h in HOLOS.items()}
            report['viewpoints'][vp['name']] = {
                'x': ex, 'z': ez, 'eyeY': ey, 'mode': 'fixed', 'forwardDeg': fdeg,
                'inFrameCount': sum(1 for m in per.values() if m['inFramePitch0']), 'per': per,
            }
            print(f"== {vp['name']:7s} fwd {fdeg:6.1f} deg  inFrame={report['viewpoints'][vp['name']]['inFrameCount']}")
            for hk, m in per.items():
                print(f"   {hk:7s} elev {m['centerElevDeg']:5.1f} ±{m['angRadiusDeg']:4.1f} delta {m['deltaDeg']:+6.1f} minElev {m['minElevDeg']:5.1f} inFrame={m['inFramePitch0']} lookUp {m['lookUpToSeeDeg']:4.1f}")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(report, open(OUT, 'w'), indent=2)
    print('wrote', OUT)


if __name__ == '__main__':
    main()
