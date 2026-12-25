"""Blender-side reconstruction helpers: deterministic primitives in the import frame
(world coordinates of the imported scene) + extraction back to glTF-local primitives."""
import bpy, bmesh, math
import numpy as np
from mathutils import Vector, Matrix
from glbpatch import CINV

# ---------------- primitives (numpy; return (verts Nx3, faces list of tuples)) ----------------
def box(c, s):
    cx, cy, cz = c; sx, sy, sz = s
    x0, x1 = cx - sx/2, cx + sx/2; y0, y1 = cy - sy/2, cy + sy/2; z0, z1 = cz - sz/2, cz + sz/2
    v = np.array([[x0,y0,z0],[x1,y0,z0],[x1,y1,z0],[x0,y1,z0],
                  [x0,y0,z1],[x1,y0,z1],[x1,y1,z1],[x0,y1,z1]], float)
    f = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    return v, f

def _frame(axis):
    a = np.array(axis, float); a /= np.linalg.norm(a)
    ref = np.array([0,0,1.0]) if abs(a[2]) < 0.9 else np.array([1.0,0,0])
    u = np.cross(a, ref); u /= np.linalg.norm(u)
    w = np.cross(a, u)
    return a, u, w

def cyl(p0, p1, r, n=16, caps=True, r1=None):
    p0 = np.array(p0, float); p1 = np.array(p1, float)
    a, u, w = _frame(p1 - p0)
    if r1 is None: r1 = r
    ang = np.arange(n) * 2 * math.pi / n
    ring = np.cos(ang)[:, None] * u[None, :] + np.sin(ang)[:, None] * w[None, :]
    v0 = p0 + ring * r; v1 = p1 + ring * r1
    verts = np.vstack([v0, v1])
    faces = []
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
    if caps:
        if r > 1e-9: faces.append(tuple(range(n - 1, -1, -1)))
        if r1 > 1e-9: faces.append(tuple(range(n, 2 * n)))
    return verts, faces

def lathe(center, profile, n=24, axis='y'):
    """profile: list of (r, h) along +axis (h may be arbitrary), revolved about axis through center."""
    cx, cy, cz = center
    ang = np.arange(n) * 2 * math.pi / n
    ca, sa = np.cos(ang), np.sin(ang)
    rings = []
    verts = []
    for r, h in profile:
        if abs(r) < 1e-9:
            rings.append([len(verts)])
            verts.append([cx, cy + (h if axis == 'y' else 0), cz] if axis == 'y' else
                         ([cx + (h if axis == 'x' else 0), cy, cz] if axis == 'x' else [cx, cy, cz + h]))
        else:
            ids = []
            for i in range(n):
                if axis == 'y': p = [cx + r * ca[i], cy + h, cz + r * sa[i]]
                elif axis == 'x': p = [cx + h, cy + r * ca[i], cz + r * sa[i]]
                else: p = [cx + r * ca[i], cy + r * sa[i], cz + h]
                ids.append(len(verts)); verts.append(p)
            rings.append(ids)
    faces = []
    for k in range(len(rings) - 1):
        A, B = rings[k], rings[k + 1]
        if len(A) == 1 and len(B) == 1: continue
        for i in range(n):
            j = (i + 1) % n
            if len(A) == 1: faces.append((A[0], B[j], B[i]))
            elif len(B) == 1: faces.append((A[i], A[j], B[0]))
            else: faces.append((A[i], A[j], B[j], B[i]))
    return np.array(verts, float), faces

def torus(center, axis, R, r, maj=16, mino=6):
    c = np.array(center, float)
    a, u, w = _frame(axis)
    verts = []
    for i in range(maj):
        th = 2 * math.pi * i / maj
        radial = math.cos(th) * u + math.sin(th) * w
        ctr = c + radial * R
        for j in range(mino):
            ph = 2 * math.pi * j / mino
            verts.append(ctr + radial * (r * math.cos(ph)) + a * (r * math.sin(ph)))
    faces = []
    for i in range(maj):
        for j in range(mino):
            a0 = i * mino + j; a1 = ((i + 1) % maj) * mino + j
            b0 = i * mino + (j + 1) % mino; b1 = ((i + 1) % maj) * mino + (j + 1) % mino
            faces.append((a0, a1, b1, b0))
    return np.array(verts, float), faces

def ring_band(center, r_in, r_out, h0, h1, n=24, axis='y'):
    """annular solid: rectangle (r_in..r_out) x (h0..h1) revolved."""
    prof = [(r_out, h0), (r_out, h1), (r_in, h1), (r_in, h0), (r_out, h0)]
    return lathe(center, prof, n, axis)

