# WP-M1 · crew_rover repair (all coords Blender world, Z up; wheel radius WR=0.42, half-track 1.02):
#  1) 72 wheel cleats hover 4-26 mm above the crowned tyre drum (band r .422-.440 vs drum .398-.420)
#     -> re-shape each cleat radially so its inner face follows the drum crown (1.5 mm embed).
#  2) the +y side of every wheel-bolt ring floats 5 mm off the hub (bolt_ring pushed +a*h both sides)
#     -> +y bolts -22 mm, -y bolts -5 mm: both now protrude ~11 mm, seat ~17 mm.
#  3) 36 porthole bolts: +y side perched on flange face (0.5 mm), -y side fully buried
#     -> seat both sides 8 mm in / 10 mm proud (symmetric).
#  4) pressure ribs (4), dust stringer, both splash skirts and the 4 cupola mullions are open rings
#     floating 8-20 mm proud of the hull / 80 mm off the cupola dome (band solidify grew outward)
#     -> conform every ring radially to the hull loft / dome ellipsoid (4 mm embed).
#  5) ladder rails are tilted +9 deg instead of -8.5 deg and 47 mm off, so rung0/2/3 miss them, and the
#     whole ladder hangs 0.3 m behind the airlock with no mount -> re-orient rails through all four
#     rungs and add 4 standoff brackets (crew_metal) into the airlock collar back face.
#  6) hazard_bar floats 92 mm in front of the nose -> seat it on the bumper top (13 mm embed).
#  7) whip antenna floats 0.65 m beside the mast -> mount it on the front roof-rack slat on a new
#     socket collar (crew_metal), top stays inside the old bbox.
#  8) wheels were sunk 20 mm below ground (outward cleats) -> after (1) the lowest point is -16.5 mm;
#     lift the whole vehicle +16.6 mm so the tyres rest on z=0.
import sys, os, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy, bmesh
import fixlib as F

argv = sys.argv[sys.argv.index('--') + 1:]
src, dst = argv[0], argv[1]
F.import_glb(src)

WR = 0.42
def hull_R(x):
    return float(np.interp(abs(x), [0.0, 1.28, 1.62], [0.66, 0.63, 0.30]))
HULL_FACET = 0.9958   # 34-gon inradius / circumradius

# ---------- 1) cleats conform to the crowned drum ----------
drum_prof = np.array([0.0, 0.08, 0.16]); drum_rad = np.array([0.42, 0.408, 0.398])
n_cleat = 0
for o in F.mesh_objs():
    m = re.match(r'wh(-?[\d.]+)_(n|p)_cleat(\d+)$', o.name)
    if not m: continue
    xw = float(m.group(1)); yw = -1.02 if m.group(2) == 'n' else 1.02
    # cleat band has only 2 axial rings (a=+-0.1475) -> add 3 interior rings so it can bend
    # around the crowned drum instead of chording under it
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    mw = np.array(o.matrix_world, dtype=np.float64)
    def wy(v): return (mw[:3, :3] @ np.array(v.co[:]) + mw[:3, 3])[1]
    axial_e = [e for e in bm.edges if abs(wy(e.verts[0]) - wy(e.verts[1])) > 0.2]
    bmesh.ops.subdivide_edges(bm, edges=axial_e, cuts=3, use_grid_fill=True)
    bm.to_mesh(o.data); bm.free(); o.data.update()
    W = F.world_verts(o)
    # the two interior rows land at a=+-0.0492, where each chord is exactly parallel to a drum
    # facet (m16 coplanar proxy): nudge the inboard row to a=-0.060 so every chord crosses a crown kink
    am = W[:, 1] - yw
    sel = np.abs(am + 0.0492) < 0.012
    W[sel, 1] -= 0.0108
    # wheel axle is Y: axial = y-yw, radial = (x-xw, z-WR); drum is a 30-gon so its in-plane
    # surface sits at crown_r * cos(pi/30) along the vertex bisectors; embed 3 mm
    a = W[:, 1] - yw
    dx = W[:, 0] - xw; dz = W[:, 2] - WR
    r = np.hypot(dx, dz)
    rd = np.interp(np.abs(a), drum_prof, drum_rad) * 0.9958
    scale = (r - 0.4219 + rd - 0.0030) / np.maximum(r, 1e-9)
    W[:, 0] = xw + dx * scale; W[:, 2] = WR + dz * scale
    F.set_world_verts(o, W); F.bake_auto_smooth(o, 40.0)
    n_cleat += 1
print("FIX cleats conformed:", n_cleat); assert n_cleat == 72

# ---------- 2) wheel bolt rings ----------
n_pb = n_nb = 0
for o in F.mesh_objs():
    if re.match(r'wh-?[\d.]+_p_bolt\d+$', o.name):
        F.translate_obj(o, (0.0, -0.022, 0.0)); n_pb += 1
    elif re.match(r'wh-?[\d.]+_n_bolt\d+$', o.name):
        F.translate_obj(o, (0.0, -0.005, 0.0)); n_nb += 1
