# rsbfix.py — shared deterministic geometry helpers for m12 / WP-M10 fixes (Blender 5.2 headless).
# Works on an imported GLB: world-space component edits that preserve node TRS and custom normals,
# plus procedural parts (lathe / tube / torus / box / rod) appended or replacing a node's mesh.
import bpy, bmesh, math, os, sys, json
import numpy as np
from mathutils import Vector, Matrix

# ────────────────────────────── scene io ──────────────────────────────
def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def import_glb(path):
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(path))
    return {o.name: o for o in bpy.data.objects if o.type == 'MESH'}

def export_glb(path):
    path = os.path.abspath(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.object.select_all(action='SELECT')
    r = bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_yup=True, export_apply=True,
                                  export_animations=False, export_skins=False, export_morph=False,
                                  export_cameras=False, export_lights=False)
    assert r == {'FINISHED'} and os.path.getsize(path) > 0, 'export failed'
    print('EXPORTED', path, os.path.getsize(path))

# ────────────────────────────── math ──────────────────────────────
def rot_x(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], float)

def rot_y(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], float)

def rot_z(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], float)

def frame_from_z(origin, zdir, xhint=(1, 0, 0)):
    z = np.array(zdir, float); z /= np.linalg.norm(z)
    x = np.array(xhint, float)
    x = x - z * np.dot(x, z)
    if np.linalg.norm(x) < 1e-6:
        x = np.array([0, 1, 0.0]); x = x - z * np.dot(x, z)
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    M = np.eye(4)
    M[:3, 0] = x; M[:3, 1] = y; M[:3, 2] = z; M[:3, 3] = origin
    return M

def xf(M, verts):
    V = np.array(verts, float)
    return (M[:3, :3] @ V.T).T + M[:3, 3]

