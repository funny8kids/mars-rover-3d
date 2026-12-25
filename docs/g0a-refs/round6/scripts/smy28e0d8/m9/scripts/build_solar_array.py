# WP-M7 rework: solar_array.glb — full rebuild of the 288-tri placeholder (12 of 15 nodes floated
# free of each other) into a bolted dual-tilt solar array that keeps the original envelope exactly:
# bbox x +-0.8625, y +-4.92, z -0.005..3.59315 (glTF x/y/z), origin, 16 node names + transforms,
# 6 material names. Geometry is authored in world space and inverse-mapped into each node's local
# frame, so every node TRS stays byte-identical to the input.
import bpy, sys, os, math
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import blib
import bmesh

argv = sys.argv[sys.argv.index('--') + 1:]
IN = os.path.abspath(argv[0])
OUTDIR = os.path.abspath(os.environ.get('RSB_OUT') or os.path.join(HERE, '..', 'out'))
OUT = os.path.join(OUTDIR, 'solar_array.glb')

blib.reset()
blib.import_glb(IN)
bpy.context.view_layer.update()

COS32 = math.cos(math.radians(32.0))
SIN32 = math.sin(math.radians(32.0))
CY = 3.73963          # panel centre y: outer LED clamp reaches y = CY + 1.37*COS32 + 0.035*SIN32 = 4.920

def frame(s):
    C = Vector((0.0, s * CY, 2.55))
    u = Vector((1.0, 0.0, 0.0))
    l = Vector((0.0, -s * COS32, SIN32))     # outer edge (b=-1.30) -> inner edge (b=+1.30)
    n = Vector((0.0, s * SIN32, COS32))      # up-outward normal
    R = Matrix(((u.x, l.x, n.x, 0.0), (u.y, l.y, n.y, 0.0), (u.z, l.z, n.z, 0.0), (0.0, 0.0, 0.0, 1.0)))
    def P(a, b, c):
        return C + u * a + l * b + n * c
    return P, R

def open_world(o, mat_name):
    """Empty bmesh carrying the node's material table; geometry is added in WORLD coordinates."""
    mi = blib.mat_slot(o, mat_name)
    return blib.bm_empty(o), mi

def commit(o, bm, normal_mode):
    """Inverse-map world-space bmesh into the node's local frame, then write the mesh.
    normal_mode: 'flat' (all faces flat, non-uniform node scale) or an auto-smooth angle."""
    inv = o.matrix_world.inverted()
    for v in bm.verts:
        v.co = inv @ v.co
    bm.to_mesh(o.data); bm.free(); o.data.update()
    if normal_mode == 'flat':
        blib.clear_custom_normals(o)
    else:
        blib.rebake(o, normal_mode)

def add_sphere(bm, r, center, segs=16, rings=10, mat_index=0, smooth=True):
    res = bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=r)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(center), verts=res['verts'])
    fs = set()
    for v in res['verts']:
        for f in v.link_faces:
            fs.add(f)
    for f in fs:
        f.material_index = mat_index; f.smooth = smooth
    return fs

# ── foot: two-tier 16-gon concrete plinth (z -0.005..0.245) ─────────────────────────────
o = blib.obj_by_name('foot')
bm, mi = open_world(o, 'hull_warm')
blib.add_cyl(bm, 0.86, 0.86, 0.17, (0, 0, 0.08), seg=16, mat_index=mi, smooth=False)
blib.add_cyl(bm, 0.78, 0.78, 0.085, (0, 0, 0.2025), seg=16, mat_index=mi, smooth=False)
commit(o, bm, 'flat')
print('SOLAR foot')

# ── pylon: flange, anchor bolts, tapered column, collars, junction box, conduit, ridge, struts ─
o = blib.obj_by_name('pylon')
bm, mi = open_world(o, 'steel')
blib.add_cyl(bm, 0.30, 0.30, 0.06, (0, 0, 0.27), seg=16, mat_index=mi, smooth=True)   # 0.24..0.30
for i in range(8):
    a = i * math.tau / 8 + math.pi / 8
    x, y = 0.245 * math.cos(a), 0.245 * math.sin(a)
    blib.add_cyl(bm, 0.018, 0.018, 0.06, (x, y, 0.31), seg=6, mat_index=mi, smooth=False)
    blib.add_cyl(bm, 0.030, 0.030, 0.024, (x, y, 0.325), seg=6, mat_index=mi, smooth=False)
