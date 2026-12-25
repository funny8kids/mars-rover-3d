"""WP-M5 · sol_outposts rebuild: remove duplicate/degenerate faces, rebuild the 5
bevel-overlapped primitives cleanly (E_rotor nose cone, W_fan hub cones, E_control
petals, W_aircraft canopy shell), embed every floating trim part (plinth chevrons,
ID columns, console bars, equipment LEDs, N radiator barrels, S cage pedestal,
S ore-bay slats, beacon caps), lap S wheel spokes, smooth-shade revolved parts.

Run (cwd = .ultramath/smy28e0d8/m7):
  PYTHONHASHSEED=0 ../../../.scratch/blender/squashfs-root/AppRun --background \
      --python scripts/build_sol_outposts.py
Input : ../../../public/assets/sol_outposts.glb (override RSB_IN)
Output: out/sol_outposts.glb                   (override RSB_OUT)
"""
import os
import sys
import math
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rsb_fix_lib as L
import bmesh
import bpy
from mathutils import Vector

NAME = 'sol_outposts'
HERE = Path(__file__).resolve().parent
MYDIR = HERE.parent
REPO = MYDIR
while not (REPO / 'public' / 'assets' / (NAME + '.glb')).exists() and REPO != REPO.parent:
    REPO = REPO.parent
INP = Path(os.environ.get('RSB_IN') or (REPO / 'public' / 'assets' / (NAME + '.glb')))
OUTDIR = Path(os.environ.get('RSB_OUT') or (MYDIR / 'out'))
OUT = OUTDIR / (NAME + '.glb')

L.reset_scene()
L.import_glb(str(INP))
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
print('IMPORTED', len(meshes), 'mesh objects')
log = []
stats = {'dup': 0, 'dead': 0}


def one(o, comps, tag, **kw):
    c = L.match_comps(o, comps, **kw)
    assert len(c) == 1, (tag, o.name, len(c))
    return c[0]


def rebuild_cone(o, bm, comp, p0, p1, prof, mat, n=16):
    L.delete_comp(bm, comp)
    v, f = L.lathe_axis(p0, p1, prof, n=n)
    L.add_poly(o, bm, mat, v, f)


def rule_E_rotor(o, bm, comps):
    comp = one(o, comps, 'nose', center=(0.0, -3.082, 18.708), tol=0.25,
               pred=lambda c, cc, ss: ss[0] > 1.5 and ss[1] > 0.8)
    rebuild_cone(o, bm, comp, (0.0, -0.499, 0.0), (0.0, -1.645, 0.0),
                 [(0.0, 0.936), (0.028, 0.918), (1.118, 0.217), (1.146, 0.198)], 'post_ceramic', n=24)
    log.append('E_rotor: rebuilt ceramic nose cone cleanly (was 44 deg + 24 bad-winding + 35 bad-normal tris)')


def rule_fan(o, bm, comps):
    sx = -4.604 if o.name.startswith('W_fan_left') else 4.604
    z0 = 0.546 + 1.678
    print('LOC', o.name, tuple(round(v, 3) for v in o.location))
    comp = one(o, comps, 'hub', center=(sx, -0.516, z0 + 0.318), tol=0.12,
               pred=lambda c, cc, ss: ss[2] < 0.3 and ss[0] < 0.7)
    rebuild_cone(o, bm, comp, (0.0, 0.0, 0.249), (0.0, 0.0, 0.387),
                 [(0.0, 0.266), (0.012, 0.254), (0.126, 0.109), (0.138, 0.097)], 'post_steel', n=16)
    log.append('%s: rebuilt steel hub cone cleanly (was 32 deg + 16 bad-winding + 16 bad-normal tris)' % o.name)


def rule_E_control_rebuild(o, bm, comps):
    targets = [(side, one(o, comps, 'petal', center=(0.981 * side, 0.9, 18.739), tol=0.08,
                          size=(0.088, 1.62, 0.609), size_tol=0.03)) for side in (-1, 1)]
    for side, comp in targets:
        L.delete_comp(bm, comp)
        v, f = L.chamfer_box(0.981 * side, 0.9, 18.739, 0.088, 1.62, 0.609, f=0.0198)
        L.add_poly(o, bm, 'post_graphite', v, f)
    log.append('E_control: rebuilt 2 graphite petal strips with safe 19.8 mm chamfer (was 16 deg + 8 bad-winding + 16 bad-normal tris)')


