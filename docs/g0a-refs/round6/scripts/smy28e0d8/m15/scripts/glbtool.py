# Shared Blender geometry helpers for m15 (WP-M13) rebuild scripts.
# All part builders return a fresh bmesh in world coordinates (Blender X, Y=-gltf Z, Z=gltf Y up).
import bpy, bmesh, math
from mathutils import Matrix, Vector


def part_box(size, center=(0, 0, 0), bevel=0.0, segs=1, rot=None, profile=0.7):
    sx, sy, sz = size
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts[:])
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=segs, profile=profile,
                        affect='EDGES', clamp_overlap=True)
    M = Matrix.Translation(center)
    if rot is not None:
        M = M @ rot
    bm.transform(M)
    return bm


def part_cyl(r, h, center=(0, 0, 0), r2=None, segs=16, axis='Z', bevel=0.0, bsegs=1, rot=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs,
                          radius1=r, radius2=(r if r2 is None else r2), depth=h)
    if bevel > 0:
        edges = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle() > math.radians(30)]
        if edges:
            bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=bsegs, profile=0.7,
                            affect='EDGES', clamp_overlap=True)
    R = Matrix.Identity(4)
    if axis == 'X':
        R = Matrix.Rotation(math.radians(90), 4, 'Y')
    elif axis == 'Y':
        R = Matrix.Rotation(math.radians(-90), 4, 'X')
    elif axis == '-Y':
        R = Matrix.Rotation(math.radians(90), 4, 'X')
    if rot is not None:
        R = R @ rot
    bm.transform(Matrix.Translation(center) @ R)
    return bm


def part_sphere(r, center=(0, 0, 0), useg=24, vseg=14, scale=None):
    """Deterministic lat-long sphere (explicit vertex/face order — bmesh.ops.create_uvsphere
    emits a run-dependent index order in Blender 5.2)."""
    bm = bmesh.new()
    sx, sy, sz = scale if scale is not None else (1.0, 1.0, 1.0)
    def P(x, y, z):
        return (x * r * sx, y * r * sy, z * r * sz)
    top = bm.verts.new(P(0, 0, 1))
    rings = []
    for j in range(1, vseg):
        phi = math.pi * j / vseg
        ring = []
        for i in range(useg):
            th = math.tau * i / useg
            ring.append(bm.verts.new(P(math.sin(phi) * math.cos(th), math.sin(phi) * math.sin(th), math.cos(phi))))
        rings.append(ring)
    bot = bm.verts.new(P(0, 0, -1))
    for i in range(useg):
        i2 = (i + 1) % useg
        bm.faces.new((top, rings[0][i], rings[0][i2]))
    for j in range(len(rings) - 1):
        for i in range(useg):
            i2 = (i + 1) % useg
            bm.faces.new((rings[j][i], rings[j + 1][i], rings[j + 1][i2], rings[j][i2]))
    for i in range(useg):
        i2 = (i + 1) % useg
        bm.faces.new((bot, rings[-1][i2], rings[-1][i]))
    bm.transform(Matrix.Translation(center))
    return bm


def part_torus(R, r, center=(0, 0, 0), plane='XY', maj=18, mino=8, u0=0.0, u1=None, rot=None):
    """Torus (closed) or arc tube (u1 given and u1-u0 < 2pi, capped ends)."""
    full = u1 is None
    if full:
        u1 = u0 + math.tau
    rows = maj if full else maj + 1
    bm = bmesh.new()
    grid = []
    for i in range(rows):
        u = u0 + (u1 - u0) * (i / maj)
        cu, su = math.cos(u), math.sin(u)
        ring = []
        for j in range(mino):
            v = math.tau * j / mino
            a = R + r * math.cos(v)
            b = r * math.sin(v)
            if plane == 'XY':
                p = (a * cu, a * su, b)
            elif plane == 'XZ':
                p = (a * cu, b, a * su)
            else:  # YZ
                p = (b, a * cu, a * su)
            ring.append(bm.verts.new(p))
        grid.append(ring)
    ni = rows if full else rows - 1
    for i in range(ni):
        i2 = (i + 1) % rows
        for j in range(mino):
            j2 = (j + 1) % mino
            bm.faces.new((grid[i][j], grid[i2][j], grid[i2][j2], grid[i][j2]))
    if not full:
        bm.faces.new(tuple(reversed(grid[0])))
        bm.faces.new(tuple(grid[-1]))
    M = Matrix.Translation(center)
    if rot is not None:
        M = M @ rot
    bm.transform(M)
    return bm


