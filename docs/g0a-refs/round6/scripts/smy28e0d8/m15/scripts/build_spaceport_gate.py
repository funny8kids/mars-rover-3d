# WP-M13 · spaceport_gate.glb structural fixes + polish (m15).
# Input : public/assets/spaceport_gate.glb (191 nodes, 15,660 tris, 8 materials, 512px textures)
# Defects fixed (all measured, see audits/):
#  P0 antenna floats 60 mm above deck_plate (base z=13.08 vs deck top 13.02)
#  P0 18 ladder rungs float 0.6..12.8 cm off the service mast; 6 cage hoops are stuck in the
#     pylon corner, no ladder stringers exist
#  P0 light channel is buried in courses 0-1, 4 cm proud at course 2 and 10 cm clear of course 3
#     (pylon inner face tapers 6.65->6.98 while the channel stays at 6.72..6.88)
#  P0/P1 top cable clamp floats 25 mm off course 3; feeder cable is buried inside the mast
#  P1 sign bolts (x=±6.2, |z| out to 1.57) pierce the runtime lettering plane (x±6.3, |z|=1.34)
#  P1 chevron bevelled AABB causes three.js Box3 mismatch 11.6 mm (baseline three_load FAIL)
# Same 192 nodes / transforms / 191 mesh names / 8 material names / world bbox
# (x ±10.6, y_up 0..16.48, z -1.82..2.004332).
# Run: PYTHONHASHSEED=0 blender --background --python scripts/build_spaceport_gate.py -- <in.glb> <out.glb>
import bpy, bmesh, sys, os, math
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from glbtool import (part_box, part_cyl, part_torus, part_tube, Part, import_glb, export_glb)

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
SRC, DST = os.path.abspath(argv[0]), os.path.abspath(argv[1])
objs = import_glb(SRC)

TILE = {'gate_metal': 1.10, 'gate_dark': 0.70, 'gate_cast': 1.55, 'gate_hazard': 1.0,
        'gate_panel': 1.0, 'light_gate_channel': 1.0, 'light_gate_flood': 1.0, 'gate_rubber': 1.0}


def bake(o, part):
    mat = o.material_slots[0].material.name
    part.bake(o, sharp_deg=38.0, uv_tile=TILE.get(mat, 1.0))

# pylon inner/outer faces + course z ranges (gltf x, gltf y up); y(depth) in Blender = -gltf z
INNER = [6.65, 6.76, 6.87, 6.98]
OUTER = [9.55, 9.44, 9.33, 9.22]
COURSE = [(0.85, 3.06), (3.2, 5.41), (5.55, 7.76), (7.9, 10.11)]

# ---------------------------------------------------------------- antenna
p = Part()
p.add(part_box((0.42, 0.42, 0.06), (9.6, 0.0, 13.00), bevel=0.012, segs=2))
for sx in (-0.15, 0.15):
    for sy in (-0.15, 0.15):
        p.add(part_cyl(0.024, 0.04, (9.6 + sx, sy, 13.045), segs=6, bevel=0.005))
p.add(part_cyl(0.13, 0.24, (9.6, 0.0, 13.12), r2=0.085, segs=16, bevel=0.015))
p.add(part_cyl(0.085, 3.20, (9.6, 0.0, 14.82), r2=0.055, segs=12, bevel=0.010))
for zr in (14.30, 15.25, 16.10):
    p.add(part_cyl(0.098, 0.06, (9.6, 0.0, zr), segs=16, bevel=0.012))
p.add(part_cyl(0.075, 0.10, (9.6, 0.0, 16.43), segs=16, bevel=0.012))   # top face exactly 16.48
bake(objs['antenna'], p)

# ---------------------------------------------------------------- mast nodes: + ladder stringers & standoffs
for sgn in (-1, 1):
    nm = 'mast%+d' % sgn if ('mast%+d' % sgn) in objs else ('mast%d' % sgn)
    o = objs[nm]
    p = Part.from_object(o)
    cx = sgn * 9.45
    for dx in (-0.24, 0.24):
        # stringer from kerb (z 0.10, embedded in kerb ±1.82) up to 9.15
        p.add(part_box((0.045, 0.05, 9.05), (cx + dx, 1.32, 4.625), bevel=0.008, segs=1))
    for zb in (1.55, 3.30, 5.20, 7.10, 8.75):
        p.add(part_box((0.56, 0.31, 0.06), (cx, 1.195, zb), bevel=0.012, segs=1))
    bake(o, p)

# ---------------------------------------------------------------- ladder rungs
for sgn in (-1, 1):
    side = '-' if sgn < 0 else ''
    for i in range(9):
        nm = 'rung%s1_%d' % (side, i)
        z = 1.28 + 0.95 * i
        p = Part()
        p.add(part_box((0.50, 0.032, 0.035), (sgn * 9.45, 1.31, z), bevel=0.007, segs=1))
        bake(objs[nm], p)

# ---------------------------------------------------------------- cage hoops (arcs rooted in the stringers)
for sgn in (-1, 1):
    side = '-' if sgn < 0 else ''
    for i, zh in enumerate((2.18, 4.78, 7.38)):
        nm = 'hoop%s1_%d' % (side, i)
        p = Part()
        p.add(part_torus(0.25, 0.018, (sgn * 9.45, 1.32, zh), plane='XY', maj=16, mino=6,
                         u0=0.0, u1=math.pi))
        bake(objs[nm], p)

# ---------------------------------------------------------------- light channels seated per course
CH_SEG = [(0, 1.12, 2.95), (1, 3.18, 5.32), (2, 5.53, 7.67), (3, 7.88, 9.43)]
for sgn in (-1, 1):
    nm = 'channel%d' % sgn
    p = Part()
    for ci, zlo, zhi in CH_SEG:
        face = INNER[ci]
        xc = sgn * (face + 0.0075)
        p.add(part_box((0.105, 0.40, zhi - zlo), (xc, 0.0, 0.5 * (zlo + zhi)),
                       bevel=0.016, segs=2))
    bake(objs[nm], p)

