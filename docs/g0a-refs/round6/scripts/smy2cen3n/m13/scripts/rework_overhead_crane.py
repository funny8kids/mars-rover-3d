# WP-R13 rework: overhead_crane.glb — clear visible coplanar overlaps (m2 z-fight metric)
# by separating coincident plate/face planes > 6.25 mm (m2 plane-bucket width) while keeping
# every node/transform/material/texture, tri count (22,780), world bbox and C21 closed shells.
# Run: PYTHONHASHSEED=0 RSB_OUT=<abs out dir> blender --background --python rework_overhead_crane.py -- <in.glb>
import bpy, sys, os, json
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rsb_lib

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
IN = os.path.abspath(argv[0])
OUTDIR = os.path.abspath(os.environ.get('RSB_OUT') or os.path.join(HERE, '..', 'out'))
OUT = os.path.join(OUTDIR, 'overhead_crane.glb')
EDIT_LOG = os.environ.get('RSB_EDIT_LOG')

rsb_lib.reset()
rsb_lib.import_glb(IN)
objs = {o.name: o for o in rsb_lib.meshes()}
log = []

def near(a, b, tol=0.012):
    return abs(a - b) <= tol

def comps_of(name):
    o = objs[name]
    return o, rsb_lib.components(o)

def take(matches, count, label):
    assert len(matches) == len(set(id(c) for c in matches)), label
    assert len(matches) == count, '%s expected %d got %d: %s' % (label, count, len(matches),
        [(tuple(round(x, 3) for x in c['ctr']), tuple(round(x, 3) for x in c['size'])) for c in matches])
    return matches

def rec(o, c, tag, note):
    log.append(dict(tag=tag, obj=o.name, comp_polys=len(c['polys']), ctr=[round(x, 4) for x in c['ctr']],
                    size=[round(x, 4) for x in c['size']], note=note))

# ---------------- T1: walkway + railing + kickplate rigid group, z -17 mm ----------------
moved = []
o, cs = comps_of('crane_crane_hazard')
sel = take([c for c in cs if near(c['size'].x, 9.8) and near(c['size'].y, 0.02, 0.004) and near(c['size'].z, 0.1)
            and near(c['ctr'].x, 0.0) and near(c['ctr'].y, -1.59) and near(c['ctr'].z, 0.12)], 1, 'T1 kickplate')
moved += [(o, c) for c in sel]
o, cs = comps_of('crane_overhead_crane')
sel = take([c for c in cs if near(c['size'].x, 9.8) and near(c['size'].y, 0.66) and near(c['size'].z, 0.04)
            and near(c['ctr'].x, 0.0) and near(c['ctr'].y, -1.25) and near(c['ctr'].z, 0.05)], 1, 'T1 walkway')
moved += [(o, c) for c in sel]
o, cs = comps_of('crane_crane_steel')
sel = take([c for c in cs if near(c['size'].x, 0.036, 0.004) and near(c['size'].y, 0.036, 0.004) and near(c['size'].z, 0.9)
            and near(c['ctr'].y, -1.56) and near(c['ctr'].z, 0.52)], 9, 'T1 rail posts')
moved += [(o, c) for c in sel]
sel = take([c for c in cs if near(c['size'].x, 9.7) and near(c['ctr'].x, 0.0) and near(c['ctr'].y, -1.56)
            and ((near(c['size'].y, 0.042, 0.004) and near(c['size'].z, 0.042, 0.004) and near(c['ctr'].z, 0.97))
                 or (near(c['size'].y, 0.032, 0.004) and near(c['size'].z, 0.032, 0.004) and near(c['ctr'].z, 0.60)))],
            2, 'T1 rails')
moved += [(o, c) for c in sel]
for o, c in moved:
    rsb_lib.translate_verts(o, c['verts'], (0.0, 0.0, -0.017))
    rec(o, c, 'T1', 'walkway/railing/kickplate group z -17mm (separate walkway top z=0.070 from girder flange top z=0.070)')
print('T1 walkway group comps:', len(moved))

