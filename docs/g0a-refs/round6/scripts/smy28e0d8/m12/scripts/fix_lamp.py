# WP-M10 fix: lamp.glb geometry repair from the shipped input GLB (single joined lamp_shell mesh).
# Run: PYTHONHASHSEED=0 blender --background --python scripts/fix_lamp.py -- <in.glb> <out.glb>
import bpy, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rsbfix import *
argv = sys.argv[sys.argv.index('--') + 1:]
src, dst = os.path.abspath(argv[0]), os.path.abspath(argv[1])
clear_scene()
objs = import_glb(src)
obj = objs['lamp_shell']
density = measure_uv_density(objs.values())
comps = mesh_components(obj)
print('COMPS', len(comps))

def bb(c): return c['bbox']
def near(a, b, tol=0.006): return abs(a - b) <= tol

def sel(pred, label=''):
    r = [c for c in comps if pred(c)]
    print('SEL %-22s n=%d' % (label, len(r)))
    return r

# ── A. P0: entire pole-top assembly floats ~22.5 mm above the pole top (pole ends z=4.220;
#    top_cap bottom z=4.2425). The 27-part contact group (top_cap, beacon, gooseneck A, headA,
#    fins, knuckles) is lowered by 32 mm so the cap seats 9.5 mm into the pole and onto the
#    z=4.20 weld collar.
groups = contact_groups(obj, comps, eps=0.002)
target = None
for g in groups:
    b = group_bbox(comps, g)
    if near(b[0], -0.189) and near(b[1], 1.016) and near(b[5], 4.760):
        target = g
assert target is not None
print('TOP_GROUP comps=%d tris=%d bb=%s' % (len(target), sum(comps[i]['ntris'] for i in target),
      [round(v, 3) for v in group_bbox(comps, target)]))
for i in target:
    translate_comp(obj, comps[i], (0, 0, -0.032))

# ── B. P1: heat-sink fin stacks floated 5.0-5.5 mm above their fixture bodies (fins z 4.5475..4.6025
#    vs body top 4.5425 for headA; 3.8875..3.9425 vs 3.882 for headB). Stretch each fin's 55 mm
#    depth to 70 mm about its centre so it welds into body (bottom) and shroud (top).
fins = sel(lambda c: c['ntris'] == 12 and (bb(c)[1]-bb(c)[0]) > 0.30 and near(bb(c)[3]-bb(c)[2], 0.010, 0.002) and near(bb(c)[5]-bb(c)[4], 0.055, 0.003), 'fins')
for c in fins:
    b = bb(c)
    cz = (b[4] + b[5]) / 2
    scale_comp(obj, c, (c['center'].x, c['center'].y, cz), 1.0, 1.0, 0.070 / 0.055)

# ── C. P1: two knurled knuckle nuts floated off their trunnion ends (headA 8.2 mm, headB 4 mm).
#    Slide each so its inner face beds 6 mm into the knuckle rod end.
knuckles = sel(lambda c: c['ntris'] == 44 and near(bb(c)[3]-bb(c)[2], 0.060, 0.003) and bb(c)[4] > 4.6, 'knuckleA')
knutA = sel(lambda c: c['ntris'] == 68 and near(bb(c)[1]-bb(c)[0], 0.016, 0.002) and c['center'].x > 0, 'knurlA')
kn = knuckles[0]; ku = knutA[0]
kn_xmin = bb(kn)[0]; ku_xmax = bb(ku)[1]
translate_comp(obj, ku, (kn_xmin + 0.006 - ku_xmax, 0, 0))
print('KNURL_A shift', round(kn_xmin + 0.006 - ku_xmax, 4))
knuckleB = [c for c in comps if c['ntris'] == 44 and near(bb(c)[3]-bb(c)[2], 0.060, 0.003) and bb(c)[4] < 4.1 and bb(c)[0] < -0.8]
knutB = [c for c in comps if c['ntris'] == 68 and near(bb(c)[1]-bb(c)[0], 0.016, 0.002) and c['center'].x < -0.5]
knb = knuckleB[0]; kub = knutB[0]
kn_xmin = bb(knb)[0]; ku_xmax = bb(kub)[1]
translate_comp(obj, kub, (kn_xmin + 0.006 - ku_xmax, 0, 0))
print('KNURL_B shift', round(kn_xmin - 0.006 - ku_xmax, 4))

