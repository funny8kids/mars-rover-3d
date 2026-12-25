# WP-M10 fix: telescope.glb — rebuild of the mis-oriented / buried optical assembly from the
# shipped input GLB. Keeps footing, pier, feed, yoke_arms, yoke_race untouched; rebuilds the
# 8 optical-tube objects in the intended +40 deg tube frame while keeping every node's TRS.
# Run: PYTHONHASHSEED=0 blender --background --python scripts/fix_telescope.py -- <in.glb> <out.glb>
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rsbfix import *
argv = sys.argv[sys.argv.index('--') + 1:]
src, dst = os.path.abspath(argv[0]), os.path.abspath(argv[1])
clear_scene()
objs = import_glb(src)
density = measure_uv_density(objs.values())
print('DENSITY', {k: round(v, 3) for k, v in density.items()})

TILT = math.radians(40.0)
D = np.array([0.0, math.sin(TILT), math.cos(TILT)])
PIVOT = 2.52
M = frame_from_z((0.0, 0.0, PIVOT), D, (1, 0, 0))
# tube frame: local +Z = tube axis d; local +Y = d x X = -u = (0, 0.766, -0.643) = underside;
# local -Y = top (+u). local X = world X.

def TF(parts, mat, smooth=True):
    """Transform tube-frame (V, F) list by M into world parts."""
    out = []
    for V, F in parts:
        out.append(dict(verts=xf(M, V), faces=F, mat=mat, smooth=smooth))
    return out

def cy(axis, r, h, segs=24, bevel=0.0):
    V, F = gen_cyl(r, h, segs, bevel)
    if axis == 'x':   V = xf(frame_from_z((0, 0, 0), (1, 0, 0)), V)
    elif axis == 'y': V = xf(frame_from_z((0, 0, 0), (0, 1, 0)), V)
    return V, F

def tv(V, F, pos):
    return V + np.array(pos, float), F

# ── 1. tube (bar_white): hollow optical tube + dew shield + rear mirror cell, one watertight lathe
prof = [(0.0, -0.930), (0.235, -0.930), (0.235, -0.870), (0.222, -0.855), (0.222, -0.800),
        (0.215, -0.800), (0.215, 1.100), (0.225, 1.120), (0.245, 1.260), (0.245, 1.730),
        (0.252, 1.742), (0.252, 1.760), (0.236, 1.760), (0.229, 1.742), (0.229, 1.265),
        (0.198, 1.130), (0.195, 1.100), (0.195, -0.840), (0.0, -0.840)]
Vt, Ft = gen_lathe(prof, segs=48, closed=True)
build_mesh(objs['tube'], TF([(Vt, Ft)], 'bar_white'), density, keep_old=False)
print('BUILD tube tris', len(Ft) * 2 if False else sum(len(f) - 2 for f in Ft))

# ── 2. aperture (scope_aperture): dark objective set 340 mm inside the shield mouth, stepped bezel
ap = [(0.0, 1.396), (0.2305, 1.396), (0.2305, 1.412), (0.208, 1.412), (0.190, 1.400), (0.0, 1.400)]
Va, Fa = gen_lathe(ap, segs=48, closed=True)
build_mesh(objs['aperture'], TF([(Va, Fa)], 'scope_aperture'), density, keep_old=False)
print('BUILD aperture tris', sum(len(f) - 2 for f in Fa))

# ── 3. baffles (tap_soot): three stepped annular baffles welded into the shield inner wall
parts_b = []
for t, rin in ((1.490, 0.205), (1.560, 0.196), (1.630, 0.187)):
    pr = [(rin, t - 0.006), (0.2355, t - 0.006), (0.2355, t + 0.006), (rin, t + 0.006)]
    V, F = gen_lathe(pr, segs=48, closed=True)
    parts_b.append((V, F))
build_mesh(objs['baffles'], TF(parts_b, 'tap_soot'), density, keep_old=False)
print('BUILD baffles tris', sum(sum(len(f) - 2 for f in F) for V, F in parts_b))

# ── 4. tube_rings (tap_iron): two tube rings + clamped dovetail bar + hex clamp bolts
parts_r = []
for t in (0.62, -0.22):
    V, F = gen_torus(0.235, 0.028, maj=40, mino=12)
    parts_r.append(tv(V, F, (0, 0, t)))
Vd, Fd = gen_box(0.26, 0.060, 1.08, bevel=0.012, segs=2)
parts_r.append(tv(Vd, Fd, (0, 0.240, 0.20)))
for t in (0.62, -0.22):
    V, F = cy('y', 0.020, 0.022, segs=6, bevel=0.003)
    parts_r.append(tv(V, F, (0, 0.273, t)))
build_mesh(objs['tube_rings'], TF(parts_r, 'tap_iron'), density, keep_old=False)
print('BUILD tube_rings tris', sum(sum(len(f) - 2 for f in F) for V, F in parts_r))

