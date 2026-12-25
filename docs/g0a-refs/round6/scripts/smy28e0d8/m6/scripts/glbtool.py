# Shared helpers: edit an imported GLB in place (world-space geometry edits) and export.
import bpy, bmesh, math
from mathutils import Vector, Matrix

def reset_import(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)

def export_glb(path):
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_yup=True, export_apply=True)

def obj(name):
    return bpy.data.objects[name]

def _local(objj, p):
    return objj.matrix_world.inverted() @ Vector(p)

def _orient(verts, faces):
    """Flip all faces if the closed shell's signed volume is negative (inward winding)."""
    vol = 0.0
    for f in faces:
        if len(f) == 3:
            a, b, c = (Vector(verts[i]) for i in f)
            vol += a.dot(b.cross(c))
        else:
            a = Vector(verts[f[0]])
            for k in range(1, len(f)-1):
                b = Vector(verts[f[k]]); c = Vector(verts[f[k+1]])
                vol += a.dot(b.cross(c))
    if vol < 0:
        faces = [tuple(reversed(f)) for f in faces]
    return verts, faces

def ensure_mat(objj, mat_name):
    for i, ms in enumerate(objj.material_slots):
        if ms.material and ms.material.name == mat_name:
            return i
    mat = bpy.data.materials.get(mat_name)
    if mat is None:
        raise KeyError("material not found: " + mat_name)
    objj.data.materials.append(mat)
    return len(objj.data.materials) - 1

