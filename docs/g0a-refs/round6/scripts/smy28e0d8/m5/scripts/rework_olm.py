"""WP-M3 rework: olm.glb (Orbital Launch Mount) rebuilt from the baseline GLB.

P0 in baseline: legacy builder wrote Blender Z-up positions as if Y-up ->
16 bollards / 24 nozzles lie on a vertical XZ hoop, 4 clamps are stacked at the
origin, water rings are offset 3 m in depth; 256 degenerate tris, 1600 duplicate
faces, 1176 non-manifold edges; solid disc pad with no flame hole / chamfers.
P1: unbeveled primitives, no deck hardware, plain cylinders.

Runtime contract (src/world/assets.js alignLaunchFurniture, name 'olm'):
    every node: p.set(p.x, -p.z, p.y)
    clamp_i:   rotation.y = -atan2(p.z,p.x); p.x*=1.43; p.z*=1.43
    clamp_base: p.set(0,0.75,0); rotation.x = pi/2
    clamp_arm:  p.set(-1.5,1.8,0); rotation = 0
    clamp_hyd:  p.set(0,1.0,0)
    water_ring_*: removed;  nozzle_*: p.y = 2.65;  pad*: material colour darkened
Blender exporter maps (x,y,z)_b -> (x, z, -y)_glTF, so Blender node location
(X, Y, Z) exports to glTF (X, Z, -Y) and the runtime remap p.set(x,-z,y) lands
it at three.js (X, Y, Z).  Here Blender node location == desired three.js world
position.  Clamp child meshes are authored so runtime child transform + Y-up
bake lands them in the intended clamp frame.

Run: PYTHONHASHSEED=0 blender --background --python scripts/rework_olm.py -- \
         audits/before/olm.glb out/olm.glb
"""
import bpy, bmesh, sys, os, math
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from kit import MB, reset_object, TAU

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SRC = os.path.abspath(argv[0]) if len(argv) > 0 else os.path.join(HERE, '..', 'audits', 'before', 'olm.glb')
DST = os.path.abspath(argv[1]) if len(argv) > 1 else os.path.join(HERE, '..', 'out', 'olm.glb')

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
bpy.context.view_layer.update()
for o in bpy.data.objects:
    reset_object(o)

PAD_TOP = 2.5
HOLE_R = 8.0
R_BOLLARD = 21.0
R_NOZZLE = 19.0
N_NOZZLE = 24
NOZZLE_PHASE = TAU / (2 * N_NOZZLE)
CLAMP_PRE_R = 12.0  # runtime *1.43 -> clamp radius 17.16
B = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))


def bolt(b, mat, x, y, z, r=0.09, h=0.07, axis=(0, 0, 1)):
    b.cyl(mat, (x, y, z), r, h, axis=axis, segs=6, smooth=False)