# ────────────────────────────── geometry generators (local coords, closed solids) ──────────────────────────────
def bm_recalc(verts, faces):
    bm = bmesh.new()
    bv = [bm.verts.new(tuple(v)) for v in verts]
    bm.verts.ensure_lookup_table()
    for f in faces:
        try:
            bm.faces.new([bv[i] for i in f])
        except ValueError:
            pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.verts.index_update()
    V = np.array([v.co[:] for v in bm.verts])
    F = [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free()
    return V, F

def gen_lathe(profile, segs=32, closed=False):
    verts = []; rings = []
    for (r, z) in profile:
        if abs(r) < 1e-9:
            rings.append([len(verts)]); verts.append((0.0, 0.0, z))
        else:
            idx = []
            for k in range(segs):
                a = 2 * math.pi * k / segs
                idx.append(len(verts)); verts.append((r * math.cos(a), r * math.sin(a), z))
            rings.append(idx)
    faces = []
    npairs = len(profile) if closed else len(profile) - 1
    for i in range(npairs):
        a = rings[i]; b = rings[(i + 1) % len(profile)]
        if len(a) == 1 and len(b) == 1:
            continue
        if len(a) == 1:
            for k in range(segs):
                faces.append((a[0], b[k], b[(k + 1) % segs]))
        elif len(b) == 1:
            for k in range(segs):
                faces.append((a[k], a[(k + 1) % segs], b[0]))
        else:
            for k in range(segs):
                k2 = (k + 1) % segs
                faces.append((a[k], a[k2], b[k2], b[k]))
    return bm_recalc(verts, faces)

def gen_cyl(r, h, segs=24, bevel=0.0):
    b = min(bevel, r * 0.45, h * 0.45)
    if b > 0:
        prof = [(0, -h / 2), (r - b, -h / 2), (r, -h / 2 + b), (r, h / 2 - b), (r - b, h / 2), (0, h / 2)]
    else:
        prof = [(0, -h / 2), (r, -h / 2), (r, h / 2), (0, h / 2)]
    return gen_lathe(prof, segs, closed=False)

def gen_cone(r1, r2, h, segs=24, bevel=0.0):
    b = bevel
    if b > 0:
        prof = [(0, -h / 2), (r1 - b, -h / 2), (r1, -h / 2 + b), (r2, h / 2 - b), (r2 - b, h / 2), (0, h / 2)]
    else:
        prof = [(0, -h / 2), (r1, -h / 2), (r2, h / 2), (0, h / 2)]
    return gen_lathe(prof, segs, closed=False)

def gen_tube(ro, ri, h, segs=32, bevel=0.0):
    b = bevel
    if b > 0:
        prof = [(ri + b, -h / 2), (ro - b, -h / 2), (ro, -h / 2 + b), (ro, h / 2 - b), (ro - b, h / 2),
                (ri + b, h / 2), (ri, h / 2 - b), (ri, -h / 2 + b)]
    else:
        prof = [(ri, -h / 2), (ro, -h / 2), (ro, h / 2), (ri, h / 2)]
    return gen_lathe(prof, segs, closed=True)

def gen_torus(R, r, maj=32, mino=10):
    verts = []; faces = []
    for i in range(maj):
        a = 2 * math.pi * i / maj; ca, sa = math.cos(a), math.sin(a)
        for j in range(mino):
            b = 2 * math.pi * j / mino
            rr = R + r * math.cos(b)
            verts.append((rr * ca, rr * sa, r * math.sin(b)))
    for i in range(maj):
        i2 = (i + 1) % maj
        for j in range(mino):
            j2 = (j + 1) % mino
            faces.append((i * mino + j, i2 * mino + j, i2 * mino + j2, i * mino + j2))
    return bm_recalc(verts, faces)

def gen_ball(r, segs=18, rings=10):
    prof = [(r * math.sin(math.pi * i / rings), -r * math.cos(math.pi * i / rings)) for i in range(rings + 1)]
    prof[0] = (0.0, -r); prof[-1] = (0.0, r)
    return gen_lathe(prof, segs, closed=False)

def gen_box(sx, sy, sz, bevel=0.0, segs=1):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=segs, profile=0.5,
                        affect='EDGES', clamp_overlap=True)
    bm.verts.index_update()
    V = np.array([v.co[:] for v in bm.verts])
    F = [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free()
    return V, F

def gen_rod(p0, p1, r, segs=10, bevel=0.0, xhint=(1, 0, 0)):
    p0 = np.array(p0, float); p1 = np.array(p1, float)
    d = p1 - p0; L = np.linalg.norm(d)
    V, F = gen_cyl(r, L, segs, bevel)
    M = frame_from_z((p0 + p1) / 2, d, xhint)
    return xf(M, V), F

def gen_rods(pts, r, segs=10, bevel=0.0):
    """Polyline of cylinders with ball joints at the vertices."""
    parts = []
    for i in range(len(pts) - 1):
        parts.append(gen_rod(pts[i], pts[i + 1], r, segs, bevel,
                             xhint=(1.0, 0.17 * (i + 1), 0.11 * (i + 1))))
    for p in pts[1:-1]:
        V, F = gen_ball(r * 1.12, max(8, segs), max(5, segs // 2))
        parts.append((V + np.array(p, float), F))
    return parts

# ────────────────────────────── mesh component access ──────────────────────────────
def mesh_components(obj, tol=2e-4):
    me = obj.data; mw = obj.matrix_world
    keys = []
    for v in me.vertices:
        w = mw @ v.co
        keys.append((round(w.x / tol), round(w.y / tol), round(w.z / tol)))
    key_id = {}; parent = []
    def newk():
        parent.append(len(parent)); return len(parent) - 1
    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a
    vk = []
    for k in keys:
        if k not in key_id: key_id[k] = newk()
        vk.append(key_id[k])
    for p in me.polygons:
        vs = p.vertices
        if len(vs) == 0: continue
        r0 = find(vk[vs[0]])
        for v in vs[1:]:
            rb = find(vk[v])
            if rb != r0: parent[rb] = r0
    root_of_key = {k: find(i) for k, i in key_id.items()}
    comps = {}
    for vi, k in enumerate(keys):
        r = root_of_key[k]
        if r not in comps: comps[r] = dict(verts=[], polys=[])
        comps[r]['verts'].append(vi)
    for pi, p in enumerate(me.polygons):
        r = root_of_key[keys[p.vertices[0]]]
        comps[r]['polys'].append(pi)
    out = []
    for r, c in comps.items():
        ws = [mw @ me.vertices[vi].co for vi in c['verts']]
        xs = [w.x for w in ws]; ys = [w.y for w in ws]; zs = [w.z for w in ws]
        c['bbox'] = (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))
        c['center'] = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, (min(zs) + max(zs)) / 2))
        c['ntris'] = sum(len(me.polygons[pi].vertices) - 2 for pi in c['polys'])
        out.append(c)
    out.sort(key=lambda c: (-c['ntris'], -len(c['verts'])))
    return out

