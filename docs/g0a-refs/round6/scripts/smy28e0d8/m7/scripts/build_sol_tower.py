"""WP-M5 · sol_tower rebuild: weld/dedupe, de-z-fight X-brace joints (lap the upper
arm), embed floating lens discs / arm light strips / safety end caps / status stripe,
add 160 bolted gusset plates at the truss V-joints, smooth-shade all revolved parts.

Run (cwd = .ultramath/smy28e0d8/m7):
  PYTHONHASHSEED=0 ../../../.scratch/blender/squashfs-root/AppRun --background \
      --python scripts/build_sol_tower.py
Input : ../../../public/assets/sol_tower.glb  (override RSB_IN)
Output: out/sol_tower.glb                     (override RSB_OUT)
"""
import os
import sys
from pathlib import Path
import math

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rsb_fix_lib as L
import bmesh
from mathutils import Vector

NAME = 'sol_tower'
HERE = Path(__file__).resolve().parent
MYDIR = HERE.parent
REPO = MYDIR
while not (REPO / 'public' / 'assets' / (NAME + '.glb')).exists() and REPO != REPO.parent:
    REPO = REPO.parent
INP = Path(os.environ.get('RSB_IN') or (REPO / 'public' / 'assets' / (NAME + '.glb')))
OUTDIR = Path(os.environ.get('RSB_OUT') or (MYDIR / 'out'))
OUT = OUTDIR / (NAME + '.glb')

AXIS = 11.0
CATCH = 82.4
JOINT_X = 2.47
JOINT_Y = 5.12
Z0 = 7.6
BAY = 13.1
CAP = Z0 + 10 * BAY
CX = -1.942

L.reset_scene()
L.import_glb(str(INP))
import bpy
stats = {'dup': 0, 'dead': 0}
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
print('IMPORTED', len(meshes), 'mesh objects')

# ---------- pass 1: weld / dedupe / dissolve degenerate on every mesh ----------
for o in meshes:
    bm = L.begin(o)
    dup, dead = L.clean_bmesh(bm)
    stats['dup'] += dup
    stats['dead'] += dead
    L.finish(o, bm)
print('CLEANED dup_faces=%d dead_faces=%d' % (stats['dup'], stats['dead']))

# ---------- pass 2: targeted geometry fixes per object ----------
log = []


def rule_tower_fixed_bare(o, bm, comps):
    """Each half-bay is an X of two coplanar diagonals; lap one arm +60 mm out of plane."""
    n = 0
    for i in range(10):
        h = Z0 + i * BAY
        for zc, plane in ((h + 3.434, 'A_lower'), (h + 9.666, 'A_upper')):
            for sx in (-1, 1):
                x = CX + sx * 3.65
                cand = L.match_comps(o, comps, center=(x, 0.0, zc), tol=0.35,
                                     pred=lambda c, cc, ss: ss[0] < 0.6 and ss[1] > 6.0 and ss[2] > 5.0)
                assert len(cand) == 2, ('A', i, sx, zc, len(cand))
                pick = None
                for c in cand:
                    mn, mx = L.comp_world_bbox(o, c)
                    lo = [(o.matrix_world @ v.co) for f in c for v in f.verts]
                    lo = [w for w in lo if w.y < mn[1] + 0.02]
                    if sum(w.z for w in lo) / len(lo) < zc:
                        pick = c
                assert pick is not None
                L.translate_comp(o, pick, (0.06, 0.0, 0.0))
                n += 1
        for zc in (h + 3.4335, h + 9.6665):
            for sy in (-1, 1):
                y = sy * 3.752
                cand = L.match_comps(o, comps, center=(CX, y, zc), tol=0.35,
                                     pred=lambda c, cc, ss: ss[1] < 0.6 and ss[0] > 6.0 and ss[2] > 5.0)
                assert len(cand) == 2, ('B', i, sy, zc, len(cand))
                pick = None
                for c in cand:
                    mn, mx = L.comp_world_bbox(o, c)
                    lo = [(o.matrix_world @ v.co) for f in c for v in f.verts]
                    lo = [w for w in lo if w.x < mn[0] + 0.02]
                    if sum(w.z for w in lo) / len(lo) < zc:
                        pick = c
                assert pick is not None
                L.translate_comp(o, pick, (0.0, 0.06, 0.0))
                n += 1
    # stair flights: every flight alternates direction at the same x planes -> lap k=1 +20 mm
    m = 0
    for i in range(10):
        hz = Z0 + i * BAY + 0.34 + 0.75 * BAY
        for xc in (-5.484, -4.370):
            cand = L.match_comps(o, comps, center=(xc, 0.0, hz), tol=0.35,
                                 pred=lambda c, cc, ss: ss[0] < 0.45 and ss[1] > 5.0 and ss[2] > 6.0 and abs(cc[1]) < 0.3)
            assert len(cand) == 1, ('stair stringer', i, xc, len(cand))
            L.translate_comp(o, cand[0], (0.02, 0.0, 0.0))
            m += 1
    log.append('tower_fixed_bare: lapped %d stair-flight stringers +20 mm out of their V-joint plane' % m)
    # elevator guide rails: bare rail tops were coplanar with alloy rail tops at CAP
    m = 0
    for yy in (-1.97, 0.37):
        cand = L.match_comps(o, comps, center=(-6.20, yy, (Z0 + CAP) * 0.5), tol=0.3,
                             pred=lambda c, cc, ss: ss[0] < 0.25 and ss[1] < 0.4 and ss[2] > 120.0)
        assert len(cand) == 1, ('bare rail', yy, len(cand))
        L.translate_comp(o, cand[0], (0.0, 0.0, -0.03))
        m += 1
    log.append('tower_fixed_bare: sank %d bare elevator guide rails 30 mm below the alloy rail tops' % m)
    log.append('tower_fixed_bare: lapped %d truss X-brace arms (+0.06 m out-of-plane)' % n)


