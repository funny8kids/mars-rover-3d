# WP-M4 production_tent: the shipped GLB was authored with a mixed Y-up/Z-up frame
# (arches centred on z=0 half-buried, roof panels and walls stacked in depth), so the whole
# 50x35x18 m tent exported as a 57.7 m tall pile.  This script rebuilds every one of the 40
# nodes as a real production tent in the canonical Y-up (Blender Z-up) frame:
#   ground pad, 10 transverse arch ribs (legs + elliptical vault), 9 ridge purlins,
#   4 fabric cover panels with lap seams and sag between ribs, 2 pleated side walls,
#   2 gable walls (the -x gable carries the 15 x 15.3 m assembly door opening + portal frame +
#   roller housing), ridge cap beam and 10 guy cables with anchor blocks and turnbuckles.
# Node names, hierarchy and the 4 material names are preserved exactly.
# usage: blender --background --python fix_production_tent.py -- <in.glb> <out.glb>
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector
import glbtool as G

argv = sys.argv[sys.argv.index("--") + 1:]
G.reset_import(argv[0])

L, D, H = 50.0, 35.0, 18.0
HX, HY = L / 2.0, D / 2.0            # 25, 17.5
ZSP = 7.0                            # arch springing height
B = H - ZSP                          # 11 m vault rise
PAD_T = 0.50
Z0 = 0.45                            # walls/arches bite 5 cm into the pad

def arc_z(y):
    q = 1.0 - (y / HY) ** 2
    return ZSP + B * math.sqrt(max(q, 0.0))

def arc_n(y):
    z = arc_z(y)
    ny = y / (HY * HY)
    nz = (z - ZSP) / (B * B)
    l = math.hypot(ny, nz)
    return (ny / l, nz / l)

def bevel_box(center, size, bevel, segs=2):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]; v.co.y *= size[1]; v.co.z *= size[2]
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=bevel, segments=segs,
                        profile=0.5, affect='EDGES', clamp_overlap=True)
    bm.verts.ensure_lookup_table()
    idx = {v: i for i, v in enumerate(bm.verts)}
    verts = [(v.co.x + center[0], v.co.y + center[1], v.co.z + center[2]) for v in bm.verts]
    faces = [[idx[v] for v in f.verts] for f in bm.faces]
    bm.free()
    return G._orient(verts, faces)

def set_node(name, parts, mat, smooth=None):
    """parts: list of (verts, faces) merged into one mesh; node transform reset to identity."""
    o = G.obj(name)
    verts = []; faces = []
    for vs, fs in parts:
        off = len(verts)
        verts.extend(vs)
        faces.extend([tuple(i + off for i in f) for f in fs])
    o.matrix_world.identity()
    o.location = (0, 0, 0); o.rotation_euler = (0, 0, 0); o.scale = (1, 1, 1)
    G.replace_mesh_local(o, verts, faces, mat, smooth_angle=smooth)

# ------------------------------------------------------------------ ground pad
vs, fs = bevel_box((0, 0, PAD_T / 2), (L + 6, D + 6, PAD_T), 0.10, 2)
set_node("ground", [(vs, fs)], "tent_ground")

# ------------------------------------------------------------------ arch ribs
ARC_N = 16
for i in range(10):
    x = -22.5 + i * 5.0
    pts = [(x, -HY, Z0 - 0.02)]
    for k in range(ARC_N + 1):
        t = math.pi * (1.0 - k / ARC_N)
        pts.append((x, HY * math.cos(t), ZSP + B * math.sin(t)))
    pts.append((x, HY, Z0 - 0.02))
    vs, fs = G.tube(pts, 0.34, nseg=10)
    set_node("arch_%d" % i, [(vs, fs)], "tent_frame", smooth=48)

# ------------------------------------------------------------------ crown purlins
for i in range(9):
    x0 = -22.5 + i * 5.0 + 0.02; x1 = x0 + 4.96
    vs, fs = G.box(((x0 + x1) / 2, 0, 17.58), (4.92, 0.16, 0.16))
    set_node("cross_%d" % i, [(vs, fs)], "tent_frame")

# ------------------------------------------------------------------ cover panels
BANDS = [(-17.5, -8.60, 0.020), (-8.9, 0.15, 0.045), (-0.15, 8.60, 0.020), (8.9, 17.5, 0.045)]
NX = 40                             # 1.25 m along X -> 2 columns per 2.5 m half-bay
NY = 4
SAG = 0.10
TH = 0.10
def sag_at(x):
    frac = ((x + 22.5) % 5.0) / 5.0
    return SAG * math.sin(math.pi * frac) ** 2

