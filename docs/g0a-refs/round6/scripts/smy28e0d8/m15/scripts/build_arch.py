# WP-M13 · arch.glb refinement (m15).
# Input : public/assets/arch.glb (296 nodes, 49,220 tris / 41,328 verts -> FAILS prop_kit budget;
#         79% of tris are 3D text curve meshes; both sign bands float 117.5 mm off the truss;
#         the roof handrail floats 14 mm off the top chord; the 15 soffit segments are yawed about
#         the wrong axis so the sagging arc reads as a saw-tooth in plan).
# Output: same 297 nodes / transforms / 296 mesh names / 8 material names / world bbox
#         (x ±3.935, y_up 0..5.225, z ±0.625):
#         - wordmark/subtitle re-tessellated (resolution_u 3 / 2, bevel res 0) : 39,072 -> 5,792 tris
#         - steel standoff brackets (chord nodes) tie both sign bands to the truss
#         - handrail stanchions widened to seat on the top chord + rail
#         - soffit segments pitched along the arc (not yawed), beveled; lens discs in bezels
#         - sign frame rails/stiles/back beveled, 12.5 mm side reveal closed; kerb tiles beveled
# Run: PYTHONHASHSEED=0 blender --background --python scripts/build_arch.py -- <in.glb> <out.glb>
import bpy, bmesh, sys, os, math
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from glbtool import (part_box, part_cyl, part_text, Part, import_glb, export_glb)

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
SRC, DST = os.path.abspath(argv[0]), os.path.abspath(argv[1])
objs = import_glb(SRC)


def rotx(a):
    return Matrix.Rotation(a, 4, 'X')


def roty(a):
    return Matrix.Rotation(a, 4, 'Y')


def rotz(a):
    return Matrix.Rotation(a, 4, 'Z')


# ---------------------------------------------------------------- 1) text meshes
# world placement: node translations in Blender = (0, sgn*|z|, z_up) for sgn=+1 -> gltf z<0 (front)
def text_world(body, size, extrude, bevel, bres, resu, sgn, y_gltf, z_up):
    # node translation gltf (0, z_up, y_gltf) -> Blender (0, -y_gltf, z_up)
    loc = Vector((0.0, -y_gltf, z_up))
    rot = rotx(math.radians(90)) if sgn < 0 else rotz(math.radians(180)) @ rotx(math.radians(90))
    p = Part()
    p.add(part_text(body, size, extrude, bevel, bres, resu, Matrix.Translation(loc) @ rot))
    return p


# inspect the original node translations so the rebuilt text sits exactly where the old one did
for nm in ('wordmark_1', 'wordmark_-1', 'subtitle_1', 'subtitle_-1'):
    t = objs[nm].matrix_world.translation
    sgn = 1 if nm.endswith('_1') else -1
    if nm.startswith('wordmark'):
        p = text_world("RED STARBASE", 0.30, 0.022, 0.003, 0, 3, sgn, t.x if False else 0.475 * (-1 if sgn > 0 else 1), 3.74)
        # node translation in Blender space (from import) should match (0, -y_gltf, 3.74)
        assert abs(t.z - 3.74) < 1e-4 and abs(abs(t.y) - 0.475) < 1e-4, (nm, t)
    else:
        p = text_world("GATE 01 · SECTOR AMAZONIS", 0.075, 0.011, 0.0, 0, 2, sgn, 0.462 * (-1 if sgn > 0 else 1), 3.50)
        assert abs(t.z - 3.50) < 1e-4 and abs(abs(t.y) - 0.462) < 1e-4, (nm, t)
    p.bake(objs[nm], sharp_deg=40.0)

# ---------------------------------------------------------------- 2) sign band -> truss brackets
# chord nodes (rover_alu): add 3 standoff brackets per chord per face (x = -1.9, 0, 1.9)
for cname, zc in (('chord_3.38', 3.38), ('chord_4.06', 4.06)):
    p = Part.from_object(objs[cname])
    for sy in (-1.0, 1.0):
        for bx in (-1.9, 0.0, 1.9):
            y0 = sy * 0.11          # inside chord (chord half depth 0.13)
            y1 = sy * 0.425         # inside signback (signback back face |y|=0.405)
            yc = 0.5 * (y0 + y1)
            p.add(part_box((0.12, abs(y1 - y0), 0.16), (bx, yc, zc), bevel=0.016, segs=2))
    p.bake(objs[cname], sharp_deg=38.0)

# ---------------------------------------------------------------- 3) handrail stanchions
# railpost_k: beveled stanchion seated on chord top (z>=4.06..4.145) and crossing the rail (y=-0.16)
for k in range(9):
    nm = 'railpost_%d' % k
    xk = -3.2 + k * 0.8
    p = Part()
    p.add(part_box((0.05, 0.09, 0.15), (xk, -0.145, 4.13), bevel=0.012, segs=1))
    # small clamp collar where the rail passes
    p.add(part_box((0.045, 0.075, 0.045), (xk, -0.16, 4.20), bevel=0.010, segs=1))
    p.bake(objs[nm], sharp_deg=38.0)