# ── D. P1: finial + lightning rod floated 12.6 mm above the beacon ball (and 44 mm after the
#    top assembly is seated). Keep the finial at its shipped height (top of bbox 5.010 kept)
#    and add the missing finial socket: a 48 mm steel pedestal that beds into the beacon ball
#    top (z 4.466) and swallows the finial root (z 4.510) by 15 mm.
fin_all = sel(lambda c: c['ntris'] == 28 and near(c['center'].x, -0.114, 0.005) and near(c['center'].y, 0.0, 0.004) and (bb(c)[1]-bb(c)[0]) < 0.04 and bb(c)[4] > 4.4, 'finial+rod')
assert len(fin_all) == 2

# ── E. P0: battery can hung 52 mm behind the pole with no bracket. Seat it 6 mm into the pole
#    flank (pole r at z=4.16 is 0.0687) and add two clamp bands wrapping pole + can.
for c in sel(lambda c: c['ntris'] == 212 and near(bb(c)[0], -0.188, 0.01), 'batt_can'):
    translate_comp(obj, c, (0, 0.0623, 0))
parts = []
Vs, Fs = gen_cyl(0.024, 0.075, 16, 0.006)
parts.append(dict(verts=Vs + np.array([-0.114, 0.0, 4.4875]), faces=Fs, mat='steel', smooth=True))
print('APPE N finial socket 1')
for z in (4.095, 4.235):
    V, F = gen_torus(0.074, 0.007, maj=28, mino=6)
    M = frame_from_z((-0.114, 0.0, z), (0, 0, 1), (1, 0, 0))
    parts.append(dict(verts=xf(M, V), faces=F, mat='dark_panel', smooth=True))
print('APPE N straps 2')

# ── F. P1: PV panel assembly floated 20-31 mm off the arm in mid air (frame, cells, grid,
#    strut). Seat the panel edge 19 mm into the gooseneck arm flank (+y 0.095), sink the cells
#    12 mm along the panel normal so they bond to the frame, and re-aim the strut as a real
#    horizontal mounting bar from the arm flank into the panel back.
pv_shift = 0.095
nrm = np.array([-0.2756, 0.0, 0.9613])   # panel normal (tilt -16 deg about Y)
for c in sel(lambda c: (near(bb(c)[0], 0.041, 0.006) and bb(c)[2] < -0.30) or
                       (near(bb(c)[0], 0.061, 0.006) and bb(c)[2] < -0.13 and c['ntris'] == 44), 'pv_frame+cells'):
    translate_comp(obj, c, (0, pv_shift, 0))
for c in sel(lambda c: c['ntris'] == 12 and near(bb(c)[0], 0.058, 0.004) and bb(c)[2] < -0.14, 'pv_grids'):
    translate_comp(obj, c, tuple(np.array([0.0, pv_shift, 0.0]) - nrm * 0.012))
for c in sel(lambda c: c['ntris'] == 44 and near(bb(c)[0], 0.061, 0.006) and bb(c)[2] < -0.13, 'pv_cells'):
    translate_comp(obj, c, tuple(-nrm * 0.012))
strut = sel(lambda c: c['ntris'] == 28 and near(bb(c)[0], 0.176, 0.005), 'pv_strut')[0]
sv = np.array([np.array(obj.matrix_world @ obj.data.vertices[vi].co) for vi in strut['verts']])
ctr = sv.mean(0)
u, s, vt = np.linalg.svd(sv - ctr, full_matrices=False)
old_axis = vt[0]
proj = (sv - ctr) @ old_axis
old_len = float(proj.max() - proj.min())
new_axis = np.array([0.0, 1.0, 0.0])
new_ctr = np.array([0.186, -0.100, 4.615])
R = rotation_between(old_axis, new_axis)
b = new_ctr - R @ ctr
print('STRUT old_axis', old_axis.round(3), 'len', round(old_len, 4))
xform_comp(obj, strut, R, b)

# ── G. P1: two cast drain strips floated 10 mm above the footing rim (z 0.118..0.138 vs
#    footing top 0.110; the cap only reaches y=0.25 while the strips sit at y 0.276..0.304).
#    Drop 12 mm so they bed 4 mm into the footing top face.
for c in sel(lambda c: c['ntris'] == 12 and near(bb(c)[0], -0.334, 0.004) and abs(c['center'].y) > 0.25, 'drains'):
    translate_comp(obj, c, (0, 0, -0.012))

