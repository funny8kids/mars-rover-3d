# WP-M1 · rover (work rover, prop_kit budget: <=25k tris / <=30k verts / <=12 mats) repair:
#  A) budget: rebuild the heavy round parts at lower segment counts (wheel/tyre+treads, rim,
#     rimflange, hub, hubcap, brakedisc, discvcap, drum, spring, dish, thruster, torus rings,
#     knuckles, canisters, bosses, limbs, seg-2 bevel boxes) -> ~24k tris / ~23k verts.
#  B) 13 -> 12 materials: merge light_red (tail lamps, thruster rings) into light_amber.
#  C) wheels sank 30 mm below ground (tread outer radius .63 vs centre z .60) -> lift vehicle +30 mm.
#  D) bayrim_+-1 hit the bevel clamp: 16 zero-area tris each -> rebuild as clean 8 mm-bevel plates.
#  E) floating parts: headvisor 2.5 mm above sensorhead; arm_palm 12.6 mm below wrist and the 4 fingers
#     9.5 mm below the palm; 2 armbolts outside the turret top; mastring_2 3.9 mm off the mast cone;
#     hingebar vertical so knuckles 0/2 float -> bar laid along Y through all 3 knuckles;
#     crates + straps hover 7.5 mm above the tray -> seated.
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy, bmesh
from mathutils import Vector
import fixlib as F

argv = sys.argv[sys.argv.index('--') + 1:]
src, dst = argv[0], argv[1]
F.import_glb(src)
OBJ = {o.name: o for o in bpy.data.objects}
TAU = 2 * math.pi

# ---------------- mesh builders (local frame, axis Z centred) ----------------
def bevel_bm(bm, width, segs=1, min_angle=28):
    edges = []
    for e in bm.edges:
        if len(e.link_faces) < 2:
            edges.append(e)
        else:
            try:
                if e.calc_face_angle() > math.radians(min_angle):
                    edges.append(e)
            except Exception:
                pass
    if edges and width > 0:
        bmesh.ops.bevel(bm, geom=edges, offset=width, segments=segs, profile=0.72,
                        affect='EDGES', clamp_overlap=True)

def extract(bm):
    bm.verts.index_update()
    V = np.array([v.co[:] for v in bm.verts], dtype=np.float64)
    Fcs = [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free()
    return V, Fcs

def box_mesh(sx, sy, sz, bevel=0.0, bsegs=1):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts[:])
    bevel_bm(bm, bevel, bsegs); return extract(bm)

def cyl_mesh(r1, depth, verts, bevel=0.0, bsegs=1, r2=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r1,
                          radius2=r1 if r2 is None else r2, depth=depth)
    bevel_bm(bm, bevel, bsegs); return extract(bm)

def canon_mesh(V, Fcs):
    """Canonical vertex/face order (bmesh uv-sphere face order is not repeatable across runs)."""
    key = np.round(V, 7)
    order = np.lexsort((key[:, 2], key[:, 1], key[:, 0]))
    remap = np.empty(len(V), dtype=int); remap[order] = np.arange(len(V))
    V2 = V[order]
    F2 = []
    for f in Fcs:
        g = [int(remap[i]) for i in f]
        k = g.index(min(g)); g = g[k:] + g[:k]
        F2.append(tuple(g))
    F2.sort()
    return V2, F2

def sphere_mesh(r, segs):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=segs // 2 + 2, radius=r)
    V, Fcs = extract(bm)
    return canon_mesh(V, Fcs)

def torus_mesh(R, r, maj, mino):
    V = []
    for i in range(maj):
        a = i / maj * TAU
        for j in range(mino):
            b = j / mino * TAU
            V.append(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b)))
    V = np.array(V)
    Fcs = []
    for i in range(maj):
        i2 = (i + 1) % maj
        for j in range(mino):
            j2 = (j + 1) % mino
            Fcs.append((i * mino + j, i2 * mino + j, i2 * mino + j2, i * mino + j2))
    return V, Fcs

