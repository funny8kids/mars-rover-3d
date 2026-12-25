# WP-M1 · roadster repair:
#  A) wheels: solid tyre + buried rim/spokes -> rebuild tyre as a crowned annulus (bore r=.25),
#     rebuild rim as a dished barrel (lip r=.21-.245, bore r=.105), shift the 5 spokes +85 mm outboard
#     so they cross the rim face from hub to lip (they were fully buried inside the solid rim/tyre).
#  B) splitter floats 84 mm under the nose -> add 4 struts (0.03x0.07x0.11) tying splitter to hull floor.
#  C) shut lines: line_hood floats 24 mm above the hood & its ends overhang the curved shoulder ->
#     shorten to 1.30 m and seat at z=.772; line_deck is buried 17 mm under the deck -> raise +27 mm;
#     line_door_x+-.9 are buried inside the body side -> conform each vertex onto the body side surface.
#  D) mirrors float 130 mm off the body -> drop to the shoulder (z .80) and stretch the stalk to reach
#     into the body side.
#  E) Starman pokes 35 cm through the glass roof & 4.5 cm through the side glass -> scale 0.72 about
#     (0.42, 0.10, 1.03) and drop 0.27 m so the figure sits inside the cabin.
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy, bmesh
import fixlib as F

argv = sys.argv[sys.argv.index('--') + 1:]
src, dst = argv[0], argv[1]
F.import_glb(src)

# ---------- body loft section (from tools/blender/build_roadster.py body stations) ----------
BODY_ST = [(-2.34, 0.52, 0.34, 0.62, 0.14), (-2.16, 0.72, 0.30, 0.70, 0.18),
           (-1.70, 0.84, 0.28, 0.76, 0.20), (-1.05, 0.90, 0.26, 0.80, 0.22),
           (-0.30, 0.93, 0.25, 0.83, 0.24), (0.45, 0.94, 0.25, 0.84, 0.24),
           (1.20, 0.92, 0.27, 0.83, 0.22), (1.78, 0.86, 0.30, 0.80, 0.20),
           (2.16, 0.74, 0.34, 0.74, 0.16), (2.34, 0.56, 0.38, 0.62, 0.12)]
def body_surface_x(y, z):
    for i in range(len(BODY_ST) - 1):
        y0, hw0, zlo0, zhi0, cr0 = BODY_ST[i]; y1, hw1, zlo1, zhi1, cr1 = BODY_ST[i + 1]
        if y0 <= y <= y1:
            t = (y - y0) / (y1 - y0)
            hw = hw0 + t * (hw1 - hw0); zlo = zlo0 + t * (zlo1 - zlo0)
            zhi = zhi0 + t * (zhi1 - zhi0); cr = cr0 + t * (cr1 - cr0)
            cr = max(0.005, min(cr, hw * 0.9, (zhi - zlo) * 0.45))
            zc = 0.5 * (zlo + zhi); hz = 0.5 * (zhi - zlo)
            if z >= zhi - cr:
                dz = min(cr, z - (zc + hz - cr)); return (hw - cr) + np.sqrt(max(0.0, cr * cr - dz * dz))
            if z <= zlo + cr:
                dz = min(cr, (zc - hz + cr) - z); return (hw - cr) + np.sqrt(max(0.0, cr * cr - dz * dz))
            return hw
    raise ValueError((y, z))

# ---------- A) wheels ----------
def revolve_mesh(name, profile, segs, axis='X', center=(0.0, 0.0, 0.0), out_sign=1, obj=None):
    """Closed solid of revolution. profile = [(axial, radius)] closed loop."""
    prof = np.array(profile, dtype=np.float64)
    n = len(prof)
    ang = np.linspace(0, 2 * np.pi, segs, endpoint=False)
    ca, sa = np.cos(ang), np.sin(ang)
    V = []
    for a, r in prof:
        if axis == 'X':
            V += [(center[0] + out_sign * a, center[1] + r * ca[k], center[2] + r * sa[k]) for k in range(segs)]
        else:  # local Z axis
            V += [(r * ca[k], r * sa[k], out_sign * a) for k in range(segs)]
    V = np.array(V)
    faces = []
    for i in range(n):
        j = (i + 1) % n
        for k in range(segs):
            k2 = (k + 1) % segs
            faces.append((i * segs + k, i * segs + k2, j * segs + k2, j * segs + k))
    return V, faces

