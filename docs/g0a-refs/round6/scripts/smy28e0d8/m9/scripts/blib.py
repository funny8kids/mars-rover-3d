# Shared Blender helpers for m9 WP-M7 rework scripts.
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix, Euler, Quaternion

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def import_glb(path):
    bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.context.scene.objects]

def meshes():
    return [o for o in bpy.context.scene.objects if o.type == 'MESH']

def mat_slot(o, name):
    for i, m in enumerate(o.data.materials):
        if m and m.name == name:
            return i
    raise KeyError('material %s not on %s (%s)' % (name, o.name, [m.name if m else None for m in o.data.materials]))

def obj_by_name(name):
    o = bpy.data.objects.get(name)
    if o is None:
        raise KeyError('no object ' + name)
    return o

# ---- component analysis in world space (weld 1e-4) ----
def components(o, weld=1e-4):
    me = o.data
    mw = o.matrix_world
    nv = len(me.vertices)
    co = [mw @ v.co for v in me.vertices]
    key = {}
    inv = [0] * nv
    for i, p in enumerate(co):
        k = (round(p.x / weld), round(p.y / weld), round(p.z / weld))
        if k not in key:
            key[k] = len(key)
        inv[i] = key[k]
    n = len(key)
    parent = list(range(n))
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb
    polys = me.polygons
    for p in polys:
        vs = p.vertices
        r0 = inv[vs[0]]
        for k in range(1, len(vs)):
            union(r0, inv[vs[k]])
    comps = {}
    for p in polys:
        r = find(inv[p.vertices[0]])
        c = comps.get(r)
        if c is None:
            c = comps[r] = dict(verts=set(), polys=[], mats=set())
        c['polys'].append(p.index)
        for v in p.vertices:
            c['verts'].add(v)
        mat = me.materials[p.material_index].name if p.material_index < len(me.materials) and me.materials[p.material_index] else ''
        c['mats'].add(mat)
    out = []
    for r, c in comps.items():
        pts = [co[i] for i in c['verts']]
        mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        out.append(dict(root=r, verts=sorted(c['verts']), polys=c['polys'], mn=mn, mx=mx,
                        ctr=(mn + mx) * 0.5, size=mx - mn, mats=c['mats'],
                        tris=sum(len(polys[i].vertices) - 2 for i in c['polys'])))
    return out

def in_box(c, mn, mx, eps=1e-3):
    return all(c['mn'][i] >= mn[i] - eps and c['mx'][i] <= mx[i] + eps for i in range(3))

def xform_verts(o, vids, fn):
    """fn(world_co)->world_co; writes back to local coords."""
    me = o.data
    mw = o.matrix_world
    inv = mw.inverted()
    for i in vids:
        w = mw @ me.vertices[i].co
        w2 = fn(w)
        me.vertices[i].co = inv @ w2
    me.update()

def translate_verts(o, vids, delta):
    d = Vector(delta)
    xform_verts(o, vids, lambda p: p + d)

def delete_polys(o, poly_indices):
    """Delete faces (and then loose verts) from mesh via bmesh."""
    idx = set(poly_indices)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.faces.ensure_lookup_table()
    fs = [bm.faces[i] for i in sorted(idx)]
    bmesh.ops.delete(bm, geom=fs, context='FACES')
    # remove loose verts
    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()

# ---- primitive builders into a bmesh, in the bmesh's coordinate space ----
def _geom_key_f(f):
    return tuple(sorted(tuple(round(c, 5) for c in v.co) for v in f.verts))

def _geom_key_e(e):
    return tuple(sorted(tuple(round(c, 5) for c in v.co) for v in e.verts))