def lathe_mesh(profile, segs):
    """profile [(r, z)]: r=0 rows become single pole vertices; closed spin around Z."""
    V = []; ring_idx = []
    for r, z in profile:
        if r < 1e-6:
            V.append((0.0, 0.0, z)); ring_idx.append([len(V) - 1] * segs)
        else:
            base = len(V)
            for k in range(segs):
                a = k / segs * TAU
                V.append((r * math.cos(a), r * math.sin(a), z))
            ring_idx.append([base + k for k in range(segs)])
    Fcs = []
    for i in range(len(profile) - 1):
        A = ring_idx[i]; B = ring_idx[i + 1]
        for k in range(segs):
            k2 = (k + 1) % segs
            quad = [A[k], A[k2], B[k2], B[k]]
            uniq = []
            for q in quad:
                if q not in uniq: uniq.append(q)
            if len(uniq) >= 3:
                Fcs.append(tuple(uniq))
    return np.array(V), Fcs

def recalc_and_assign(o, V, Fcs, smooth_deg):
    mats = list(o.data.materials)
    me = bpy.data.meshes.new(o.name + "_m")
    me.from_pydata([tuple(x) for x in V], [], [tuple(f) for f in Fcs]); me.update()
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    old = o.data; o.data = me
    if old.users == 0: bpy.data.meshes.remove(old)
    F.bake_auto_smooth(o, smooth_deg)

def replace_local(o, VF, smooth_deg):
    recalc_and_assign(o, VF[0], VF[1], smooth_deg)

def replace_world(o, Vw, Fcs, smooth_deg):
    mw = np.array(o.matrix_world, dtype=np.float64); inv = np.linalg.inv(mw)
    Vl = Vw @ inv[:3, :3].T + inv[:3, 3]
    recalc_and_assign(o, Vl, Fcs, smooth_deg)

def merge_parts(parts):
    Vs = []; Fs = []; off = 0
    for V, Fc in parts:
        Vs.append(V); Fs.extend([tuple(off + k for k in f) for f in Fc]); off += len(V)
    return np.vstack(Vs), Fs

def Rx(a):
    c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def Ry(a):
    c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])

# =====================================================================
# A) wheels
# =====================================================================
WHEELS = [(-1.30, -1.22, 0.60), (1.30, -1.22, 0.60), (-1.30, 0.05, 0.60), (1.30, 0.05, 0.60),
          (-1.30, 1.30, 0.60), (1.30, 1.30, 0.60)]
