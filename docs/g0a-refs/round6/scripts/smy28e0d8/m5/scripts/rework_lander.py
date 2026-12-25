"""WP-M3 rework: lander.glb (DAWN-7 wreck) repaired from the baseline GLB.

Defects found in the shipped baseline (all measured in builder frame = Blender
world - (0.640, 0.512, 1.609); the offset is the bogus join/snap_datum shift):
  P0  lander_body carries a join-residue node transform (172 deg rotation +
      translation).  World geometry is kept identical (runtime parity) but the
      transform is baked into the mesh so the node is identity under root.
  P0  every obase() panel is anchored by its max corner instead of its centre
      -> MLI blankets cover only half of each hull face and hang below the hull,
      service panels/windscreen/radiator panels/crate plates are off-centre,
      layered panels share coplanar outer faces (307 coplanar pairs, z-fight).
  P1  touchdown lamps (4) float 9 cm off the footpad rims; antenna rods float
      0.20 m from the cabin and their tip balls 0.24 m from the rod ends;
      4 tank valves are buried inside the pressure spheres (invisible);
      3 service-panel bolts float 2-16 cm off the hull.

Fix (all from the baseline GLB, deterministic):
  * delete the misplaced obase boxes / buried valves / antenna rods, rebuild
    them centred and conforming to the octagonal hull taper (MLI bands with
    strap ties, bolted service panels, tilted windscreen frame+glass+glow,
    conforming radiator plates with 7-fin stacks each, crate bands & plates,
    flood lenses, conforming hull ID bands, tank valves on the sphere surface
    with boss/stem/handwheel, antennas anchored in the cabin top, lamp brackets)
  * order the sun-facing/top stipple -> keep existing material names.

Run: PYTHONHASHSEED=0 blender --background --python scripts/rework_lander.py -- \
         audits/before/lander.glb out/lander.glb
"""
import bpy, bmesh, sys, os, math
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from kit import MB, reset_object, TAU

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SRC = os.path.abspath(argv[0]) if len(argv) > 0 else os.path.join(HERE, '..', 'audits', 'before', 'lander.glb')
DST = os.path.abspath(argv[1]) if len(argv) > 1 else os.path.join(HERE, '..', 'out', 'lander.glb')

OFF = Vector((0.640, 0.512, 1.609))   # blender world -> builder frame
OCT = math.cos(math.pi / 8.0)
HULL = [(0.94, 1.28), (1.14, 1.46), (1.62, 1.56), (2.06, 1.58), (2.34, 1.50), (2.52, 1.36)]
UPPER = [(2.62, 1.26), (2.80, 1.34), (3.34, 1.32), (3.70, 1.18), (3.96, 0.96)]
CABIN = [(3.98, 0.94), (4.14, 0.90), (4.36, 0.62), (4.48, 0.30)]
CRATES = [(-0.44, -1.36, 1.44, 0.44, 0.05), (0.30, -1.30, 1.40, 0.40, -0.14),
          (-0.98, -2.26, 0.20, 0.42, 0.62), (0.72, -2.40, 0.16, 0.36, -0.30)]

def rprof(prof, z):
    if z <= prof[0][0]:
        return prof[0][1]
    for i in range(len(prof) - 1):
        z0, r0 = prof[i]; z1, r1 = prof[i + 1]
        if z <= z1:
            return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return prof[-1][1]

def ap(prof, z):
    return OCT * rprof(prof, z)

def face_basis(k):
    a = math.radians(45.0 * k)
    u = Vector((math.cos(a), math.sin(a), 0.0))
    t = Vector((-math.sin(a), math.cos(a), 0.0))
    return u, t

def to_world(p_bf):
    """builder-frame vector -> Blender world vertex."""
    return Vector(p_bf) + OFF

# ============================================================ load + bake node transform
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
bpy.context.view_layer.update()
obj = bpy.data.objects.get('lander_body')
root = bpy.data.objects.get('lander')
if obj is None or root is None:
    raise RuntimeError('lander_body / lander missing')