def rule_tower_fixed_alloy(o, bm, comps):
    n = 0
    for sx in (-1, 1):
        x = CX + sx * 3.65 + sx * 0.444
        for sy in (-1, 1):
            y = sy * 3.752
            cand = L.match_comps(o, comps, center=(x, y, (Z0 + CAP + 1.265) * 0.5), tol=0.4,
                                 pred=lambda c, cc, ss: ss[0] < 0.3 and ss[1] < 0.7 and ss[2] > 120.0)
            assert len(cand) == 1, ('strip', sx, sy, len(cand))
            L.translate_comp(o, cand[0], (0.0, 0.0, -0.06))
            n += 1
    log.append('tower_fixed_alloy: sank %d guide strips 60 mm into the Z0 deck' % n)


def rule_tower_fixed_safety(o, bm, comps):
    n = 0
    for sy in (-1, 1):
        cand = L.match_comps(o, comps, center=(3.215, sy * 3.88, CAP + 0.86), tol=0.1,
                             pred=lambda c, cc, ss: ss[0] < 0.2 and 1.2 < ss[1] < 1.5 and 1.2 < ss[2] < 1.5)
        assert len(cand) == 1, ('cap', sy, len(cand))
        L.translate_comp(o, cand[0], (-0.05, 0.0, 0.0))
        n += 1
    cand = L.match_comps(o, comps, center=(3.31, -1.13, 6.67), tol=0.1,
                         pred=lambda c, cc, ss: ss[0] > 1.5 and ss[1] < 0.2 and ss[2] < 0.3)
    assert len(cand) == 1, ('stripe', len(cand))
    L.translate_comp(o, cand[0], (0.0, 0.02, 0.0))
    n += 1
    log.append('tower_fixed_safety: closed %d gaps (hoist end caps, equipment stripe)' % n)


def rule_tower_fixed_light_deck(o, bm, comps):
    n = 0
    for c in comps:
        cc, ss = L.comp_center_size(o, c)
        r = math.hypot(cc[0] - AXIS, cc[1] - 0.0)
        if r < 3.0 or ss[2] > 0.3:
            continue
        d = 0.010
        L.translate_comp(o, c, ((AXIS - cc[0]) / r * d, (0.0 - cc[1]) / r * d, 0.0))
        n += 1
    assert n == 12, ("lenses", n)
    log.append('tower_fixed_light_deck: pulled %d mount lens discs 10 mm into their housings' % n)


def rule_arm_light_deck(o, bm, comps):
    n = 0
    for c in comps:
        cc, ss = L.comp_center_size(o, c)
        if ss[0] < 0.3 or ss[2] > 0.2:
            continue
        s = 1 if o.name.startswith('catch_minus') else -1
        L.translate_comp(o, c, (0.0, -s * 0.005, 0.095))
        n += 1
    assert n == 5, ('arm strips', o.name, n)
    log.append('%s: raised %d deck light strips 95 mm into their safety housings' % (o.name, n))