# ---------------- T2: end-truck top plates #532/#584: x 10mm toward centre, y +10mm, z +10mm ----------------
o, cs = comps_of('crane_overhead_crane')
sels = take([c for c in cs if near(c['size'].x, 1.07, 0.01) and near(c['size'].y, 2.86, 0.01) and near(c['size'].z, 0.06, 0.01)
             and near(c['ctr'].z, 1.09) and near(abs(c['ctr'].x), 5.71)], 2, 'T2 top plates')
for c in sels:
    dx = -0.010 if c['ctr'].x > 0 else 0.010
    rsb_lib.translate_verts(o, c['verts'], (dx, 0.010, 0.010))
    rec(o, c, 'T2', 'top plate dx %+0.3f (toward centre), dy +10mm, dz +10mm (separate from end-plate tops/faces and y=±1.43 bevel seams)' % dx)
print('T2 top plates comps:', len(sels))

# ---------------- T3: hinge cover strips #546/#551/#598/#603: y 8mm toward centre ----------------
sels = take([c for c in cs if near(c['size'].x, 0.07, 0.008) and near(c['size'].y, 0.03, 0.004) and near(c['size'].z, 2.38, 0.02)
             and near(abs(c['ctr'].x), 5.71) and near(abs(c['ctr'].y), 1.466)], 4, 'T3 hinge strips')
for c in sels:
    dy = 0.010 if c['ctr'].y > 0 else -0.010
    rsb_lib.translate_verts(o, c['verts'], (0.0, dy, 0.0))
    rec(o, c, 'T3', 'hinge strip dy %+0.3f (outward; separates y=±1.45/1.48 faces from hinge plate and y=±1.452/1.472 hazard plates)' % dy)
print('T3 hinge strips comps:', len(sels))

# ---------------- T4: end-truck side posts: thickness 50 -> 66 mm (x scale 1.32 about frame plane) ----------------
sels = take([c for c in cs if near(c['size'].x, 0.05, 0.008) and near(c['size'].y, 0.26, 0.01) and near(c['size'].z, 2.66, 0.02)
             and (near(abs(c['ctr'].x), 5.2, 0.005) or near(abs(c['ctr'].x), 6.2, 0.005))], 8, 'T4 side posts')
for c in sels:
    x0 = round(c['ctr'].x, 1)
    def f(p, x0=x0):
        return Vector((x0 + (p.x - x0) * 1.32, p.y, p.z))
    rsb_lib.xform_verts(o, c['verts'], f)
    rec(o, c, 'T4', 'side post thickness x 50->66mm about frame plane x=%.1f (separate x faces from 50mm cross plates ±25 -> ±33)' % x0)
print('T4 side posts comps:', len(sels))

# ---------------- T6: end-truck X-braces: small x centre offsets, thickness 28 unchanged ----------------
braces = take([c for c in cs if ((near(c['size'].x, 0.028, 0.004) and near(c['size'].y, 1.2488, 0.02) and near(c['size'].z, 2.3984, 0.02))
                                 or (near(c['size'].x, 0.028, 0.004) and near(c['size'].y, 1.0599, 0.02) and near(c['size'].z, 1.3602, 0.02)))
               and (near(abs(c['ctr'].x), 5.2, 0.005) or near(abs(c['ctr'].x), 6.2, 0.005))], 16, 'T6 braces')
for c in braces:
    is_long = near(c['size'].y, 1.2488, 0.02)
    yneg = c['ctr'].y < 0
    if is_long and yneg:
        dx = -0.004   # A
    elif is_long and not yneg:
        dx = +0.003   # B
    elif (not is_long) and yneg:
        dx = +0.003   # C
    else:
        dx = -0.004   # D
    rsb_lib.translate_verts(o, c['verts'], (dx, 0.0, 0.0))
    rec(o, c, 'T6', 'brace dx %+0.3f (separate crossing brace faces; 28mm thickness kept)' % dx)
print('T6 braces comps:', len(braces))

