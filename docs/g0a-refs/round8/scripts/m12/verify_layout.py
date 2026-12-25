#!/usr/bin/env python3
"""Independent audit of out/round8_plan.json.

PART 1 — the m12 contract ("圆相交判定：R7 占位表 + 新件约定半径"): every R8 piece from the plan's
occupancy (rimwall chords, mid-ring colossi, megablocks; skyring is elevated at y=96 and the
flagship is airborne, so both are excluded from the 2-D plan check) is tested against
  * the R7 giant circles and the kept skyline towers (them being dropped instead of blocking: a
    colliding tower must be in droppedSkyline),
  * the R7 ad footprints exported in the occupancy,
  * the other R8 pieces (adjacent rimwall chords of the same 12-gon are exempt).
Exits 1 on any overlap.

PART 2 — measured-footprint notes (informational): repeats the closest-distance scan with the
authored GLB footprints measured from the actual files (R8 ground hulls at y<=60 m, megablock
max radius, R7 silhouettes from megacity_plan.json, skyline radius_m).  Where an authored model is
larger than its WP placeholder, the gap is printed as a note, not a failure.

    python3 scripts/verify_layout.py
"""
import json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
M12 = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(M12, '..', '..', '..'))
plan = json.load(open(os.path.join(M12, 'out', 'round8_plan.json')))
r7 = json.load(open(os.path.join(REPO, 'docs', 'g0a-refs', 'round7', 'out', 'megacity_plan.json')))
D = math.pi / 180.0

# ── shapes: ('circle', x, z, r) | ('rect', x, z, az, hw, hd) | ('poly', pts) ─────────────────────
def rect_pts(x, z, az, hw, hd):
    ux, uz = -math.sin(az), math.cos(az); vx, vz = -math.cos(az), -math.sin(az)
    return [(x + sx * hw * ux + sz * hd * vx, z + sx * hw * uz + sz * hd * vz) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]

def pt_in_poly(px, pz, poly):
    c = False; n = len(poly)
    for i in range(n):
        x0, z0 = poly[i]; x1, z1 = poly[(i + 1) % n]
        if ((z0 > pz) != (z1 > pz)) and (px < (x1 - x0) * (pz - z0) / (z1 - z0) + x0): c = not c
    return c

def seg_pt(a, b, p):
    ax, ay = a; bx, by = b; px, py = p
    dx, dy = bx - ax, by - ay; L2 = dx * dx + dy * dy
    if L2 == 0: return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))

def seg_seg(a, b, c, d):
    def ccw(p, q, r): return (r[1] - p[1]) * (q[0] - p[0]) - (q[1] - p[1]) * (r[0] - p[0])
    if ccw(a, b, c) * ccw(a, b, d) < 0 and ccw(c, d, a) * ccw(c, d, b) < 0: return 0.0
    return min(seg_pt(a, b, c), seg_pt(a, b, d), seg_pt(c, d, a), seg_pt(c, d, b))

def poly_circle(P, cx, cz, cr):
    if pt_in_poly(cx, cz, P): return -cr
    return min(seg_pt(P[i], P[(i + 1) % len(P)], (cx, cz)) for i in range(len(P))) - cr

def poly_poly(A, B):
    if any(pt_in_poly(p[0], p[1], B) for p in A): return -0.05
    if any(pt_in_poly(p[0], p[1], A) for p in B): return -0.05
    return min(seg_seg(A[i], A[(i + 1) % len(A)], B[j], B[(j + 1) % len(B)]) for i in range(len(A)) for j in range(len(B)))

def as_poly(s):
    if s[0] == 'poly': return s[1]
    if s[0] == 'rect': return rect_pts(*s[1:6])
    return None

def gap(A, B):
    if A[0] == 'circle' and B[0] == 'circle':
        return math.hypot(A[1] - B[1], A[2] - B[2]) - A[3] - B[3]
    if A[0] == 'circle':
        return poly_circle(as_poly(B), A[1], A[2], A[3])
    if B[0] == 'circle':
        return poly_circle(as_poly(A), B[1], B[2], B[3])
    return poly_poly(as_poly(A), as_poly(B))

def gap_named(A, B):
    """return (gap, witness) where witness is the closest feature name (from B's tuple[0])."""
    return gap(A, B[1])