def rule_arm_bare(o, bm, comps):
    s = 1 if o.name.startswith('catch_minus') else -1
    base = (JOINT_X, s * JOINT_Y, CATCH)
    n = 0
    for side in (-1, 1):
        for i in range(8):
            ly = s * (0.823 + side * 0.405)
            cx = base[0] + 1.735 + 2.09 * i
            cy = base[1] + ly
            cz = base[2] - 1.849
            cand = L.match_comps(o, comps, center=(cx, cy, cz), tol=0.12,
                                 pred=lambda c, cc, ss: 2.0 < ss[0] < 2.5 and 0.15 < ss[1] < 0.3 and 2.1 < ss[2] < 2.6)
            assert len(cand) == 2, ('arm X', o.name, i, side, len(cand))
            # pick the arm whose low-x end sits at low z (the / diagonal)
            pick = None
            for c in cand:
                mn, mx = L.comp_world_bbox(o, c)
                lo = [(o.matrix_world @ v.co) for f in c for v in f.verts]
                lo = [w for w in lo if w.x < mn[0] + 0.02]
                zmean = sum(w.z for w in lo) / len(lo)
                if zmean < cz:
                    pick = c
            assert pick is not None
            L.translate_comp(o, pick, (0.0, s * 0.055, 0.0))
            n += 1
    log.append('%s: lapped %d arm lattice diagonals 55 mm out-of-plane' % (o.name, n))


def rule_arm_weld(o, bm, comps):
    s = 1 if o.name.startswith('catch_minus') else -1
    cand = L.match_comps(o, comps, center=(JOINT_X + 9.45, s * (JOINT_Y + 1.205), CATCH - 0.632), tol=0.2,
                         pred=lambda c, cc, ss: ss[0] > 17.0 and ss[1] < 0.7 and ss[2] < 0.6)
    assert len(cand) == 1, ('arm weld', o.name, len(cand))
    L.translate_comp(o, cand[0], (0.0, -s * 0.008, 0.0))
    log.append('%s: lowered arm sliding rail 8 mm below the safety cap top face (still lapped onto the cap)' % o.name)


def rule_noop(o, bm, comps):
    pass


RULES = {
    'tower_fixed_bare': rule_tower_fixed_bare,
    'tower_fixed_alloy': rule_tower_fixed_alloy,
    'tower_fixed_safety': rule_tower_fixed_safety,
    'tower_fixed_light_deck': rule_tower_fixed_light_deck,
    'catch_plus_light_deck': rule_arm_light_deck,
    'catch_minus_light_deck': rule_arm_light_deck,
    'catch_plus_bare': rule_arm_bare,
    'catch_minus_bare': rule_arm_bare,
    'catch_plus_weld': rule_arm_weld,
    'catch_minus_weld': rule_arm_weld,
}


def add_gusset_plates(o, bm):
    """160 galvanised gusset pucks at both faces of every truss X-crossing."""
    n = 0
    for i in range(10):
        h = Z0 + i * BAY
        for zc in (h + 3.434, h + 9.666):
            for sx in (-1, 1):
                x = CX + sx * 3.65
                for (a, b) in ((x + 0.250, x + 0.295), (x - 0.240, x - 0.190)):
                    v, f = L.lathe_axis((a, 0.0, zc), (b, 0.0, zc), [(0.0, 0.36), (b - a, 0.36)], n=10)
                    L.add_poly(o, bm, 'sol_weld', v, f)
                    n += 1
        for zc in (h + 3.4335, h + 9.6665):
            for sy in (-1, 1):
                y = sy * 3.752
                for (a, b) in ((y + 0.250, y + 0.295), (y - 0.240, y - 0.190)):
                    v, f = L.lathe_axis((CX, a, zc), (CX, b, zc), [(0.0, 0.36), (b - a, 0.36)], n=10)
                    L.add_poly(o, bm, 'sol_weld', v, f)
                    n += 1
    assert n == 160, n
    log.append('tower_fixed_weld: added %d gusset plates at truss X-crossings' % n)
    return n


# ---------- pass 2+3: rules, additions, smoothing ----------
smooth_total = 0
for o in meshes:
    bm = L.begin(o)
    comps = L.components(bm)
    fn = RULES.get(o.name)
    if fn is not None:
        fn(o, bm, comps)
    if o.name == 'tower_fixed_weld':
        add_gusset_plates(o, bm)
    ns = L.smooth_round_components(bm)
    smooth_total += ns
    L.finish(o, bm)
print('SMOOTH_COMPS', smooth_total)
for line in log:
    print('FIX', line)

size = L.export_glb(str(OUT))
tris = sum(len(p.vertices) - 2 for o in bpy.data.objects if o.type == 'MESH' for p in o.data.polygons)
print('BUILT', OUT, size, 'bytes', tris, 'tris', len([o for o in bpy.data.objects if o.type == 'MESH']), 'meshes')
