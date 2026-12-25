# WP-M13 · gate.glb sculptural rebuild (m15).
# Input : public/assets/gate.glb (7 meshes, 252 tris: two 8-gon posts, a 4.35 m "top" bar that
#         does not reach the posts at x=±4, two floating neon strips, two 8x6 sphere bulbs).
# Output: same 8 nodes / same node transforms / same 7 mesh names / same 5 material names /
#         same world bbox (x ±4.4, y_up 0..7.6, z ±0.4375) — geometry fully rebuilt:
#         stepped octagonal plinths w/ anchor bolts, tapered fluted shafts w/ ring bands,
#         bell capitals, lantern cradles (claw arms + ring) hugging the bulb lenses,
#         full-span box girder w/ top ridge, soffit rib, gussets, stiffeners, bolt bosses,
#         recessed channel shrouds holding the front magenta / rear cyan light bars.
# Run: PYTHONHASHSEED=0 blender --background --python scripts/build_gate.py -- <in.glb> <out.glb>
import bpy, bmesh, sys, os, math
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from glbtool import (part_box, part_cyl, part_sphere, part_torus, Part, import_glb, export_glb)

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
SRC, DST = os.path.abspath(argv[0]), os.path.abspath(argv[1])

objs = import_glb(SRC)
for need in ('gate', 'post_l', 'post_r', 'top', 'neon', 'neon2', 'bulb_l', 'bulb_r'):
    assert need in objs, "missing node " + need


def rotz(a):
    return Matrix.Rotation(a, 4, 'Z')


def build_post(sgn):
    cx = sgn * 4.0
    p = Part()
    # --- octagonal plinth (base radius 0.35 = baseline silhouette) ---
    p.add(part_cyl(0.35, 0.14, (cx, 0, 0.07), r2=0.33, segs=8, bevel=0.018, bsegs=2))
    # 8 anchor bolts on the plinth shoulder
    for k in range(8):
        a = math.tau * (k + 0.5) / 8.0
        p.add(part_cyl(0.027, 0.055, (cx + 0.268 * math.cos(a), 0.268 * math.sin(a), 0.16),
                       segs=6, bevel=0.006))
    # --- lower collar frustum ---
    p.add(part_cyl(0.30, 0.29, (cx, 0, 0.275), r2=0.215, segs=16, bevel=0.016))
    # --- tapered 12-gon shaft ---
    p.add(part_cyl(0.195, 5.66, (cx, 0, 3.22), r2=0.165, segs=12, bevel=0.012))
    # --- 4 ring bands ---
    for zb in (1.05, 2.55, 4.05, 5.55):
        p.add(part_cyl(0.245, 0.11, (cx, 0, zb), segs=16, bevel=0.018, bsegs=2))
    # --- 8 vertical flutes ---
    for k in range(8):
        a = math.tau * k / 8.0
        px = cx + 0.185 * math.cos(a)
        py = 0.185 * math.sin(a)
        p.add(part_box((0.055, 0.05, 5.30), (px, py, 3.15), bevel=0.010, rot=rotz(a)))
    # --- bell capital + collar + neck ---
    p.add(part_cyl(0.20, 0.38, (cx, 0, 6.19), r2=0.32, segs=16, bevel=0.020))
    p.add(part_cyl(0.345, 0.16, (cx, 0, 6.48), segs=16, bevel=0.025, bsegs=2))
    p.add(part_cyl(0.34, 0.15, (cx, 0, 6.62), r2=0.30, segs=16, bevel=0.015))
    # --- lantern cradle: 4 claw arms from neck to the ring hugging the bulb ---
    for k in range(4):
        a = math.tau * (k * 0.25 + 0.125)
        M = Matrix.Translation((cx, 0, 0)) @ rotz(a) @ Matrix.Translation((0.3225, 0, 6.845)) @ Matrix.Rotation(0.18, 4, 'Y')
        p.add(part_box((0.05, 0.05, 0.40), (0, 0, 0), bevel=0.010, rot=M))
    # ring around the bulb equator (r=0.352 ± 0.019; bulb radius at z=7.0 is 0.3464 -> embedded)
    p.add(part_torus(0.352, 0.019, (cx, 0, 7.00), plane='XY', maj=20, mino=8))
    return p