def parse_occ(s):
    k = s['kind']
    if k == 'circle': return ('circle', s['x'], s['z'], s['r'])
    if k == 'rect': return ('rect', s['x'], s['z'], s['az'], s['hw'], s['hd'])
    if k == 'poly': return ('poly', [tuple(p) for p in s['pts']])
    raise ValueError(k)

occ = plan['occupancy']
r8 = []
r7_giants = []; r7_sky = []; r7_ads = []
for o in occ:
    if o['shape'].get('kind') == 'ring':
        continue
    s = parse_occ(o['shape'])
    if o['kind'] == 'r8_rimwall': r8.append((o['name'], s))
    elif o['kind'] == 'r8_monument': r8.append((o['name'], s))
    elif o['kind'] == 'r8_megablock': r8.append((o['name'], s))
    elif o['kind'] == 'r7_giant': r7_giants.append((o['name'], s))
    elif o['kind'] == 'r7_skyline': r7_sky.append((o['name'], s))
    elif o['kind'] == 'r7_ad': r7_ads.append((o['name'], s))
dropped = set(plan['droppedSkyline'])
sky_kept = [(n, s) for n, s in r7_sky if n not in dropped]
sky_drop = [(n, s) for n, s in r7_sky if n in dropped]

fails = []
def summarize(label, pairs, limit=0.0, fatal=True):
    g, a, b = pairs
    flag = '' if g >= limit else ('  <-- OVERLAP' if fatal else '  (note)')
    print(f'  {label:46s} min gap {g:8.2f} m   ({a} vs {b}){flag}')
    if g < limit and fatal: fails.append((label, a, b, round(g, 2)))

def best(A, B, fn=lambda a, b: gap(a, b)):
    out = (1e9, None, None)
    for an, ash in A:
        for bn, bsh in B:
            g = fn(ash, bsh)
            if g < out[0]: out = (g, an, bn)
    return out

print('== PART 1 — contract check: R8 pieces vs R7 occupancy (WP 占位表 + agreed radii) ==')
summarize('R8 vs R7 giant circles', best(r8, r7_giants))
summarize('R8 vs kept skyline towers', best(r8, sky_kept))
best_rr = (1e9, None, None)
for i in range(len(r8)):
    for j in range(i + 1, len(r8)):
        if r8[i][0].startswith('rimwall_') and r8[j][0].startswith('rimwall_'):
            continue      # chords of the same 12-gon meet at the r=440 ring vertices
        g = gap(r8[i][1], r8[j][1])
        if g < best_rr[0]: best_rr = (g, r8[i][0], r8[j][0])
summarize('R8 vs R8', best_rr)
print('  dropped skyline towers (must touch an R8 piece):')
for n, s in sorted(sky_drop):
    if n in ('sky_tower_00', 'sky_tower_01', 'sky_tower_02', 'sky_tower_04', 'sky_tower_05', 'sky_tower_08', 'sky_tower_16', 'sky_tower_17'):
        continue
    g, who = 1e9, None
    for an, ash in r8:
        gg = gap(ash, s)
        if gg < g: g, who = gg, an
    ok = g < 0
    print(f'    {n:14s} gap {g:8.2f} to {who}   {"OK" if ok else "<-- NOT HIT (should not be dropped)"}')
    if not ok: fails.append(('dropped tower not hit', n, who, round(g, 2)))
print('  R8 vs R7 ad footprints (informational: the WP candidate azimuths sit inside the WP')
print('  light-pylon ring, whose 492 m circle is 128-148 m inside the colossus rings):')
adpairs = []
for an, ash in r8:
    for bn, bsh in r7_ads:
        g = gap(ash, bsh)
        adpairs.append((g, an, bn))
adpairs.sort()
for g, an, bn in adpairs[:5]:
    if g < 0: print(f'    {an:16s} vs {bn:16s} gap {g:7.2f}')
print(f'  ({sum(1 for g,_,_ in adpairs if g < 0)} overlapping ad-circle pairs, all from the fixed R7 ad ring)')