M = obj.matrix_world.copy()
me = obj.data
mesh_mats = [m.name for m in me.materials]
me.transform(M)
obj.parent = root
obj.matrix_parent_inverse = Matrix.Identity(4)
obj.location = (0, 0, 0)
obj.rotation_mode = 'XYZ'
obj.rotation_euler = (0, 0, 0)
obj.scale = (1, 1, 1)
bpy.context.view_layer.update()

# ============================================================ island analysis on bmesh
bm = bmesh.new()
bm.from_mesh(me)
bm.verts.ensure_lookup_table()
bm.faces.ensure_lookup_table()

WELD = 1e-4
wkey = {}
wid = []
for v in bm.verts:
    p = v.co - OFF
    k = (round(p.x / WELD), round(p.y / WELD), round(p.z / WELD))
    wid.append(wkey.setdefault(k, len(wkey)))
NW = len(wkey)
par = list(range(NW))
def find(x):
    while par[x] != x:
        par[x] = par[par[x]]; x = par[x]
    return x
def union(a, b):
    ra, rb = find(a), find(b)
    if ra != rb:
        par[rb] = ra
for f in bm.faces:
    ws = [wid[v.index] for v in f.verts]
    for j in range(1, len(ws)):
        union(ws[0], ws[j])
for v in bm.verts:
    vid = wid[v.index]
    par[vid] = find(vid)

comp_verts = {}
comp_faces = {}
for v in bm.verts:
    comp_verts.setdefault(par[wid[v.index]], []).append(v)
for f in bm.faces:
    comp_faces.setdefault(par[wid[f.verts[0].index]], []).append(f)

def comp_info(r):
    vs = comp_verts[r]
    fs = comp_faces.get(r, [])
    mats = {}
    for f in fs:
        mn = mesh_mats[f.material_index]
        mats[mn] = mats.get(mn, 0) + 1
    xs = [v.co for v in vs]
    mn = Vector((min(p.x for p in xs), min(p.y for p in xs), min(p.z for p in xs))) - OFF
    mx = Vector((max(p.x for p in xs), max(p.y for p in xs), max(p.z for p in xs))) - OFF
    c = (mn + mx) * 0.5
    return len(fs), mats, mn, mx, c

islands = []
for r in sorted(comp_verts.keys()):
    if r not in comp_faces:
        continue
    nf, mats, mn, mx, c = comp_info(r)
    islands.append(dict(root=r, nf=nf, mats=mats, mn=mn, mx=mx, c=c))

def mat_count(mats, m):
    return mats.get(m, 0)

def radius_xy(c):
    return math.hypot(c.x, c.y)

# ============================================================ classify + delete / move
to_delete = []
delete_log = {}
def mark(r, tag):
    to_delete.append(r)
    delete_log[tag] = delete_log.get(tag, 0) + 1

move_ops = []   # (list of bmesh verts, delta Vector in blender world)

foil_islands, tape_islands, svc_islands, bolt_islands = [], [], [], []
crate_plate_islands, crate_strake_islands = [], []
glass_islands, glow_islands = [], []
rad_islands, fin_islands = [], []
flood_islands, idband_islands = [], []
valve_islands, rod_islands, cable_islands = [], [], []

def crate_near(c):
    best = 1e9; bc = None
    for cr in CRATES:
        d = math.hypot(c.x - cr[0], c.y - cr[1])
        if d < best:
            best = d; bc = cr
    return best, bc