# ---------------- T7: end-truck gusset blocks: small x centre offsets + thickness tweak ----------------
blocks = take([c for c in cs if near(c['size'].x, 0.035, 0.004) and near(c['size'].y, 0.20, 0.01) and near(c['size'].z, 0.20, 0.01)
               and (near(abs(c['ctr'].x), 5.2, 0.005) or near(abs(c['ctr'].x), 6.2, 0.005))], 24, 'T7 blocks')
for c in blocks:
    yneg = c['ctr'].y < 0
    z = c['ctr'].z
    if yneg and z > 0.5:
        e, hb = +0.0035, 0.0147   # #524 type (brace A)
    elif yneg and z < -1.4:
        e, hb = -0.0040, 0.0142   # #525 type (brace C)
    elif yneg:
        e, hb = -0.0073, 0.0175   # #526 type (brace C, no plate/post overlap)
    elif z > 0.5:
        e, hb = -0.0040, 0.0142   # #529 type (brace B)
    elif z < -1.4:
        e, hb = +0.0035, 0.0147   # #530 type (brace D)
    else:
        e, hb = +0.0063, 0.0175   # #531 type (brace D, no plate/post overlap)
    x0 = round(c['ctr'].x, 1)
    sc = hb / 0.0175
    def f(p, x0=x0, e=e, sc=sc):
        return Vector((x0 + e + (p.x - x0) * sc, p.y, p.z))
    rsb_lib.xform_verts(o, c['verts'], f)
    rec(o, c, 'T7', 'block x centre %+0.2fmm half %.1fmm (x0=%+.1f; separate from brace/plate faces)' % (e * 1000, hb * 1000, x0))
print('T7 blocks comps:', len(blocks))

# ---------------- T9: end-truck cross beams #542/#543/#594/#595: x 10 mm outward ----------------
o2, cs2 = comps_of('crane_overhead_crane')
beams = take([c for c in cs2 if near(c['size'].x, 1.04, 0.01) and near(c['size'].y, 0.08, 0.008) and near(c['size'].z, 0.1, 0.008)
              and near(abs(c['ctr'].x), 5.71, 0.01) and near(abs(c['ctr'].y), 0.55, 0.01) and near(c['ctr'].z, -0.43, 0.01)], 4, 'T9 cross beams')
for c in beams:
    dx = -0.010 if c['ctr'].x < 0 else 0.010
    rsb_lib.translate_verts(o2, c['verts'], (dx, 0.0, 0.0))
    rec(o2, c, 'T9', 'cross beam dx %+0.3f (outward; separates beam end faces from shifted brace faces)' % dx)
print('T9 cross beams comps:', len(beams))

# ---------------- T5: trim frame corner cubes: shrink half-extents by 8 mm each axis ----------------
o, cs = comps_of('crane_overhead_crane_trim')
sels = take([c for c in cs if near(c['size'].x, 0.18, 0.008) and near(c['size'].y, 0.22, 0.008) and near(c['size'].z, 0.22, 0.008)
             and near(abs(c['ctr'].x), 2.03) and near(abs(c['ctr'].y), 0.85)], 4, 'T5 trim cubes')
for c in sels:
    ctr = c['ctr'].copy(); sz = c['size'].copy()
    sx = (sz.x - 0.016) / sz.x; sy = (sz.y - 0.016) / sz.y; szz = (sz.z - 0.016) / sz.z
    def f(p, ctr=ctr, sx=sx, sy=sy, szz=szz):
        return Vector((ctr.x + (p.x - ctr.x) * sx, ctr.y + (p.y - ctr.y) * sy, ctr.z + (p.z - ctr.z) * szz))
    rsb_lib.xform_verts(o, c['verts'], f)
    rec(o, c, 'T5', 'trim corner cube shrunk 8mm per side in x/y/z (separate from trim beams at y±0.96, x±2.12, z -0.44/-0.22)')
print('T5 trim cubes comps:', len(sels))

if EDIT_LOG:
    os.makedirs(os.path.dirname(os.path.abspath(EDIT_LOG)), exist_ok=True)
    json.dump(log, open(EDIT_LOG, 'w'), indent=1)
rsb_lib.export_glb(OUT)
print('OVERHEAD_CRANE_REWORK_DONE edits=%d' % len(log))
