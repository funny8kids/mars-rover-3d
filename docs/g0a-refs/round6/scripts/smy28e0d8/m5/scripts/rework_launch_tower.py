"""WP-M3 rework: launch_tower.glb (Mechazilla-style catch tower) rebuilt from baseline.

P0 in baseline: legacy builder wrote Blender Z-up positions as if Y-up ->
the 8 corner beams sit 81 m off in depth (z=-81) spanning y 8..154, brace nodes
are at (0, 12..148, 0) spread along depth, platforms are vertical walls at
y=20..120, chopstick arms and beacon are at ground level, the base is a
vertical slab; 3256 duplicate faces, 2512 non-manifold edges, 400 coplanar
clusters.  Rebuilt in true glTF Y-up: 18 m square twin-column lattice tower
on a 26x8x20 base, 146 m to column tops, 6 work platforms with railings,
12 cross-braced tie levels, 2 chopstick arms (y=141 / y=126) on column
carriages with hydraulic actuators and end-effector fingers, and a top beacon
(151 m).  Node names / hierarchy / materials identical to baseline.

Run: PYTHONHASHSEED=0 blender --background --python scripts/rework_launch_tower.py -- \
         audits/before/launch_tower.glb out/launch_tower.glb
"""
import bpy, bmesh, sys, os, math
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from kit import MB, reset_object, TAU, to_b

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SRC = os.path.abspath(argv[0]) if len(argv) > 0 else os.path.join(HERE, '..', 'audits', 'before', 'launch_tower.glb')
DST = os.path.abspath(argv[1]) if len(argv) > 1 else os.path.join(HERE, '..', 'out', 'launch_tower.glb')

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
bpy.context.view_layer.update()
for o in bpy.data.objects:
    reset_object(o)

BASE_H = 8.0
COL_X = 6.75       # column centre offset from tower centre
COL_HALF = 2.25    # corner beams at +-2.25 inside each column
COL_TOP = 146.0
N_LEV = 18
LEV_Y0 = 12.0
LEV_DY = (143.0 - 12.0) / (N_LEV - 1)
N_CROSS = 12
CROSS_Y0 = 14.0
CROSS_DY = 11.5
PLATFORMS = [20, 40, 60, 80, 100, 120]
ARM_Y = {0: 141.0, 1: 126.0}
ARM_SIDE = {0: 1.0, 1: -1.0}
ARM_LEN = 35.0
LOC = {}
MY = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))  # Y-up design -> Blender mesh

# ------------------------------------------------------------------ base
def build_base():
    b = MB('base', ['tower_dark'])
    # footing plinth + chamfered main block 26 x 8 x 20
    b.box('tower_dark', (0, 0.6, 0), (27.0, 1.2, 21.0), bevel=0.10, segs=1)
    b.box('tower_dark', (0, 4.2, 0), (26.0, 7.2, 20.0), bevel=0.25, segs=2)
    # top steel cap + perimeter band
    b.box('tower_steel', (0, 8.02, 0), (26.3, 0.36, 20.3), bevel=0.08, segs=1)
    b.box('tower_accent', (0, 7.45, 0), (26.25, 0.5, 20.25), bevel=0.06, segs=1)
    # anchor bolts around the plinth
    for i in range(8):
        for sz in (-1, 1):
            x = -11.4 + i * 3.257
            b.cyl('tower_steel', (x, 1.28, sz * 9.6), 0.16, 0.24, axis=(0, 1, 0),
                  segs=6, smooth=False)
    # access stair on +z side (12 steps up to the deck)
    for k in range(12):
        y = 0.30 + k * 0.64
        z = 12.9 - k * 0.34
        b.box('tower_dark', (0, y, z), (5.4, 0.22, 0.62), bevel=0.0, segs=1)
    for sx in (-1, 1):
        b.beam('tower_steel', (sx * 2.75, 0.10, 13.15), (sx * 2.75, 7.90, 8.85), 0.16, 0.34,
               up=(0, 1, 0), bevel=0.0, segs=1)
    # two equipment cabinets on the deck
    for sx in (-1, 1):
        b.box('tower_steel', (sx * 9.6, 8.85, 6.2), (1.8, 1.3, 1.4), bevel=0.08, segs=1)
        b.box('tower_dark', (sx * 9.6, 8.85, 6.95), (1.5, 1.0, 0.12), bevel=0.03, segs=1)
    return b