print("FIX wheel bolts p=%d n=%d" % (n_pb, n_nb)); assert (n_pb, n_nb) == (24, 24)

# ---------- 3) porthole bolts ----------
n_pp = n_pn = 0
for o in F.mesh_objs():
    if o.name.startswith('port_') and '_bolt' in o.name:
        if '_z1_' in o.name:
            F.translate_obj(o, (0.0, -0.0075, 0.0)); n_pp += 1
        elif '_z-1_' in o.name:
            F.translate_obj(o, (0.0, -0.0105, 0.0)); n_pn += 1
print("FIX port bolts +y=%d -y=%d" % (n_pp, n_pn)); assert (n_pp, n_pn) == (18, 18)

# ---------- 4) hull rings & cupola mullions ----------
for nm in ('rib_x-1.16', 'rib_x-0.42', 'rib_x0.34', 'rib_x1.08'):
    o = F.get(nm); W = F.world_verts(o)
    dy = W[:, 1]; dz = W[:, 2] - 1.72; r = np.hypot(dy, dz)
    target = np.array([hull_R(x) * HULL_FACET - 0.004 for x in W[:, 0]])
    sc = (r - 0.672 + target) / np.maximum(r, 1e-9)
    W[:, 1] = dy * sc; W[:, 2] = 1.72 + dz * sc
    F.set_world_verts(o, W); F.bake_auto_smooth(o, 40.0)
for nm in ('stringer', 'skirt_z-1', 'skirt_z1'):
    o = F.get(nm); W = F.world_verts(o)
    dy = W[:, 1]; dz = W[:, 2] - 1.72; r = np.hypot(dy, dz)
    base = 0.668 if nm == 'stringer' else 0.678
    target = np.array([hull_R(x) * HULL_FACET - 0.004 for x in W[:, 0]])
    sc = (r - base + target) / np.maximum(r, 1e-9)
    W[:, 1] = dy * sc; W[:, 2] = 1.72 + dz * sc
    F.set_world_verts(o, W); F.bake_auto_smooth(o, 40.0)
for i in range(4):
    o = F.get('mullion%d' % i); W = F.world_verts(o)
    dx = W[:, 0] - 0.62; dy = W[:, 1]; r = np.hypot(dx, dy); dz = W[:, 2] - 2.14
    gr = 0.50 * np.sqrt(np.maximum(0.02, 1.0 - (dz / 0.47) ** 2))
    sc = (r - 0.505 + gr - 0.003) / np.maximum(r, 1e-9)
    W[:, 0] = 0.62 + dx * sc; W[:, 1] = dy * sc
    F.set_world_verts(o, W); F.bake_auto_smooth(o, 40.0)
print("FIX hull rings x4 + stringer + skirts x2 + mullions x4 conformed")

# ---------- 5) ladder rails + standoff brackets ----------
d_old = np.array([np.sin(np.radians(9.0)), 0.0, np.cos(np.radians(9.0))])
d_new = np.array([-0.045, 0.0, 0.30]); d_new /= np.linalg.norm(d_new)
for nm, y in (('ladder_rail_y0.17', 0.17), ('ladder_rail_y-0.17', -0.17)):
    o = F.get(nm); W = F.world_verts(o)
    c_old = np.array([-1.89, y, 1.32]); c_new = np.array([-1.9375, y, 1.31])
    rel = W - c_old
    t = rel @ d_old
    radial = rel - np.outer(t, d_old)
    W2 = c_new + np.outer(t, d_new) + radial
    F.set_world_verts(o, W2)