# ---------------------------------------------------------------- primitives (world coords)
def box(c, s, rotz=0.0):
    """Axis-aligned (or z-rotated) box centered at c with size s -> (verts, faces)."""
    cx, cy, cz = c; sx, sy, sz = s
    vs = []
    for dz in (-0.5, 0.5):
        for dy in (-0.5, 0.5):
            for dx in (-0.5, 0.5):
                x, y, z = dx*sx, dy*sy, dz*sz
                if rotz:
                    ca, sa = math.cos(rotz), math.sin(rotz)
                    x, y = x*ca - y*sa, x*sa + y*ca
                vs.append((cx+x, cy+y, cz+z))
    fs = [(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    return _orient(vs, fs)

def box_between(p0, p1, w, h, up=(0,0,1)):
    """Beam with rectangular section w (side) x h (up) from p0 to p1."""
    p0 = Vector(p0); p1 = Vector(p1); d = p1 - p0
    L = d.length
    if L < 1e-9: return [], []
    z = Vector(up)
    if abs(d.normalized().dot(z.normalized())) > 0.999:
        z = Vector((0,1,0))
    side = d.cross(z).normalized()
    upv = side.cross(d.normalized()).normalized()
    vs = []
    for a in (-0.5, 0.5):
        for b in (-0.5, 0.5):
            for e in (0.0, 1.0):
                p = p0 + d*e + side*(w*a) + upv*(h*b)
                vs.append(tuple(p))
    fs = [(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    return _orient(vs, fs)

def tube(points, r, nseg=10, closed_ends=True):
    """Round tube swept along polyline points (list of 3-tuples), world coords."""
    pts = [Vector(p) for p in points]
    n = len(pts)
    tangents = []
    for i in range(n):
        if i == 0: t = pts[1] - pts[0]
        elif i == n-1: t = pts[-1] - pts[-2]
        else: t = (pts[i+1] - pts[i-1])
        tangents.append(t.normalized())
    # parallel transport frame
    ref = Vector((0,0,1)) if abs(tangents[0].z) < 0.9 else Vector((1,0,0))
    u = tangents[0].cross(ref).normalized()
    vs = []
    rings = []
    prev_t = tangents[0]
    for i in range(n):
        t = tangents[i]
        # transport u
        axis = prev_t.cross(t)
        if axis.length > 1e-8:
            ang = prev_t.angle(t)
            u = Matrix.Rotation(ang, 3, axis.normalized()) @ u
        u = (u - t * u.dot(t)).normalized()
        v = t.cross(u).normalized()
        ring = []
        for k in range(nseg):
            a = 2*math.pi*k/nseg
            p = pts[i] + u*(r*math.cos(a)) + v*(r*math.sin(a))
            ring.append(len(vs)); vs.append(tuple(p))
        rings.append(ring)
        prev_t = t
    fs = []
    for i in range(n-1):
        for k in range(nseg):
            a, b = rings[i][k], rings[i][(k+1) % nseg]
            c, d = rings[i+1][(k+1) % nseg], rings[i+1][k]
            fs.append((a, b, c, d))
    if closed_ends:
        # caps as fans
        for ring, flip in ((rings[0], True), (rings[-1], False)):
            ctr = Vector((0,0,0))
            for idx in ring: ctr += Vector(vs[idx])
            ctr = ctr / nseg
            ci = len(vs); vs.append(tuple(ctr))
            for k in range(nseg):
                a, b = ring[k], ring[(k+1) % nseg]
                fs.append((ci, b, a) if flip else (ci, a, b))
    return _orient(vs, fs)

def lathe(profile, nseg=48, center=(0,0,0), close_ends=True):
    """Revolve profile [(r,z), ...] about Z at center.  Profile order: bottom->top along outer surface."""
    cx, cy, cz = center
    vs = []; rings = []
    for (r, z) in profile:
        ring = []
        if r < 1e-9:
            ring = [len(vs)]*nseg; vs.append((cx, cy, cz+z))
        else:
            for k in range(nseg):
                a = 2*math.pi*k/nseg
                ring.append(len(vs)); vs.append((cx + r*math.cos(a), cy + r*math.sin(a), cz + z))
        rings.append(ring)
    fs = []
    for i in range(len(rings)-1):
        ra, rb = rings[i], rings[i+1]
        for k in range(nseg):
            k2 = (k+1) % nseg
            a, b, c, d = ra[k], ra[k2], rb[k2], rb[k]
            if a == b and c == d: continue
            if a == b: fs.append((a, c, d))
            elif c == d: fs.append((a, b, c))
            else: fs.append((a, b, c, d))
    return _orient(vs, fs)

def annulus(r_in, r_out, z0, z1, center=(0,0,0), nseg=48, chamfer=0.0):
    """Closed rectangular-section ring (band). Optional chamfer on outer top & outer bottom edges."""
    c = chamfer
    if c > 0:
        prof = [(r_in, z0), (r_out - c, z0), (r_out, z0 + c), (r_out, z1 - c), (r_out - c, z1), (r_in, z1)]
    else:
        prof = [(r_in, z0), (r_out, z0), (r_out, z1), (r_in, z1)]
    # revolve -> need closing between last and first profile point (r_in side)
    cx, cy, cz = center
    vs = []; rings = []
    for (r, z) in prof:
        ring = []
        for k in range(nseg):
            a = 2*math.pi*k/nseg
            ring.append(len(vs)); vs.append((cx + r*math.cos(a), cy + r*math.sin(a), cz + z))
        rings.append(ring)
    fs = []
    m = len(rings)
    for i in range(m):
        ra, rb = rings[i], rings[(i+1) % m]
        for k in range(nseg):
            k2 = (k+1) % nseg
            fs.append((ra[k], ra[k2], rb[k2], rb[k]))
    return _orient(vs, fs)

# ---------------------------------------------------------------- mesh merge into object
def add_geom(objj, parts, smooth_angle=None):
    """parts: list of (verts_world, faces, mat_name). Merges into objj's mesh."""
    bm = bmesh.new(); bm.from_mesh(objj.data)
    Minv = objj.matrix_world.inverted()
    uvl = bm.loops.layers.uv.verify()
    for verts, faces, mat_name in parts:
        mi = ensure_mat(objj, mat_name)
        bvs = []
        for p in verts:
            bvs.append(bm.verts.new(Minv @ Vector(p)))
        bm.verts.ensure_lookup_table()
        for f in faces:
            try:
                face = bm.faces.new([bvs[i] for i in f])
            except ValueError:
                continue
            face.material_index = mi
            face.smooth = (smooth_angle is not None)
            wv = [Vector(verts[i]) for i in f]
            nrm = _face_normal(wv)
            for lp, p in zip(face.loops, wv):
                lp[uvl].uv = _box_uv(p, nrm)
    if smooth_angle is not None:
        bm.normal_update()
        for e in bm.edges:
            if len(e.link_faces) == 2:
                ang = e.calc_face_angle(0.0)
                e.smooth = ang < math.radians(smooth_angle)
    bm.to_mesh(objj.data)
    bm.free()
    objj.data.update()

def edit_obj(objj, fn):
    """Run fn(bm, Minv) on objj's mesh in a single bmesh session."""
    bm = bmesh.new(); bm.from_mesh(objj.data)
    Minv = objj.matrix_world.inverted()
    fn(bm, Minv)
    bm.to_mesh(objj.data)
    bm.free()
    objj.data.update()

def faces_in_bbox(bm, mn, mx, Minv, tol=1e-4):
    """Faces whose local vertices transformed to world all lie inside world bbox."""
    out = []
    for f in bm.faces:
        ok = True
        for v in f.verts:
            w = Minv.inverted() @ v.co
            for i in range(3):
                if w[i] < mn[i] - tol or w[i] > mx[i] + tol:
                    ok = False; break
            if not ok: break
        if ok: out.append(f)
    return out

def delete_faces(bm, faces):
    bmesh.ops.delete(bm, geom=faces, context='FACES')

def _box_uv(p, n, scale=0.5):
    ax = max(range(3), key=lambda i: abs(n[i]))
    if ax == 0: return (p[1] * scale + 0.5, p[2] * scale + 0.5)
    if ax == 1: return (p[0] * scale + 0.5, p[2] * scale + 0.5)
    return (p[0] * scale + 0.5, p[1] * scale + 0.5)

def _face_normal(vs):
    a = Vector(vs[0]); n = Vector((0, 0, 0))
    for k in range(1, len(vs) - 1):
        n += (Vector(vs[k]) - a).cross(Vector(vs[k+1]) - a)
    return n

def replace_mesh_local(objj, verts, faces, mat_name, smooth_angle=None, uv=True):
    bm = bmesh.new()
    bvs = [bm.verts.new(v) for v in verts]
    uvl = bm.loops.layers.uv.new("UVMap") if uv else None
    for f in faces:
        face = bm.faces.new([bvs[i] for i in f])
        face.smooth = (smooth_angle is not None)
        if uvl is not None:
            wv = [objj.matrix_world @ Vector(verts[i]) for i in f]
            nrm = _face_normal(wv)
            for lp, p in zip(face.loops, wv):
                lp[uvl].uv = _box_uv(p, nrm)
    bm.normal_update()
    if smooth_angle is not None:
        for e in bm.edges:
            if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(smooth_angle):
                e.smooth = False
    bm.to_mesh(objj.data); bm.free()
    objj.data.materials.clear()
    objj.data.materials.append(bpy.data.materials[mat_name])
    objj.data.update()

def scale_mesh_local(objj, axis, factor, pivot=0.0):
    for v in objj.data.vertices:
        v.co[axis] = pivot + (v.co[axis] - pivot) * factor
    objj.data.update()

def replace_mesh_world(objj, verts, faces, mat_name, smooth_angle=None):
    Minv = objj.matrix_world.inverted()
    lv = [tuple(Minv @ Vector(p)) for p in verts]
    return replace_mesh_local(objj, lv, faces, mat_name, smooth_angle)

def translate_mesh_local(objj, axis, delta):
    for v in objj.data.vertices:
        v.co[axis] += delta
    objj.data.update()

def recalc_normals(objj):
    bm = bmesh.new(); bm.from_mesh(objj.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(objj.data); bm.free()
    objj.data.update()