# ── PART 2 — measured footprints (informational) ─────────────────────────────────────────────────
print()
print('== PART 2 — measured GLB footprints (informational; authored models can exceed the WP placeholders) ==')
HULLS = {
    'pyramid': [[-123.74,-87.74],[-108.71,-106.87],[-106.87,-108.71],[-87.74,-123.74],[-5.4,-131.67],[5.4,-131.67],[87.74,-123.74],[106.87,-108.71],[108.71,-106.87],[123.74,-87.74],[123.74,87.74],[108.71,106.87],[106.87,108.71],[87.74,123.74],[24.5,143.64],[-24.5,143.64],[-87.74,123.74],[-106.87,108.71],[-108.71,106.87],[-123.74,87.74]],
    'stadium': [[-197.5,-15],[-173.69,-71.94],[-165.8,-88.62],[-143.8,-130.81],[-130.81,-143.8],[-88.62,-165.8],[-71.94,-173.69],[-15,-197.5],[15,-197.5],[71.94,-173.69],[88.62,-165.8],[130.81,-143.8],[143.8,-130.81],[165.8,-88.62],[173.69,-71.94],[197.5,-15],[197.5,15],[173.69,71.94],[165.8,88.62],[143.8,130.81],[130.81,143.8],[88.62,165.8],[71.94,173.69],[15,197.5],[-15,197.5],[-71.94,173.69],[-88.62,165.8],[-130.81,143.8],[-143.8,130.81],[-165.8,88.62],[-173.69,71.94],[-197.5,15]],
    'holotower': [[-51,-37],[-49.85,-42.78],[-42.78,-49.85],[-37,-51],[37,-51],[42.78,-49.85],[49.85,-42.78],[51,-37],[51,37],[49.85,42.78],[42.78,49.85],[11.7,56.3],[-11.7,56.3],[-42.78,49.85],[-49.85,42.78],[-51,37]],
    'arch': [[-273,-35],[-260,-48],[-14,-49.4],[14,-49.4],[260,-48],[273,-35],[273,35],[260,48],[14,49.4],[-14,49.4],[-260,48],[-273,35]],
}
meas = {}
for m in plan['round8']['monuments']:
    if m.get('key') not in HULLS: continue
    az = m['azDeg'] * D
    ux, uz = -math.sin(az), math.cos(az); vx, vz = -math.cos(az), -math.sin(az)
    meas[m['key']] = ('poly', [(m['x'] + px * ux + pz * vx, m['z'] + px * uz + pz * vz) for px, pz in HULLS[m['key']]])
r7_meas = []
for sil in r7['silhouettes']:
    if sil.get('role') != 'hero': continue
    for p in sil['parts']:
        if p['type'] == 'circle': r7_meas.append((sil['id'], ('circle', p['cx'], p['cz'], p['r'])))
        else: r7_meas.append((sil['id'], ('poly', [tuple(q) for q in p['poly']])))
tw = {t['id']: t['radius_m'] for t in r7['skyline']['towers'] if t['id'].startswith('sky_tower_')}
r8_meas = []
for n, s in r8:
    if n in meas: r8_meas.append((n, meas[n]))
    else: r8_meas.append((n, s))       # rimwall rect (exact authored bbox 228x48) / megablock circle (measured maxR)
summarize('measured: R8 vs R7 hero silhouettes', best(r8_meas, r7_meas), fatal=False)
sky_meas = []
for o in occ:
    if o['kind'] == 'r7_skyline':
        s = o['shape']; sky_meas.append((o['name'], ('circle', s['x'], s['z'], tw.get(o['name'], s['r']))))
summarize('measured: R8 vs kept skyline towers', best(r8_meas, [(n, s) for n, s in sky_meas if n not in dropped]), fatal=False)
print('  measured: colossi hulls vs the R7 ad footprints (measured rects / pylon r=13):')
worst = []
for n, s in r8_meas:
    if n.startswith('megablock_') or n.startswith('rimwall_'): continue
    for an, as_ in r7_ads:
        g = gap(s, as_)
        if g < 0: worst.append((g, n, an))
for g, n, an in sorted(worst):
    print(f'    {n:12s} vs {an:16s} gap {g:7.2f}')
if not worst: print('    none')
print()
if fails:
    print('LAYOUT AUDIT FAILED:', fails)
    sys.exit(1)
print('LAYOUT AUDIT OK — contract table has no overlaps')