for i in range(4):
    a = i * math.tau / 4 + math.pi / 4
    x, y = 0.56 * math.cos(a), 0.56 * math.sin(a)
    blib.add_cyl(bm, 0.022, 0.022, 0.06, (x, y, 0.27), seg=8, mat_index=mi, smooth=True)
    blib.add_cyl(bm, 0.034, 0.034, 0.022, (x, y, 0.29), seg=6, mat_index=mi, smooth=False)
# column (bottom 0.29 embeds into the flange top 0.30)
blib.add_cyl(bm, 0.20, 0.15, 1.96, (0, 0, 1.27), seg=16, mat_index=mi, smooth=True)   # 0.29..2.25
blib.add_cyl(bm, 0.19, 0.19, 0.07, (0, 0, 2.25), seg=16, mat_index=mi, smooth=True)   # 2.215..2.285
blib.add_cyl(bm, 0.15, 0.11, 0.78, (0, 0, 2.66), seg=16, mat_index=mi, smooth=True)   # 2.27..3.05
blib.add_cyl(bm, 0.17, 0.17, 0.10, (0, 0, 3.07), seg=16, mat_index=mi, smooth=True)   # 3.02..3.12
for i in range(4):
    a = i * math.tau / 4
    Rg = Matrix.Rotation(a, 4, 'Z')
    Cg = Vector((0.0, 0.0, 0.405)) + Rg @ Vector((0.19, 0.0, 0.0))
    blib.add_box(bm, (0.16, 0.026, 0.22), Cg, rot=Rg, mat_index=mi)
blib.add_box(bm, (0.14, 5.36, 0.15), (0, 0, 3.185), mat_index=mi)             # ridge beam y +-2.68, z 3.11..3.26
blib.add_box(bm, (0.14, 0.16, 0.26), (0.19, 0.0, 1.00), mat_index=mi)
blib.add_run(bm, (0.19, 0.0, 0.88), (0.20, 0.0, 0.32), 0.018, seg=8, mat_index=mi)
for s in (-1, 1):
    P, R = frame(s)
    for zc, (a, b) in ((1.30, (0.52, -0.45)), (1.95, (-0.52, 0.55))):
        p0 = (0.0, s * 0.10, zc)
        p1 = P(a, b, -0.055)
        blib.add_run(bm, p0, tuple(p1), 0.05, seg=10, mat_index=mi)
        blib.add_cyl(bm, 0.085, 0.085, 0.04, tuple(p1), rot=R.to_3x3(), seg=12, mat_index=mi, smooth=True)
commit(o, bm, 40)
print('SOLAR pylon')

# ── node: amber beacon on the ridge; lens top = 3.59315 (original envelope crown) ────────
o = blib.obj_by_name('node')
bm, mi = open_world(o, 'light_amber')
blib.add_cyl(bm, 0.09, 0.09, 0.05, (0, 0, 3.28), seg=16, mat_index=mi, smooth=True)    # 3.255..3.305
blib.add_cyl(bm, 0.05, 0.05, 0.13, (0, 0, 3.365), seg=12, mat_index=mi, smooth=True)   # 3.30..3.43
add_sphere(bm, 0.085, (0, 0, 3.50815), segs=16, rings=10, mat_index=mi, smooth=True)   # top 3.59315
commit(o, bm, 40)
print('SOLAR node')