# ------------------------------------------------------------------ corner beams
def build_beam(name, side):
    """Corner tube of a column.  Node local (+-2.25, 77, +-2.25); geometry spans
    local y -69..+69 (world 8..146)."""
    b = MB(name, ['tower_steel'])
    L = COL_TOP - BASE_H          # 138
    b.cyl('tower_steel', (0, 0.15, 0), 0.42, L - 0.30, axis=(0, 1, 0), segs=8, bevel=0.04, bsegs=1)
    # splice collars every ~27 m
    for k in range(5):
        y = -L / 2 + 15.0 + k * 27.0
        if y > L / 2 - 4:
            continue
        b.cyl('tower_dark', (0, y, 0), 0.50, 0.42, axis=(0, 1, 0), segs=8)
    # base plate at y = -L/2 (sits on the base cap)
    b.box('tower_steel', (0, -L / 2 + 0.14, 0), (1.25, 0.28, 1.25), bevel=0.0, segs=1)
    for sx in (-1, 1):
        for sz in (-1, 1):
            b.cyl('tower_dark', (sx * 0.42, -L / 2 + 0.34, sz * 0.42), 0.10, 0.14,
                  axis=(0, 1, 0), segs=6, smooth=False)
    # top cap plate
    b.box('tower_steel', (0, L / 2 - 0.10, 0), (1.15, 0.24, 1.15), bevel=0.0, segs=1)
    return b

# ------------------------------------------------------------------ column braces
def build_brace(name, level, which, outer_x):
    """One diagonal lattice brace + two gusset plates, on the column face at
    local x = outer_x*2.25 (which=0) or -outer_x*2.25 (which=1)."""
    b = MB(name, ['tower_dark'])
    fx = (outer_x if which == 0 else -outer_x) * COL_HALF
    sgn = (1.0 if (level % 2 == 0) else -1.0) * (1.0 if which == 0 else -1.0)
    z0, z1 = -2.12 * sgn, 2.12 * sgn
    y0, y1 = -3.25, 3.25
    b.beam('tower_dark', (fx * 0.92, y0, z0), (fx * 0.92, y1, z1), 0.24, 0.26,
           up=(1, 0, 0), bevel=0.0, segs=1)
    for (yy, zz) in ((y0, z0), (y1, z1)):
        b.box('tower_steel', (fx * 0.96, yy * 0.94, zz * 0.98), (0.14, 0.72, 0.82),
              bevel=0.0, segs=1)
    return b

# ------------------------------------------------------------------ cross bracing
def build_cross(name, idx):
    b = MB(name, ['tower_dark'])
    # deep horizontal tie beam 13.5 wide x 4.9 deep: passes through both columns
    # and intersects all four corner tubes of each (z = +-2.25)
    b.box('tower_steel', (0, 0, 0), (13.5, 0.46, 4.90), bevel=0.05, segs=1)
    # two crossing diagonal struts anchored on the corner tubes of both columns
    b.beam('tower_dark', (-6.75, -3.6, 2.25), (6.75, 3.6, -2.25), 0.24, 0.24,
           up=(0, 0, 1), bevel=0.0, segs=1)
    b.beam('tower_dark', (-6.75, 3.6, 2.25), (6.75, -3.6, -2.25), 0.24, 0.24,
           up=(0, 0, 1), bevel=0.0, segs=1)
    # gusset collars around the corner tubes (clamp the rods)
    for sx in (-1, 1):
        for sz in (-1, 1):
            b.box('tower_dark', (sx * 6.75, 0, sz * 2.25), (1.15, 1.3, 1.15),
                  bevel=0.0, segs=1)
    return b