# ── 5. handle (tap_soot): carry handle proud of the tube top (was wholly buried inside the tube)
parts_h = []
for sx in (-1, 1):
    # pads sit on the curved tube shoulder at x=+/-0.16 (surface y=-sqrt(0.215^2-0.16^2)=-0.144)
    V, F = cy('y', 0.038, 0.024, segs=20, bevel=0.004)
    parts_h.append(tv(V, F, (sx * 0.16, -0.150, 0.30)))
    V, F = gen_rod((sx * 0.16, -0.140, 0.30), (sx * 0.16, -0.335, 0.30), 0.018, 14, 0.004)
    parts_h.append((V, F))
    V, F = gen_ball(0.023, 14, 8)
    parts_h.append(tv(V, F, (sx * 0.17, -0.335, 0.30)))
V, F = gen_rod((-0.17, -0.335, 0.30), (0.17, -0.335, 0.30), 0.022, 16, 0.004)
parts_h.append((V, F))
build_mesh(objs['handle'], TF(parts_h, 'tap_soot'), density, keep_old=False)
print('BUILD handle tris', sum(sum(len(f) - 2 for f in F) for V, F in parts_h))

# ── 6. finder (tap_iron): finder scope on two saddle rings + stalks above the tube
parts_f = []
V, F = gen_cyl(0.045, 0.52, 24, bevel=0.006); parts_f.append(tv(V, F, (0, -0.300, 0.72)))
for t, R, r in ((0.975, 0.046, 0.008), (0.467, 0.046, 0.007), (0.560, 0.050, 0.012), (0.880, 0.050, 0.012)):
    V, F = gen_torus(R, r, maj=24, mino=8); parts_f.append(tv(V, F, (0, -0.300, t)))
for t in (0.560, 0.880):
    V, F = gen_box(0.032, 0.055, 0.045, bevel=0.006, segs=1); parts_f.append(tv(V, F, (0, -0.238, t)))
V, F = cy('y', 0.030, 0.016, segs=14, bevel=0.004); parts_f.append(tv(V, F, (0, -0.211, 0.560)))
V, F = cy('y', 0.030, 0.016, segs=14, bevel=0.004); parts_f.append(tv(V, F, (0, -0.211, 0.880)))
build_mesh(objs['finder'], TF(parts_f, 'tap_iron'), density, keep_old=False)
print('BUILD finder tris', sum(sum(len(f) - 2 for f in F) for V, F in parts_f))

# ── 7. focuser (tap_cast): radial Newtonian focuser near the tube back, with flange, bolts,
#      drawtube, collar, eyepiece cup and two knurled focus knobs.
parts_c = []
V, F = cy('y', 0.090, 0.030, segs=28, bevel=0.006); parts_c.append(tv(V, F, (0, -0.222, -0.70)))
for k in range(6):
    a = k * math.pi / 3
    V, F = cy('y', 0.011, 0.014, segs=6, bevel=0.002)
    parts_c.append(tv(V, F, (0.072 * math.cos(a), -0.243, -0.70 + 0.072 * math.sin(a))))
V, F = cy('y', 0.050, 0.26, segs=28, bevel=0.006); parts_c.append(tv(V, F, (0, -0.330, -0.70)))
V, F = cy('y', 0.074, 0.038, segs=28, bevel=0.008); parts_c.append(tv(V, F, (0, -0.360, -0.70)))
V, F = cy('y', 0.060, 0.060, segs=28, bevel=0.008); parts_c.append(tv(V, F, (0, -0.470, -0.70)))
V, F = cy('y', 0.044, 0.012, segs=24, bevel=0.003); parts_c.append(tv(V, F, (0, -0.497, -0.70)))
for sx in (-1, 1):
    V, F = gen_rod((sx * 0.05, -0.360, -0.70), (sx * 0.115, -0.360, -0.70), 0.012, 12, 0.002)
    parts_c.append((V, F))
    V, F = cy('x', 0.034, 0.032, segs=18, bevel=0.006)
    parts_c.append(tv(V, F, (sx * 0.122, -0.360, -0.70)))
build_mesh(objs['focuser'], TF(parts_c, 'tap_cast'), density, keep_old=False)
print('BUILD focuser tris', sum(sum(len(f) - 2 for f in F) for V, F in parts_c))

# ── 8. counterweight (tap_soot): bar along -axis through a rear boss, two slung weights, end nut
parts_w = []
V, F = gen_cyl(0.042, 1.06, 22, bevel=0.006); parts_w.append(tv(V, F, (0, 0, -0.725)))
V, F = gen_cyl(0.072, 0.060, 28, bevel=0.010); parts_w.append(tv(V, F, (0, 0, -0.955)))
V, F = gen_cyl(0.135, 0.110, 32, bevel=0.012); parts_w.append(tv(V, F, (0, 0, -1.020)))
V, F = gen_cyl(0.115, 0.100, 32, bevel=0.012); parts_w.append(tv(V, F, (0, 0, -1.180)))
V, F = gen_cyl(0.052, 0.036, 6, bevel=0.004); parts_w.append(tv(V, F, (0, 0, -1.240)))
build_mesh(objs['counterweight'], TF(parts_w, 'tap_soot'), density, keep_old=False)
print('BUILD counterweight tris', sum(sum(len(f) - 2 for f in F) for V, F in parts_w))

export_glb(dst)
print('TELESCOPE_FIX_DONE')
