# WP-M7 rework: reactor_tap.glb — structural reconnect of every detached sub-assembly.
#  * bushing rods extended down into the conservator cone (through all 3 porcelain sheds)
#  * drum gets a tapered pedestal ring + 8 anchor bolts onto the flange (was hovering 20 mm)
#  * anchor keys extended radially so they clamp the flange rim (were 27 mm outside the octagon)
#  * hanger extended to the yoke + hub collar + 4 radial spokes; cage bars made vertical, deck-mounted
#    with base plates; cage_hoop rebuilt at R=0.72 to ring the bars; guard posts moved to mid-edge
#  * lower mast sockets (0.39..2.15) with base plates, collars and gussets so the raw GLB stands on
#    the flange (runtime stretch of leg_* still lands inside the 0.16 sockets; leg_* untouched)
# ALL node transforms stay byte-identical to the input (geometry is authored in world space and
# inverse-mapped into each node's local frame). Node/material names, origin and world bbox
# (x/y +-2.046, z 0..6.582) unchanged. New faces get box-projected UVs so textured materials stay clean.
import bpy, sys, os, math
from mathutils import Vector, Matrix, Euler
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import blib

argv = sys.argv[sys.argv.index('--') + 1:]
IN = os.path.abspath(argv[0])
OUTDIR = os.path.abspath(os.environ.get('RSB_OUT') or os.path.join(HERE, '..', 'out'))
OUT = os.path.join(OUTDIR, 'reactor_tap.glb')

blib.reset()
blib.import_glb(IN)
bpy.context.view_layer.update()

# 1) bushing rods: 1.75..2.21 -> 1.55..2.22 (into the conservator cone top 1.58, through all sheds)
for name in ('rod0', 'rod1', 'rod2'):
    o = blib.obj_by_name(name)
    def f(p):
        return Vector((p.x, p.y, 1.55 + (p.z - 1.75) * (0.67 / 0.46)))
    blib.xform_verts(o, range(len(o.data.vertices)), f)
print('TAP rods extended')

# 2) anchor keys: radial range [1.35,1.49] -> [1.17,1.42] so they clamp the flange rim (apothem 1.312)
for i in range(8):
    o = blib.obj_by_name('key%d' % i)
    tx, ty = o.location.x, o.location.y
    L = math.hypot(tx, ty)
    ux, uy = tx / L, ty / L
    def f(p, ux=ux, uy=uy):
        r = p.x * ux + p.y * uy
        tx_ = p.x - r * ux
        ty_ = p.y - r * uy
        rn = 1.42 - (1.49 - r) * (0.25 / 0.14)
        return Vector((rn * ux + tx_, rn * uy + ty_, p.z))
    blib.xform_verts(o, range(len(o.data.vertices)), f)
print('TAP keys extended')

# 3) drum: pedestal ring + 8 bolts bridging the 20 mm gap to the flange (flange top 0.40, drum bottom 0.42)
o = blib.obj_by_name('drum')
bm = blib.bm_begin(o)
mi = blib.mat_slot(o, 'tap_iron')
nf = blib.add_cyl_w(o, bm, 0.74, 0.66, 0.09, (0, 0, 0.435), seg=24, mat_index=mi, smooth=True)
for i in range(8):
    a = i * math.tau / 8 + math.pi / 8
    nf |= blib.add_cyl_w(o, bm, 0.024, 0.024, 0.03, (0.60 * math.cos(a), 0.60 * math.sin(a), 0.492),
                         seg=6, mat_index=mi, smooth=False)
blib.uv_fix(o, bm, nf, scale=0.55)
blib.bm_end(o, bm, autosmooth=40)
print('TAP drum pedestal')

# 4) hanger: stretch to yoke, hub collar, 4 spokes, lower mast sockets + plates + collars + gussets
o = blib.obj_by_name('hanger')
def fh(p):
    return Vector((p.x, p.y, 4.52 + (p.z - 4.55) * (1.30 / 0.90)))
