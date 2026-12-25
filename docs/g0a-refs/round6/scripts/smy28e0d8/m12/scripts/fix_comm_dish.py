# WP-M10 fix: comm_dish.glb — full rebuild of the 208-tri block-out into a refined parabolic
# dish antenna. Input GLB supplies the node names/TRS, materials and root; all 5 meshes rebuilt.
# Run: PYTHONHASHSEED=0 blender --background --python scripts/fix_comm_dish.py -- <in.glb> <out.glb>
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rsbfix import *
argv = sys.argv[sys.argv.index('--') + 1:]
src, dst = os.path.abspath(argv[0]), os.path.abspath(argv[1])
clear_scene()
objs = import_glb(src)

# dish frame: opening direction n (the shipped bearing), rim centre C chosen so the world bbox
# matches the shipped x[-2.925,2.925], z max 6.8775, y min -1.427 exactly at rim R=2.925.
R = 2.925
N_OUT = np.array([0.0, -0.8829, 0.4695]); N_OUT /= np.linalg.norm(N_OUT)
C = None   # solved from the dish rim vertices below so the world bbox is preserved
MD = None
def T(parts, mat, smooth=True):
    return [dict(verts=xf(MD, V), faces=F, mat=mat, smooth=smooth) for V, F in parts]

# ── dish (hull_white): parabolic reflector shell with rolled rim, rear hub and 8 back ribs
D_DEPTH = 1.10; R_V = 0.34; R_HUB = 0.42
def zf(r): return -D_DEPTH * (R * R - r * r) / (R * R - R_V * R_V)
prof = [(0.0, -1.30), (R_HUB, -1.30), (R_HUB, zf(R_HUB) - 0.055)]
NB = 12
for i in range(NB + 1):
    r = R_HUB + (R - R_HUB) * i / NB
    prof.append((r, zf(r) - 0.055))
prof += [(R, -0.036), (R - 0.010, 0.012), (R - 0.032, 0.016)]
NF = 14
for i in range(NF + 1):
    r = (R - 0.030) + (0.36 - (R - 0.030)) * i / NF
    prof.append((r, zf(r)))
prof.append((0.0, zf(0.36)))
Vd, Fd = gen_lathe(prof, segs=48, closed=True)
dish_parts = [(Vd, Fd)]
# back ribs following the parabola (8 radial fins, 70 mm deep, 80 mm wide)
rr = [R_HUB + 0.06 + (R - 0.14 - R_HUB - 0.06) * i / 8 for i in range(9)]
rib_loop = [(r, zf(r) - 0.055 + 0.006) for r in rr] + [(r, zf(r) - 0.055 - 0.070) for r in reversed(rr)]
for k in range(8):
    Vr, Fr = gen_prism_rz(rib_loop, k * math.pi / 4 + math.pi / 8, 0.080)
    dish_parts.append((Vr, Fr))
# solve C from the dish's own local extremes: world x = lx, y = Cy + 0.4695 ly - 0.8829 lz,
# z = Cz + 0.8829 ly + 0.4695 lz  (MD columns X=(1,0,0), Y=(0,0.4695,0.8829), Z=(0,-0.8829,0.4695))
allV = np.vstack([V for V, F in dish_parts])
ly = allV[:, 1]; lz = allV[:, 2]
Cy = -1.427 - float(np.min(0.4695 * ly - 0.8829 * lz))
Cz = 6.8775 - float(np.max(0.8829 * ly + 0.4695 * lz))
C = np.array([0.0, Cy, Cz])
MD = frame_from_z(C, N_OUT, (1, 0, 0))
print('DISH_C', C.round(4))
build_mesh(objs['dish'], T(dish_parts, 'hull_white'), {}, keep_old=False)
print('BUILD dish tris', sum(sum(len(f) - 2 for f in F) for V, F in dish_parts))

# ── feed (dark_panel): conical feed horn at the focus (z_local = -1.10 + f, f = 1.918) on a
#    four-strut quadrapod anchored to blocks welded onto the rim.
F_LEN = (R * R - R_V * R_V) / (4.0 * D_DEPTH)       # focal length 1.918
Z_FOC = -D_DEPTH + F_LEN                            # +0.818 in dish frame
horn_prof = [(0.0, 1.20), (0.11, 1.20), (0.11, 0.86), (0.158, 0.86), (0.158, 0.79), (0.140, 0.78),
             (0.128, 0.795), (0.104, 0.86), (0.104, 1.10), (0.0, 1.10)]
