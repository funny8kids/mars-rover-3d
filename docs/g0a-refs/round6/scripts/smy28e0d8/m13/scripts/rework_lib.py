# Shared helpers for WP-M11 (m13) Blender rework scripts.
# Everything is built in WORLD space and written into each node's unchanged local frame, so
# node names / TRS / parents / materials / bbox stay identical to the input GLB.
import bpy, bmesh, math, os
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree


def load_glb(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    bpy.context.view_layer.update()


def get_obj(name):
    o = bpy.data.objects.get(name)
    if o is None or o.type != 'MESH':
        raise SystemExit("REWORK_MISSING_OBJECT %s" % name)
    return o


def export_glb(outpath):
    os.makedirs(os.path.dirname(outpath), exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT')
    roots = [o for o in bpy.data.objects if o.parent is None]
    if not roots:
        raise SystemExit("REWORK_NO_ROOT")
    for r in roots:
        r.select_set(True)
        for c in r.children_recursive:
            c.select_set(True)
    bpy.context.view_layer.objects.active = roots[0]
    bpy.ops.export_scene.gltf(filepath=outpath, export_format='GLB', use_selection=True,
                              export_yup=True, export_apply=True)
    if not os.path.isfile(outpath) or os.path.getsize(outpath) <= 0:
        raise SystemExit("REWORK_EXPORT_FAILED %s" % outpath)
    print("REWORK_EXPORTED", outpath, os.path.getsize(outpath))


# ───────────────────────── bmesh builders (world space) ─────────────────────────
def recalc(bm):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def bevel_edges(bm, width, segs=1, min_angle=28, profile=0.72):
    edges = []
    for e in bm.edges:
        if not e.verts:
            continue
        if len(e.link_faces) < 2:
            edges.append(e)
        else:
            try:
                if e.calc_face_angle() > math.radians(min_angle):
                    edges.append(e)
            except Exception:
                pass
    def _key(e):
        return tuple(c for v in sorted(tuple(round(x, 7) for x in vv.co) for vv in e.verts) for c in v)
    edges.sort(key=_key)
    if edges and width > 0:
        bmesh.ops.bevel(bm, geom=edges, offset=width, segments=segs, profile=profile,
                        affect='EDGES', clamp_overlap=True)
    return bm


def box(center, dims, rot=(0, 0, 0), bevel=0.0, segs=1):
    """Beveled box. rot = Euler XYZ (matches rsbkit rbox: scale then rotate then translate)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(dims), verts=bm.verts)
    if bevel > 0:
        bevel_edges(bm, bevel, segs)
    M = Matrix.Translation(Vector(center)) @ Euler(rot, 'XYZ').to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
    return recalc(bm)


def boxM(matrix, dims, bevel=0.0, segs=1):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(dims), verts=bm.verts)
    if bevel > 0:
        bevel_edges(bm, bevel, segs)
    bmesh.ops.transform(bm, matrix=matrix, verts=bm.verts)
    return recalc(bm)


def cone(p0, p1, r0, r1, verts=16, bevel=0.0, segs=2, min_angle=28):
    """Cylinder/cone from world p0 (radius r0) to p1 (radius r1)."""
    p0 = Vector(p0); p1 = Vector(p1)
    d = p1 - p0
    L = d.length
    if L < 1e-9:
        raise SystemExit("REWORK_ZERO_CONE")
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=verts,
                          radius1=r0, radius2=r1, depth=L)
    if bevel > 0:
        bevel_edges(bm, bevel, segs, min_angle)
    q = d.to_track_quat('Z', 'Y')
    M = Matrix.Translation((p0 + p1) * 0.5) @ q.to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
    return recalc(bm)


def lathe(profile, segs, center=(0, 0, 0)):
    """Revolve a (r,z) silhouette around Z. Profile runs pole->...->pole (r=0 ends)."""
    bm = bmesh.new()
    rings = []
    for r, z in profile:
        if r < 1e-9:
            rings.append(('pole', bm.verts.new((0, 0, z))))
        else:
            rings.append(('ring', [bm.verts.new((r * math.cos(2 * math.pi * i / segs),
                                                 r * math.sin(2 * math.pi * i / segs), z))
                                   for i in range(segs)]))
    def connect(a, b):
        if a[0] == 'pole' and b[0] == 'pole':
            return
        if a[0] == 'pole' and b[0] == 'ring':
            for i in range(segs):
                bm.faces.new((a[1], b[1][(i + 1) % segs], b[1][i]))
        elif a[0] == 'ring' and b[0] == 'pole':
            for i in range(segs):
                bm.faces.new((a[1][i], a[1][(i + 1) % segs], b[1]))
        elif a[0] == 'ring' and b[0] == 'ring':
            for i in range(segs):
                i2 = (i + 1) % segs
                bm.faces.new((a[1][i], a[1][i2], b[1][i2], b[1][i]))
        else:
            raise SystemExit("REWORK_LATHE_POLES")
    for a, b in zip(rings, rings[1:]):
        connect(a, b)
    if rings[0][0] != 'pole' or rings[-1][0] != 'pole':
        raise SystemExit("REWORK_LATHE_OPEN")
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center)), verts=bm.verts)
    return recalc(bm)


def arc_loft(profile, a0, arc, nseg, closed=True):
    """Sweep a (r,z) profile around Z over [a0, a0+arc] with end caps."""
    bm = bmesh.new()
    rows = []
    for i in range(nseg + 1):
        b = a0 + arc * i / nseg
        rows.append([bm.verts.new((math.sin(b) * r, math.cos(b) * r, z)) for (r, z) in profile])
    n = len(profile)
    m = n if closed else n - 1
    for i in range(nseg):
        for j in range(m):
            j2 = (j + 1) % n
            bm.faces.new((rows[i][j], rows[i + 1][j], rows[i + 1][j2], rows[i][j2]))
    bm.faces.new(list(reversed(rows[0])))
    bm.faces.new(rows[-1])
    return recalc(bm)


def arc_tube(R, z, r, a0, arc, nmaj, nmin, cap=True):
    """Round tube along a circle of radius R at height z, from a0 to a0+arc (sweep about Z)."""
    bm = bmesh.new()
    rings = []
    for i in range(nmaj + 1):
        b = a0 + arc * i / nmaj
        c = Vector((math.sin(b) * R, math.cos(b) * R, z))
        radial = Vector((math.sin(b), math.cos(b), 0))
        up = Vector((0, 0, 1))
        rings.append([bm.verts.new(c + radial * (r * math.cos(2 * math.pi * k / nmin)) +
                                   up * (r * math.sin(2 * math.pi * k / nmin)))
                      for k in range(nmin)])
    for i in range(nmaj):
        for k in range(nmin):
            k2 = (k + 1) % nmin
            bm.faces.new((rings[i][k], rings[i + 1][k], rings[i + 1][k2], rings[i][k2]))
    if cap:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    return recalc(bm)


def merge_bm(dst, src):
    """Append src bmesh geometry into dst (both already in the same space)."""
    vmap = {}
    for v in src.verts:
        vmap[v] = dst.verts.new(v.co)
    src.verts.ensure_lookup_table()
    for f in src.faces:
        try:
            dst.faces.new([vmap[v] for v in f.verts])
        except ValueError:
            pass
    src.free()
    return dst


def canonicalize(bm):
    """Reorder verts by coordinate and faces by centroid so exports are byte-reproducible
    (bmesh bevel face order is allocation-order dependent)."""
    bm.verts.index_update()
    bm.faces.index_update()
    coords = [v.co.copy() for v in bm.verts]
    order = sorted(range(len(coords)), key=lambda i: (round(coords[i].x, 6), round(coords[i].y, 6), round(coords[i].z, 6)))
    newidx = {old: k for k, old in enumerate(order)}
    scoords = [coords[i] for i in order]
    faces = []
    for f in bm.faces:
        ids = [newidx[v.index] for v in f.verts]
        faces.append(ids)
    def fkey(ids):
        n = len(ids)
        cx = sum(scoords[i].x for i in ids) / n
        cy = sum(scoords[i].y for i in ids) / n
        cz = sum(scoords[i].z for i in ids) / n
        return (round(cx, 6), round(cy, 6), round(cz, 6), n,
                tuple((round(scoords[i].x, 6), round(scoords[i].y, 6), round(scoords[i].z, 6)) for i in ids))
    faces.sort(key=fkey)
    bm2 = bmesh.new()
    bv = [bm2.verts.new(c) for c in scoords]
    for ids in faces:
        try:
            bm2.faces.new([bv[i] for i in ids])
        except ValueError:
            pass
    bm.free()
    return bm2


# ───────────────────────── write geometry into a node ─────────────────────────
def write_bm(obj, bm_world, smooth_deg=40, uv_size=None, mat_names=None, free=True):
    """Replace obj's mesh with bm_world (given in world space), keeping the node's TRS."""
    inv = obj.matrix_world.inverted()
    bmesh.ops.transform(bm_world, matrix=inv, verts=bm_world.verts)
    bm_world = canonicalize(bm_world)
    old = obj.data
    if mat_names is None:
        mat_names = [m.name for m in old.materials if m is not None]
    me = bpy.data.meshes.new(old.name)
    bm_world.to_mesh(me)
    if free:
        bm_world.free()
    for nm in mat_names:
        me.materials.append(bpy.data.materials[nm])
    for p in me.polygons:
        p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(smooth_deg))
    obj.data = me
    if old.users == 0:
        bpy.data.meshes.remove(old)
    if uv_size:
        uv_cube_obj(obj, uv_size)
    return obj


def bake_bm_local(obj, bm_local, smooth_deg=40, uv_size=None, mat_names=None):
    """Replace obj's mesh with bm_local given directly in the node's local frame."""
    bm_local = canonicalize(bm_local)
    old = obj.data
    if mat_names is None:
        mat_names = [m.name for m in old.materials if m is not None]
    me = bpy.data.meshes.new(old.name)
    bm_local.to_mesh(me)
    bm_local.free()
    for nm in mat_names:
        me.materials.append(bpy.data.materials[nm])
    for p in me.polygons:
        p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(smooth_deg))
    obj.data = me
    if old.users == 0:
        bpy.data.meshes.remove(old)
    if uv_size:
        uv_cube_obj(obj, uv_size)
    return obj


def uv_cube_obj(obj, size):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.cube_project(cube_size=size, correct_aspect=True)
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='DESELECT')


def bvh_of(obj):
    deps = bpy.context.evaluated_depsgraph_get()
    oe = obj.evaluated_get(deps)
    me = oe.to_mesh()
    mw = obj.matrix_world
    vs = [mw @ v.co for v in me.vertices]
    ps = [tuple(p.vertices) for p in me.polygons]
    bvh = BVHTree.FromPolygons(vs, ps)
    oe.to_mesh_clear()
    return bvh


def ray_z(bvh, x, y, up=True):
    """World z of the first surface hit at (x,y) cast from below (up=True) or above."""
    start = Vector((x, y, -50.0 if up else 50.0))
    d = Vector((0, 0, 1.0 if up else -1.0))
    hit = bvh.ray_cast(start, d)
    if hit[0] is None:
        raise SystemExit("RAY_MISS %s %s" % (x, y))
    return hit[0].z


def shift_local(obj, delta_world):
    """Translate an object's mesh data by a world-space delta without touching node TRS."""
    d = obj.matrix_world.to_3x3().inverted() @ Vector(delta_world)
    me = obj.data
    for v in me.vertices:
        v.co = v.co + d
    me.update()