def comp_desc(c):
    b = c['bbox']
    return 't=%d bb=[%.3f,%.3f,%.3f,%.3f,%.3f,%.3f]' % (c['ntris'], b[0], b[1], b[2], b[3], b[4], b[5])

def xform_comp(obj, comp, A=None, b=None, normals=True):
    """Apply world-space affine w' = A w + b to a component; rotate/scale its custom normals."""
    me = obj.data; mw = obj.matrix_world
    R3 = np.array(mw.to_3x3(), float); t = np.array(mw.translation, float)
    invR3 = np.linalg.inv(R3)
    if A is None: A = np.eye(3)
    A = np.array(A, float)
    if b is None: b = np.zeros(3)
    b = np.array(b, float)
    linear = not np.allclose(A, np.eye(3))
    old_cn = None
    if normals and linear:
        old_cn = [c.vector.copy() for c in me.corner_normals]
    for vi in comp['verts']:
        w = np.array(mw @ me.vertices[vi].co, float)
        w2 = A @ w + b
        me.vertices[vi].co = Vector(invR3 @ (w2 - t))
    if normals and linear:
        An = np.linalg.inv(A).T
        cn = old_cn
        for pi in comp['polys']:
            p = me.polygons[pi]
            for li in range(p.loop_start, p.loop_start + p.loop_total):
                nw = R3 @ np.array(cn[li], float)
                nw2 = An @ nw
                ln = np.linalg.norm(nw2)
                if ln < 1e-12: continue
                nw2 /= ln
                nl = invR3 @ nw2
                nl /= max(np.linalg.norm(nl), 1e-12)
                cn[li] = Vector(nl)
        me.normals_split_custom_set([tuple(c) for c in cn])
    me.update()

def translate_comp(obj, comp, delta):
    xform_comp(obj, comp, None, delta)

def scale_comp(obj, comp, center, sx, sy, sz):
    C = np.array(center, float)
    A = np.diag([sx, sy, sz]).astype(float)
    b = C - A @ C
    xform_comp(obj, comp, A, b)

def rotate_comp(obj, comp, center, angle, axis='X'):
    C = np.array(center, float)
    A = {'X': rot_x, 'Y': rot_y, 'Z': rot_z}[axis](angle)
    b = C - A @ C
    xform_comp(obj, comp, A, b)

def rigid_comp(obj, comp, A, b):
    xform_comp(obj, comp, A, b)

# ────────────────────────────── UV densities measured from the imported asset ──────────────────────────────
def measure_uv_density(objs):
    res = {}
    for o in objs:
        if o.type != 'MESH': continue
        me = o.data
        if not me.uv_layers: continue
        uv = me.uv_layers.active.data
        for p in me.polygons:
            if p.loop_total < 3 or p.material_index >= len(me.materials): continue
            m = me.materials[p.material_index]
            if not m: continue
            l0 = p.loop_start
            v0 = me.vertices[me.loops[l0].vertex_index].co
            v1 = me.vertices[me.loops[l0 + 1].vertex_index].co
            v2 = me.vertices[me.loops[l0 + 2].vertex_index].co
            u0, u1, u2 = uv[l0].uv, uv[l0 + 1].uv, uv[l0 + 2].uv
            wa = 0.5 * abs((v1 - v0).cross(v2 - v0).length)
            ua = 0.5 * abs((u1[0] - u0[0]) * (u2[1] - u0[1]) - (u2[0] - u0[0]) * (u1[1] - u0[1]))
            if wa > 1e-8 and ua > 1e-12:
                res.setdefault(m.name, []).append(math.sqrt(ua / wa))
    return {k: float(np.median(v)) for k, v in res.items()}