blib.xform_verts(o, range(len(o.data.vertices)), fh)
bm = blib.bm_begin(o)
mi = blib.mat_slot(o, 'tap_iron')
nf = blib.add_cyl_w(o, bm, 0.17, 0.17, 0.18, (0, 0, 5.85), seg=16, mat_index=mi, smooth=True)
for ang in (0, math.pi / 2, math.pi, 3 * math.pi / 2):
    cx, cy = 0.49 * math.cos(ang), 0.49 * math.sin(ang)
    if abs(math.cos(ang)) > 0.5:
        nf |= blib.add_box_w(o, bm, (0.78, 0.065, 0.065), (cx, cy, 5.85), mat_index=mi)
    else:
        nf |= blib.add_box_w(o, bm, (0.065, 0.78, 0.065), (cx, cy, 5.85), mat_index=mi)
for sx in (-1, 1):
    for sy in (-1, 1):
        nf |= blib.add_box_w(o, bm, (0.16, 0.16, 1.76), (sx * 0.6, sy * 0.6, 1.27), mat_index=mi, bevel=0.014, bevel_seg=1)
        nf |= blib.add_box_w(o, bm, (0.26, 0.26, 0.06), (sx * 0.6, sy * 0.6, 0.41), mat_index=mi, bevel=0.010, bevel_seg=1)
        nf |= blib.add_box_w(o, bm, (0.19, 0.19, 0.07), (sx * 0.6, sy * 0.6, 2.125), mat_index=mi, bevel=0.010, bevel_seg=1)
        nf |= blib.add_box_w(o, bm, (0.026, 0.14, 0.22), (sx * 0.69, sy * 0.6, 0.505), mat_index=mi)
        nf |= blib.add_box_w(o, bm, (0.14, 0.026, 0.22), (sx * 0.6, sy * 0.69, 0.505), mat_index=mi)
blib.uv_fix(o, bm, nf, scale=0.55)
blib.bm_end(o, bm, autosmooth=40)
print('TAP hanger + lower sockets')

# 5) cage bars: vertical, deck-mounted; base plates; node rotation untouched (world geometry -> local)
import bmesh
for i in range(4):
    o = blib.obj_by_name('cage%d' % i)
    cx, cy = o.location.x, o.location.y
    bm = blib.bm_empty(o)
    nf = blib.add_box_w(o, bm, (0.055, 0.055, 1.792), (cx, cy, 5.686), mat_index=0)
    nf |= blib.add_box_w(o, bm, (0.16, 0.16, 0.06), (cx, cy, 4.84), mat_index=0, bevel=0.012, bevel_seg=1)
    blib.uv_fix(o, bm, nf, scale=0.55)
    bm.to_mesh(o.data); bm.free(); o.data.update()
    blib.rebake(o, 40)
print('TAP cage bars rebuilt')

# 6) cage hoop: torus R=0.72 (was 0.60, floating inside the bars)
o = blib.obj_by_name('cage_hoop')
bm = blib.bm_empty(o)
nf = blib.add_torus_w(o, bm, 0.72, 0.035, (0, 0, 6.42), axis='z', maj=24, mino=8, mat_index=0, smooth=True)
blib.uv_fix(o, bm, nf, scale=0.55)
bm.to_mesh(o.data); bm.free(); o.data.update()
blib.clear_custom_normals(o)
print('TAP cage hoop rebuilt')

# 7) guard posts: mid-edge, lengthened to the rail, with base flange on the deck (node transform kept)
GUARD_POS = [(0.70, 0.70), (0.70, -0.70), (-0.70, -0.70), (-0.70, 0.70)]
for k in range(4):
    o = blib.obj_by_name('guard_post%d' % k)
    px, py = GUARD_POS[k]
    bm = blib.bm_empty(o)
    nf = blib.add_cyl_w(o, bm, 0.028, 0.028, 0.46, (px, py, 5.02), seg=12, mat_index=0, smooth=True)
    nf |= blib.add_cyl_w(o, bm, 0.055, 0.055, 0.035, (px, py, 4.8275), seg=12, mat_index=0, smooth=True)
    blib.uv_fix(o, bm, nf, scale=0.55)
    bm.to_mesh(o.data); bm.free(); o.data.update()
    blib.rebake(o, 40)
print('TAP guard posts repositioned')

blib.export_glb(OUT)
print('REACTOR_TAP_DONE')