def _assign(bm, verts, mat_index, smooth, bevel=0.0, bevel_seg=1):
    faces = set()
    for v in verts:
        for f in v.link_faces:
            faces.add(f)
    faces = sorted(faces, key=_geom_key_f)
    for f in faces:
        f.material_index = mat_index
        f.smooth = smooth
    if bevel and bevel > 0:
        edges = set()
        for f in faces:
            for e in f.edges:
                edges.add(e)
        edges = sorted(edges, key=_geom_key_e)
        r = bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=bevel_seg,
                            profile=0.7, affect='EDGES', clamp_overlap=True)
        # bevel rebuilds adjacent faces: re-collect every face touching the (new or surviving) verts
        vv = [v for v in (list(verts) + list(r.get('verts', []))) if v.is_valid]
        fs = set()
        for v in vv:
            for f in v.link_faces:
                fs.add(f)
        faces = sorted(fs, key=_geom_key_f)
        for f in faces:
            f.material_index = mat_index
            f.smooth = smooth
    return set(faces)

def add_box(bm, size, center, rot=None, mat_index=0, smooth=False, bevel=0.0, bevel_seg=1):
    """size=(sx,sy,sz); rot = Euler tuple (radians) or Matrix 3x3 applied about center."""
    r = bmesh.ops.create_cube(bm, size=1.0)
    verts = r['verts']
    S = Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    if rot is None:
        R = Matrix.Identity(4)
    elif isinstance(rot, Matrix):
        R = rot.to_4x4()
    else:
        R = Euler(rot, 'XYZ').to_matrix().to_4x4()
    T = Matrix.Translation(center) @ R @ S
    bmesh.ops.transform(bm, matrix=T, verts=verts)
    return _assign(bm, verts, mat_index, smooth, bevel, bevel_seg)

def add_cyl(bm, r1, r2, depth, center, rot=None, seg=16, mat_index=0, smooth=True, cap=True, bevel=0.0):
    r = bmesh.ops.create_cone(bm, cap_ends=cap, cap_tris=False, segments=seg,
                              radius1=r1, radius2=r2, depth=depth)
    verts = r['verts']
    if rot is None:
        R = Matrix.Identity(4)
    elif isinstance(rot, Matrix):
        R = rot.to_4x4()
    else:
        R = Euler(rot, 'XYZ').to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(center) @ R, verts=verts)
    return _assign(bm, verts, mat_index, smooth, bevel)

def add_run(bm, p0, p1, r, seg=8, mat_index=0, smooth=True, r2=None):
    a = Vector(p0); b = Vector(p1)
    d = b - a
    L = d.length
    if L < 1e-6:
        return set()
    q = d.to_track_quat('Z', 'Y')
    rr2 = r if r2 is None else r2
    res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg,
                                radius1=r, radius2=rr2, depth=L)
    verts = res['verts']
    bmesh.ops.transform(bm, matrix=Matrix.Translation((a + b) * 0.5) @ q.to_matrix().to_4x4(), verts=verts)
    return _assign(bm, verts, mat_index, smooth)

def add_torus(bm, R, r, center, axis='z', maj=20, mino=8, mat_index=0, smooth=True):
    """Torus centred at center, symmetry axis axis ('x','y','z')."""
    ring = []
    for i in range(maj):
        a = 2 * math.pi * i / maj
        ca, sa = math.cos(a), math.sin(a)
        row = []
        for j in range(mino):
            b = 2 * math.pi * j / mino
            rr = R + r * math.cos(b)
            zz = r * math.sin(b)
            if axis == 'z':
                p = (ca * rr, sa * rr, zz)
            elif axis == 'x':
                p = (zz, ca * rr, sa * rr)
            else:
                p = (ca * rr, zz, sa * rr)
            row.append(bm.verts.new((center[0] + p[0], center[1] + p[1], center[2] + p[2])))
        ring.append(row)
    faces = []
    for i in range(maj):
        for j in range(mino):
            q = (ring[i][j], ring[(i + 1) % maj][j], ring[(i + 1) % maj][(j + 1) % mino], ring[i][(j + 1) % mino])
            try:
                f = bm.faces.new(q)
                f.material_index = mat_index
                f.smooth = smooth
                faces.append(f)
            except ValueError:
                pass
    return set(faces)

def add_prism(bm, r_bot, r_top, depth, center, seg=16, mat_index=0, smooth=False, rot_z=0.0):
    return add_cyl(bm, r_bot, r_top, depth, center, rot=(0, 0, rot_z), seg=seg, mat_index=mat_index, smooth=smooth)

