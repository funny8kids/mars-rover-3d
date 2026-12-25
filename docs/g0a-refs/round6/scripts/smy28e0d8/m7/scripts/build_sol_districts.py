"""WP-M5 · sol_districts rebuild: remove duplicate z-fighting faces (skywalk end
frames, bridge corner posts), separate interpenetrating hab floor slabs, embed the
6 fascia lamp bars, skylight mullion, ice bridge railing, cargo pod/cabin end trim,
hab roof exchanger and guard bars, seat the floating hab roof railing on a new
terrace deck, hang the cargo crane cabin from 4 new steel hangers, seat the 3 ice
tower bases on flanged alloy collars + ceramic skirts, smooth-shade revolved parts.

Run (cwd = .ultramath/smy28e0d8/m7):
  PYTHONHASHSEED=0 ../../../.scratch/blender/squashfs-root/AppRun --background \
      --python scripts/build_sol_districts.py
Input : ../../../public/assets/sol_districts.glb (override RSB_IN)
Output: out/sol_districts.glb                   (override RSB_OUT)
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

NAME = 'sol_districts'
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

LAMP_OBJS = {'arcade_light_ice', 'atrium_light_amberline', 'cargo_light_amberline',
             'farm_light_grow', 'hab_light_coral', 'ice_light_ice'}
WIRE_OBJS = {'arcade_wire', 'atrium_wire', 'cargo_wire', 'farm_wire', 'hab_wire', 'ice_wire'}
B = 'arcade'
ICES = [(-3.8, 1.6), (0.094, 2.014), (4.1, 1.467)]


def rule_common(o, bm, comps):
    name = o.name
    n = 0
    if name in LAMP_OBJS:
        k = 0
        for c in comps:
            cc, ss = L.comp_center_size(o, c)
            if abs(cc[1] + 4.994) < 0.03 and 4.25 < cc[2] < 4.60 and abs(cc[0]) > 4.2 and ss[0] < 0.4:
                L.translate_comp(o, c, (0.0, 0.048, 0.0))
                k += 1
        assert k == 6, (name, k)
        log.append('%s: pushed 6 fascia lamp bars 48 mm back into the sign fascia' % name)
    if name in WIRE_OBJS:
        k = 0
        for c in comps:
            cc, ss = L.comp_center_size(o, c)
            if (abs(cc[1] + 2.543) < 0.05 and abs(cc[2] - 3.349) < 0.05
                    and abs(ss[0] - 3.788) < 0.1 and abs(ss[1] - 0.168) < 0.03
                    and abs(ss[2] - 0.168) < 0.03):
                L.translate_comp(o, c, (0.0, 0.0, -0.012))
                k += 1
        assert k == 1, (name, k)
        log.append('%s: lowered the airlock twin lintel bars 12 mm under the stone transom (were coplanar)' % name)
    if name == 'arcade_bare':
        k = 0
        for c in comps:
            cc, ss = L.comp_center_size(o, c)
            if abs(ss[0] - 0.123) < 0.01 and abs(ss[1] - 5.159) < 0.02 and abs(cc[0] - 5.314) < 0.05:
                L.translate_comp(o, c, (-0.03, 0.0, 0.0))
                k += 1
        assert k == 1, ('skylight', k)
        log.append('arcade_bare: moved outer skylight mullion 30 mm inside the roof beam face (was flush)')
    if name == 'cargo_light_amberline':
        k = 0
        for c in comps:
            cc, ss = L.comp_center_size(o, c)
            if abs(abs(cc[0]) - 6.427) < 0.05 and abs(cc[2] - 13.311) < 0.05 and abs(ss[0] - 0.195) < 0.02:
                L.translate_comp(o, c, (0.0, 0.0, -0.008))
                k += 1
        assert k == 2, ('cargo lamps', k)
        log.append('cargo_light_amberline: seated 2 travelling-bridge end lamps 8 mm on the beam top')
    if name.startswith('cargo_'):
        k = 0
        for c in comps:
            cc, ss = L.comp_center_size(o, c)
            if 4.2 < cc[2] < 6.42 and abs(cc[0]) < 1.81 and abs(cc[1]) < 2.25:
                L.translate_comp(o, c, (0.0, 0.0, -0.03))
                k += 1
        if k:
            log.append('%s: lowered %d central cargo-pod parts 30 mm onto the roof trim' % (name, k))
    if name == 'hab_alloy':
        k = 0
        for c in comps:
            cc, ss = L.comp_center_size(o, c)
            if (ss[0] < 0.06 and ss[2] < 0.04 and 16.9 < cc[2] < 17.28
                    and -4.5 < cc[0] < -1.4):
                L.translate_comp(o, c, (0.0, 0.0, -0.123))
                k += 1
        assert k == 6, ('hab guard bars', k)
        log.append('hab_alloy: lowered 6 exchanger fan-guard bars 8 mm onto the fan rings (plus exchanger shift)')
    if name.startswith('hab_'):
        k = 0
        for c in comps:
            cc, ss = L.comp_center_size(o, c)
            if (ss[0] < 0.06 and ss[2] < 0.04 and 16.9 < cc[2] < 17.28 and -4.5 < cc[0] < -1.4):
                continue
            if -4.7 < cc[0] < -1.1 and -0.72 < cc[1] < 1.12 and 16.35 < cc[2] < 17.25:
                L.translate_comp(o, c, (0.0, 0.0, -0.115))
                k += 1
        if k:
            log.append('%s: lowered %d roof-exchanger parts 115 mm onto the roof slab' % (name, k))
    if name == 'hab_stone':
        k = 0
        for c in comps:
            cc, ss = L.comp_center_size(o, c)
            if (abs(ss[0] - 4.811) < 0.05 and abs(ss[1] - 5.071) < 0.05 and abs(ss[2] - 0.37) < 0.03
                    and min(abs(cc[2] - 7.163), abs(cc[2] - 10.183), abs(cc[2] - 13.203), abs(cc[2] - 16.223)) < 0.05):
                L.translate_comp(o, c, (0.0, 0.0, -0.10))
                k += 1
        assert k == 7, ('hab slabs', k)
        log.append('hab_stone: dropped 7 upper terrace slabs 100 mm to break the 72 mm overlap with the storey above')
    if name == 'ice_bare':
        k = 0
        for c in comps:
            cc, ss = L.comp_center_size(o, c)
            if abs(cc[1] + 2.854) < 0.05 and 9.40 < cc[2] < 9.60 and ss[2] < 1.0:
                L.translate_comp(o, c, (0.0, 0.0, -0.020))
                k += 1
        assert k == 11, ('ice rail posts', k)
        log.append('ice_bare: lowered 11 ice-bridge rail posts 20 mm onto the fascia box')
    if name == 'skywalk_bare':
        k = 0
        for c in comps:
            cc, ss = L.comp_center_size(o, c)
            if (0.06 < ss[1] < 0.10 and 1.2 < ss[0] < 1.6 and 1.7 < ss[2] < 2.2
                    and abs(abs(cc[1]) - 1.372) < 0.02 and abs(cc[2] - 1.58) < 0.10):
                idx = int(round((cc[0] + 6.55 - 0.6585) / 1.31))
                if idx % 2 == 1:
                    L.translate_comp(o, c, (0.0, 0.013 if cc[1] > 0 else -0.013, 0.0))
                    k += 1
        assert k == 10, ('skywalk braces', k)
        log.append('skywalk_bare: lapped 10 alternating tie braces 13 mm out of the mullion plane (kills V-joint z-fight)')
    if name == 'ice_lagoon':
        k = 0
        for c in comps:
            cc, ss = L.comp_center_size(o, c)
            if abs(cc[1] + 2.854) < 0.06 and 9.30 < cc[2] < 10.0 and ss[0] > 10.0:
                L.translate_comp(o, c, (0.0, 0.0, -0.020))
                k += 1
        assert k == 2, ('ice rails', k)
        log.append('ice_lagoon: lowered 2 ice-bridge rail bars 20 mm with their posts')


def add_hab_terrace(o, bm):
    v, f = L.chamfer_box(3.075, -0.10, 13.395, 4.45, 4.92, 0.25, f=0.06)
    L.add_poly(o, bm, 'sol_stone', v, f)
    log.append('hab_stone: added 4.45 x 4.92 m roof-terrace slab (z 13.27..13.52) under the floating railing')


def add_cargo_hangers(o, bm):
    n = 0
    for x in (-4.18, -2.18):
        for y in (-0.66, 0.66):
            v, f = L.chamfer_box(x, y, 11.80, 0.14, 0.14, 0.46, f=0.015)
            L.add_poly(o, bm, 'sol_safety', v, f)
            n += 1
    log.append('cargo_safety: added %d steel hanger posts tying the crane cabin roof to the bridge girders' % n)


def add_ice_collars(o, bm):
    """Flanged alloy collar + tapered ceramic skirt seating each ice tower on the roof."""
    mat = o.data.materials[0].name
    n = 0
    for x, r in ICES:
        rb = r * 0.69
        cy = 0.375
        if o.name == 'ice_alloy':
            prof = [(rb + 0.20, 4.00), (rb + 0.20, 4.14), (rb - 0.08, 4.14), (rb - 0.08, 4.00)]
            v, f = L.revolve_closed(x, cy, prof, n=20)
            L.add_poly(o, bm, 'sol_alloy', v, f)
            n += 1
        elif o.name == 'ice_ceramic':
            prof = [(rb + 0.12, 4.14), (rb + 0.02, 4.34), (rb - 0.08, 4.34), (rb - 0.08, 4.14)]
            v, f = L.revolve_closed(x, cy, prof, n=20)
            L.add_poly(o, bm, 'sol_ceramic', v, f)
            n += 1
    if n:
        log.append('%s: added %d ice-tower base collars/skirts closing the 18.75 cm gap above the roof' % (o.name, n))


smooth_total = 0
for o in meshes:
    bm = L.begin(o)
    stats['dup'] += L.weld_dedupe(bm)
    rule_common(o, bm, L.components(bm))
    if o.name == 'hab_stone':
        add_hab_terrace(o, bm)
    if o.name == 'cargo_safety':
        add_cargo_hangers(o, bm)
    if o.name in ('ice_alloy', 'ice_ceramic'):
        add_ice_collars(o, bm)
    stats['dead'] += L.drop_degenerate(bm)
    smooth_total += L.smooth_round_components(bm)
    L.finish(o, bm)

print('CLEANED dup_faces=%d dead_faces=%d smooth_comps=%d' % (stats['dup'], stats['dead'], smooth_total))
for line in log:
    print('FIX', line)
size = L.export_glb(str(OUT))
tris = sum(len(p.vertices) - 2 for o in bpy.data.objects if o.type == 'MESH' for p in o.data.polygons)
print('BUILT', OUT, size, 'bytes', tris, 'tris', len([o for o in bpy.data.objects if o.type == 'MESH']), 'meshes')