# shift horn so its mouth plane (local 0.78) sits at the focus plane: dz = Z_FOC - 0.78 - 0.12
HZ = Z_FOC - 0.90
horn_prof = [(r, z + HZ) for (r, z) in horn_prof]
Vh, Fh = gen_lathe(horn_prof, segs=36, closed=True)
feed_parts = [(Vh, Fh)]
R_ANCH = 2.60
za = zf(R_ANCH) - 0.085
for k in range(4):
    phi = k * math.pi / 2 + math.pi / 4
    # anchor block seated into the rim face
    blk = [(R_ANCH - 0.08, za - 0.045), (R_ANCH + 0.10, za - 0.045), (R_ANCH + 0.10, za + 0.075),
           (R_ANCH - 0.08, za + 0.075)]
    Vb, Fb = gen_prism_rz(blk, phi, 0.13)
    feed_parts.append((Vb, Fb))
    p0 = np.array([(R_ANCH + 0.01) * math.cos(phi), (R_ANCH + 0.01) * math.sin(phi), za + 0.075])
    p1 = np.array([0.095 * math.cos(phi), 0.095 * math.sin(phi), HZ + 1.05])
    Vr, Fr = gen_rod(p0, p1, 0.024, 12, 0.004)
    feed_parts.append((Vr, Fr))
build_mesh(objs['feed'], T(feed_parts, 'dark_panel'), {}, keep_old=False)
print('BUILD feed tris', sum(sum(len(f) - 2 for f in F) for V, F in feed_parts), 'Z_FOC', round(Z_FOC, 3), 'HZ', round(HZ, 3))

# ── feed_tip (light_amber): emissive receive lens recessed inside the horn mouth + bezel ring
lens_p = [(0.0, HZ + 0.840), (0.108, HZ + 0.840), (0.108, HZ + 0.885), (0.0, HZ + 0.885)]
Vl, Fl = gen_lathe(lens_p, segs=36, closed=True)
torusV, torusF = gen_torus(0.142, 0.010, maj=36, mino=8)
torusV = torusV + np.array([0.0, 0.0, HZ + 0.786])
build_mesh(objs['feed_tip'], T([(Vl, Fl), (torusV, torusF)], 'light_amber'), {}, keep_old=False)
print('BUILD feed_tip tris', sum(len(f) - 2 for f in Fl) + sum(len(f) - 2 for f in torusF))

# ── foot (hull_warm): stepped cast concrete plinth (bottom -0.025 matches shipped z_min)
foot_p = [(0.0, -0.025), (1.10, -0.025), (1.10, 0.140), (0.92, 0.300), (0.70, 0.300), (0.70, 0.360), (0.0, 0.360)]
Vf, Ff = gen_lathe(foot_p, segs=40, closed=True)
foot_parts = [(Vf, Ff)]
for k in range(8):
    phi = k * math.pi / 4
    blk = [(0.56, 0.292), (0.90, 0.292), (0.90, 0.335), (0.72, 0.440), (0.56, 0.440)]
    Vb, Fb = gen_prism_rz(blk, phi, 0.075)
    foot_parts.append((Vb, Fb))
build_mesh(objs['foot'], [dict(verts=V, faces=F, mat='hull_warm', smooth=True) for V, F in foot_parts], {}, keep_old=False)
print('BUILD foot tris', sum(sum(len(f) - 2 for f in F) for V, F in foot_parts))

# ── mast (steel): bolted base flange on the footing, tapered fluted column with weld collars,
#    conduit + clamps, hatch, azimuth bearing, yoke, elevation axle and hub boom to the dish.
M = []   # world-space (V, F) parts (no frame transform)
def cylz(r, h, z, segs=28, bevel=0.0):
    V, F = gen_cyl(r, h, segs, bevel); return V + np.array([0, 0, z]), F
def torz(Rt, rt, z, maj=32, mino=8):
    V, F = gen_torus(Rt, rt, maj, mino); return V + np.array([0, 0, z]), F
def boxw(sx, sy, sz, c, bevel=0.02, segs=1, rz=0.0):
    V, F = gen_box(sx, sy, sz, bevel, segs)
    if rz: V = (rot_z(rz) @ V.T).T
    return V + np.array(c, float), F
# base flange + bolts
M.append(cylz(0.46, 0.070, 0.345, 32, 0.012))
for k in range(12):
    a = k * math.pi / 6
    V, F = gen_cyl(0.026, 0.030, 6, 0.004)
    M.append((V + np.array([0.40 * math.cos(a), 0.40 * math.sin(a), 0.389]), F))
# tapered column with a subtle profile (base 0.30 -> top 0.20), z 0.36..3.30
col_p = [(0.0, 0.348), (0.300, 0.348), (0.300, 0.42), (0.200, 3.26), (0.200, 3.345), (0.0, 3.345)]
V, F = gen_lathe(col_p, segs=32, closed=True); M.append((V, F))
for z in (0.70, 1.50, 2.30, 3.10):
    rc = 0.30 - 0.10 * (z - 0.36) / 2.94
    M.append(cylz(rc + 0.022, 0.050, z, 32, 0.008))
# conduit on the -Y flank following the taper, with clamp bands and a junction box
cpts = [(0.0, -0.335, 0.42), (0.0, -0.305, 1.20), (0.0, -0.265, 2.20), (0.0, -0.240, 3.05)]
M += gen_rods(cpts, 0.030, 12, 0.0)
for z in (0.90, 1.80, 2.70):
    rc = 0.30 - 0.10 * (z - 0.36) / 2.94
    M.append(torz(rc + 0.002, 0.012, z, 28, 6))