# ── H. P1 z-fight: banner frame corners (rail x stile overlapped 0.39 m tall stile ends inside
#    the 0.05 m rails, coplanar x faces). Trim each stile to butt between the rails: z 2.91..3.25.
for c in sel(lambda c: c['ntris'] == 44 and near(bb(c)[0], -0.143, 0.004) and near(bb(c)[4], 2.885, 0.01), 'banner_stiles'):
    # 6 mm into each rail, and 2 mm narrower than the rail channel so no face is coplanar
    scale_comp(obj, c, (c['center'].x, c['center'].y, 3.08), 1.0, 1.0, 0.176 / 0.195)
    c2 = [k for k in mesh_components(obj) if near(k['center'].y, c['center'].y, 0.01) and near(k['bbox'][1]-k['bbox'][0], 0.054, 0.005)][0]
    scale_comp(obj, c2, (-0.114, c['center'].y, 3.08), 0.054 / 0.058, 1.0, 1.0)

# ── I. P1 z-fight: the 4 lens-retainer bars on each head overlapped at the corners (same
#    z extent 4.389..4.435 / 3.729..3.775, coplanar faces). Shorten the two Y-running bars of
#    each head so they butt against the inner face of the X-running bars.
for zlo, zhi in ((4.389, 4.435), (3.729, 3.775)):
    band = [c for c in comps if c['ntris'] == 12 and near(bb(c)[4], zlo, 0.003) and near(bb(c)[5], zhi, 0.003)]
    xbars = [c for c in band if (bb(c)[1] - bb(c)[0]) > 0.3]
    ybars = [c for c in band if (bb(c)[3] - bb(c)[2]) > 0.3]
    assert len(xbars) == 2 and len(ybars) == 2, (len(xbars), len(ybars))
    inner = min(min(abs(bb(c)[2]), abs(bb(c)[3])) for c in xbars)
    zc = (zlo + zhi) / 2
    for c in ybars:
        cur = max(abs(bb(c)[2]), abs(bb(c)[3]))
        scale_comp(obj, c, (c['center'].x, 0.0, zc), 1.0, (inner + 0.006) / cur, 0.040 / (zhi - zlo))
        print('RETAINER trim', zlo, round(cur, 3), '->', round(inner + 0.006, 3), 'z', round((zhi - zlo) * 0.040 / (zhi - zlo), 4))

# ── J. P1 z-fight: the four controller-box louvre slats were stacked along Y (spacing 42 mm)
#    while each slat is 160 mm long in Y, so all four overlapped each other and protruded 20 mm
#    past the box back. Re-space them vertically on the +X face (y=0, z=2.285 + 0.040 k) so
#    they read as four louvre slats 16 mm proud, below the status screen (z 2.4325+).
louvers = sel(lambda c: c['ntris'] == 12 and near(c['center'].x, -0.010, 0.008) and 2.28 < c['center'].z < 2.32 and -0.07 <= c['center'].y <= 0.07, 'louvers')
louvers.sort(key=lambda c: c['center'].y)
assert len(louvers) == 4
for k, c in enumerate(louvers):
    dz = (2.285 + 0.040 * k) - c['center'].z
    translate_comp(obj, c, (0, 0.06, dz))
    print('LOUVER', k, 'dz', round(dz, 4))

# ── K. P1 z-fight: each double-chevron graphic is two 50 mm-thick bars crossing at +/-36 deg
#    with coplanar X faces (4 corners, 0.0025 m2 each). Thin the lower bar of each pair to
#    46 mm so the crossing bars step 2 mm instead of sharing a plane.
chev = [c for c in comps if c['ntris'] == 12 and near(bb(c)[1]-bb(c)[0], 0.050, 0.003)
        and abs(c['center'].y) > 0.4 and 2.95 < c['center'].z < 3.20 and (bb(c)[5]-bb(c)[4]) < 0.13]
print('SEL chevrons n=%d' % len(chev))
assert len(chev) == 8
for c in chev:
    upper = c['center'].z > 3.08
    a = math.radians(36 if upper else -36)
    u = np.array([0.0, math.cos(a), math.sin(a)])       # bar's own long axis (local Y rotated)
    C = np.array([c['center'].x, c['center'].y, c['center'].z])
    k = 0.118 / 0.145                                    # shorten arms: adjacent chevrons 9 mm apart
    A = np.eye(3) + (k - 1.0) * np.outer(u, u)
    xform_comp(obj, c, A, C - A @ C)
    if not upper:
        Ax = np.diag([0.046 / 0.050, 1.0, 1.0])
        Cx = np.array([-0.114, c['center'].y, c['center'].z])
        xform_comp(obj, c, Ax, Cx - Ax @ Cx)

build_mesh(obj, parts, density, keep_old=True)
export_glb(dst)
print('LAMP_FIX_DONE')