def part_tube(points, radius, sides=8):
    """Swept round tube along polyline with capped ends (parallel-transport frames)."""
    pts = [Vector(p) for p in points]
    n = len(pts)
    tangents = []
    for i in range(n):
        if i == 0:
            t = pts[1] - pts[0]
        elif i == n - 1:
            t = pts[-1] - pts[-2]
        else:
            t = pts[i + 1] - pts[i - 1]
        tangents.append(t.normalized())
    # initial normal perpendicular to first tangent
    t0 = tangents[0]
    ref = Vector((0, 0, 1)) if abs(t0.z) < 0.9 else Vector((1, 0, 0))
    nrm = (ref - t0 * ref.dot(t0)).normalized()
    bm = bmesh.new()
    rings = []
    for i in range(n):
        t = tangents[i]
        nrm = (nrm - t * nrm.dot(t))
        if nrm.length < 1e-6:
            nrm = Vector((1, 0, 0)) - t * t.x
        nrm.normalize()
        bn = t.cross(nrm).normalized()
        ring = []
        for k in range(sides):
            a = math.tau * k / sides
            p = pts[i] + (nrm * math.cos(a) + bn * math.sin(a)) * radius
            ring.append(bm.verts.new(p))
        rings.append(ring)
    for i in range(n - 1):
        for k in range(sides):
            k2 = (k + 1) % sides
            bm.faces.new((rings[i][k], rings[i + 1][k], rings[i + 1][k2], rings[i][k2]))
    bm.faces.new(tuple(reversed(rings[0])))
    bm.faces.new(tuple(rings[-1]))
    return bm


def part_text(body, size, extrude, bevel_depth, bevel_res, res_u, matrix):
    bpy.ops.object.text_add()
    t = bpy.context.object
    t.data.body = body
    t.data.size = size
    t.data.align_x = 'CENTER'
    t.data.align_y = 'CENTER'
    t.data.extrude = extrude
    t.data.bevel_depth = bevel_depth
    t.data.bevel_resolution = bevel_res
    t.data.resolution_u = res_u
    bpy.ops.object.select_all(action='DESELECT')
    t.select_set(True)
    bpy.context.view_layer.objects.active = t
    bpy.ops.object.convert(target='MESH')
    o = bpy.context.object
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.transform(matrix)
    me = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.meshes.remove(me)
    # Blender's converted text mesh duplicates every vertex; weld first, then triangulate and
    # re-orient (the glTF exporter's own ngon triangulation of glyph caps flips triangles:
    # measured 232/2760 same-direction edges on 'RED STARBASE' before this).
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='FIXED', ngon_method='EAR_CLIP')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


class Part:
    def __init__(self):
        self.bm = bmesh.new()

    @classmethod
    def from_object(cls, obj):
        p = cls()
        p.bm.from_mesh(obj.data)
        p.bm.transform(obj.matrix_world)
        return p

    def add(self, sub, recalc=True):
        if recalc:
            bmesh.ops.recalc_face_normals(sub, faces=sub.faces[:])
        me = bpy.data.meshes.new("_m15_tmp")
        sub.to_mesh(me)
        sub.free()
        self.bm.from_mesh(me)
        bpy.data.meshes.remove(me)
        return self

    def bake(self, obj, sharp_deg=38.0, recalc=False, uv_tile=None):
        bm = self.bm
        if recalc:
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.transform(obj.matrix_world.inverted())
        if uv_tile:
            # metric box projection (matches rsbkit.uv_cube: one repeat every uv_tile metres)
            uvl = bm.loops.layers.uv.verify()
            bm.normal_update()
            for f in bm.faces:
                n = f.normal
                ax = 0 if (abs(n.x) >= abs(n.y) and abs(n.x) >= abs(n.z)) else (1 if abs(n.y) >= abs(n.z) else 2)
                for l in f.loops:
                    co = l.vert.co
                    if ax == 0:
                        u, v = co.y, co.z
                    elif ax == 1:
                        u, v = co.x, co.z
                    else:
                        u, v = co.x, co.y
                    l[uvl].uv = (u / uv_tile, v / uv_tile)
        for f in bm.faces:
            f.smooth = True
        thr = math.radians(sharp_deg)
        for e in bm.edges:
            if len(e.link_faces) == 2:
                try:
                    a = e.calc_face_angle()
                except Exception:
                    a = 0.0
                if a > thr:
                    e.smooth = False
            else:
                e.smooth = False
        me = obj.data
        me.clear_geometry()
        bm.to_mesh(me)
        bm.free()
        me.update()
        self.bm = None


def import_glb(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    bpy.context.view_layer.update()
    return {o.name: o for o in bpy.data.objects}


def export_glb(path, root_name=None):
    bpy.ops.object.select_all(action='DESELECT')
    for o in bpy.data.objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active = bpy.data.objects.get(root_name) if root_name else None
    rc = bpy.ops.export_scene.gltf(filepath=path, export_format='GLB',
                                   use_selection=True, export_yup=True, export_apply=True)
    if rc != {'FINISHED'}:
        raise SystemExit("EXPORT_FAILED %s rc=%s" % (path, rc))
    return path