# ------------------------------------------------------------------ platforms + rails
def build_platform(name, h):
    b = MB(name, ['tower_dark'])
    # deck 22 x 16, top at +0.18, with frame beams underneath
    b.box('tower_dark', (0, 0.0, 0), (22.0, 0.36, 16.0), bevel=0.06, segs=1)
    for sx in (-9.4, 9.4):
        b.box('tower_steel', (sx, -0.42, 0), (0.42, 0.46, 15.4), bevel=0.0, segs=1)
    for sz in (-7.2, 0.0, 7.2):
        b.box('tower_steel', (0, -0.42, sz), (21.2, 0.42, 0.40), bevel=0.0, segs=1)
    # corbels tying the deck to the columns
    for sx in (-1, 1):
        for sz in (-1, 1):
            b.box('tower_steel', (sx * 6.75, -0.35, sz * 2.25), (1.4, 1.0, 1.1),
                  bevel=0.0, segs=1)
            b.beam('tower_steel', (sx * 6.75, -2.4, sz * 2.25), (sx * 4.6, 0.0, sz * 2.25),
                   0.22, 0.24, up=(0, 0, 1), bevel=0.0, segs=1)
    # grating strips on top
    for i in range(9):
        z = -6.8 + i * 1.7
        b.box('tower_steel', (0, 0.20, z), (21.0, 0.06, 0.16), bevel=0.0, segs=1)
    # toe boards on the long edges
    for sx in (-1, 1):
        b.box('tower_accent', (sx * 10.85, 0.34, 0), (0.10, 0.34, 15.9), bevel=0.0, segs=1)
    for sz in (-1, 1):
        b.box('tower_accent', (0, 0.32, sz * 7.85), (21.7, 0.32, 0.10), bevel=0.0, segs=1)
    return b

def build_rail(name, side):
    """Guard rail on the platform edge at local x = side*11 (node on deck top)."""
    b = MB(name, ['tower_accent'])
    x = side * 0.0
    # top rail + mid rail along z
    b.cyl('tower_accent', (0, 1.15, 0), 0.055, 16.0, axis=(0, 0, 1), segs=6)
    b.cyl('tower_accent', (0, 0.62, 0), 0.045, 16.0, axis=(0, 0, 1), segs=6)
    for k in range(5):
        z = -8.0 + k * 4.0
        b.box('tower_accent', (0, 0.575, z), (0.075, 1.15, 0.075), bevel=0.0, segs=1)
        b.box('tower_steel', (0, 0.04, z), (0.22, 0.08, 0.22), bevel=0.0, segs=1)
    return b

# ------------------------------------------------------------------ arms
def build_arm_beam(i):
    """Chopstick arm + tower carriage.  Node local origin at (side*17.5, 0, 0)
    inside arm_i (arm_0 at y=141, +x; arm_1 at y=126, -x)."""
    side = ARM_SIDE[i]
    b = MB('arm_beam_%d' % i, ['tower_steel'])
    ox = side * 17.5            # node local origin (world x = side*17.5)
    def LX(xw):
        return xw * side - ox   # world |x| -> local x
    # carriage around both columns: box x [-11.4, 11.4] (local shifted by -ox)
    cx = -ox
    b.box('tower_steel', (cx, 0, 0), (22.8, 1.5, 6.2), bevel=0.14, segs=2)
    # roller housings clamped on the four corner beams
    for sx in (-1, 1):
        for sz in (-1, 1):
            b.box('tower_dark', (cx + sx * 6.75, 0, sz * 2.25), (1.5, 2.1, 1.5),
                  bevel=0.10, segs=1)
            b.cyl('tower_dark', (cx + sx * 6.75, 0.86, sz * 2.25), 0.26, 1.2,
                  axis=(0, 0, 1), segs=10, bevel=0.03, bsegs=1)
    # main chopstick beam: 3 tapered segments from x=0 to side*35 (y height, z width)
    segs = [(4.0, 8.8, 2.50, 2.10, 2.15, 1.80), (13.0, 9.4, 2.15, 1.80, 1.80, 1.50),
            (21.5, 9.4, 1.80, 1.50, 1.45, 1.30), (30.8, 9.6, 1.45, 1.30, 1.05, 0.95)]
    for (xc, ln, h0, w0, h1, w1) in segs:
        b.box('tower_steel', (LX(xc), 0, 0), (ln, (h0 + h1) / 2, (w0 + w1) / 2),
              bevel=0.10, segs=1)
    # web stiffener plates along the beam
    for k in range(6):
        x = LX(3.0 + k * 5.2)
        b.box('tower_dark', (x, 0.0, 0), (0.32, 1.95 - k * 0.12, 1.96 - k * 0.16),
              bevel=0.0, segs=1)
    # root gusset between carriage and beam
    for sz in (-1, 1):
        b.beam('tower_steel', (cx + side * 9.0, -0.5, sz * 1.8), (LX(3.2), -0.9, sz * 0.8),
               0.26, 0.9, up=(0, 0, 1), bevel=0.0, segs=1)
    # hydraulic anchor brackets on the beam top
    for dx in (10.5, 24.5):
        b.box('tower_steel', (LX(dx), 1.25 - (0.35 if dx > 20 else 0.0), 0),
              (1.0, 0.7, 1.05), bevel=0.06, segs=1)
    # end plate at the tip
    b.box('tower_steel', (LX(34.9), 0, 0), (0.32, 1.10, 1.0), bevel=0.05, segs=1)
    return b