for bi, (y0, y1, off) in enumerate(BANDS):
    xs = [-(HX - 0.20) + k * (2 * (HX - 0.20)) / NX for k in range(NX + 1)]
    ys = [y0 + j * (y1 - y0) / NY for j in range(NY + 1)]
    outer = []; inner = []
    for j, y in enumerate(ys):
        ny, nz = arc_n(y)
        row_o = []; row_i = []
        for x in xs:
            z = arc_z(y)
            s = sag_at(x)
            row_o.append((x, y - ny * (off + s), z - nz * (off + s)))
            row_i.append((x, y - ny * (off + TH + s), z - nz * (off + TH + s)))
        outer.append(row_o); inner.append(row_i)
    vs = []; idx_o = {}; idx_i = {}
    for j in range(NY + 1):
        for k in range(NX + 1):
            idx_o[(j, k)] = len(vs); vs.append(outer[j][k])
    for j in range(NY + 1):
        for k in range(NX + 1):
            idx_i[(j, k)] = len(vs); vs.append(inner[j][k])
    fs = []
    for j in range(NY):
        for k in range(NX):
            fs.append((idx_o[(j, k)], idx_o[(j, k+1)], idx_o[(j+1, k+1)], idx_o[(j+1, k)]))
            fs.append((idx_i[(j, k)], idx_i[(j+1, k)], idx_i[(j+1, k+1)], idx_i[(j, k+1)]))
    for k in range(NX):
        fs.append((idx_o[(0, k)], idx_i[(0, k)], idx_i[(0, k+1)], idx_o[(0, k+1)]))
        fs.append((idx_o[(NY, k+1)], idx_i[(NY, k+1)], idx_i[(NY, k)], idx_o[(NY, k)]))
    for j in range(NY):
        fs.append((idx_o[(j, 0)], idx_o[(j+1, 0)], idx_i[(j+1, 0)], idx_i[(j, 0)]))
        fs.append((idx_o[(j+1, NX)], idx_o[(j, NX)], idx_i[(j, NX)], idx_i[(j+1, NX)]))
    vs, fs = G._orient(vs, fs)
    set_node("panel_%d" % bi, [(vs, fs)], "tent_cover", smooth=40)

# ------------------------------------------------------------------ side walls (pleated)
for nm, sgn in (("end_-1", -1), ("end_1", 1)):
    NXP = 40; NZp = 3
    xs = [-(HX - 0.18) + k * (2 * (HX - 0.18)) / NXP for k in range(NXP + 1)]
    zs = [Z0 + 0.02 + j * (7.05 - Z0 - 0.02) / NZp for j in range(NZp + 1)]
    outer = []; inner = []
    for j, z in enumerate(zs):
        ro = []; ri = []
        for x in xs:
            pl = 0.030 * math.cos(2 * math.pi * (x + 25.0) / 1.25)
            y_out = sgn * (HY + pl)
            ro.append((x, y_out, z))
            ri.append((x, y_out - sgn * 0.20, z))
        outer.append(ro); inner.append(ri)
    vs = []; io = {}; ii = {}
    for j in range(NZp + 1):
        for k in range(NXP + 1):
            io[(j, k)] = len(vs); vs.append(outer[j][k])
    for j in range(NZp + 1):
        for k in range(NXP + 1):
            ii[(j, k)] = len(vs); vs.append(inner[j][k])
    fs = []
    for j in range(NZp):
        for k in range(NXP):
            a, b = io[(j, k)], io[(j, k+1)]; c, d = io[(j+1, k+1)], io[(j+1, k)]
            e, f = ii[(j, k)], ii[(j, k+1)]; g, h = ii[(j+1, k+1)], ii[(j+1, k)]
            fs.append((a, b, c, d) if sgn > 0 else (a, d, c, b))
            fs.append((e, h, g, f) if sgn > 0 else (e, f, g, h))
    for k in range(NXP):
        fs.append((io[(0, k)], io[(0, k+1)], ii[(0, k+1)], ii[(0, k)]))
        fs.append((io[(NZp, k+1)], io[(NZp, k)], ii[(NZp, k)], ii[(NZp, k+1)]))
    for j in range(NZp):
        fs.append((io[(j, 0)], ii[(j, 0)], ii[(j+1, 0)], io[(j+1, 0)]))
        fs.append((io[(j, NXP)], io[(j+1, NXP)], ii[(j+1, NXP)], ii[(j, NXP)]))
    vs, fs = G._orient(vs, fs)
    set_node(nm, [(vs, fs)], "tent_cover", smooth=50)

# ------------------------------------------------------------------ gable walls
def strip_solid(ys, lo, x0, x1):
    """Closed prism: y in [ys[0], ys[-1]], z from constant lo to arc_z(y), x in [x0, x1]."""
    vs = []; B0 = []; T0 = []; B1 = []; T1 = []
    for y in ys:
        top = arc_z(y)
        B0.append(len(vs)); vs.append((x0, y, lo))
        T0.append(len(vs)); vs.append((x0, y, top))
        B1.append(len(vs)); vs.append((x1, y, lo))
        T1.append(len(vs)); vs.append((x1, y, top))
    fs = []
    n = len(ys)
    for k in range(n - 1):
        fs.append((B0[k], B0[k+1], T0[k+1], T0[k]))
        fs.append((B1[k+1], B1[k], T1[k], T1[k+1]))
        fs.append((B1[k], B1[k+1], B0[k+1], B0[k]))
        fs.append((T0[k], T0[k+1], T1[k+1], T1[k]))
    fs.append((B0[0], T0[0], T1[0], B1[0]))
    fs.append((B0[-1], B1[-1], T1[-1], T0[-1]))
    return G._orient(vs, fs)