for isl in islands:
    r, nf, mats, mn, mx, c = isl['root'], isl['nf'], isl['mats'], isl['mn'], isl['mx'], isl['c']
    rad = radius_xy(c)
    dx, dy, dz = (mx - mn)
    dmin, dmax = min(dx, dy, dz), max(dx, dy, dz)
    has = lambda m: mats.get(m, 0) > 0
    cnear, bc = crate_near(c)
    if nf == 12 and 1.36 < rad < 1.52:
        if min(abs(c.z - z) for z in (0.84, 1.34, 1.91)) < 0.02 and dz > 0.25:
            foil_islands.append(isl)
        elif min(abs(c.z - z) for z in (1.02, 1.52, 2.02)) < 0.015 and dz < 0.08:
            tape_islands.append(isl)
        elif abs(c.z - 1.14) < 0.02 and dz > 0.30:
            svc_islands.append(isl)
    if nf == 68 and 1.35 < rad < 1.55 and 1.0 < c.z < 1.6:
        bolt_islands.append(isl)
    if nf == 68 and has('dark_panel') and 1.1 < rad < 1.35 and 1.4 < c.z < 1.65:
        valve_islands.append(isl)
    is_hull_panel = isl in foil_islands or isl in tape_islands or isl in svc_islands
    if nf == 12 and cnear < 0.55 and c.z < 1.9 and not is_hull_panel:
        if has('acc_orange') and dz < 0.035 and 0.08 < min(dx, dy) < 0.22 and abs(c.z - (bc[2] + bc[3] * 0.34 - 0.01)) < 0.04:
            crate_plate_islands.append(isl)
        elif 0.25 < dmax < 0.55 and dz < 0.05 and dmin < 0.12:
            crate_strake_islands.append(isl)
    if nf == 24 and has('glass_clear'):
        glass_islands.append(isl)
    if nf == 12 and has('light_warm'):
        if c.z > 3.5:
            glow_islands.append(isl)
        elif c.z < 3.0:
            flood_islands.append(isl)
    if nf == 12 and has('acc_red') and 2.0 < c.z < 2.4 and 1.3 < rad < 1.55:
        idband_islands.append(isl)
    if nf == 12 and 1.1 < rad < 1.35:
        if min(abs(c.z - z) for z in (2.74, 3.04, 3.34)) < 0.02:
            rad_islands.append(isl)
        elif min(abs(c.z - z) for z in (2.86, 3.16, 3.46)) < 0.02 and dmin < 0.05:
            fin_islands.append(isl)
    if nf == 20 and 4.8 < c.z < 5.1 and abs(abs(c.x) - 0.30) < 0.08 and abs(c.y - 0.26) < 0.08:
        rod_islands.append(isl)
    if nf == 12 and mats.get('cu_pipe', 0) >= 8 and abs(c.x - 0.52) < 0.1 and c.y < -1.5:
        cable_islands.append(isl)

print('TF', len(foil_islands), len(tape_islands), len(svc_islands), len(bolt_islands),
      len(crate_plate_islands), len(crate_strake_islands), len(glass_islands),
      len(glow_islands), len(rad_islands), len(fin_islands), len(flood_islands),
      len(idband_islands), len(valve_islands), len(rod_islands))
print('LANDER_CLASSIFY foil', len(foil_islands), 'tape', len(tape_islands), 'svc', len(svc_islands),
      'bolts', len(bolt_islands), 'crate_plate', len(crate_plate_islands),
      'strake', len(crate_strake_islands), 'glass', len(glass_islands),
      len(glow_islands), 'rad', len(rad_islands),
      'fin', len(fin_islands), 'flood', len(flood_islands), 'idband', len(idband_islands),
      'valve', len(valve_islands), 'rod', len(rod_islands))

for group, tag in ((foil_islands, 'foil'), (tape_islands, 'tape'), (svc_islands, 'svc'),
                   (bolt_islands, 'bolts'), (crate_plate_islands, 'crate_plate'),
                   (crate_strake_islands, 'strake'), (glass_islands, 'glass'),
                   (glow_islands, 'glow'), (rad_islands, 'rad'),
                   (fin_islands, 'fin'), (flood_islands, 'flood'),
                   (idband_islands, 'idband'), (valve_islands, 'valve'),
                   (rod_islands, 'rod'), (cable_islands, 'cable')):
    for isl in group:
        mark(isl['root'], tag)

del_verts = []
for r in to_delete:
    del_verts.extend(comp_verts[r])
bmesh.ops.delete(bm, geom=del_verts, context='VERTS')
bm.to_mesh(me)
bm.free()