def replace_mesh_world(obj, Vw, faces, angle):
    mw = np.array(obj.matrix_world, dtype=np.float64); inv = np.linalg.inv(mw)
    Vl = Vw @ inv[:3, :3].T + inv[:3, 3]
    mat = obj.data.materials[0] if obj.data.materials else None
    me = bpy.data.meshes.new(obj.name + "_mesh")
    me.from_pydata([tuple(v) for v in Vl], [], [tuple(f) for f in faces])
    me.update()
    if mat: me.materials.append(mat)
    old = obj.data
    obj.data = me
    if old.users == 0: bpy.data.meshes.remove(old)
    F.bake_auto_smooth(obj, angle)

TYRE_PROF = [(-0.175, 0.250), (-0.186, 0.262), (-0.190, 0.305), (-0.163, 0.374), (-0.090, 0.409),
             (0.0, 0.420), (0.090, 0.409), (0.163, 0.374), (0.190, 0.305), (0.186, 0.262), (0.175, 0.250)]
RIM_PROF = [(-0.100, 0.105), (-0.100, 0.260), (0.140, 0.260), (0.200, 0.245), (0.200, 0.210),
            (0.130, 0.175), (0.110, 0.105)]
RIM_UV_TILE = 0.22
for (wx, wy) in ((0.92, -1.50), (-0.92, -1.50), (0.92, 1.55), (-0.92, 1.55)):
    s = 1 if wx > 0 else -1
    tname = "tyre_%g_%g" % (wx, wy)
    rname = "rim_%g_%g" % (wx, wy)
    to = F.get(tname); ro = F.get(rname)
    Vw, faces = revolve_mesh(tname, TYRE_PROF, 20, axis='X', center=(wx, wy, 0.42))
    replace_mesh_world(to, Vw, faces, 46.0)
    # rim: build in world then replace (object has translation+Ry90, local z = world +x)
    Vw, faces = revolve_mesh(rname, RIM_PROF, 20, axis='X', center=(wx, wy, 0.42), out_sign=s)
    replace_mesh_world(ro, Vw, faces, 40.0)
    # re-project the rim UVs the same way the builder did (uv_cube tile)
    F.only(ro)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.cube_project(cube_size=RIM_UV_TILE, correct_aspect=True)
    bpy.ops.object.mode_set(mode='OBJECT')
    # shift spokes outboard onto the rim face
    for i in range(5):
        so = F.get("spoke_%g_%g_%d" % (wx, wy, i))
        F.translate_obj(so, (s * 0.085, 0.0, 0.0))
    print("FIX wheel %g %g  tyre/rim rebuilt, 5 spokes +%.3f x" % (wx, wy, s * 0.085))