# ────────────────────────────── rebuild / append parts into an object's mesh ──────────────────────────────
def _box_uv(pts, n, den):
    ax = int(np.argmax(np.abs(n)))
    out = []
    for p in pts:
        if ax == 2:   out.append((p[0] * den, p[1] * den))
        elif ax == 0: out.append((p[1] * den, p[2] * den))
        else:         out.append((p[0] * den, p[2] * den))
    return out

def build_mesh(obj, parts, density=None, keep_old=False):
    """Rebuild obj.data from optional old geometry + new parts (world-space verts).
    parts: list of dict(verts=world Nx3, faces=[...], mat=name, smooth=True).
    Preserves existing loops' UVs & custom normals; new loops get box-projected UVs and
    per-part vertex normals (smooth) or face normals (flat)."""
    density = density or {}
    me = obj.data; mw = obj.matrix_world
    R3 = np.array(mw.to_3x3(), float); t = np.array(mw.translation, float)
    invR3 = np.linalg.inv(R3)
    def w2l(w):
        return tuple(invR3 @ (np.array(w, float) - t))
    allv = []; allf = []; fmat = []; fsmooth = []; loop_uv = []; loop_n = []; loop_cnt = []
    mats = [m for m in me.materials if m]
    slot = {m.name: i for i, m in enumerate(mats)}
    def get_slot(name):
        if name not in slot:
            m = bpy.data.materials.get(name)
            if m is None: raise RuntimeError('unknown material ' + name)
            mats.append(m); slot[name] = len(mats) - 1
            return slot[name]
        return slot[name]
    if keep_old and len(me.polygons):
        uv = me.uv_layers.active.data if me.uv_layers else None
        cn = [c.vector.copy() for c in me.corner_normals]
        for v in me.vertices:
            allv.append(tuple(v.co))
        for p in me.polygons:
            allf.append(tuple(p.vertices))
            fmat.append(p.material_index); fsmooth.append(p.use_smooth)
            loop_cnt.append(p.loop_total)
            for li in range(p.loop_start, p.loop_start + p.loop_total):
                loop_uv.append(tuple(uv[li].uv) if uv is not None else (0.0, 0.0))
                loop_n.append(tuple(cn[li]))
    for part in parts:
        Vw = np.array(part['verts'], float); F = part['faces']
        mat = part['mat']; smooth = part.get('smooth', True)
        mi = get_slot(mat)
        den = density.get(mat, 1.0)
        base = len(allv)
        for w in Vw:
            allv.append(w2l(w))
        # face normals + angle-limited (40 deg) corner normals per part
        fdata = []
        for f in F:
            pts = [Vw[i] for i in f]
            n = np.zeros(3)
            for i in range(len(pts)):
                a, b = pts[i], pts[(i + 1) % len(pts)]
                n += np.cross(a, b)
            ln = np.linalg.norm(n)
            n = n / ln if ln > 1e-12 else np.array([0, 0, 1.0])
            fdata.append((f, pts, n))
        vert_faces = {}
        for fi, (f, pts, n) in enumerate(fdata):
            for vi in f:
                vert_faces.setdefault(vi, []).append(fi)
        cos_lim = math.cos(math.radians(40.0))
        for f, pts, n in fdata:
            allf.append(tuple(base + i for i in f))
            fmat.append(mi); fsmooth.append(smooth); loop_cnt.append(len(f))
            uvs = _box_uv(pts, n, den) if den > 0 else [(0.0, 0.0)] * len(f)
            for k, vi in enumerate(f):
                loop_uv.append(uvs[k])
                if smooth:
                    ssum = np.zeros(3)
                    for gj in vert_faces[vi]:
                        ng = fdata[gj][2]
                        if float(np.dot(ng, n)) >= cos_lim - 1e-9:
                            ssum += ng
                    ln = np.linalg.norm(ssum)
                    nw = ssum / ln if ln > 1e-12 else n
                else:
                    nw = n
                nl = invR3 @ nw
                nl = nl / max(np.linalg.norm(nl), 1e-12)
                loop_n.append(tuple(nl))
    new = bpy.data.meshes.new(me.name + '_new')
    new.from_pydata(allv, [], allf)
    new.update()
    for m in mats:
        new.materials.append(m)
    for i, p in enumerate(new.polygons):
        p.use_smooth = fsmooth[i]
        if p.material_index != fmat[i]:
            p.material_index = fmat[i]
    uvl = new.uv_layers.new(name='UVMap')
    li = 0
    for i, p in enumerate(new.polygons):
        for k in range(p.loop_total):
            uvl.data[p.loop_start + k].uv = loop_uv[li]; li += 1
    new.normals_split_custom_set([tuple(x) for x in loop_n])
    new.name = me.name
    old_name = me.name
    obj.data = new
    bpy.data.meshes.remove(me)
    new.name = old_name
    obj.data.update()
    return obj