def build_top():
    p = Part()
    # main box girder: spans into both capitals (x ±4.20), z 6.68..7.24
    p.add(part_box((8.40, 0.52, 0.56), (0, 0, 6.96), bevel=0.055, segs=3))
    # end caps embedded in the post capitals
    for sx in (-1, 1):
        p.add(part_box((0.10, 0.56, 0.60), (sx * 4.18, 0, 6.96), bevel=0.030, segs=2))
    # top ridge cap
    p.add(part_box((8.00, 0.30, 0.10), (0, 0, 7.27), bevel=0.030, segs=2))
    # soffit rib under the girder
    p.add(part_box((7.90, 0.40, 0.06), (0, 0, 6.66), bevel=0.020, segs=2))
    # 5 hanging gusset brackets
    for gx in (-3.2, -1.6, 0.0, 1.6, 3.2):
        p.add(part_box((0.12, 0.44, 0.26), (gx, 0, 6.60), bevel=0.020, segs=1))
    # vertical stiffener ribs on both faces, below the light channels
    for sx in (-1, 1):
        for ry in (-1, 1):
            for rx in (1.2, 2.4, 3.6):
                p.add(part_box((0.08, 0.05, 0.30), (rx * sx, ry * 0.265, 6.86),
                               bevel=0.012, segs=1))
    # bolt bosses along beam top either side of the ridge
    for ry in (-1, 1):
        for k in range(7):
            bx = -3.6 + k * 1.2
            p.add(part_cyl(0.032, 0.04, (bx, ry * 0.19, 7.245), segs=6, bevel=0.007))
    # recessed front channel shroud (upper) and rear channel shroud (lower)
    p.add(part_box((6.76, 0.125, 0.24), (0, -0.3125, 7.20), bevel=0.022, segs=2))
    p.add(part_box((6.76, 0.125, 0.24), (0, 0.3125, 6.82), bevel=0.022, segs=2))
    # relief panels on the beam faces between the channels
    p.add(part_box((2.40, 0.06, 0.26), (0, -0.275, 6.94), bevel=0.018, segs=1))
    p.add(part_box((1.90, 0.04, 0.16), (0, -0.305, 6.94), bevel=0.012, segs=1))
    p.add(part_box((2.40, 0.06, 0.22), (0, 0.275, 6.94), bevel=0.018, segs=1))
    p.add(part_box((1.90, 0.04, 0.13), (0, 0.305, 6.94), bevel=0.012, segs=1))
    return p


def build_lens(front):
    """neon (front, magenta) / neon2 (rear, cyan): emissive bar seated inside its shroud."""
    p = Part()
    if front:
        p.add(part_box((6.60, 0.0725, 0.09), (0, -0.40125, 7.20), bevel=0.012, segs=1))
    else:
        p.add(part_box((6.60, 0.0725, 0.09), (0, 0.40125, 6.82), bevel=0.012, segs=1))
    return p


def build_bulb(sgn):
    p = Part()
    p.add(part_sphere(0.40, (sgn * 4.0, 0, 7.20), useg=28, vseg=16))
    return p


outputs = {
    'post_l': build_post(-1),
    'post_r': build_post(1),
    'top': build_top(),
    'neon': build_lens(True),
    'neon2': build_lens(False),
    'bulb_l': build_bulb(-1),
    'bulb_r': build_bulb(1),
}
for name, part in outputs.items():
    part.bake(objs[name], sharp_deg=38.0)

os.makedirs(os.path.dirname(DST), exist_ok=True)
export_glb(DST, root_name='gate')
print("BUILT", DST, os.path.getsize(DST))
for name, o in sorted(objs.items()):
    if o.type == 'MESH':
        me = o.data
        tris = sum(len(pl.vertices) - 2 for pl in me.polygons)
        print("  NODE %-8s mesh=%-13s tris=%5d mats=%s" % (name, me.name, tris,
              [s.material.name for s in o.material_slots if s.material]))