# ---------------------------------------------------------------- channel clamps (wrap the bar, bolted)
for sgn in (-1, 1):
    side = '-' if sgn < 0 else ''
    for i, (ci, zb) in enumerate(((0, 1.68), (1, 3.68), (2, 5.68), (3, 7.68))):
        nm = 'chan_brk%s1_%d' % (side, i)
        face = INNER[ci]
        p = Part()
        # clamp plate from face-0.075 to face+0.13, y ±0.26, up ±0.075
        p.add(part_box((0.205, 0.52, 0.15), (sgn * (face + 0.0275), 0.0, zb), bevel=0.02, segs=2))
        for by in (-0.16, 0.16):
            p.add(part_cyl(0.030, 0.035, (sgn * (face - 0.085), by, zb), segs=6, axis='X',
                           bevel=0.006))
        bake(objs[nm], p)

# ---------------------------------------------------------------- cable clamps: saddle collar + standoff arm
CLAMPS = (('0.6', 0), ('3.1', 1), ('5.6', 2), ('8.1', 3))
for sgn in (-1, 1):
    side = '-' if sgn < 0 else ''
    for tag, ci in CLAMPS:
        nm = 'clamp%s1_%s' % (side, tag)
        zc = float(tag) + 0.78          # node local z: 0.6+0.78=1.38 ... (matches original heights)
        face = OUTER[ci]
        x0 = min(face - 0.06, sgn * 9.40 * (1 if sgn > 0 else 1))
        if sgn > 0:
            xa, xb = min(face - 0.06, 9.40), 9.47
        else:
            xa, xb = -9.47, -min(face - 0.06, 9.40)
        p = Part()
        p.add(part_cyl(0.21, 0.18, (sgn * 9.45, 0.95, zc), segs=16, bevel=0.02, bsegs=2))
        p.add(part_box((xb - xa, 0.30, 0.14), (0.5 * (xa + xb), 0.95, zc), bevel=0.02, segs=2))
        bake(objs[nm], p)

# ---------------------------------------------------------------- feeder cable rerouted outside the mast
for sgn in (-1, 1):
    nm = 'feeder%d' % sgn
    pts = []
    z0, z1 = 1.42, 9.20
    for k in range(81):
        z = z0 + (z1 - z0) * k / 80.0
        x = sgn * (9.45 + 0.028 * math.sin((z - z0) * math.tau / 1.05))
        y = 1.125 + 0.010 * math.sin((z - z0) * math.tau / 0.525 + 0.7)
        pts.append((x, y, z))
    p = Part()
    p.add(part_tube(pts, 0.048, sides=8))
    bake(objs[nm], p)

# ---------------------------------------------------------------- sign bolts moved outside the runtime lettering plane
for nm in ('sign_bolt-1_-6.2', 'sign_bolt-1_6.2', 'sign_bolt1_-6.2', 'sign_bolt1_6.2'):
    t = objs[nm].matrix_world.translation
    sx = 1.0 if t.x > 0 else -1.0
    sy = -1.0 if t.y < 0 else 1.0      # board outer face at Blender y = sy*1.30
    bx = sx * 6.48
    p = Part()
    p.add(part_cyl(0.10, 0.025, (bx, sy * 1.3025, 11.58), segs=16, axis='Y', bevel=0.006))
    p.add(part_cyl(0.072, 0.085, (bx, sy * 1.355, 11.58), segs=6, axis='Y', bevel=0.012))
    bake(objs[nm], p)

# ---------------------------------------------------------------- chevrons: small chamfer, tight local box so the
# rotated AABB (three.js Box3) matches the true vertex bbox within 2 mm while keeping the
# world z max at exactly 2.004332 (measured from the node matrix).
BEV = 0.0028
for sgn in (-1, 1):
    side = '-' if sgn < 0 else ''
    for i in range(3):
        nm = 'chevron%s1_%d' % (side, i)
        o = objs[nm]
        M = o.matrix_world
        a = abs(M[0][1]); c = abs(M[0][0])      # |x_l| and |y_l| weights into gltf z (= -Blender y)
        base = -M.translation.y                  # gltf z of node origin = 1.83
        hx = 0.245
        # actual world z max = base + a*hx + c*hy - a*BEV  ==  baseline 2.004332
        target = 2.004332
        hy = (target + a * BEV - base - a * hx) / c
        assert 0.03 < hy < 0.06, (nm, hy)
        # baseline stacks all three chevron cards on the same spot (1_0 == 1_2 bit-identical:
        # 88 duplicate faces + 132 non-manifold edges, z-fighting). Spread the two dark cards
        # to a real 0.50 m chevron stripe (pure world-X shift keeps gltf z_max = 2.004332).
        dx_w = sgn * (0.50 if i == 0 else (0.0 if i == 1 else 1.00))
        loc_off = M.to_3x3().transposed() @ Vector((dx_w, 0.0, 0.0))
        sub = part_box((2 * hx, 2 * hy, 0.62), (loc_off.x, loc_off.y, loc_off.z), bevel=BEV, segs=1)
        sub.transform(M)
        p = Part()
        p.add(sub)
        bake(o, p)

os.makedirs(os.path.dirname(DST), exist_ok=True)
export_glb(DST, root_name='spaceport_gate')
tot = 0
for o in bpy.data.objects:
    if o.type == 'MESH':
        tot += sum(len(pl.vertices) - 2 for pl in o.data.polygons)
print("BUILT", DST, os.path.getsize(DST), "tris", tot)