# ============================================================ rebuild parts (builder frame -> world)
parts = []
def new_part(name, mats):
    b = MB(name, mats)
    parts.append(b)
    return b

# ---- 1. MLI foil bands (8 faces x 3, conforming to the hull taper)
FOIL_BANDS = [(0.98, 1.28), (1.34, 1.78), (1.91, 2.21)]
b = new_part('fix_foil', ['cryo_insul'])
for k in range(8):
    u, t = face_basis(k)
    for (z0, z1) in FOIL_BANDS:
        a0, a1 = ap(HULL, z0), ap(HULL, z1)
        p00 = to_world(u * (a0 + 0.035) - t * 0.43 + Vector((0, 0, z0)))
        p10 = to_world(u * (a0 + 0.035) + t * 0.43 + Vector((0, 0, z0)))
        p11 = to_world(u * (a1 + 0.035) + t * 0.43 + Vector((0, 0, z1)))
        p01 = to_world(u * (a1 + 0.035) - t * 0.43 + Vector((0, 0, z1)))
        b.slab('cryo_insul', p00, p10, p11, p01, 0.055)

# ---- 2. strap ties
b = new_part('fix_tape', ['alu_bright'])
for k in range(8):
    u, t = face_basis(k)
    for zc in (1.04, 1.54, 2.04):
        z0, z1 = zc - 0.024, zc + 0.024
        a0, a1 = ap(HULL, z0) + 0.050, ap(HULL, z1) + 0.050
        p00 = to_world(u * a0 - t * 0.46 + Vector((0, 0, z0)))
        p10 = to_world(u * a0 + t * 0.46 + Vector((0, 0, z0)))
        p11 = to_world(u * a1 + t * 0.46 + Vector((0, 0, z1)))
        p01 = to_world(u * a1 - t * 0.46 + Vector((0, 0, z1)))
        b.slab('alu_bright', p00, p10, p11, p01, 0.036)

# ---- 3. service panels + bolts on even faces
b = new_part('fix_svc', ['worn_metal'])
bb = new_part('fix_svc_bolts', ['alu_bright'])
for k in (0, 2, 4, 6):
    u, t = face_basis(k)
    z0, z1 = 1.14, 1.54
    a0, a1 = ap(HULL, z0) + 0.064, ap(HULL, z1) + 0.064
    p00 = to_world(u * a0 - t * 0.22 + Vector((0, 0, z0)))
    p10 = to_world(u * a0 + t * 0.22 + Vector((0, 0, z0)))
    p11 = to_world(u * a1 + t * 0.22 + Vector((0, 0, z1)))
    p01 = to_world(u * a1 - t * 0.22 + Vector((0, 0, z1)))
    b.slab('worn_metal', p00, p10, p11, p01, 0.082)
# (bolts rebuilt below, sitting on the panel outer face)
for k in (0, 2, 4, 6):
    u, t = face_basis(k)
    for sv in (-1, 1):
        for su in (-1, 1):
            z = 1.34 + sv * 0.15
            a = ap(HULL, z) + 0.064 + 0.008
            pos = u * a + t * (0.17 * su) + Vector((0, 0, z))
            bb.cyl('alu_bright', to_world(pos), 0.045, 0.036, axis=tuple(u),
                   segs=6, smooth=False)

# ---- 4. crate bands + plates (centred on the four crates)
b = new_part('fix_crate', ['alu_bright'])
for (c0, c1, c2, s, rz) in CRATES:
    U = Vector((math.cos(rz), math.sin(rz), 0))
    V = Vector((-math.sin(rz), math.cos(rz), 0))
    Z = Vector((0, 0, 1))
    C = Vector((c0, c1, c2))
    for i in range(2):
        zc = c2 - s * 0.22 + i * s * 0.44
        h = s * 0.10
        for (axis, sign) in ((U, 1), (U, -1)):
            cen = Vector((c0, c1, zc)) + axis * sign * (s / 2 + 0.0025)
            b.obox('alu_bright', to_world(cen), (U, V, Z), (0.035, s * 0.78 + 0.04, h))
        for (axis, sign) in ((V, 1), (V, -1)):
            cen = Vector((c0, c1, zc)) + axis * sign * (s * 0.39 + 0.0025)
            b.obox('alu_bright', to_world(cen), (U, V, Z), (s + 0.02, 0.035, h))