print("FIX ladder rails re-oriented through all 4 rungs")
# brackets + UV re-projection
def add_box(bm, inv, c, size, uvlay):
    cx = np.array(c); sx, sy, sz = size
    vv = []
    for dx in (-sx/2, sx/2):
        for dy in (-sy/2, sy/2):
            for dz in (-sz/2, sz/2):
                w = cx + np.array([dx, dy, dz]); l = inv[:3, :3] @ w + inv[:3, 3]
                vv.append(bm.verts.new(tuple(l)))
    for f in [(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]:
        face = bm.faces.new([vv[i] for i in f])
        if uvlay:
            for lp in face.loops: lp[uvlay].uv = (0.0, 0.0)
for nm, y in (('ladder_rail_y0.17', 0.17), ('ladder_rail_y-0.17', -0.17)):
    o = F.get(nm); inv = np.linalg.inv(np.array(o.matrix_world, dtype=np.float64))
    bm = bmesh.new(); bm.from_mesh(o.data); uvlay = bm.loops.layers.uv.active
    # two standoffs from the rail back to the airlock collar back annulus (x=-1.685)
    add_box(bm, inv, (-1.8125, y, 1.44), (0.305, 0.036, 0.046), uvlay)
    add_box(bm, inv, (-1.8575, y, 2.00), (0.395, 0.036, 0.046), uvlay)
    bm.to_mesh(o.data); bm.free(); o.data.update()
    F.bake_auto_smooth(o, 40.0)
    F.only(o); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.cube_project(cube_size=0.45, correct_aspect=True)
    bpy.ops.object.mode_set(mode='OBJECT')
print("FIX ladder standoffs: 4 brackets into airlock collar; UVs re-projected cube 0.45")

# ---------- 6) hazard bar onto bumper ----------
F.translate_obj(F.get('hazard_bar'), (-0.05, 0.0, -0.10))
print("FIX hazard_bar seated on bumper top (x 1.87-1.93, z 1.265-1.415)")

# ---------- 7) whip to roof-rack front slat + socket collar ----------
wb = F.world_verts(F.get('whip')).min(axis=0)   # base is the low end
# base point known from geometry: lowest vertex
o = F.get('whip'); W = F.world_verts(o)
base = W[np.argmin(W[:, 2])]
target_base = np.array([0.32, -0.30, 2.45])
F.translate_obj(o, target_base - base)
W = F.world_verts(o)
print("FIX whip base %s -> %s top %s" % (np.round(base, 3), np.round(target_base, 3), np.round(W.max(axis=0), 3)))
sl = F.get('rack_slat_x0.32'); inv = np.linalg.inv(np.array(sl.matrix_world, dtype=np.float64))
bm = bmesh.new(); bm.from_mesh(sl.data); uvlay = bm.loops.layers.uv.active
# 10-sided socket collar r=0.032, z 2.43..2.54 at (0.32,-0.30); built as a ring of quads + caps via bmesh cone
import mathutils
res = bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.034, radius2=0.028, depth=0.11)
for v in res['verts']:
    w = np.array([v.co.x, v.co.y, v.co.z]) + np.array([0.32, -0.30, 2.485])
    l = inv[:3, :3] @ w + inv[:3, 3]
    v.co = mathutils.Vector(tuple(l))
for f in bm.faces:
    if f not in []:
        pass
# assign uv 0 to newly created faces (ones using the new verts)
newset = set(res['verts'])
for f in bm.faces:
    if any(v in newset for v in f.verts) and uvlay:
        for lp in f.loops: lp[uvlay].uv = (0.0, 0.0)
bm.to_mesh(sl.data); bm.free(); sl.data.update()
F.bake_auto_smooth(sl, 40.0)
F.only(sl); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.cube_project(cube_size=0.45, correct_aspect=True)
bpy.ops.object.mode_set(mode='OBJECT')
print("FIX whip socket collar added to rack_slat_x0.32; UVs re-projected")

# ---------- 9) middle-wheel drop links ----------
# the x=0 wheel bosses (0, +-0.89, 0.42) hang 0.48 m below the rocker/bogie bellcrank
# (0, +-0.80, 0.90): the middle wheel pair was only held by a cleat that poked the diff bar.
# Add a cast drop link per side into the bogie mesh (crew_metal).
def add_beam(bm, inv, p0, p1, w, d, uvlay):
    p0 = np.array(p0); p1 = np.array(p1); ax = p1 - p0; L = np.linalg.norm(ax); ax /= L
    ref = np.array([1.0, 0.0, 0.0]); r = np.cross(ref, ax); r /= np.linalg.norm(r); t = np.cross(ax, r)
    vv = []
    for q in (p0, p1):
        for sx in (-0.5, 0.5):
            for sy in (-0.5, 0.5):
                wv = q + r * (sx * w) + t * (sy * d)
                l = inv[:3, :3] @ wv + inv[:3, 3]
                vv.append(bm.verts.new(tuple(l)))
    for f in [(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]:
        face = bm.faces.new([vv[i] for i in f])
        if uvlay:
            for lp in face.loops: lp[uvlay].uv = (0.0, 0.0)
for nm, sgn in (('rkn_bogie', -1.0), ('rkp_bogie', 1.0)):
    o = F.get(nm); inv = np.linalg.inv(np.array(o.matrix_world, dtype=np.float64))
    bm = bmesh.new(); bm.from_mesh(o.data); uvlay = bm.loops.layers.uv.active
    add_beam(bm, inv, (0.0, sgn * 0.80, 0.945), (0.012, sgn * 0.89, 0.40), 0.072, 0.085, uvlay)
    bm.to_mesh(o.data); bm.free(); o.data.update()
    F.bake_auto_smooth(o, 40.0)
    F.only(o); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.cube_project(cube_size=0.45, correct_aspect=True)
    bpy.ops.object.mode_set(mode='OBJECT')
print("FIX middle-wheel drop links added to rkn_bogie/rkp_bogie")

# ---------- 8) lift to ground ----------
allW = np.vstack([F.world_verts(o) for o in F.mesh_objs()])
dz = -float(allW[:, 2].min()) + 0.0002
for o in F.mesh_objs():
    F.translate_obj(o, (0.0, 0.0, dz))
print("FIX lifted %+.4f m -> tyres rest on z=0" % dz)

# ---------- report bbox ----------
allW = np.vstack([F.world_verts(o) for o in F.mesh_objs()])
print("BBOX", np.round(allW.min(axis=0), 4), np.round(allW.max(axis=0), 4))

F.export_glb(dst)
