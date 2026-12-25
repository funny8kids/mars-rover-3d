# cryo_tank.glb geometry repair (single cryo_body mesh, 16 material slots, node transforms untouched).
# Run: PYTHONHASHSEED=0 blender --background --python fix_cryo_tank.py -- <in.glb> <out.glb>
import bpy, bmesh, sys, math, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector
import glbpatch as GP
from rsb_build import box, cyl, torus, tube_path, merge, make_object, extract_prims_world, world_to_gltf_local, dedup_prim

argv = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT = argv[0], argv[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
J, BIN = GP.read_glb(SRC)
WM = GP.node_world_matrices(J)
name2node = {n.get('name'): i for i, n in enumerate(J['nodes'])}
ob = bpy.data.objects['cryo_body']
me = ob.data
MW = np.array(ob.matrix_world)
MT = MW[:3, 3]
AX, AY = -0.081025, -0.42        # tank axis (world Blender frame)
MATS = [m.name for m in me.materials]
def mi(name): return MATS.index(name)

# ---------- component table (world frame) ----------
bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
vl = [MW[:3, :3] @ np.array(v.co) + MT for v in bm.verts]
W = {}; wid = []
for p in vl:
    k = (round(p[0] * 1e4), round(p[1] * 1e4), round(p[2] * 1e4))
    wid.append(W.setdefault(k, len(W)))
par = list(range(len(W)))
def find(a):
    while par[a] != a: par[a] = par[par[a]]; a = par[a]
    return a
for f in bm.faces:
    vs = [wid[v.index] for v in f.verts]; r = find(vs[0])
    for v in vs[1:]:
        q = find(v)
        if q != r: par[q] = r
comps = {}
for f in bm.faces:
    comps.setdefault(find(wid[f.verts[0].index]), []).append(f)
CINFO = []
face2comp = {}
for ci, (root, fl) in enumerate(comps.items()):
    pts = np.array([vl[v.index] for f in fl for v in f.verts])
    for f in fl: face2comp[f.index] = ci
    CINFO.append(dict(ci=ci, faces=len(fl), mat=MATS[fl[0].material_index],
                      mn=pts.min(0), mx=pts.max(0), c=(pts.min(0) + pts.max(0)) / 2))
def sel(pred):
    return [c['ci'] for c in CINFO if pred(c)]
def rad(c): return math.hypot(c[0] - AX, c[1] - AY)
def radial_big(c): return math.hypot(c['c'][0] - AX, c['c'][1] - AY) > 1.5

# ---------- classifications ----------
hoops   = sel(lambda c: c['mat'] == 'alu_bright' and c['faces'] == 160 and c['mn'][0] > 1.8 and abs(c['c'][1] + 0.42) < 0.05)
straps  = sel(lambda c: c['mat'] == 'alu_bright' and c['faces'] == 12 and 2.29 < c['c'][0] < 2.35 and -0.9 < c['c'][1] < 0.1)
rungs_t = sel(lambda c: c['mat'] == 'steel' and c['faces'] == 12 and (c['mx'][2] - c['mn'][2]) < 0.05 and 1.86 < rad(c['c']) < 2.02 and max(c['mx'] - c['mn']) <= 0.36)
knees   = sel(lambda c: c['mat'] == 'steel' and c['faces'] == 36 and abs(c['c'][0] - 1.92) < 0.03 and abs(c['c'][2] - 7.01) < 0.05)
placard = sel(lambda c: c['mat'] == 'hull_white' and c['faces'] == 28)
chevrons = sel(lambda c: c['mat'] == 'acc_red' and c['c'][1] > 1.3 and 1.9 < c['c'][2] < 2.5)
datapl  = sel(lambda c: c['mat'] == 'alu_bright' and c['faces'] == 28 and abs(c['c'][0] + 0.74) < 0.03 and abs(c['c'][2] - 1.67) < 0.05)
letters = sel(lambda c: c['mat'] == 'acc_orange' and c['faces'] == 12 and c['c'][1] > 1.35 and 3.4 < c['c'][2] < 4.0)
prv_exit = sel(lambda c: c['mat'] == 'steel' and c['faces'] == 36 and c['c'][2] > 9.2 and (c['mx'][2]-c['mn'][2]) < 0.15 and 0.9 < rad(c['c']) < 1.45)
prv_body = sel(lambda c: c['mat'] == 'ti_anodised' and c['c'][2] > 8.8 and c['faces'] > 30)
service, manhole, sbolts, sladder = [], [], [], []
print('SEL hoops', len(hoops), 'straps', len(straps), 'tray_rungs', len(rungs_t), 'knees', len(knees),
      'placard', len(placard), 'chev', len(chevrons), 'datapl', len(datapl), 'letters', len(letters),
      'prv_exit', len(prv_exit), 'prv_body', len(prv_body), 'service', len(service), 'mh', len(manhole), 'bolts', len(sbolts), 'sladder', len(sladder))
# conduit comp
conduit = sel(lambda c: 60 <= c['faces'] <= 80 and (c['mx'][2] - c['mn'][2]) > 6.5 and rad(c['c']) > 1.5)
print('conduit', conduit)

# build COMP_VERT_IDS from snapshot (before deletion)
COMP_VERT_IDS = {}
for ci, (root, fl) in enumerate(comps.items()):
    vs = set()
    for f in fl:
        for v in f.verts: vs.add(v.index)
    COMP_VERT_IDS[ci] = sorted(vs)

# ---------- mutation helpers on bmesh ----------
gauge = sel(lambda c: 0.45 < c['c'][0] < 0.72 and 1.30 < c['c'][1] < 1.58 and 0.8 < c['c'][2] < 6.7 and c['faces'] < 300 and rad(c['c']) > 1.94)
gauge_back = [ci for ci in gauge if CINFO[ci]['faces'] == 12 and CINFO[ci]['mat'] == 'dark_panel' and (CINFO[ci]['mx'][2] - CINFO[ci]['mn'][2]) > 4.0]
gauge_rest = [ci for ci in gauge if ci not in gauge_back]
az_g = math.atan2(CINFO[gauge_back[0]]['c'][1] - AY, CINFO[gauge_back[0]]['c'][0] - AX) if gauge_back else math.pi / 2
rc_back = math.hypot(CINFO[gauge_back[0]]['c'][0] - AX, CINFO[gauge_back[0]]['c'][1] - AY) if gauge_back else 1.97
to_del = set(hoops + straps + rungs_t + knees + placard + datapl + gauge_back)
del_faces = [f for f in bm.faces if face2comp[f.index] in to_del]
bmesh.ops.delete(bm, geom=del_faces, context='FACES')
bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()

def comp_verts(ci):
    """live bm verts of original comp ci (by original bbox predicate re-found after deletion)" """
    pass

# work on world-space snapshots instead: redo comps after deletion is messy.
# Strategy: compute transforms per original comp from snapshot verts via coordinate lookup.
def move_comps(ids, fn):
    pts = set()
    for ci in ids:
        for f in comps[list(comps.keys())[ci]] if False else []:
            pass
# simpler: apply transforms by scanning live bm verts against snapshot membership
def apply_fn_to_old_comps(ids, fn):
    """fn(p) -> new world point; applied to every live vertex that belonged to comp ids (matched by old position)."""
    oldset = {}
    for ci in ids:
        for vi in COMP_VERT_IDS[ci]:
            oldset[tuple(np.round(vl[vi], 5))] = True
    n = 0
    for v in bm.verts:
        p = MW[:3, :3] @ np.array(v.co) + MT
        k = tuple(np.round(p, 5))
        if k in oldset:
            q = fn(p)
            v.co = Vector(np.linalg.solve(MW[:3, :3], q - MT))
            n += 1
    return n

# ---- A. move manway + service ladder out to the shell ----

# ---- B/C/D/E: re-seat letters, chevrons, gauge column; pull prv exits ----
def reseat(ids, target_r, pivot=None, az_target=None):
    """Make each flat part tangent at its own azimuth and slide it to radius target_r.
    With pivot+az_target: rotate the whole set rigidly about the vertical line through pivot
    (from azimuth 90 deg to az_target) and move the pivot point onto radius target_r."""
    n = 0
    if pivot is not None:
        px, py = pivot
        d = az_target - math.pi / 2
        cd, sd = math.cos(d), math.sin(d)
        tx = AX + target_r * math.cos(az_target) - px
        ty = AY + target_r * math.sin(az_target) - py
        def fn(p):
            x, y = p[0] - px, p[1] - py
            return np.array([px + x * cd - y * sd + tx, py + x * sd + y * cd + ty, p[2]])
        return apply_fn_to_old_comps(ids, fn)
    for ci in ids:
        c = np.array(CINFO[ci]['c'], float)
        az = math.atan2(c[1] - AY, c[0] - AX)
        d = az - math.pi / 2
        cd, sd = math.cos(d), math.sin(d)
        nx, ny = AX + target_r * math.cos(az), AY + target_r * math.sin(az)
        tx, ty = nx - c[0], ny - c[1]
        def fn(p, c=c, cd=cd, sd=sd, tx=tx, ty=ty):
            x, y = p[0] - c[0], p[1] - c[1]
            return np.array([c[0] + x * cd - y * sd + tx, c[1] + x * sd + y * cd + ty, p[2]])
        n += apply_fn_to_old_comps([ci], fn)
    return n
n1 = reseat(chevrons, 1.879)
n2 = reseat(letters, 1.8745)
print('gauge', len(gauge), 'back', len(gauge_back), 'rest', len(gauge_rest))
if gauge_rest and gauge_back:
    gc = np.array(CINFO[gauge_back[0]]['c'], float)
    reseat(gauge_rest, 1.858, pivot=(gc[0], gc[1]), az_target=az_g)

def pull(ids, bodies, dist):
    tot = 0
    for ci in ids:
        c = CINFO[ci]['c'].astype(float)
        b = min((np.array(CINFO[j]['c'], float) for j in bodies), key=lambda q: np.linalg.norm(q - c))
        d = (b - c); d /= np.linalg.norm(d)
        shift = d * dist
        def fn(p, shift=shift): return p + shift
        tot += apply_fn_to_old_comps([ci], fn)
    return tot
n3 = pull(prv_exit, prv_body, 0.048)

# ---------- new geometry (world frame) ----------
NEW = []   # list of (matname, parts)
def arc_band(r0, r1, a0, a1, z0, z1, n=12):
    verts = []; faces = []
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        ca, sa = math.cos(a), math.sin(a)
        for r, z in ((r0, z0), (r1, z0), (r1, z1), (r0, z1)):
            verts.append([AX + r * ca, AY + r * sa, z])
    for i in range(n):
        b = i * 4; c = (i + 1) * 4
        for k in range(4):
            k2 = (k + 1) % 4
            faces.append((b + k, c + k, c + k2, b + k2) if False else (b + k, b + k2, c + k2, c + k))
    faces.append((0, 1, 2, 3))
    faces.append((n * 4 + 3, n * 4 + 2, n * 4 + 1, n * 4))
    return np.array(verts, float), faces

def arc_tube(rc, a0, a1, z, r, n=10, seg=6):
    pts = []
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        pts.append((AX + rc * math.cos(a), AY + rc * math.sin(a), z))
    return tube_path(pts, r, seg)

# B. ladder cage on +x ladder: 5 horizontal hoops around the ladder (centre offset outward,
# reaching the baseline silhouette x=2.7838), 3 vertical straps, rail links, top links to platform.
LCX, LCY, R_CAGE = 2.3166, -0.42, 0.4514
cage_parts = []
for z in (2.35, 3.60, 4.85, 6.10, 7.30):
    cage_parts.append(torus((LCX, LCY, z), (0, 0, 1), R_CAGE, 0.016, 16, 4))
    for sy in (-1, 1):
        yy = LCY + 0.24 * sy
        xh = LCX - math.sqrt(max(R_CAGE**2 - 0.24**2, 1e-6))
        cage_parts.append(tube_path([(xh, yy, z), (2.017, yy, z)], 0.013, 6))
for a_deg in (0, 75, -75):
    a = math.radians(a_deg)
    x, y = LCX + R_CAGE * math.cos(a), LCY + R_CAGE * math.sin(a)
    cage_parts.append(tube_path([(x, y, 2.30), (x, y, 7.32)], 0.015, 6))
for sy in (-1, 1):
    cage_parts.append(tube_path([(LCX, LCY + R_CAGE * sy, 7.28), (LCX, LCY + R_CAGE * sy, 7.44)], 0.015, 6))
NEW.append(('alu_bright', cage_parts))

# C. derrick bracket to shell (+ collar + diagonal brace)
y_rel = lambda dy: AY + dy
brk = [box((AX, y_rel(2.04), 5.06), (0.22, 0.46, 0.14)),
       cyl((AX, y_rel(2.14), 4.99), (AX, y_rel(2.14), 5.13), 0.10, 8),
       tube_path([(AX, y_rel(1.87), 5.72), (AX, y_rel(2.08), 5.18)], 0.030, 6)]
brk[1] = cyl((AX, y_rel(2.14), 4.962), (AX, y_rel(2.14), 5.158), 0.10, 8)
NEW.append(('steel', brk))

# D. curved signage plates
az0 = math.atan2(1.86, -0.66)
daz_p = 0.33 / 1.86
NEW.append(('hull_white', [arc_band(1.845, 1.872, az0 - daz_p, az0 + daz_p, 1.97, 2.43, 12)]))
daz_d = 0.16 / 1.86
NEW.append(('alu_bright', [arc_band(1.845, 1.866, az0 - daz_d, az0 + daz_d, 1.415, 1.625, 8)]))
azL = math.atan2(1.856, -0.44); azR = math.atan2(1.856, 0.40)
NEW.append(('dark_panel', [arc_band(1.845, 1.870, min(azL, azR) - 0.02, max(azL, azR) + 0.02, 3.44, 3.88, 14)]))
if gauge_back:
    NEW.append(('dark_panel', [arc_band(1.843, 1.872, az_g - 0.046, az_g + 0.046, 0.95, 6.55, 4)]))

# F. conduit standoffs (replacing the floating tray rungs): brackets from conduit to shell
con_pts = np.array([vl[vi] for ci in conduit for vi in COMP_VERT_IDS[ci]])
print('conduit comps', len(conduit), 'pts', len(con_pts))
for zt in (6.25, 4.75, 3.25, 1.85):
    m = np.abs(con_pts[:, 2] - zt) < 0.22
    if not m.any(): continue
    c = con_pts[m].mean(axis=0)
    rr = math.hypot(c[0] - AX, c[1] - AY)
    ux, uy = (c[0] - AX) / rr, (c[1] - AY) / rr
    rmid = (rr + 1.82) / 2
    bx, by = AX + rmid * ux, AY + rmid * uy
    ang = math.atan2(uy, ux)
    v, f = box((0, 0, 0), (abs(rr - 1.82) + 0.10, 0.11, 0.07))
    c2, s2 = math.cos(ang), math.sin(ang)
    V = np.stack([bx + v[:, 0] * c2 - v[:, 1] * s2, by + v[:, 0] * s2 + v[:, 1] * c2, c[2] + v[:, 2]], axis=1)
    NEW.append(('steel', [(V, f)]))

# G. proper radial knee braces under the platform
kn = []
for s in (-1, 1):
    kn.append(tube_path([(AX + 1.60, AY + 0.80 * s, 6.42), (AX + 2.55, AY + 0.80 * s, 7.37)], 0.045, 6))
NEW.append(('steel', kn))

# F2. manifold gusset posts: tie the two floating gussets (z 0.60..0.69) down to the manifold posts (top 0.46)
NEW.append(('cryo_insul', [box((AX - 2.30, AY - 1.98, 0.52), (0.36, 0.06, 0.22)),
                           box((AX - 2.30, AY + 1.98, 0.52), (0.36, 0.06, 0.22))]))

# H. lamp base on the platform
lp = [cyl((AX + 2.50, AY + 0.63, 7.47), (AX + 2.50, AY + 0.63, 7.62), 0.085, 8),
      cyl((AX + 2.50, AY + 0.63, 7.47), (AX + 2.50, AY + 0.63, 7.53), 0.14, 10)]
NEW.append(('steel', lp + [cyl((AX + 2.50, AY + 0.63, 8.84), (AX + 2.50, AY + 0.63, 8.96), 0.045, 6)]))


# ---------- add NEW geometry into the bmesh ----------
Minv = np.linalg.inv(MW[:3, :3])
def add_parts_to_bm(bm, parts, mat_index):
    for verts, faces in parts:
        V = np.asarray(verts, float)
        # signed volume -> outward winding for each closed part
        vol = 0.0
        for face in faces:
            for k in range(1, len(face) - 1):
                a, b, c = V[face[0]], V[face[k]], V[face[k + 1]]
                vol += float(np.dot(a, np.cross(b, c)))
        fl = faces if vol >= 0 else [tuple(reversed(f)) for f in faces]
        vlist = [bm.verts.new(Vector(Minv @ (p - MT))) for p in V]
        for face in fl:
            try:
                f = bm.faces.new([vlist[i] for i in face])
                f.material_index = mat_index
                f.smooth = True
            except ValueError:
                pass
for matname, parts in NEW:
    add_parts_to_bm(bm, parts, mi(matname))
bm.to_mesh(me); bm.free(); me.update()
# smooth-shade everything at the builder's 34 deg threshold
for o in bpy.context.selected_objects: o.select_set(False)
ob.select_set(True); bpy.context.view_layer.objects.active = ob
bpy.ops.object.shade_smooth_by_angle(angle=math.radians(34))
# ---------- extract per material and patch GLB ----------
me = ob.data
me.calc_loop_triangles()
prims_w = extract_prims_world(ob, mat_groups=None)
node = name2node['cryo_body']
M = WM[node]
gp = []
for pr in prims_w:
    matname = MATS[pr['mat_idx']]
    pos, nrm = pr['pos'] @ GP.CINV.T, pr['nrm'] @ GP.CINV.T
    nrm = nrm / np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-12)
    P, N, U, I = dedup_prim(pos, nrm, None, pr['idx'])
    gp.append(dict(mat=matname, pos=P, nrm=N, uv=None, idx=I))
J, BIN = GP.set_mesh_prims(J, BIN, J['nodes'][node]['mesh'], gp)
J, BIN = GP.compact(J, BIN)
GP.write_glb(OUT, J, BIN)
print('CRYO prims', len(gp), 'tris', sum(len(p['idx']) // 3 for p in gp), 'verts', sum(len(p['pos']) for p in gp), 'bytes', os.path.getsize(OUT))