b = new_part('fix_crate_plates', ['acc_orange'])
for (c0, c1, c2, s, rz) in CRATES:
    U = Vector((math.cos(rz), math.sin(rz), 0))
    V = Vector((-math.sin(rz), math.cos(rz), 0))
    Z = Vector((0, 0, 1))
    cen = Vector((c0, c1, c2 + s * 0.34))
    b.obox('acc_orange', to_world(cen), (U, V, Z), (s * 0.34, s * 0.20, 0.02))

# ---- 5. windscreen (tilted frames + glass + inner glow) on cabin faces 0, 1, 7
frame_b = new_part('fix_wind_frame', ['dark_panel'])
glass_b = new_part('fix_wind_glass', ['glass_clear'])
glow_b = new_part('fix_wind_glow', ['light_warm'])
ZC = 4.215
dr_dz = (0.62 - 0.90) / (4.36 - 4.14)
slope = Vector((dr_dz, 1.0)).normalized()      # up-inward (radial, z)
nrm2 = Vector((-slope.y, slope.x))             # wait: perpendicular outward-up
# radial-z basis: tangent along slope = (dr,1)/L ; outward normal = (1,-dr)/L
sl = Vector((dr_dz, 1.0)).normalized()
nl = Vector((-dr_dz, 1.0)).normalized()        # (0.786, 0.618) outward-up? check below
if nl.x < 0:
    nl = -nl
# nl = (1, -dr_dz)/L -> (0.618? ) compute properly:
nl = Vector((1.0, -dr_dz)).normalized()        # (0.618, 0.786) radial-out, z-up
vup2 = Vector((dr_dz, 1.0)).normalized()       # (-0.786, 0.618) radial-in, z-up
vup2 = -vup2 * -1.0                            # (-0.786, 0.618)
a_c = ap(CABIN, ZC)
for k in (0, 1, 7):
    u, _t = face_basis(k)
    Cface = u * a_c + Vector((0, 0, ZC))
    Vup = u * vup2.x + Vector((0, 0, vup2.y))
    N = u * nl.x + Vector((0, 0, nl.y))
    Uax = _t
    C0 = Cface - N * 0.010
    frame_b.obox('dark_panel', to_world(C0), (Uax, Vup, N), (0.54, 0.32, 0.06),
                 bevel=0.0, segs=1)
    glass_b.obox('glass_clear', to_world(C0 + N * 0.025), (Uax, Vup, N),
                 (0.44, 0.22, 0.05))
    glow_b.obox('light_warm', to_world(C0 - N * 0.010), (Uax, Vup, N),
                (0.36, 0.15, 0.03))

# ---- 6. radiator panels + fin stacks on upper hull face 0 (+x)
rad_b = new_part('fix_rad', ['alu_bright'])
fin_b = new_part('fix_rad_fins', ['alu_bright'])
u0 = Vector((1, 0, 0))
for j, zc in enumerate((2.86, 3.16, 3.46)):
    z0, z1 = zc - 0.12, zc + 0.12
    a0, a1 = ap(UPPER, z0) + 0.050, ap(UPPER, z1) + 0.050
    p00 = to_world(Vector((a0, -0.31, z0)))
    p10 = to_world(Vector((a0, 0.31, z0)))
    p11 = to_world(Vector((a1, 0.31, z1)))
    p01 = to_world(Vector((a1, -0.31, z1)))
    rad_b.slab('alu_bright', p00, p10, p11, p01, 0.060)
    xo = ap(UPPER, zc) + 0.050
    for i in range(7):
        y = -0.255 + i * 0.085
        cen = Vector((xo - 0.01 + 0.0425, y, zc))
        fin_b.box('alu_bright', to_world(cen), (0.085, 0.014, 0.20),
                  rot=(0, 0, 0), bevel=0.0, segs=1)