# ────────────────────────────── contact groups (BVH overlap or <= eps gap) ──────────────────────────────
def contact_groups(obj, comps, eps=0.002):
    from mathutils.bvhtree import BVHTree
    me = obj.data; mw = obj.matrix_world
    bvhs = []; bbs = []; wvs = []
    for c in comps:
        W = [mw @ me.vertices[vi].co for vi in c['verts']]
        idx = {vi: i for i, vi in enumerate(c['verts'])}
        P = [[idx[v] for v in me.polygons[pi].vertices] for pi in c['polys']]
        bvhs.append(BVHTree.FromPolygons([tuple(w) for w in W], P, all_triangles=False, epsilon=0.0))
        bbs.append(c['bbox']); wvs.append(W)
    n = len(comps); par = list(range(n))
    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]; a = par[a]
        return a
    for i in range(n):
        for j in range(i + 1, n):
            a, b = bbs[i], bbs[j]
            if (a[1] + eps < b[0] or b[1] + eps < a[0] or a[3] + eps < b[2] or b[3] + eps < a[2]
                    or a[5] + eps < b[4] or b[5] + eps < a[4]):
                continue
            hit = False
            if bvhs[i].overlap(bvhs[j]):
                hit = True
            else:
                for w in wvs[i][::max(1, len(wvs[i]) // 12)]:
                    nr = bvhs[j].find_nearest(w, eps)
                    if nr and nr[3] is not None and nr[3] <= eps:
                        hit = True; break
            if hit:
                ra, rb = find(i), find(j)
                if ra != rb: par[ra] = rb
    groups = {}
    for i in range(n): groups.setdefault(find(i), []).append(i)
    return list(groups.values())

def group_bbox(comps, ids):
    bs = [comps[i]['bbox'] for i in ids]
    return (min(b[0] for b in bs), max(b[1] for b in bs), min(b[2] for b in bs),
            max(b[3] for b in bs), min(b[4] for b in bs), max(b[5] for b in bs))

def rotation_between(a, b):
    a = np.array(a, float); a /= np.linalg.norm(a)
    b = np.array(b, float); b /= np.linalg.norm(b)
    v = np.cross(a, b); c = float(np.dot(a, b))
    if np.linalg.norm(v) < 1e-10:
        return np.eye(3) if c > 0 else -np.eye(3)
    vx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + vx + vx @ vx * (1.0 / (1.0 + c))

def gen_prism_rz(loop_rz, phi, width):
    """Closed 2D loop in (r, z) extruded tangentially (thickness width) at angle phi."""
    ca, sa = math.cos(phi), math.sin(phi)
    tx, ty = -sa, ca
    V = []; n = len(loop_rz)
    for side in (-1, 1):
        for (r, z) in loop_rz:
            V.append((r * ca + side * width / 2 * tx, r * sa + side * width / 2 * ty, z))
    F = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    for i in range(n):
        j = (i + 1) % n
        F.append((i, j, n + j, n + i))
    return bm_recalc(np.array(V, float), F)