# ---------------------------------------------------------------- 4) soffit arc + downlights + boots
for k in range(15):
    nm = 'soffit_%d' % k
    t = k / 14.0
    x = -2.86 + t * 5.72
    z = 3.30 - math.sin(t * math.pi) * 0.20
    s = -0.20 * math.pi / 5.72 * math.cos(t * math.pi)
    theta = -math.atan(s)
    # depth bows out toward mid-span (0.46 -> 0.49) so adjacent segments' cheeks are never coplanar
    depth = 0.46 + 0.03 * math.sin(t * math.pi)
    p = Part()
    p.add(part_box((0.44, depth, 0.06), (x, 0.0, z), bevel=0.012, segs=1, rot=roty(theta)))
    p.bake(objs[nm], sharp_deg=38.0)

for k in (1, 5, 9, 13):
    nm = 'downlight_%d' % k
    t = k / 14.0
    x = -2.86 + t * 5.72
    z = 3.30 - math.sin(t * math.pi) * 0.20
    s = -0.20 * math.pi / 5.72 * math.cos(t * math.pi)
    theta = -math.atan(s)
    p = Part()
    # lens disc sunk into the soffit underside (soffit half thickness 0.03 + tilt drop)
    p.add(part_cyl(0.075, 0.045, (x, 0.0, z - 0.030), segs=12, bevel=0.010, bsegs=1,
                   rot=roty(theta)))
    p.bake(objs[nm], sharp_deg=38.0)

for sgn in (-1, 1):
    nm = 'soffitboot_%d' % sgn
    p = Part()
    p.add(part_box((0.30, 0.50, 0.30), (sgn * 2.98, 0.0, 3.22), bevel=0.025, segs=2))
    p.bake(objs[nm], sharp_deg=38.0)

# ---------------------------------------------------------------- 5) sign frame
for sgn in (-1, 1):
    # signback panel: widened to 4.76 and heightened to 0.62 so it seats into the frame all round
    nm = 'signback_%d' % sgn
    p = Part()
    p.add(part_box((4.76, 0.05, 0.62), (0.0, sgn * 0.43, 3.72), bevel=0.014, segs=2))
    p.bake(objs[nm], sharp_deg=38.0)
    for nm, size, ctr in (
            ('signrail_t_%d' % sgn, (4.86, 0.075, 0.055), (0.0, sgn * 0.445, 4.045)),
            ('signrail_b_%d' % sgn, (4.86, 0.075, 0.055), (0.0, sgn * 0.445, 3.395)),
            ('signst_l_%d' % sgn, (0.055, 0.070, 0.70), (-2.40, sgn * 0.450, 3.72)),
            ('signst_r_%d' % sgn, (0.055, 0.070, 0.70), (2.40, sgn * 0.450, 3.72))):
        p = Part()
        p.add(part_box(size, ctr, bevel=0.012, segs=1))
        p.bake(objs[nm], sharp_deg=38.0)

# ---------------------------------------------------------------- 6) kerb tiles beveled
for sgn in (-1, 1):
    for i in range(7):
        x = sgn * 3.1 - 0.66 + i * 0.22
        for tag, ctr, size in (
                ('kerb_f_%d_%d' % (sgn, i), (x, -0.60, 0.13), (0.21, 0.05, 0.075)),
                ('kerb_b_%d_%d' % (sgn, i), (x, 0.60, 0.13), (0.21, 0.05, 0.075))):
            p = Part()
            p.add(part_box(size, ctr, bevel=0.010, segs=1))
            p.bake(objs[tag], sharp_deg=38.0)
    for i in range(4):
        y = -0.44 + i * 0.29
        for tag, sx in (('kerb_l_%d_%d' % (sgn, i), sgn * (3.1 + 0.81)),
                        ('kerb_r_%d_%d' % (sgn, i), sgn * (3.1 - 0.81))):
            p = Part()
            p.add(part_box((0.05, 0.28, 0.075), (sx, y, 0.13), bevel=0.010, segs=1))
            p.bake(objs[tag], sharp_deg=38.0)

# ---------------------------------------------------------------- 7) foot-cap anchor bolts
for sgn in (-1, 1):
    nm = 'footcap_%d' % sgn
    p = Part.from_object(objs[nm])
    for sx in (-0.56, 0.56):
        for sy in (-0.38, 0.38):
            p.add(part_cyl(0.055, 0.05, (sgn * 3.1 + sx, sy, 0.245), segs=6, bevel=0.010))
    p.bake(objs[nm], sharp_deg=38.0)

os.makedirs(os.path.dirname(DST), exist_ok=True)
export_glb(DST, root_name='arch')
tot = 0
for o in bpy.data.objects:
    if o.type == 'MESH':
        t = sum(len(pl.vertices) - 2 for pl in o.data.polygons)
        tot += t
print("BUILT", DST, os.path.getsize(DST), "tris", tot)