# ── panels, frames, grids, edge lights ──────────────────────────────────────────────────
def build_panel(s, panel_name, grid_names, light_name):
    P, R = frame(s)
    # panel node: 6 x 10 PV cell tiles (sunk 1 mm into the backsheet, no coplanar contact)
    o = blib.obj_by_name(panel_name)
    bm, mi = open_world(o, 'solar_blue')
    for i in range(6):
        for j in range(10):
            a = (i - 2.5) * 0.280
            b = (j - 4.5) * 0.258
            blib.add_box(bm, (0.266, 0.244, 0.016), P(a, b, 0.015), rot=R, mat_index=mi,
                         smooth=False, bevel=0.003, bevel_seg=1)
    commit(o, bm, 'flat')

    # grid 0: frame rails (outer half-width 0.8625, length half 1.33) + backsheet
    o = blib.obj_by_name(grid_names[0])
    bm, mi = open_world(o, 'dark_panel')
    for sa in (-1, 1):
        blib.add_box(bm, (0.050, 2.660, 0.090), P(sa * 0.8375, 0, -0.005), rot=R, mat_index=mi,
                     smooth=False, bevel=0.008, bevel_seg=1)
    for sb in (-1, 1):
        blib.add_box(bm, (1.716, 0.054, 0.084), P(0, sb * 1.300, -0.005), rot=R, mat_index=mi,
                     smooth=False, bevel=0.008, bevel_seg=1)
    blib.add_box(bm, (1.700, 2.600, 0.012), P(0, 0, 0.002), rot=R, mat_index=mi, smooth=False)
    commit(o, bm, 'flat')

    # grid 1: vertical cell busbars in the 14 mm gaps between cell columns
    o = blib.obj_by_name(grid_names[1])
    bm, mi = open_world(o, 'dark_panel')
    for a in (-0.56, -0.28, 0.0, 0.28, 0.56):
        blib.add_box(bm, (0.010, 2.56, 0.012), P(a, 0, 0.013), rot=R, mat_index=mi, smooth=False)
    commit(o, bm, 'flat')

    # grid 2: horizontal cell busbars in the gaps between cell rows
    o = blib.obj_by_name(grid_names[2])
    bm, mi = open_world(o, 'dark_panel')
    for j in range(9):
        b = (j - 4) * 0.258
        blib.add_box(bm, (1.66, 0.010, 0.012), P(0, b, 0.011), rot=R, mat_index=mi, smooth=False)
    commit(o, bm, 'flat')

    # grid 3: back rails (touch the backsheet), cross ribs, clamps, junction box
    o = blib.obj_by_name(grid_names[3])
    bm, mi = open_world(o, 'dark_panel')
    for sa in (-1, 1):
        blib.add_box(bm, (0.055, 2.50, 0.060), P(sa * 0.52, 0, -0.032), rot=R, mat_index=mi, smooth=False)
    for b in (-0.85, 0.0, 0.85):
        blib.add_box(bm, (1.10, 0.050, 0.050), P(0, b, -0.040), rot=R, mat_index=mi, smooth=False)
    for sa in (-1, 1):
        for sb in (-1, 1):
            blib.add_box(bm, (0.14, 0.10, 0.090), P(sa * 0.52, sb * 0.95, -0.075), rot=R, mat_index=mi, smooth=False)
    blib.add_box(bm, (0.20, 0.26, 0.085), P(0.34, -0.78, -0.080), rot=R, mat_index=mi, smooth=False,
                 bevel=0.006, bevel_seg=1)
    commit(o, bm, 'flat')

    # edge_light: LED bar on the outer end rail + 2 clamp blocks (reach y = +-4.92)
    o = blib.obj_by_name(light_name)
    bm, mi = open_world(o, 'light_cyan')
    blib.add_box(bm, (1.700, 0.035, 0.050), P(0, -1.345, 0.0), rot=R, mat_index=mi, smooth=False)
    for sa in (-1, 1):
        blib.add_box(bm, (0.08, 0.050, 0.070), P(sa * 0.80, -1.345, 0.0), rot=R, mat_index=mi, smooth=False)
    commit(o, bm, 'flat')

build_panel(-1, 'panel', ['grid', 'grid.001', 'grid.002', 'grid.003'], 'edge_light')
build_panel(1, 'panel.001', ['grid.004', 'grid.005', 'grid.006', 'grid.007'], 'edge_light.001')
print('SOLAR panels')

for o in blib.meshes():
    blib.canon_polys(o)
blib.export_glb(OUT)
print('SOLAR_DONE')