def rule_W_aircraft_rebuild(o, bm, comps):
    comp = one(o, comps, 'canopy', center=(0.0, -0.692, 3.110), tol=0.15,
               pred=lambda c, cc, ss: ss[0] > 1.5 and ss[1] > 2.5 and ss[2] < 0.9)

    def keel(y, w, lo, hi):
        h = hi - lo
        return [(-w * 0.651, y, lo), (w * 0.651, y, lo), (w, y, lo + 0.25 * h),
                (w, y, lo + 0.66 * h), (w * 0.659, y, hi), (-w * 0.659, y, hi),
                (-w, y, lo + 0.66 * h), (-w, y, lo + 0.25 * h)]
    rings = [keel(-2.221, 0.831, 2.706, 2.821), keel(-0.439, 0.91, 2.723, 2.906),
             keel(0.837, 0.754, 2.321, 2.51)]
    L.delete_comp(bm, comp)
    verts = [p for r in rings for p in r]
    faces = [tuple(reversed(range(8)))]
    for k in range(2):
        for i in range(8):
            j = (i + 1) % 8
            faces.append((k * 8 + i, k * 8 + j, (k + 1) * 8 + j, (k + 1) * 8 + i))
    faces.append(tuple(range(16, 24)))
    newf = L.add_poly(o, bm, 'post_vermilion', verts, faces)
    bmesh.ops.recalc_face_normals(bm, faces=newf)
    log.append('W_aircraft: rebuilt canopy rim shell cleanly (was 4 deg + 2 bad-winding + 4 bad-normal tris)')


def comp_mat(o, comp):
    mi = comp[0].material_index
    return o.data.materials[mi].name if mi < len(o.data.materials) else '?'


def rule_hull(o, bm, comps):
    """Station hull assemblies: E_control, N_control, S_headframe, W_hangar."""
    n_chev = n_id = n_dot = n_bar = 0
    for c in comps:
        cc, ss = L.comp_center_size(o, c)
        mat = comp_mat(o, c)
        # plinth-front diagonal chevrons (12 tris, 0.34 x 0.45 x 0.031) 2.4 cm above plinth top
        if (7.4 < abs(cc[0]) < 9.2 and -5.5 < cc[1] < -4.9 and 0.44 < cc[2] < 0.50
                and 0.30 < ss[0] < 0.40 and 0.40 < ss[1] < 0.50 and 0.02 < ss[2] < 0.05):
            L.translate_comp(o, c, (0.0, 0.0, -0.028))
            n_chev += 1
            continue
        # end-on illuminated ID columns (x = +-9.83, 1.2 cm air gap above plinth)
        if (9.4 < abs(cc[0]) < 10.25 and -5.0 < cc[1] < -3.2 and 0.35 < cc[2] < 4.1
                and ss[0] < 0.8 and ss[1] < 1.9 and ss[2] < 3.2):
            L.translate_comp(o, c, (0.0, 0.0, -0.02))
            n_id += 1
            continue
        # equipment status LEDs (12 tris, 0.178 x 0.035 x 0.091) -> push 80 mm back into box
        if (0.16 < ss[0] < 0.20 and 0.02 < ss[1] < 0.05 and 0.08 < ss[2] < 0.11
                and cc[1] < -3.0 and len(c) <= 12):
            L.translate_comp(o, c, (0.0, 0.080, 0.0))
            n_dot += 1
            continue
        # console status strips (12 tris, 0.79 x 0.052 x 0.055) -> push 20 mm back
        if (0.72 < ss[0] < 0.86 and 0.03 < ss[1] < 0.075 and 0.04 < ss[2] < 0.07
                and len(c) <= 12):
            L.translate_comp(o, c, (0.0, 0.020, 0.0))
            n_bar += 1
            continue
        # beacon end caps (steel discs, 36 tris, 0.24 x 0.24 x 0.055) -> seat 8 mm onto lens
        if (0.20 < ss[0] < 0.30 and 0.20 < ss[1] < 0.30 and 0.04 < ss[2] < 0.07
                and cc[2] > 7.0 and 30 <= len(c) <= 40):
            L.translate_comp(o, c, (0.0, 0.0, -0.008))
            n_bar += 1
            continue
    if o.name == 'N_control':
        n_rad = 0
        for c in comps:
            cc, ss = L.comp_center_size(o, c)
            if ss[0] > 0.7 and ss[1] > 0.7 and ss[2] > 2.8 and abs(cc[0]) > 6.0 and abs(cc[1] - 1.1) < 0.25:
                L.translate_comp(o, c, (0.0, 0.0, -0.015))
                n_rad += 1
        assert n_rad == 6, ('radiators', n_rad)
        log.append('N_control: seated 6 ceramic radiator barrels 15 mm into the plinth (were 10 mm proud)')
    if o.name == 'S_headframe':
        n_slat = 0
        for c in comps:
            cc, ss = L.comp_center_size(o, c)
            if (1.2 < ss[2] < 1.5 and ss[1] < 0.25 and 2.65 < abs(cc[1]) < 3.0
                    and 2.4 < cc[2] < 4.0 and comp_mat(o, c) == 'post_slate'):
                s = 1.0 if cc[1] > 0 else -1.0
                L.translate_comp(o, c, (0.0, -s * 0.150, 0.0))
                n_slat += 1
        assert n_slat == 10, ('slats', n_slat)
        log.append('S_headframe: seated 10 ore-bay louvre slats on the gold parapet (were floating 17 cm outside)')
    if o.name == 'W_hangar':
        n_rib = 0
        for c in comps:
            cc, ss = L.comp_center_size(o, c)
            mat = comp_mat(o, c)
            if mat not in ('post_slate', 'post_vermilion'):
                continue
            ys = 3.278 if mat == 'post_slate' else -3.518
            if (2.5 < ss[0] < 3.3 and 1.0 < ss[2] < 1.5 and 0.35 < ss[1] < 0.60
                    and abs(cc[1] - ys) < 0.06):
                L.translate_comp(o, c, (0.0, 0.014 if ys > 0 else -0.014, 0.0))
                n_rib += 1
        assert n_rib == 4, ('ribs', n_rib)
        log.append('W_hangar: lapped 4 portal-rib knee bars 14 mm out of the adjacent bar plane')
    if o.name == 'S_cage':
        n_ped = 0
        for c in comps:
            cc, ss = L.comp_center_size(o, c)
            if abs(cc[0]) < 0.15 and -2.4 < cc[1] < -1.6 and 1.0 < cc[2] < 2.2 and ss[0] > 2.0:
                L.translate_comp(o, c, (0.0, 0.0, -0.140))
                n_ped += 1
        assert n_ped == 2, ('pedestal', n_ped)
        log.append('S_cage: lowered control pedestal 140 mm onto the cage floor (was floating 11 cm)')
    if n_chev or n_id or n_dot or n_bar:
        log.append('%s: embedded %d chevrons, %d ID-column parts, %d LEDs, %d bars/caps' %
                   (o.name, n_chev, n_id, n_dot, n_bar))