def build_arm_finger(i, dz):
    side = ARM_SIDE[i]
    b = MB('arm_finger_%d_%s' % (i, ('1.2' if dz > 0 else '-1.2')), ['tower_dark'])
    # local origin at the finger node (side*35, 0, dz): pad block + shoe + pivot
    b.box('tower_dark', (0, 0, 0), (1.15, 1.75, 0.78), bevel=0.09, segs=1)
    b.box('tower_steel', (-side * 0.45, 0, 0), (0.42, 1.45, 0.62), bevel=0.0, segs=1)
    # grip pads facing the vehicle (inner side) and a pivot pin
    for sy in (-0.52, 0.52):
        b.box('tower_accent', (-side * 0.70, sy, 0), (0.16, 0.34, 0.54), bevel=0.0, segs=1)
    b.cyl('tower_steel', (side * 0.45, 0, 0), 0.15, 0.98, axis=(0, 0, 1), segs=8)
    # link arm back to the beam end
    b.beam('tower_steel', (side * 0.35, 0.75, 0), (side * 0.8, 0.0, 0), 0.40, 0.34,
           up=(0, 0, 1), bevel=0.0, segs=1)
    return b

def build_arm_hyd(i, dx):
    side = ARM_SIDE[i]
    b = MB('arm_hyd_%d_%s' % (i, ('10.5' if dx < 20 else '24.5')), ['tower_accent'])
    # local origin at (side*dx, 2.0, 0) in arm frame; strut slants down toward tip
    a0 = Vector((-side * 2.1, 0.55, 0.0))
    a1 = Vector((side * 0.2, -0.25, 0.0))
    a2 = Vector((side * 2.0, -1.05, 0.0))
    b.rod('tower_accent', a0, a1, 0.30, segs=8)
    b.rod('tower_steel', a1, a2, 0.15, segs=6)
    for c, r in ((a0, 0.36), (a2, 0.30)):
        b.cyl('tower_steel', c, r, 0.72, axis=(0, 0, 1), segs=8)
    for t in (0.10, 0.88):
        c = a0.lerp(a1, t)
        b.cyl('tower_steel', c, 0.34, 0.16, axis=(a1 - a0).normalized(), segs=8)
    return b

# ------------------------------------------------------------------ beacon
def build_beacon():
    b = MB('beacon', ['tower_light'])
    b.cyl('tower_steel', (0, 0.15, 0), 1.1, 0.30, axis=(0, 1, 0), segs=10, bevel=0.03, bsegs=1)
    b.cyl('tower_steel', (0, 1.5, 0), 0.30, 2.4, axis=(0, 1, 0), segs=10, bevel=0.03, bsegs=1)
    b.cyl('tower_steel', (0, 2.85, 0), 0.62, 0.22, axis=(0, 1, 0), segs=10, bevel=0.03, bsegs=1)
    b.cyl('tower_light', (0, 3.55, 0), 0.52, 1.15, axis=(0, 1, 0), segs=10, bevel=0.08, bsegs=1)
    b.cyl('tower_steel', (0, 4.24, 0), 0.66, 0.20, axis=(0, 1, 0), segs=10, bevel=0.03, bsegs=1)
    b.cyl('tower_steel', (0, 4.62, 0), 0.085, 0.62, axis=(0, 1, 0), segs=8, bevel=0.015, bsegs=1)
    for k in range(4):
        a = TAU * k / 4 + TAU / 8
        b.beam('tower_steel', (0.40 * math.cos(a), 2.95, 0.40 * math.sin(a)),
               (0.58 * math.cos(a), 4.2, 0.58 * math.sin(a)), 0.06, 0.08,
               up=(0, 1, 0), bevel=0.0, segs=1)
    return b