def tube_path(pts, r, n=10, caps=True):
    """circular tube along a polyline with mitered joints."""
    pts = [np.array(p, float) for p in pts]
    rings = []; verts = []
    m = len(pts)
    for i in range(m):
        if i == 0: t = pts[1] - pts[0]
        elif i == m - 1: t = pts[-1] - pts[-2]
        else:
            a = pts[i] - pts[i - 1]; b = pts[i + 1] - pts[i]
            a /= np.linalg.norm(a); b /= np.linalg.norm(b)
            t = a + b
            if np.linalg.norm(t) < 1e-6: t = a
        a, u, w = _frame(t)
        ang = np.arange(n) * 2 * math.pi / n
        ring = []
        for k in range(n):
            p = pts[i] + r * (math.cos(ang[k]) * u + math.sin(ang[k]) * w)
            ring.append(len(verts)); verts.append(p)
        rings.append(ring)
    faces = []
    for i in range(m - 1):
        A, B = rings[i], rings[i + 1]
        for k in range(n):
            j = (k + 1) % n
            faces.append((A[k], A[j], B[j], B[k]))
    if caps:
        faces.append(tuple(reversed(rings[0])))
        faces.append(tuple(rings[-1]))
    return np.array(verts, float), faces

def merge(parts):
    """parts: list of (verts, faces) -> single (verts, faces)"""
    V = []; F = []
    for v, f in parts:
        off = len(V)
        V.extend(np.asarray(v, float).tolist())
        F.extend([tuple(i + off for i in face) for face in f])
    return np.array(V, float), F

def xform(part, M3, t):
    v, f = part
    return (np.asarray(v, float) @ np.asarray(M3, float).T + np.asarray(t, float), f)

# ---------------- Blender object -> corner-normal mesh ----------------
def make_object(parts, angle=35.0):
    verts, faces = merge(parts)
    me = bpy.data.meshes.new('rsb_tmp')
    me.from_pydata([tuple(p) for p in verts], [], [tuple(int(i) for i in f) for f in faces])
    me.update()
    ob = bpy.data.objects.new('rsb_tmp', me)
    bpy.context.scene.collection.objects.link(ob)
    for o in bpy.context.selected_objects: o.select_set(False)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle))
    return ob

def extract_prims_world(ob, mat_groups=None):
    """Extract triangles from a Blender mesh object whose vertices are in WORLD (import-frame)
    coordinates and whose matrix_world is identity. Returns list of dicts with world-frame
    pos/nrm and material slot index groups: [{'mat_idx': i, 'pos':..., 'nrm':..., 'uv':..., 'idx':...}]"""
    me = ob.data
    me.calc_loop_triangles()
    cn = me.corner_normals
    # gather loops per material
    per = {}
    for tri in me.loop_triangles:
        mi = tri.material_index if mat_groups is None else mat_groups[tri.material_index]
        per.setdefault(mi, []).append(tri)
    out = []
    for mi, tris in sorted(per.items()):
        vmap = {}; pos = []; nrm = []; uv = []; idx = []
        for tri in tris:
            for li in tri.loops:
                vi = me.loops[li].vertex_index
                p = me.vertices[vi].co
                n = cn[li].vector
                key = (round(p.x, 5), round(p.y, 5), round(p.z, 5), round(n.x, 3), round(n.y, 3), round(n.z, 3))
                k = vmap.get(key)
                if k is None:
                    k = len(pos); vmap[key] = k
                    pos.append((p.x, p.y, p.z)); nrm.append((n.x, n.y, n.z))
                    uv.append((0.0, 0.0))
                idx.append(k)
        out.append(dict(mat_idx=mi, pos=np.array(pos), nrm=np.array(nrm), uv=None, idx=np.array(idx)))
    return out

def world_to_gltf_local(pos_w, nrm_w, M_node_b):
    """Convert world (import-frame Blender) arrays to glTF-local coords for a node whose
    Blender-frame world matrix is M_node_b (4x4)."""
    Minv = np.linalg.inv(M_node_b)
    R = M_node_b[:3, :3]
    Rinv = np.linalg.inv(R)
    p_l = pos_w @ Minv[:3, :3].T + Minv[:3, 3]
    n_l = nrm_w @ Rinv.T
    n_l /= np.maximum(np.linalg.norm(n_l, axis=1, keepdims=True), 1e-12)
    return p_l @ CINV.T, n_l @ CINV.T

def dedup_prim(pos, nrm, uv, idx):
    """Re-index a triangle soup with (pos,nrm,uv) dedup; returns pos,nrm,uv,idx."""
    key = np.round(np.concatenate([pos * 1e5, nrm * 1e3] + ([uv * 1e4] if uv is not None else []), axis=1)).astype(np.int64)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    return pos[first], nrm[first], (uv[first] if uv is not None else None), inv[idx]