YS = [-17.5, -14.0, -10.5, -7.5, -3.75, 0.0, 3.75, 7.5, 10.5, 14.0, 17.5]
# wall_1 at +x: one solid
vs, fs = strip_solid(YS, 0.45, HX - 0.30, HX)
set_node("wall_1", [(vs, fs)], "tent_cover", smooth=30)
# wall_-1 at -x with the 15 x 14.75 m assembly door opening (z 0.45..15.2, y +-7.5):
# three closed solids; the head piece laps 6 mm in front of the side pieces so the seams
# read as a cladding lap and no verts coincide.
parts = []
for ys in ([-17.5, -14.0, -10.5, -7.5], [7.5, 10.5, 14.0, 17.5]):
    vs, fs = strip_solid(ys, 0.45, -HX, -HX + 0.30)
    parts.append((vs, fs))
ys_head = [-7.6, -5.0, -2.5, 0.0, 2.5, 5.0, 7.6]
vs, fs = strip_solid(ys_head, 15.2, -HX - 0.006, -HX + 0.306)
parts.append((vs, fs))
set_node("wall_-1", parts, "tent_cover", smooth=30)

# ------------------------------------------------------------------ ridge cap beam
prof = [(-0.58, 18.16), (-0.42, 18.54), (0.42, 18.54), (0.58, 18.16)]
vs = []; fs = []
for x in (-HX - 0.05, HX + 0.05):
    for (y, z) in prof:
        vs.append((x, y, z))
m = len(prof)
for i in range(m):
    j = (i + 1) % m
    fs.append((i, j, m + j, m + i))
fs.append((m - 1, m - 2, m - 3, m - 4))
fs.append((m, m + 1, m + 2, m + 3))
vs, fs = G._orient(vs, fs)
set_node("ridge", [(vs, fs)], "tent_frame")

# ------------------------------------------------------------------ door portal + roller shutter
parts = []
# jambs
for sgn in (-1, 1):
    vs, fs = bevel_box((-HX - 0.145, sgn * 7.68, (Z0 + 15.55) / 2), (0.33, 0.34, 15.55 - Z0), 0.05, 1)
    parts.append((vs, fs))
# header (ends nested inside the jambs so no verts coincide after weld)
vs, fs = bevel_box((-HX - 0.145, 0, 15.16), (0.33, 15.30, 0.34), 0.05, 1)
parts.append((vs, fs))
# knee brackets outboard of the jambs
for sgn in (-1, 1):
    vs, fs = bevel_box((-HX - 0.145, sgn * 8.06, 15.02), (0.33, 0.62, 0.26), 0.04, 1)
    parts.append((vs, fs))
# roller housing above the header
vs, fs = G.tube([(-HX - 0.42, -7.55, 16.02), (-HX - 0.42, 7.55, 16.02)], 0.50, nseg=16)
parts.append((vs, fs))
# threshold plate on the pad
vs, fs = bevel_box((-HX + 0.15, 0, 0.52), (0.60, 15.0, 0.08), 0.015, 1)
parts.append((vs, fs))
set_node("door_frame", parts, "tent_detail", smooth=46)

# ------------------------------------------------------------------ guy cables
for i in range(0, 10, 2):
    x = -22.5 + i * 5.0
    for sgn in (-1, 1):
        name = "cable_%d_%d" % (i, 1 if sgn > 0 else -1)
        y_top = HY * math.sqrt(1.0 - ((11.5 - ZSP) / B) ** 2) * sgn
        p_top = Vector((x, y_top, 11.5))
        p_bot = Vector((x, sgn * 19.30, 0.86))
        parts = []
        vs, fs = G.tube([tuple(p_bot), tuple(p_top)], 0.045, nseg=10)
        parts.append((vs, fs))
        d = (p_top - p_bot); Lc = d.length; dn = d.normalized()
        p1 = p_bot + dn * 0.95; p2 = p_bot + dn * 2.15
        vs, fs = G.tube([tuple(p1), tuple(p2)], 0.085, nseg=12)
        parts.append((vs, fs))
        # clevis plate on the rib
        c = p_top
        vs, fs = G.box((c.x, c.y, c.z), (0.26, 0.30, 0.34))
        parts.append((vs, fs))
        # anchor block on the pad
        vs, fs = bevel_box((x, sgn * 19.40, 0.64), (1.00, 0.70, 0.42), 0.05, 1)
        parts.append((vs, fs))
        # turnbuckle eye at the anchor
        vs, fs = G.tube([(x, sgn * 19.30, 0.80), (x, sgn * 19.30, 1.00)], 0.075, nseg=10)
        parts.append((vs, fs))
        set_node(name, parts, "tent_detail", smooth=48)

# make every generated shell's winding consistent & outward
for o in bpy.data.objects:
    if o.type == 'MESH':
        G.recalc_normals(o)
G.export_glb(argv[1])
print("PRODUCTION_TENT_FIXED", argv[1])