# ---- 7. flood lenses
fl_b = new_part('fix_flood', ['light_warm'])
th = math.radians(28.0)
Nf = Vector((0.0, -math.cos(th), -math.sin(th)))
Vu = Vector((0.0, -math.sin(th), math.cos(th)))
Uu = Vector((1, 0, 0))
for s in (-1, 1):
    H = Vector((s * 0.52, -1.30, 2.66))
    front = H + Nf * 0.05 + Nf * 0.005
    fl_b.obox('light_warm', to_world(front), (Uu, Vu, Nf), (0.15, 0.10, 0.03))

# ---- 8. hull ID bands on faces +y / -y
ib_b = new_part('fix_idband', ['acc_red'])
for k in (2, 6):
    u, t = face_basis(k)
    z0, z1 = 2.13, 2.23
    a0, a1 = ap(HULL, z0) + 0.030, ap(HULL, z1) + 0.030
    p00 = to_world(u * a0 - t * 0.47 + Vector((0, 0, z0)))
    p10 = to_world(u * a0 + t * 0.47 + Vector((0, 0, z0)))
    p11 = to_world(u * a1 + t * 0.47 + Vector((0, 0, z1)))
    p01 = to_world(u * a1 - t * 0.47 + Vector((0, 0, z1)))
    ib_b.slab('acc_red', p00, p10, p11, p01, 0.045)

# ---- 9. tank valves on the pressure spheres (were buried inside)
vb = new_part('fix_valves', ['dark_panel'])
for j in range(4):
    a = math.radians(90 * j + 45)
    ux, uy = math.cos(a), math.sin(a)
    T = Vector((1.06 * ux, 1.06 * uy, 1.30))
    d = Vector((ux * 0.819, uy * 0.819, 0.574)).normalized()
    vb.rod('dark_panel', to_world(T + d * 0.30), to_world(T + d * 0.44), 0.055, segs=8)
    vb.cyl('dark_panel', to_world(T + d * 0.47), 0.078, 0.080, axis=tuple(d), segs=6,
           smooth=False)
    vb.rod('dark_panel', to_world(T + d * 0.44), to_world(T + d * 0.60), 0.022, segs=6)
    vb.ring('dark_panel', to_world(T + d * 0.615), 0.075, 0.014, axis=tuple(d),
            maj=10, mino=5)

# ---- 10. antenna rods anchored in the cabin top, ending on the existing tip balls
ab = new_part('fix_antenna', ['alu_bright'])
fb = new_part('fix_antenna_ferrule', ['dark_panel'])
for s in (-1, 1):
    A = Vector((s * 0.22, 0.20, 4.42))
    B = Vector((s * 0.36, 0.32, 5.34))
    ab.rod('alu_bright', to_world(A), to_world(B), 0.018, segs=6)
    d = (B - A).normalized()
    F = A + d * 0.11
    fb.cyl('dark_panel', to_world(F), 0.045, 0.09, axis=tuple(d), segs=8, bevel=0.012,
           bsegs=1)
    fb.cyl('dark_panel', to_world(F + d * 0.055), 0.030, 0.05, axis=tuple(d), segs=8)

# ---- 11. touchdown lamp brackets (pad rim -> lamp)
kb = new_part('fix_tdl_brackets', ['dark_panel'])
for k in (1, 3, 5, 7):
    a = math.radians(45 * k)
    ux, uy = math.cos(a), math.sin(a)
    bent = (k == 7)
    r1, z1 = (1.72 if bent else 2.06), (0.52 if bent else 0.30)
    p_pad = Vector((r1 * ux, r1 * uy, z1 - 0.24))
    P0 = Vector(((r1 + 0.505) * ux, (r1 + 0.505) * uy, p_pad.z + 0.02))
    P1 = Vector(((r1 + 0.42) * ux, (r1 + 0.42) * uy, p_pad.z + 0.24))
    kb.rod('dark_panel', to_world(P0), to_world(P1), 0.030, segs=8)
    kb.cyl('dark_panel', to_world(P0), 0.055, 0.045, axis=(0, 0, 1), segs=8,
           bevel=0.01, bsegs=1)