# ---------- B) splitter struts ----------
sp = F.get('splitter')
bm = bmesh.new(); bm.from_mesh(sp.data)
mw = np.array(sp.matrix_world, dtype=np.float64); inv = np.linalg.inv(mw)
uvlay = bm.loops.layers.uv.active
def add_box(bm, c, size):
    cx = np.array(c); sx, sy, sz = size
    vv = []
    for dx in (-sx/2, sx/2):
        for dy in (-sy/2, sy/2):
            for dz in (-sz/2, sz/2):
                w = cx + np.array([dx, dy, dz])
                l = inv[:3, :3] @ w + inv[:3, 3]
                vv.append(bm.verts.new(tuple(l)))
    idx = [(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    for f in idx:
        face = bm.faces.new([vv[i] for i in f])
        if uvlay:
            for lp in face.loops: lp[uvlay].uv = (0.0, 0.0)
for sx in (-0.40, 0.40, -0.14, 0.14):
    add_box(bm, (sx, -2.24, 0.29), (0.03, 0.07, 0.11))
bm.to_mesh(sp.data); bm.free(); sp.data.update()
print("FIX splitter +4 struts to hull floor")

# ---------- C) shut lines ----------
# rebuild both cross-car shut lines as clean 3.5 mm-chamfer bars (the authored 6 mm bevel on a
# 12 mm thick bar clamps to a knife edge: 16 nm edges + slivers under 1e-12 m2).
def box_mesh(sx, sy, sz, bevel, bsegs=1):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts[:])
    edges = []
    for e in bm.edges:
        if len(e.link_faces) < 2 or e.calc_face_angle() > math.radians(28):
            edges.append(e)
    if edges:
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=bsegs, profile=0.72,
                        affect='EDGES', clamp_overlap=True)
    bm.verts.index_update()
    V = np.array([v.co[:] for v in bm.verts]); Fcs = [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free()
    return V, Fcs
import bmesh
def rebuild_line(nm, sy, sz, center):
    o = F.get(nm)
    V, Fcs = box_mesh(1.30 if nm == 'line_hood' else 1.52, sy, sz, 0.0035, 1)
    mw = np.array(o.matrix_world, dtype=np.float64); inv = np.linalg.inv(mw)
    Vw = V + np.asarray(center)
    Vl = Vw @ inv[:3, :3].T + inv[:3, 3]
    mat = list(o.data.materials)
    me = bpy.data.meshes.new(o.name + "_m")
    me.from_pydata([tuple(x) for x in Vl], [], Fcs); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()
    for m in mat: me.materials.append(m)
    old = o.data; o.data = me
    if old.users == 0: bpy.data.meshes.remove(old)
    F.bake_auto_smooth(o, 42.0)
    F.only(o); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.cube_project(cube_size=0.30, correct_aspect=True)
    bpy.ops.object.mode_set(mode='OBJECT')
rebuild_line('line_hood', 0.022, 0.012, (0.0, -1.52, 0.7691))
rebuild_line('line_deck', 0.022, 0.012, (0.0, 1.42, 0.8216))
print("FIX line_hood/line_deck rebuilt as clean 1.30/1.52 x 0.022 x 0.012 bars with 3.5 mm chamfer, seated")
for nm in ('line_door_x0.9', 'line_door_x-0.9'):
    o = F.get(nm); W = F.world_verts(o)
    for k in range(len(W)):
        x, y, z = W[k]
        s = 1.0 if x > 0 else -1.0
        surf = body_surface_x(y, z)
        W[k, 0] = s * (surf - 0.007 + (abs(x) - 0.90))
    F.set_world_verts(o, W)
    F.bake_auto_smooth(o, 42.0)
print("FIX line_door x+-0.9 conformed onto body side")

# ---------- D) mirrors ----------
for s in (-1, 1):
    mo = F.get('mirror_x%g' % (s * 0.98))
    F.translate_obj(mo, (0.0, 0.0, -0.16))
    so = F.get('mirror_stay_x%g' % (s * 0.98)); W = F.world_verts(so)
    c = W.mean(axis=0)
    W[:, 0] = s * 0.87 + (W[:, 0] - c[0]) * (0.26 / 0.16)
    W[:, 2] -= 0.14
    F.set_world_verts(so, W)
print("FIX mirrors dropped to z=0.80, stalks stretched into body side")

# ---------- E) Starman ----------
C = np.array([0.42, 0.10, 1.03]); SC = 0.72; DZ = np.array([0.0, 0.0, -0.27])
for nm in ('star_torso', 'star_helm', 'star_visor', 'star_arm_l', 'star_arm_r', 'star_leg_l', 'star_leg_r'):
    o = F.get(nm); W = F.world_verts(o)
    W = C + SC * (W - C) + DZ
    F.set_world_verts(o, W)
# seat the helmet into the torso collar (it hovered ~1 mm above the shoulder originally)
for nm in ('star_helm', 'star_visor'):
    o = F.get(nm); F.translate_obj(o, (0.0, 0.0, -0.026))
print("FIX Starman scaled 0.72 about seat and dropped 0.27 m into the cabin; helm seated -26 mm")

F.export_glb(dst)