def build_pad():
    b = MB('pad.001', ['olm_concrete'])
    prof = [(HOLE_R + 0.55, 0.0), (21.70, 0.0), (21.80, 0.40),
            (21.80, 2.02), (21.40, PAD_TOP), (HOLE_R + 0.55, PAD_TOP),
            (HOLE_R, 1.92), (HOLE_R, 0.42)]
    b.lathe('olm_concrete', prof, segs=40, closed=True, smooth=True)
    b.lathe('olm_dark', [(0.0, 0.06), (HOLE_R + 0.06, 0.06), (HOLE_R + 0.06, 0.44),
                         (HOLE_R + 0.02, 0.52)], segs=32, closed=True, smooth=True)
    b.lathe('olm_dark', [(HOLE_R - 0.06, 0.40), (HOLE_R - 0.06, 1.94),
                         (HOLE_R + 0.04, 2.10), (HOLE_R + 0.04, 0.40)],
            segs=40, closed=True, smooth=True)
    b.lathe('olm_steel', [(21.92, 0.34), (22.0, 0.50), (22.0, 2.06),
                          (21.86, 2.26), (21.50, 2.58), (21.40, 2.52),
                          (21.78, 2.18), (21.78, 0.52)], segs=40, closed=True, smooth=True)
    b.lathe('olm_rust', [(20.45, PAD_TOP - 0.03), (20.45, PAD_TOP + 0.055),
                         (21.30, PAD_TOP + 0.055), (21.30, PAD_TOP - 0.03)],
            segs=40, closed=True, smooth=True)
    b.lathe('olm_steel', [(HOLE_R + 0.52, PAD_TOP - 0.04), (HOLE_R + 0.52, PAD_TOP + 0.05),
                          (HOLE_R + 0.92, PAD_TOP + 0.05), (HOLE_R + 0.92, PAD_TOP - 0.04)],
            segs=40, closed=True, smooth=True)
    # 16 radial steel deck plates with one anchor bolt each
    for k in range(12):
        a = TAU * k / 12 + TAU / 24
        r = 14.6
        cx, cy = r * math.cos(a), r * math.sin(a)
        b.box('olm_steel', (cx, cy, PAD_TOP - 0.015), (2.6, 1.15, 0.09),
              rot=(0, 0, a), bevel=0.022, segs=1)
        bolt(b, 'olm_dark', (r - 0.84) * math.cos(a), (r - 0.84) * math.sin(a),
             PAD_TOP + 0.035, 0.085, 0.075)
    # 4 hold-down clamp pedestals (clamps land at r=17.16, 45/135/225/315 deg)
    for i in range(4):
        a = math.radians(45 + 90 * i)
        cx, cy = 17.16 * math.cos(a), 17.16 * math.sin(a)
        b.box('olm_steel', (cx, cy, PAD_TOP + 0.02), (2.0, 2.4, 0.16),
              rot=(0, 0, a), bevel=0.045, segs=1)
        for su in (-1, 1):
            for sv in (-1, 1):
                ox, oy = 0.80 * su, 1.02 * sv
                px = cx + ox * math.cos(a) - oy * math.sin(a)
                py = cy + ox * math.sin(a) + oy * math.cos(a)
                bolt(b, 'olm_dark', px, py, PAD_TOP + 0.125, 0.10, 0.07)
    # perimeter anchor bolts on the hazard band (16)
    for k in range(12):
        a = TAU * k / 12
        bolt(b, 'olm_dark', 20.88 * math.cos(a), 20.88 * math.sin(a),
             PAD_TOP + 0.085, 0.11, 0.085)
    # 4 hold-down controller boxes on the deck
    for i in range(4):
        a = math.radians(90 * i)
        cx, cy = 11.0 * math.cos(a), 11.0 * math.sin(a)
        b.box('olm_dark', (cx, cy, PAD_TOP + 0.18), (1.5, 0.9, 0.36),
              rot=(0, 0, a), bevel=0.05, segs=1)
        b.box('olm_rust', (cx, cy, PAD_TOP + 0.39), (1.2, 0.62, 0.10),
              rot=(0, 0, a), bevel=0.025, segs=1)
    return b


def build_bollard(idx):
    b = MB('bollard_%d' % idx, ['olm_rust'])
    prof = [(0.0, 0.0), (0.44, 0.0), (0.44, 0.11), (0.34, 0.17), (0.25, 0.22),
            (0.23, 0.52), (0.30, 0.56), (0.30, 0.66), (0.23, 0.70),
            (0.22, 0.96), (0.27, 1.00), (0.27, 1.06), (0.18, 1.10), (0.0, 1.10)]
    b.lathe('olm_rust', prof, segs=10, closed=False, smooth=True)
    b.lathe('olm_dark', [(0.0, 1.095), (0.20, 1.095), (0.20, 1.13), (0.14, 1.16),
                         (0.0, 1.15)], segs=10, closed=False, smooth=True)
    return b