# ---- 12. torn bay control cable: a sagging loop anchored at both bay ribs
cb = new_part('fix_bay_cable', ['cu_pipe'])
A = Vector((0.52, -1.39, 2.30))
M1 = Vector((0.56, -1.92, 1.80))
B = Vector((0.52, -1.39, 1.32))
cb.rod('cu_pipe', to_world(A), to_world(M1), 0.024, segs=6)
cb.rod('cu_pipe', to_world(M1), to_world(B), 0.024, segs=6)
cb.cyl('cu_pipe', to_world(M1), 0.026, 0.04, axis=(1, 0, 0), segs=6)
for P in (A, B):
    cb.cyl('dark_panel', to_world(P), 0.045, 0.07, axis=(0, 1, 0), segs=6, smooth=False)

# ============================================================ join new parts into lander_body
tmp_objs = []
for b in parts:
    if b is None:
        continue
    tname = '__fix_' + b.name
    tobj = bpy.data.objects.new(tname, bpy.data.meshes.new(tname + '_m'))
    bpy.context.scene.collection.objects.link(tobj)
    reset_object(tobj)
    b.apply_matrix(Matrix.Identity(4))
    b.finish(tobj, sharp_deg=50.0)
    tmp_objs.append(tobj)

bpy.ops.object.select_all(action='DESELECT')
for o in tmp_objs:
    o.select_set(True)
obj.select_set(True)
bpy.context.view_layer.objects.active = obj
bpy.ops.object.join()

# ============================================================ re-derive shading (34 deg, like builder)
me = obj.data
bm = bmesh.new()
bm.from_mesh(me)
bm.normal_update()
ANG = math.radians(34.0)
for e in bm.edges:
    if len(e.link_faces) == 2:
        try:
            a = e.calc_face_angle(0.0)
        except ValueError:
            a = 0.0
        e.smooth = (a < ANG)
    else:
        e.smooth = False
# ---- UV repair: the imported baseline keeps its UVs; every rebuilt part had
# no UV layer (join filled (0,0) -> zero-area UV triangles).  Assign a box
# projection in world metres to any face whose UV area is degenerate, so no
# zero-area UV triangles remain (materials carry no textures; geometry is
# untouched).
uv_layer = bm.loops.layers.uv.verify()
uv_fixed = 0
for f in bm.faces:
    loops = f.loops
    if len(loops) < 3:
        continue
    uvs = [(l[uv_layer].uv.x, l[uv_layer].uv.y) for l in loops]
    a = 0.0
    for i in range(1, len(uvs) - 1):
        a += (uvs[i][0] - uvs[0][0]) * (uvs[i + 1][1] - uvs[0][1]) - \
             (uvs[i + 1][0] - uvs[0][0]) * (uvs[i][1] - uvs[0][1])
    if abs(a) < 1e-8:
        n = f.normal
        ax = max(range(3), key=lambda k: abs(n[k]))
        ua, va = ((1, 2), (0, 2), (0, 1))[ax]
        for l in loops:
            co = l.vert.co
            l[uv_layer].uv = (co[ua] * 0.5 + 0.5, co[va] * 0.5 + 0.5)
        uv_fixed += 1
print('LANDER_UV_FACES_FIXED', uv_fixed)
for f in bm.faces:
    f.smooth = True
bm.to_mesh(me)
bm.free()
me.validate()
me.update()
bpy.context.view_layer.update()

os.makedirs(os.path.dirname(DST), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=DST, export_format='GLB', export_yup=True,
                          export_animations=False, export_extras=False,
                          export_cameras=False, export_lights=False)
print('REWORK_LANDER_DONE', DST, os.path.getsize(DST))