def bm_begin(o):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    return bm

def bm_end(o, bm, autosmooth=None):
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()
    if autosmooth is not None:
        bpy.ops.object.select_all(action='DESELECT')
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.shade_auto_smooth(angle=math.radians(autosmooth))
        o.select_set(False)

def clear_custom_normals(o):
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    try:
        bpy.ops.mesh.customdata_custom_splitnormals_clear()
    except Exception as e:
        print('clear normals warn', o.name, e)
    o.select_set(False)

def export_glb(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True,
                              export_yup=True, export_apply=True, export_materials='EXPORT')
    print('WROTE', path, os.path.getsize(path))

def set_identity_node(o):
    o.location = (0, 0, 0)
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = (1, 0, 0, 0)
    o.scale = (1, 1, 1)

# ---- world-space primitive helpers (geometry authored in world coords, written into local mesh) ----
def _rotm(rot):
    if rot is None:
        return Matrix.Identity(4)
    if isinstance(rot, Matrix):
        return rot.to_4x4()
    return Euler(rot, 'XYZ').to_matrix().to_4x4()

def _assign_m(bm, verts, mat_index, smooth, bevel=0.0, bevel_seg=1):
    return _assign(bm, verts, mat_index, smooth, bevel, bevel_seg)

def add_box_w(o, bm, size, center, rot=None, mat_index=0, smooth=False, bevel=0.0, bevel_seg=1):
    r = bmesh.ops.create_cube(bm, size=1.0)
    Mw = Matrix.Translation(center) @ _rotm(rot) @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    Ml = o.matrix_world.inverted() @ Mw
    bmesh.ops.transform(bm, matrix=Ml, verts=r['verts'])
    return _assign_m(bm, r['verts'], mat_index, smooth, bevel, bevel_seg)

def add_cyl_w(o, bm, r1, r2, depth, center, rot=None, seg=16, mat_index=0, smooth=True, bevel=0.0):
    r = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r1, radius2=r2, depth=depth)
    Mw = Matrix.Translation(center) @ _rotm(rot)
    Ml = o.matrix_world.inverted() @ Mw
    bmesh.ops.transform(bm, matrix=Ml, verts=r['verts'])
    return _assign_m(bm, r['verts'], mat_index, smooth, bevel)

def add_run_w(o, bm, p0, p1, r, seg=8, mat_index=0, smooth=True, r2=None):
    a = Vector(p0); b = Vector(p1)
    d = b - a
    L = d.length
    if L < 1e-6:
        return set()
    q = d.to_track_quat('Z', 'Y')
    rr2 = r if r2 is None else r2
    res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r, radius2=rr2, depth=L)
    Mw = Matrix.Translation((a + b) * 0.5) @ q.to_matrix().to_4x4()
    Ml = o.matrix_world.inverted() @ Mw
    bmesh.ops.transform(bm, matrix=Ml, verts=res['verts'])
    return _assign_m(bm, res['verts'], mat_index, smooth)

def add_torus_w(o, bm, R, r, center, axis='z', maj=20, mino=8, mat_index=0, smooth=True):
    ring = []
    for i in range(maj):
        a = 2 * math.pi * i / maj
        ca, sa = math.cos(a), math.sin(a)
        row = []
        for j in range(mino):
            bb = 2 * math.pi * j / mino
            rr = R + r * math.cos(bb)
            zz = r * math.sin(bb)
            if axis == 'z':
                p = (ca * rr, sa * rr, zz)
            elif axis == 'x':
                p = (zz, ca * rr, sa * rr)
            else:
                p = (ca * rr, zz, sa * rr)
            row.append(bm.verts.new((center[0] + p[0], center[1] + p[1], center[2] + p[2])))
        ring.append(row)
    faces = []
    for i in range(maj):
        for j in range(mino):
            q = (ring[i][j], ring[(i + 1) % maj][j], ring[(i + 1) % maj][(j + 1) % mino], ring[i][(j + 1) % mino])
            try:
                f = bm.faces.new(q)
                f.material_index = mat_index
                f.smooth = smooth
                faces.append(f)
            except ValueError:
                pass
    # convert world verts to local
    inv = o.matrix_world.inverted()
    for row in ring:
        for v in row:
            v.co = inv @ v.co
    return set(faces)