def build_nozzle(idx):
    b = MB('nozzle_%d' % idx, ['olm_steel'])
    b.lathe('olm_steel', [(0.0, -0.16), (0.30, -0.16), (0.30, -0.06), (0.18, -0.02),
                          (0.14, 0.10), (0.14, 0.40), (0.25, 0.50),
                          (0.25, 0.66), (0.14, 0.76), (0.0, 0.76)], segs=8,
            closed=False, smooth=True)
    b.lathe('olm_dark', [(0.0, 0.755), (0.15, 0.755), (0.15, 0.80), (0.09, 0.82),
                         (0.0, 0.80)], segs=8, closed=False, smooth=True)
    return b


def build_clamp_base(i):
    b = MB('clamp_base_%d' % i, ['olm_steel'])
    P = Vector((0, 0.75, 0))
    def BB(center, size, bevel=0.05, mat='olm_steel', segs=1, rot=(0, 0, 0)):
        b.box(mat, tuple(Vector(center) - P), size, rot=rot, bevel=bevel, segs=segs)
    BB((0, 0.75, 0), (1.30, 1.50, 1.90), bevel=0.07)
    BB((0, 1.56, 0), (1.48, 0.12, 2.06), bevel=0.035)
    for s in (-1, 1):
        BB((0.18, 1.85, s * 0.58), (0.80, 0.58, 0.16), bevel=0.035)
        b.cyl('olm_dark', tuple(Vector((0.18, 1.85, s * 0.58)) - P), 0.20, 0.20,
              axis=(0, 0, 1), segs=10, bevel=0.02, bsegs=1)
    b.cyl('olm_dark', tuple(Vector((0.18, 1.85, 0.0)) - P), 0.105, 1.46,
          axis=(0, 0, 1), segs=8, bevel=0.015, bsegs=1)
    BB((0.55, 1.56, 0), (0.36, 0.26, 0.52), bevel=0.03)
    for sx in (-1, 1):
        for sz in (-1, 1):
            bolt(b, 'olm_dark', sx * 0.52 - P.x, 1.65 - P.y, sz * 0.82 - P.z, 0.085, 0.075)
    return b


def build_clamp_arm(i):
    b = MB('clamp_arm_%d' % i, ['olm_dark'])
    P = Vector((-1.5, 1.8, 0))
    def Q(p):
        return (B @ (Vector(p) - P))
    ax = [B @ Vector((1, 0, 0)), B @ Vector((0, 1, 0)), B @ Vector((0, 0, 1))]
    b.obox('olm_dark', Q((0.36, 1.84, 0)), ax, (0.76, 0.56, 1.02), bevel=0.06, segs=1)
    b.obox('olm_dark', Q((-1.05, 1.84, 0)), ax, (2.60, 0.46, 0.74), bevel=0.055, segs=1)
    b.obox('olm_dark', Q((-2.44, 1.84, 0)), ax, (0.46, 0.36, 0.60), bevel=0.05, segs=1)
    b.obox('olm_steel', Q((-2.44, 1.60, 0)), ax, (0.42, 0.16, 0.52), bevel=0.03, segs=1)
    BT = B @ Vector((0, 0, 1))
    b.cyl('olm_steel', Q((0.18, 1.85, 0)), 0.25, 1.26, axis=tuple(BT), segs=12,
          bevel=0.03, bsegs=1)
    b.cyl('olm_steel', Q((0.18, 1.85, 0)), 0.13, 1.56, axis=tuple(BT), segs=8,
          bevel=0.02, bsegs=1)
    b.obox('olm_steel', Q((-0.82, 1.50, 0)), ax, (0.34, 0.22, 0.48), bevel=0.03, segs=1)
    for s in (-1, 1):
        b.obox('olm_steel', Q((-1.15, 1.84, s * 0.40)), ax, (1.20, 0.16, 0.06),
               bevel=0.015, segs=1)
    return b