def rule_wheel(o, bm, comps):
    """Eight spokes weld into four opposite pairs; give each pair its own axle offset."""
    import numpy as np
    n = 0
    for c in comps:
        if len(c) != 24 or comp_mat(o, c) != 'post_amber':
            continue
        vids = list({v.index: v for f in c for v in f.verts}.values())
        P = np.array([tuple(v.co) for v in vids], dtype=np.float64)
        Q = P - P.mean(0)
        cov = Q[:, [0, 2]].T @ Q[:, [0, 2]]
        ev, evec = np.linalg.eigh(cov)
        d = evec[:, np.argmax(ev)]
        ang = math.atan2(d[1], d[0])
        k = int(round((ang % math.pi) / (math.pi / 4))) % 4
        dy = (k - 1.5) * 0.02
        L.translate_comp(o, c, (0.0, dy, 0.0))
        n += 1
    assert n == 4, (o.name, n)
    log.append('%s: staggered 4 welded spoke pairs in 20 mm steps along the axle (ends spoke z-fight)' % o.name)


def rule_N_dish(o, bm, comps):
    n = 0
    for c in comps:
        if comp_mat(o, c) != 'post_power':
            continue
        cc, ss = L.comp_center_size(o, c)
        r = math.hypot(cc[0], cc[2] - 11.916)
        if r > 5.5:
            L.translate_comp(o, c, (cc[0] / r * 0.022, 0.0, (cc[2] - 11.916) / r * 0.022))
            n += 1
    assert n == 4, ('dish rim', n)
    log.append('N_dish: lifted 4 rim indicator rods 22 mm proud of the slate rim slats (ends z-fight)')


REBUILD = {
    'E_rotor': rule_E_rotor,
    'W_fan_left': rule_fan,
    'W_fan_right': rule_fan,
    'E_control': rule_E_control_rebuild,
    'W_aircraft': rule_W_aircraft_rebuild,
}
HULLS = {'E_control', 'N_control', 'S_headframe', 'W_hangar', 'S_cage'}
WHEELS = {'S_wheel_left', 'S_wheel_right'}

smooth_total = 0
for o in meshes:
    bm = L.begin(o)
    stats['dup'] += L.weld_dedupe(bm)
    if o.name in REBUILD:
        comps = L.components(bm)
        REBUILD[o.name](o, bm, comps)
        stats['dead'] += L.drop_degenerate(bm)
        comps = L.components(bm)
    if o.name in HULLS:
        rule_hull(o, bm, L.components(bm))
    if o.name in WHEELS:
        rule_wheel(o, bm, L.components(bm))
    if o.name == 'N_dish':
        rule_N_dish(o, bm, L.components(bm))
    if o.name not in REBUILD:
        stats['dead'] += L.drop_degenerate(bm)
    smooth_total += L.smooth_round_components(bm)
    L.finish(o, bm)

print('CLEANED dup_faces=%d dead_faces=%d smooth_comps=%d' % (stats['dup'], stats['dead'], smooth_total))
for line in log:
    print('FIX', line)
size = L.export_glb(str(OUT))
tris = sum(len(p.vertices) - 2 for o in bpy.data.objects if o.type == 'MESH' for p in o.data.polygons)
print('BUILT', OUT, size, 'bytes', tris, 'tris', len([o for o in bpy.data.objects if o.type == 'MESH']), 'meshes')