def rebake(o, angle=40):
    blib_clear = clear_custom_normals(o)
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.shade_auto_smooth(angle=math.radians(angle))
    o.select_set(False)

def bm_empty(o):
    """BMesh with the object's material table, all geometry removed."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=bm.verts[:], context='VERTS')
    return bm

def canon_polys(o):
    """Reorder polygons from geometry alone (same pin as rsbkit.canon_polys) so two builds
    of one source export identical index buffers. Copies materials + smooth flags; drops UV
    (none of the WP-M7 reworked meshes carry UVs) and custom normals."""
    me = o.data
    old_name = me.name
    co = [tuple(v.co) for v in me.vertices]
    rows = []
    for p in me.polygons:
        vs = tuple(p.vertices)
        n = len(vs)
        key = (p.material_index,
               round(sum(co[v][0] for v in vs) / n, 6),
               round(sum(co[v][1] for v in vs) / n, 6),
               round(sum(co[v][2] for v in vs) / n, 6),
               n,
               tuple(tuple(round(c, 6) for c in co[v]) for v in vs))
        rows.append((key, p.use_smooth, p.material_index, vs))
    rows.sort(key=lambda r: r[0])
    new = bpy.data.meshes.new(old_name + '~canon')
    new.from_pydata(co, [], [r[3] for r in rows])
    new.update()
    for m in me.materials:
        new.materials.append(m)
    for i, p in enumerate(new.polygons):
        p.use_smooth = rows[i][1]
        p.material_index = rows[i][2]
    o.data = new
    bpy.data.meshes.remove(me)
    new.name = old_name
    new.update()


def uv_fix(o, bm, faces, scale=0.5):
    """Give freshly added faces a box-projected UV so textured meshes do not acquire
    UV-degenerate triangles (the source meshes carry a UVMap layer on every node)."""
    uvl = bm.loops.layers.uv.active
    if uvl is None:
        return
    for f in faces:
        if not f.is_valid:
            continue
        f.normal_update()
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for lp in f.loops:
            c = lp.vert.co
            if ax >= ay and ax >= az:
                u, v = c.y, c.z
            elif ay >= az:
                u, v = c.x, c.z
            else:
                u, v = c.x, c.y
            lp[uvl].uv = (u / scale + 0.13, v / scale + 0.29)

def add_tube(bm, pts, r, seg=8, mat_index=0, smooth=True):
    """Swept round tube along a polyline (world/bmesh coordinates); n-gon end caps, quads between."""
    up = Vector((0.0, 0.0, 1.0))
    rings = []
    n = len(pts)
    for i, p in enumerate(pts):
        p = Vector(p)
        if i == 0:
            t = Vector(pts[1]) - p
        elif i == n - 1:
            t = p - Vector(pts[n - 2])
        else:
            t = Vector(pts[i + 1]) - Vector(pts[i - 1])
        t.normalize()
        side = t.cross(up)
        if side.length < 1e-4:
            side = t.cross(Vector((1.0, 0.0, 0.0)))
        side.normalize()
        up2 = side.cross(t).normalized()
        row = []
        for j in range(seg):
            a = 2 * math.pi * j / seg
            row.append(bm.verts.new(p + side * (math.cos(a) * r) + up2 * (math.sin(a) * r)))
        rings.append(row)
    faces = []
    for i in range(n - 1):
        for j in range(seg):
            q = (rings[i][j], rings[i + 1][j], rings[i + 1][(j + 1) % seg], rings[i][(j + 1) % seg])
            try:
                f = bm.faces.new(q)
                faces.append(f)
            except ValueError:
                pass
    try:
        faces.append(bm.faces.new(list(reversed(rings[0]))))
        faces.append(bm.faces.new(rings[-1]))
    except ValueError:
        pass
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    for f in faces:
        f.material_index = mat_index
        f.smooth = smooth
    return set(faces)