def build_clamp_hyd(i):
    b = MB('clamp_hyd_%d' % i, ['olm_rust'])
    P = Vector((0, 1.0, 0))
    def Q(p):
        return (B @ (Vector(p) - P))
    a0 = Vector((0.55, 1.58, 0.0))
    a1 = Vector((-0.35, 1.49, 0.0))
    a2 = Vector((-0.80, 1.44, 0.0))
    b.rod('olm_rust', Q(a0), Q(a1), 0.14, segs=10, bevel=0.02)
    b.rod('olm_steel', Q(a1), Q(a2), 0.075, segs=8)
    BT = B @ Vector((0, 0, 1))
    BD = B @ (a1 - a0).normalized()
    for c, r in ((a0, 0.17), (a2, 0.15)):
        b.cyl('olm_steel', Q(c), r, 0.34, axis=tuple(BT), segs=10, bevel=0.02, bsegs=1)
    for t in (0.10, 0.88):
        c = a0.lerp(a1, t)
        b.cyl('olm_steel', Q(c), 0.165, 0.09, axis=tuple(BD),
              segs=10, bevel=0.012, bsegs=1)
    return b


def build_water_ring(i, r):
    b = MB('water_ring_%d' % i, ['olm_water'])
    z0 = PAD_TOP - 0.03
    z1 = PAD_TOP + 0.10
    b.lathe('olm_water', [(r - 0.12, z0), (r - 0.12, z1), (r + 0.12, z1),
                          (r + 0.12, z0)], segs=24, closed=True, smooth=True)
    return b


built = {}
LOC = {}
built['pad.001'] = build_pad(); LOC['pad.001'] = (0.0, 0.0, 0.0)
for i in range(16):
    a = TAU * i / 16
    built['bollard_%d' % i] = build_bollard(i)
    LOC['bollard_%d' % i] = (R_BOLLARD * math.cos(a), PAD_TOP, R_BOLLARD * math.sin(a))
for i in range(N_NOZZLE):
    a = NOZZLE_PHASE + TAU * i / N_NOZZLE
    built['nozzle_%d' % i] = build_nozzle(i)
    LOC['nozzle_%d' % i] = (R_NOZZLE * math.cos(a), 2.65, R_NOZZLE * math.sin(a))
for i in range(4):
    a = math.radians(45 + 90 * i)
    empty = bpy.data.objects.get('clamp_%d' % i)
    reset_object(empty)
    empty.location = (CLAMP_PRE_R * math.cos(a), PAD_TOP, CLAMP_PRE_R * math.sin(a))
    for part, fn in (('base', build_clamp_base), ('arm', build_clamp_arm), ('hyd', build_clamp_hyd)):
        nm = 'clamp_%s_%d' % (part, i)
        built[nm] = fn(i)
        LOC[nm] = (0.0, 0.0, 0.0)
for i, r in enumerate((18.0, 15.0, 12.0)):
    built['water_ring_%d' % i] = build_water_ring(i, r)
    LOC['water_ring_%d' % i] = (0.0, 0.0, 0.0)

for name, loc in LOC.items():
    obj = bpy.data.objects.get(name)
    if obj is None:
        raise RuntimeError('missing baseline node %s' % name)
    reset_object(obj)
    obj.location = loc

for name, b in built.items():
    obj = bpy.data.objects[name]
    # single material per node: assets.js alignLaunchFurniture uses name.
    # startsWith('clamp_base'/'clamp_arm'/'clamp_hyd'/'pad') rules on every
    # traversed object; multi-primitive children (..._0) would be matched a
    # second time (double transform) -- keep one primitive per node as in the
    # baseline runtime contract.
    b.finish(obj, sharp_deg=50.0, single_mat=True)

bpy.context.view_layer.update()
os.makedirs(os.path.dirname(DST), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=DST, export_format='GLB', export_yup=True,
                          export_animations=False, export_extras=False,
                          export_cameras=False, export_lights=False)
print('REWORK_OLM_DONE', DST, os.path.getsize(DST))