RY90 = Ry(math.pi / 2)
for i, (wx, wy, wz) in enumerate(WHEELS):
    lo = 1 if wx > 0 else -1
    # ---- wheel_i: tyre + 12 tread positions (was 16) ----
    parts = []
    Vt, Ft = cyl_mesh(0.575, 0.40, 20, 0.11, 1)          # local Z axis -> world X
    parts.append((Vt @ RY90.T + np.array([wx, wy, wz]), Ft))
    for k in range(12):
        a = k / 12 * TAU; wide = (k % 2 == 0)
        offs = (-0.09, 0.09) if wide else (0.0,)
        for ox in offs:
            Vb, Fb = box_mesh(0.14 if wide else 0.30, 0.15, 0.06, 0.015, 1)
            R = Rx(-a)
            c = np.array([wx + ox, wy + 0.600 * math.sin(a), wz + 0.600 * math.cos(a)])
            parts.append((Vb @ R.T + c, Fb))
    replace_world(OBJ['wheel_%d' % i], *merge_parts(parts), 42.0)
    # ---- sitelugs_i: 8 per side (was 10) ----
    parts = []
    for s in (-1, 1):
        for k in range(6):
            a = (k + 0.5) / 6 * TAU
            Vb, Fb = box_mesh(0.05, 0.13, 0.10)
            R = Rx(-a)
            c = np.array([wx + s * 0.135, wy + 0.575 * math.sin(a), wz + 0.575 * math.cos(a)])
            parts.append((Vb @ R.T + c, Fb))
    replace_world(OBJ['sitelugs_%d' % i], *merge_parts(parts), 38.0)
    # ---- rim_i: drilled disc 16-gon + 6 holes of 8-gon, bevel 0.02 ----
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.40, depth=0.44)
    tmp = bpy.context.object
    cutters = []
    for k in range(6):
        a = k / 6 * TAU + 0.26
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.115, depth=1.0,
            location=(0.24 * math.cos(a), 0.24 * math.sin(a), 0.0))
        cutters.append(bpy.context.object)
    for c in cutters:
        md = tmp.modifiers.new("bs", 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = c; md.solver = 'EXACT'
        F.only(tmp); bpy.ops.object.modifier_apply(modifier=md.name)
        bpy.data.objects.remove(c, do_unlink=True)
    bm = bmesh.new(); bm.from_mesh(tmp.data)
    Vr, Fr = extract(bm); bpy.data.objects.remove(tmp, do_unlink=True)
    replace_local(OBJ['rim_%d' % i], (Vr, Fr), 40.0)
    # ---- round parts ----
    replace_local(OBJ['rimflange_%d' % i], torus_mesh(0.375, 0.035, 14, 4), 38.0)
    replace_local(OBJ['hub_%d' % i], cyl_mesh(0.13, 0.50, 10, 0.02, 1), 38.0)
    replace_local(OBJ['hubcap_%d' % i], sphere_mesh(0.115, 8), 38.0)
    replace_local(OBJ['brakedisc_%d' % i], cyl_mesh(0.30, 0.035, 14, 0.006, 1), 38.0)
    replace_local(OBJ['discvcap_%d' % i], cyl_mesh(0.16, 0.05, 10, 0.006, 1), 38.0)
    replace_local(OBJ['drum_%d' % i], cyl_mesh(0.20, 0.26, 12, 0.012, 1), 38.0)
print("A wheels rebuilt (6): wheel/sitelugs/rim/rimflange/hub/hubcap/brakedisc/discvcap/drum")

# =====================================================================
# springs (2): helix tube, 8 pts/turn, 6-sided wire (was 12 / 12-sided)
# =====================================================================
def helix_tube_mesh(r, h, turns, wire, center, Rmat, ppt=8, sides=6):
    n = int(round(turns * ppt))
    pts = []
    for k in range(n + 1):
        t = k / n; a = t * turns * TAU
        p = np.array([r * math.cos(a), r * math.sin(a), t * h - h / 2.0])
        pts.append(center + Rmat @ p)
    pts = np.array(pts)
    V = []; rings = []
    prev_n = None
    for k in range(len(pts)):
        if k == 0: tan = pts[1] - pts[0]
        elif k == len(pts) - 1: tan = pts[-1] - pts[-2]
        else: tan = pts[k + 1] - pts[k - 1]
        tan = tan / np.linalg.norm(tan)
        if prev_n is None:
            ref = np.array([0.0, 0.0, 1.0]) if abs(tan[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
            nrm = np.cross(tan, ref); nrm /= np.linalg.norm(nrm)
        else:
            nrm = prev_n - tan * (prev_n @ tan); nrm /= np.linalg.norm(nrm)
        prev_n = nrm
        bi = np.cross(tan, nrm)
        base = len(V)
        for j in range(sides):
            b = j / sides * TAU
            V.append(pts[k] + wire * (math.cos(b) * nrm + math.sin(b) * bi))
        rings.append(list(range(base, base + sides)))
    Fc = []
    for k in range(len(rings) - 1):
        for j in range(sides):
            j2 = (j + 1) % sides
            Fc.append((rings[k][j], rings[k][j2], rings[k + 1][j2], rings[k + 1][j]))
    Fc.append(tuple(rings[0][::-1])); Fc.append(tuple(rings[-1]))
    return np.array(V), Fc
for sgn in (-1, 1):
    x = 1.10 * sgn
    d0 = np.array([x * 0.97, -0.18, 1.30]); d1 = np.array([x * 0.99, 0.30, 0.98]); dv = d1 - d0
    q = Vector(dv).to_track_quat('Z', 'Y'); Rmat = np.array(q.to_matrix())
    V, Fc = helix_tube_mesh(0.075, float(np.linalg.norm(dv)) * 0.55, 6.5, 0.016, d0 + dv * 0.38, Rmat, ppt=8, sides=6)
    replace_world(OBJ['spring_%d' % sgn], V, Fc, 50.0)
print("A springs rebuilt (652 tris each)")

# =====================================================================
# A) lathes: dish, thrusters
# =====================================================================
dish_prof = [(0.0, 0.0), (0.11, 0.014), (0.21, 0.052), (0.30, 0.115),
             (0.30, 0.135), (0.21, 0.078), (0.11, 0.040), (0.0, 0.030)]
replace_local(OBJ['dish'], lathe_mesh(dish_prof, 28), 60.0)
bell_prof = [(0.0, 0.0), (0.05, 0.0), (0.055, 0.045), (0.085, 0.105), (0.115, 0.14),
             (0.13, 0.15), (0.118, 0.148), (0.092, 0.112), (0.06, 0.058), (0.055, 0.01), (0.0, 0.01)]
for k, sc in enumerate((1.0, 1.0, 0.72)):
    replace_local(OBJ['thruster_%d' % k], lathe_mesh(bell_prof, 12), 38.0)
    replace_local(OBJ['thring_%d' % k], cyl_mesh(0.062 * sc, 0.035, 8, 0.0, 1), 38.0)
print("A dish + 3 thruster bells + 3 throat rings rebuilt")

# =====================================================================
# A) torus rings, knuckles, canisters, bosses, rods, seg-2 boxes, limbs
# =====================================================================
for k in range(3):
    replace_local(OBJ['mastring_%d' % k], torus_mesh(0.065, 0.012, 8, 4), 38.0)
for sx in (-1, 1):
    replace_local(OBJ['towhook_%d' % sx], torus_mesh(0.07, 0.022, 8, 4), 38.0)
for k in range(3):
    replace_local(OBJ['hinge_knuckle_%d' % k], cyl_mesh(0.045, 0.12, 8, 0.008, 1), 38.0)
# hingebar: was vertical (Z) so knuckle 0 and 2 floated -> lay it along Y through all three knuckles
Vh, Fh = cyl_mesh(0.03, 1.05, 8, 0.0, 1)
replace_local(OBJ['hingebar'], (Vh @ Rx(math.pi / 2).T, Fh), 38.0)
for k in (-1, 0, 1):
    replace_local(OBJ['canister_%d' % k], cyl_mesh(0.075, 0.30, 10, 0.010, 1), 38.0)
    replace_local(OBJ['canister_cap_%d' % k], sphere_mesh(0.062, 8), 38.0)
replace_local(OBJ['canister_band'], cyl_mesh(0.078, 0.05, 10, 0.0, 1), 38.0)
for tag in ('bogiefivot', 'rockpivot'):
    for s in (-1, 1):
        replace_local(OBJ['boss_%s_%d' % (tag, s)], cyl_mesh(0.105, 0.30, 12, 0.012, 1), 38.0)
        replace_local(OBJ['boss_pin_%s_%d' % (tag, s)], cyl_mesh(0.05, 0.04, 6, 0.011, 1), 35.0)
for sgn in (-1, 1):
    x = 1.10 * sgn
    d0 = np.array([x * 0.97, -0.18, 1.30]); d1 = np.array([x * 0.99, 0.30, 0.98]); dv = d1 - d0
    replace_local(OBJ['damper_%d' % sgn], cyl_mesh(0.032, float(np.linalg.norm(dv)), 8, 0.0, 1), 38.0)
    replace_local(OBJ['damper_body_%d' % sgn], cyl_mesh(0.052, float(np.linalg.norm(dv)) * 0.45, 8, 0.010, 1), 38.0)
for nm, r, d, vt, bv in (('arm_shoulder', 0.06, 0.24, 8, 0.010), ('arm_elbow', 0.055, 0.22, 8, 0.010),
                          ('arm_wrist', 0.045, 0.16, 8, 0.008), ('mast', None, 0.78, 8, 0.008),
                          ('whipsock', 0.032, 0.12, 8, 0.008), ('lidar', 0.085, 0.17, 8, 0.008),
                          ('lidartop', 0.05, 0.03, 8, 0.0), ('cagebar', 0.05, 1.78, 8, 0.010)):
    if nm == 'mast':
        Vc, Fc = cyl_mesh(0.075, 0.78, 8, 0.008, 1, r2=0.05)
    else:
        Vc, Fc = cyl_mesh(r, d, vt, bv, 1)
    replace_local(OBJ[nm], (Vc, Fc), 38.0)
def box_world(o, dims, bevel, center, R=None, bsegs=1, smooth=38.0):
    Vb, Fb = box_mesh(dims[0], dims[1], dims[2], bevel, bsegs)
    Vw = Vb @ (np.eye(3) if R is None else R.T) + np.asarray(center)
    replace_world(o, Vw, Fb, smooth)
for s in (-1, 1):
    replace_local(OBJ['camglass_%d' % s], sphere_mesh(0.036, 8), 38.0)
    box_world(OBJ['lens_%d' % s], (0.26, 0.05, 0.15), 0.018, (s * 0.55, -1.99, 1.16))
    box_world(OBJ['bayrim_%d' % s], (0.03, 0.70, 0.34), 0.008, (s * 1.075, -0.92, 1.14))
box_world(OBJ['hull'], (2.02, 3.05, 0.50), 0.10, (0.0, -0.10, 1.15))
box_world(OBJ['nose'], (1.50, 0.34, 0.46), 0.07, (0.0, -1.72, 1.06))
box_world(OBJ['sensorhead'], (0.46, 0.26, 0.22), 0.035, (0.58, -1.04, 2.55))
# suspension limbs (8): seg-2 -> seg-1 bevel (same dims/orientation from the builder params)
for sgn in (-1, 1):
    x = 1.10 * sgn
    boss = np.array([x * 0.93, -0.42, 1.04]); bogie_p = np.array([x, 0.66, 0.92])
    front = np.array(WHEELS[0 if sgn < 0 else 1]); mid = np.array(WHEELS[2 if sgn < 0 else 3]); rear = np.array(WHEELS[4 if sgn < 0 else 5])
    for a, b, nm in ((boss, front, 'rocker_f'), (boss, bogie_p, 'rocker_r'),
                     (bogie_p, mid, 'bogie_f'), (bogie_p, rear, 'bogie_r')):
        d = b - a
        q = Vector(d).to_track_quat('X', 'Z'); Rm = np.array(q.to_matrix())
        box_world(OBJ['%s_%d' % (nm, sgn)], (float(np.linalg.norm(d)), 0.15, 0.17), 0.057, (a + b) / 2, Rm)
for k, (cx_, cy_) in enumerate([(-0.70, -1.12), (-0.70, -0.72), (0.86, 0.55), (0.86, -0.15), (0.86, -0.52)]):
    replace_local(OBJ['clampbolt_%d' % k], cyl_mesh(0.016, 0.018, 6, 0.0, 1), 35.0)
for k in range(2):
    replace_local(OBJ['buckle_%d' % k], cyl_mesh(0.022, 0.016, 6, 0.0, 1), 35.0)
print("A rings/knuckles/canisters/bosses/rods/boxes/limbs rebuilt")

# =====================================================================
# B) material merge: light_red -> light_amber (13 -> 12)
# =====================================================================
red = bpy.data.materials.get('light_red'); amber = bpy.data.materials.get('light_amber')
n_red = 0
for o in F.mesh_objs():
    for k, m in enumerate(o.data.materials):
        if m is red:
            o.data.materials[k] = amber; n_red += 1
print("B light_red slots -> light_amber:", n_red); assert n_red == 5

# =====================================================================
# E) float fixes
# =====================================================================
F.translate_obj(OBJ['headvisor'], (0.0, 0.0, -0.006))
# arm bolts: ring radius .155 sat partly outside the beveled turret top -> shrink ring to r=.112
for nm in ('armbolt',):
    o = OBJ[nm]; W = F.world_verts(o)
    W[:, 0] = -0.62 + (W[:, 0] + 0.62) * (0.112 / 0.155)
    W[:, 1] = -0.35 + (W[:, 1] + 0.35) * (0.112 / 0.155)
    F.set_world_verts(o, W)
# arm palm into wrist, fingers into palm
F.translate_obj(OBJ['arm_palm'], (0.0, 0.011, 0.011))
for nm in ('finger_1', 'finger_-1', 'finger2_1', 'finger2_-1'):
    F.translate_obj(OBJ[nm], (0.0, 0.0198, 0.0198))
# crates + straps + buckles down 10 mm onto the tray
for nm in ('crate_1', 'crate_2', 'cratestrap_0', 'cratestrap_1', 'cratestrap2_0', 'cratestrap2_1', 'buckle_0', 'buckle_1'):
    F.translate_obj(OBJ[nm], (0.0, 0.0, -0.010))
print("E floating parts seated: headvisor, armbolt ring, arm palm, 4 fingers, 2 crates + 6 straps/buckles")
# thruster bells sat 50 mm behind the mount plate -> seat them 10 mm into it (rings travel with them)
for k in range(3):
    F.translate_obj(OBJ['thruster_%d' % k], (0.0, -0.060, 0.0))
    F.translate_obj(OBJ['thring_%d' % k], (0.0, -0.060, 0.0))
# solar wing stowed 65 mm above the deck -> lay it on the deck; cradle base 5 mm -> seat
for nm in ['hingebar', 'solar_frame', 'solar_cells', 'solar_leaf2', 'solar_cells2', 'wing_latch',
           'solarbolt_a', 'solarbolt_b'] + ['hinge_knuckle_%d' % k for k in range(3)] + \
          ['hinge_pin_%d' % k for k in range(3)] + ['cellgridx_%d' % k for k in range(4)] + \
          ['cellgridy_%d' % k for k in range(3)]:
    # +90 mm inboard: the hinge bar sat 70 mm outboard of the deck edge (x=-0.97 vs deck x<=0.90)
    F.translate_obj(OBJ[nm], (0.090, 0.0, -0.0645))
F.translate_obj(OBJ['cradle_base'], (0.0, 0.0, -0.008))
# robot arm shoulder floated 30 mm above the turret -> drop the arm 45 mm into it
for nm in ['arm_shoulder', 'arm_seg1', 'arm_elbow', 'arm_seg2', 'arm_wrist', 'arm_cable', 'arm_palm',
           'finger_1', 'finger_-1', 'finger2_1', 'finger2_-1']:
    F.translate_obj(OBJ[nm], (0.0, 0.0, -0.045))
# sensor pan head floated 30 mm above the pan pin -> drop 35 mm
for nm in ['sensorhead', 'headvisor', 'cambox_-1', 'cambox_1', 'camlens_-1', 'camlens_1',
           'camglass_-1', 'camglass_1', 'lidar', 'lidar_window', 'lidartop']:
    F.translate_obj(OBJ[nm], (0.0, 0.0, -0.035))
# rear cage + dish + whip group floated 35 mm above the deck -> drop 45 mm
for nm in ['cage_-1', 'cage_1', 'cagebar', 'worklight_-1', 'worklight_1', 'wlbeam_-1', 'wlbeam_1',
           'dishpost', 'dish', 'dishfeed', 'dishfeedtip', 'dishhub', 'whip', 'whipsock', 'whipbead']:
    F.translate_obj(OBJ[nm], (0.0, 0.0, -0.045))
print("E groups seated: thrusters -60mm, solar wing +90/-64.5mm, cradle base -8mm, arm -45mm, pan head -35mm, cage/dish -45mm")

# =====================================================================
# C) lift vehicle +30 mm so tyres rest on z=0 (wheel pivots follow)
# =====================================================================
pivots = [o for o in bpy.data.objects if o.name.startswith('wheelpivot_')]
assert len(pivots) == 6
pivset = set(p.name for p in pivots)
def has_pivot_ancestor(o):
    p = o.parent
    while p is not None:
        if p.name in pivset: return True
        p = p.parent
    return False
n_mv = 0
for o in F.mesh_objs():
    if not has_pivot_ancestor(o):
        F.translate_obj(o, (0.0, 0.0, 0.030)); n_mv += 1
for p in pivots:
    p.location.z += 0.030
print("C lifted: %d root meshes + 6 wheelpivots +0.030 m" % n_mv)

allW = np.vstack([F.world_verts(o) for o in F.mesh_objs()])
print("BBOX", np.round(allW.min(axis=0), 4), np.round(allW.max(axis=0), 4))
print("MATS", sorted(m.name for m in bpy.data.materials if m.name in [mm.name for o in F.mesh_objs() for mm in o.data.materials]))
F.export_glb(dst)