# ------------------------------------------------------------------ assemble
built = {}
built['base'] = build_base(); LOC['base'] = to_b(0, 0, 0)
for side_name, outer_x, col_x in (('left', -1.0, -COL_X), ('right', 1.0, COL_X)):
    empty = bpy.data.objects.get('col_%s' % side_name)
    reset_object(empty)
    empty.location = to_b(col_x, 0, 0)
    for dx in (COL_HALF, -COL_HALF):
        for dz in (COL_HALF, -COL_HALF):
            nm = 'beam_%s_%s_%s' % (side_name, ('2.25' if dx > 0 else '-2.25'),
                                    ('2.25' if dz > 0 else '-2.25'))
            built[nm] = build_beam(nm, side_name)
            LOC[nm] = to_b(dx, BASE_H + (COL_TOP - BASE_H) / 2, dz)
    for lev in range(N_LEV):
        y = LEV_Y0 + lev * LEV_DY
        for which in (0, 1):
            nm = 'brace_%s_%d_%d' % (side_name, lev, which)
            built[nm] = build_brace(nm, lev, which, outer_x)
            LOC[nm] = to_b(0, y, 0)
for idx in range(N_CROSS):
    nm = 'cross_%d' % idx
    built[nm] = build_cross(nm, idx)
    LOC[nm] = to_b(0, CROSS_Y0 + idx * CROSS_DY, 0)
for h in PLATFORMS:
    nm = 'platform_%d' % h
    built[nm] = build_platform(nm, h)
    LOC[nm] = to_b(0, h, 0)
    for side in (-1, 1):
        rn = 'rail_%d_%d' % (h, side)
        built[rn] = build_rail(rn, side)
        LOC[rn] = to_b(side * 11.0, h + 0.20, 0)
for i in (0, 1):
    empty = bpy.data.objects.get('arm_%d' % i)
    reset_object(empty)
    empty.location = to_b(0, ARM_Y[i], 0)
    side = ARM_SIDE[i]
    nm = 'arm_beam_%d' % i
    built[nm] = build_arm_beam(i); LOC[nm] = to_b(side * 17.5, 0, 0)
    for dz in (1.2, -1.2):
        fn = 'arm_finger_%d_%s' % (i, ('1.2' if dz > 0 else '-1.2'))
        built[fn] = build_arm_finger(i, dz); LOC[fn] = to_b(side * 35.0, 0, dz)
    for dx in (10.5, 24.5):
        hn = 'arm_hyd_%d_%s' % (i, ('10.5' if dx < 20 else '24.5'))
        built[hn] = build_arm_hyd(i, dx); LOC[hn] = to_b(side * dx, 2.0, 0)
built['beacon'] = build_beacon(); LOC['beacon'] = to_b(0, COL_TOP, 0)

for name, b in built.items():
    obj = bpy.data.objects.get(name)
    if obj is None:
        raise RuntimeError('missing baseline node %s' % name)
    reset_object(obj)
    obj.location = LOC[name]
    b.apply_matrix(MY)
    b.finish(obj, sharp_deg=50.0)

bpy.context.view_layer.update()
os.makedirs(os.path.dirname(DST), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=DST, export_format='GLB', export_yup=True,
                          export_animations=False, export_extras=False,
                          export_cameras=False, export_lights=False)
print('REWORK_LAUNCH_TOWER_DONE', DST, os.path.getsize(DST))