M.append(boxw(0.20, 0.10, 0.28, (0.0, -0.292, 1.25), 0.016, 1))
M.append(boxw(0.24, 0.06, 0.34, (0.255, 0.0, 1.70), 0.014, 1))
# mast head: top flange, azimuth bearing with bolts, yoke base + cheeks + elevation axle
M.append(cylz(0.295, 0.060, 3.33, 32, 0.010))
M.append(cylz(0.360, 0.120, 3.415, 36, 0.014))
for k in range(10):
    a = k * math.pi / 5
    V, F = gen_cyl(0.024, 0.028, 6, 0.004)
    M.append((V + np.array([0.325 * math.cos(a), 0.325 * math.sin(a), 3.485]), F))
M.append(boxw(0.88, 0.52, 0.10, (0, 0.02, 3.52), 0.02, 1))
for sx in (-1, 1):
    M.append(boxw(0.090, 0.54, 0.62, (sx * 0.36, 0.02, 3.86), 0.022, 2))
    V, F = gen_cyl(0.075, 0.100, 20, 0.010)
    V = (rot_y(math.pi / 2) @ V.T).T + np.array([sx * 0.405, 0.02, 3.93])
    M.append((V, F))
V, F = gen_cyl(0.055, 0.68, 24, 0.008)
V = (rot_y(math.pi / 2) @ V.T).T + np.array([0, 0.02, 3.93]); M.append((V, F))
# elevation handwheel on +X cheek: rim ring + hub + three spokes + shaft
V, F = gen_torus(0.110, 0.018, 24, 8)
V = (rot_y(math.pi / 2) @ V.T).T + np.array([0.47, 0.02, 3.93]); M.append((V, F))
V, F = gen_cyl(0.036, 0.040, 18, 0.006)
V = (rot_y(math.pi / 2) @ V.T).T + np.array([0.47, 0.02, 3.93]); M.append((V, F))
for k in range(3):
    a = k * 2 * math.pi / 3 + 0.5
    p0 = np.array([0.47, 0.02, 3.93])
    p1 = np.array([0.47, 0.02 + 0.110 * math.cos(a), 3.93 + 0.110 * math.sin(a)])
    d = p1 - p0
    Msp = frame_from_z((p0 + p1) / 2, d, (1.0, math.cos(a + 0.7), math.sin(a + 0.7)))
    V, F = gen_cyl(0.010, float(np.linalg.norm(d)), 10, 0.002)
    M.append((xf(Msp, V), F))
V, F = gen_cyl(0.022, 0.090, 12, 0.004)
V = (rot_y(math.pi / 2) @ V.T).T + np.array([0.455, 0.02, 3.93]); M.append((V, F))
# boom from the elevation axle to the dish hub (straight box with two collars)
HUB = C + (-1.2225) * N_OUT                 # hub cylinder mid-point in world
p0 = np.array([0.0, 0.02, 3.93]); p1 = HUB
Lboom = float(np.linalg.norm(p1 - p0))
Mb = frame_from_z((p0 + p1) / 2, p1 - p0, (1, 0, 0))
V, F = gen_box(0.24, 0.24, Lboom, 0.030, 2); M.append((xf(Mb, V), F))
for f in (0.22, 0.72):
    pc = p0 + (p1 - p0) * f
    Mf = frame_from_z(pc, p1 - p0, (1, 0, 0))
    V, F = gen_box(0.30, 0.30, 0.06, 0.016, 1); M.append((xf(Mf, V), F))
# rear counterweight boom behind the dish hub: balances the 5.85 m reflector and keeps the
# shipped world-bbox depth (y max 2.420) that the floating legacy feed_tip used to define.
p0 = HUB + np.array([0.0, 0.058, -0.034])
p1 = np.array([0.0, 2.24, 3.60])
darm = p1 - p0
Larm = float(np.linalg.norm(darm))
darm_u = darm / Larm
Ma = frame_from_z((p0 + p1) / 2, darm, (1, 0, 0))
V, F = gen_box(0.20, 0.20, Larm, 0.028, 2); M.append((xf(Ma, V), F))
pc = np.array([0.0, 2.20, 3.612])
Mc = frame_from_z(pc, darm, (1, 0, 0))
V, F = gen_box(0.48, 0.26, 0.40, 0.030, 2)
Vw = xf(Mc, V)
ymax = float(Vw[:, 1].max())
shift = (2.420 - ymax) / float(darm_u[1])
Vw = Vw + darm_u * shift
print('REAR_CW ymax', round(float(Vw[:, 1].max()), 4), 'shift', round(shift, 4))
M.append((Vw, F))
build_mesh(objs['mast'], [dict(verts=V, faces=F, mat='steel', smooth=True) for V, F in M], {}, keep_old=False)
print('BUILD mast tris', sum(sum(len(f) - 2 for f in F) for V, F in M), 'HUB', HUB.round(3), 'boom', round(Lboom, 3))

export_glb(dst)
print('COMM_DISH_FIX_DONE')
