"""WP-R4 · sol_districts coplanar cleanup (headless Blender 5.2).

Input : .scratch/latest/sol_districts.glb (override RSB_IN)
Output: .ultramath/smy2cen3n/m4/out/sol_districts.glb (override RSB_OUT)

Fixes (all pure component rigid moves / 1-3.5 mm face insets, no topology change):
 1. hab_wire 3 large core slabs (tops z=7.2495/10.2695/13.2895) raised +4 mm so
    their +Z tops leave the hab_stone terrace-slab plane bucket (z=7.248/10.268/13.288);
    the wire top was already 1.5 mm proud of the stone slab, so appearance is preserved.
 2. arcade/atrium/hab/farm glass window panes (6 per module): Y-extreme faces that
    sat flush with stone posts (planes y=+-0.5725 / +-1.8325) are inset in Y by
    1 mm / 3.5 mm so the glass edge now sits behind the stone post face.
 3. farm glass-vault stone rib wedges (108 comps): shifted 11 mm along the arch
    tangent (CCW), taking their radial cut faces off the glass facet cut planes.
 4. 6 modules' fascia lamp bars (2 per module): pushed +2 mm in +Y so their +Y
    face leaves the wire fascia plane y=-2.482.

Run (cwd = .ultramath/smy2cen3n/m4):
  PYTHONHASHSEED=0 ../../../.scratch/blender/squashfs-root/AppRun --background \
      --python scripts/fix_sol_districts.py
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rsb_fix_lib as L
import bpy
import bmesh
from mathutils import Vector

NAME = 'sol_districts'
HERE = Path(__file__).resolve().parent
MYDIR = HERE.parent
REPO = MYDIR
while not (REPO / 'public' / 'assets' / (NAME + '.glb')).exists() and REPO != REPO.parent:
    REPO = REPO.parent
INP = Path(os.environ.get('RSB_IN') or (REPO / '.scratch' / 'latest' / (NAME + '.glb')))
OUT = Path(os.environ.get('RSB_OUT') or (MYDIR / 'out' / (NAME + '.glb')))

# pass 1: default glTF import to capture the authored per-polygon smooth flags
# (the fix pipeline imports FLAT and clears split normals, then restores them).
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(INP))
smooth_flags = {}
for _o in bpy.data.objects:
    if _o.type == 'MESH':
        smooth_flags[_o.name] = [bool(p.use_smooth) for p in _o.data.polygons]

# pass 2: fix-lib import (FLAT shading, split normals cleared)
L.reset_scene()
L.import_glb(str(INP))
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
print('IMPORTED', len(meshes), 'mesh objects from', INP)

stats = {'dup': 0, 'dead': 0, 'smooth': 0}
log = []

PANE_OBJS = {'arcade_glass': 6, 'atrium_glass': 6, 'hab_glass': 6, 'farm_glass': 6,
             'cargo_wire': 6}  # hab_glass<->cargo_wire hold identical copies of the same 6 panes
LIGHT_OBJS = ['arcade_light_ice', 'atrium_light_amberline', 'cargo_light_amberline',
              'farm_light_grow', 'hab_light_coral', 'ice_light_ice']
VAULT_AXIS_Z = 10.1439
VAULT_DT = 0.011


def comp_verts(faces):
    vs = set()
    for f in faces:
        for v in f.verts:
            vs.add(v)
    return list(vs)


def shift_verts(verts, delta):
    d = Vector(delta)
    for v in verts:
        v.co = v.co + d


for o in meshes:
    bm = L.begin(o)
    stats['dup'] += L.weld_dedupe(bm)
    stats['dead'] += L.drop_degenerate(bm)
    comps = L.components(bm)
    name = o.name

    # ---------------- 1. hab_wire core slabs: +4 mm Z ----------------
    if name == 'hab_wire':
        k = 0
        for c in comps:
            cc, ss = L.comp_center_size(o, c)
            if ss[0] > 9.0 and ss[1] > 3.0 and cc[2] > 4.0:
                ztop = max((o.matrix_world @ v.co).z for v in comp_verts(c))
                shift_verts(comp_verts(c), (0.0, 0.0, 0.004))
                k += 1
                log.append('hab_wire: comp c=(%.3f,%.3f,%.3f) size=(%.3f,%.3f,%.3f) top z %.4f -> %.4f (+4mm)'
                           % (cc[0], cc[1], cc[2], ss[0], ss[1], ss[2], ztop, ztop + 0.004))
        assert k == 3, ('hab_wire big slabs', k)

    # ---------------- 2. window panes: inset Y faces ----------------
    # The 24 glass panes exist as 30 identical 12-tri boxes across objects
    # (arcade_glass<->farm_glass 12 copies, hab_glass<->cargo_wire 12 copies,
    #  atrium_glass 6 unique); identical copies MUST receive the same inset so
    # they stay vertex-identical (gate z-fight proxy skips shared-vertex faces).
    pane_k = 0
    if name not in PANE_OBJS:
        comps_pane = []
    else:
        comps_pane = comps
    for c in comps_pane:
        cc, ss = L.comp_center_size(o, c)
        if abs(ss[0] - 0.073) > 0.002 or abs(ss[2] - 2.461) > 0.002 or abs(cc[2] - 1.96) > 0.005:
            continue
        ymin = min((o.matrix_world @ v.co).y for v in comp_verts(c))
        ymax = max((o.matrix_world @ v.co).y for v in comp_verts(c))
        mode = None
        new_min, new_max = ymin, ymax
        if abs(ymax - 1.835) < 1e-3 and ymin > 0.0:
            mode = 'y+'
            new_max = 1.8290
        elif abs(ymin + 1.835) < 1e-3 and ymax < 0.0:
            mode = 'y-'
            new_min = -1.8290
        elif abs(ymax - 0.575) < 1e-3 and abs(ymin + 0.575) < 1e-3:
            mode = 'y+-'
            new_min, new_max = -0.5715, 0.5715
        if mode is None:
            continue
        for v in comp_verts(c):
            wy = (o.matrix_world @ v.co).y
            if abs(wy - ymax) < 1e-4:
                v.co.y += new_max - ymax
            elif abs(wy - ymin) < 1e-4:
                v.co.y += new_min - ymin
            else:
                raise RuntimeError('unexpected y vertex %s %r' % (name, wy))
        pane_k += 1
        log.append('%s: pane c=(%.3f,%.3f,%.3f) %s y=[%.4f,%.4f] -> [%.4f,%.4f]'
                   % (name, cc[0], cc[1], cc[2], mode, ymin, ymax, new_min, new_max))
    if name in PANE_OBJS:
        assert pane_k == PANE_OBJS[name], (name, 'window panes', pane_k)

    # ---------------- 3. farm vault stone rib wedges: tangent +11 mm ----------------
    if name == 'farm_stone':
        k = 0
        for c in comps:
            cc, ss = L.comp_center_size(o, c)
            if not (0.15 < ss[0] < 0.17 and ss[1] < 0.7 and ss[2] < 0.7
                    and cc[2] > 9.8 and abs(cc[1]) < 3.2):
                continue
            # largest-area face with |n.x|<0.5 = curved facet face (radial normal)
            best_a, best_n = 0.0, None
            for f in c:
                n = f.normal
                if abs(n.x) > 0.5:
                    continue
                a = f.calc_area()
                if a > best_a:
                    best_a, best_n = a, n.copy()
            assert best_n is not None
            rel = Vector((0.0, cc[1], cc[2] - VAULT_AXIS_Z))
            if best_n.dot(rel) < 0:
                best_n = -best_n
            t = Vector((0.0, -best_n.z, best_n.y))
            shift_verts(comp_verts(c), t * VAULT_DT)
            k += 1
        assert k == 108, ('farm vault ribs', k)
        log.append('farm_stone: shifted %d vault rib wedges tangentially +11 mm' % k)

    # ---------------- 4. lamp bars: +2 mm Y ----------------
    if name in LIGHT_OBJS:
        k = 0
        for c in comps:
            cc, ss = L.comp_center_size(o, c)
            ymax = max((o.matrix_world @ v.co).y for v in comp_verts(c))
            if abs(ymax + 2.479) < 3e-3 and 2.2 < cc[2] < 2.45:
                shift_verts(comp_verts(c), (0.0, 0.002, 0.0))
                k += 1
                log.append('%s: lamp c=(%.3f,%.3f,%.3f) ymax %.4f -> %.4f (+2mm)'
                           % (name, cc[0], cc[1], cc[2], ymax, ymax + 0.002))
        assert k == 2, (name, 'lamps', k)

    fl = smooth_flags[name]
    assert len(bm.faces) == len(fl), (name, len(bm.faces), len(fl))
    for f, sf in zip(bm.faces, fl):
        f.smooth = sf
    stats['smooth'] += 1
    L.finish(o, bm)

print('CLEANED dup_faces=%d dead_faces=%d meshes_smooth_restored=%d' % (stats['dup'], stats['dead'], stats['smooth']))
for line in log:
    print('FIX', line)
size = L.export_glb(str(OUT))
tris = sum(len(p.vertices) - 2 for o in bpy.data.objects if o.type == 'MESH' for p in o.data.polygons)
print('BUILT', OUT, size, 'bytes', tris, 'tris', len([o for o in bpy.data.objects if o.type == 'MESH']), 'meshes')
