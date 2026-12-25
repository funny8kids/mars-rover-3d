# -*- coding: utf-8 -*-
"""Shared Blender helpers for m14 / WP-M12 GDD-assets repair scripts.

All edits are deterministic mesh-data edits on the imported source GLB; the
node names, node transforms and material datablocks of the source are kept.
"""
import bpy, bmesh, math, os
from mathutils import Vector, Matrix

TILES = {"hub_wall": 1.2, "hub_deck": 0.75, "hub_steel": 0.5}


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def load_glb(path):
    bpy.ops.import_scene.gltf(filepath=path)


def get(name):
    o = bpy.data.objects.get(name)
    if o is None:
        raise KeyError("object not found: " + name)
    return o


ACTIVE_ROOT = None


def root_empty():
    if ACTIVE_ROOT is not None:
        return ACTIVE_ROOT
    for o in bpy.data.objects:
        if o.type == "EMPTY" and o.parent is None:
            return o
    return None


def mesh_objects():
    return [o for o in bpy.data.objects if o.type == "MESH"]


def world_verts(o):
    mw = o.matrix_world
    return [mw @ v.co for v in o.data.vertices]


def bbox_world(o):
    vs = world_verts(o)
    if not vs:
        return Vector((0, 0, 0)), Vector((0, 0, 0))
    mn = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
    mx = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
    return mn, mx


def tri_count(o):
    return sum(max(len(p.vertices) - 2, 0) for p in o.data.polygons)


def edit_world(o, fn):
    """Apply fn(world Vector)->world Vector to every vertex of o."""
    mw = o.matrix_world.copy()
    mwi = mw.inverted()
    me = o.data
    for v in me.vertices:
        w = mw @ v.co
        v.co = mwi @ fn(w.copy())
    me.update()


def move(obj, dx, dy, dz):
    d = Vector((dx, dy, dz))
    edit_world(obj if not isinstance(obj, str) else get(obj), lambda w: w + d)


def set_world_extent(obj, axis, new_min, new_max):
    """Scale+translate an axis-aligned object so its world bbox spans [new_min,new_max] on axis."""
    o = obj if not isinstance(obj, str) else get(obj)
    vs = world_verts(o)
    cmin = min(v[axis] for v in vs)
    cmax = max(v[axis] for v in vs)
    sc = (new_max - new_min) / (cmax - cmin)
    mc = (cmin + cmax) / 2.0
    mn = (new_min + new_max) / 2.0

    def fn(w):
        w[axis] = mn + (w[axis] - mc) * sc
        return w
    edit_world(o, fn)


def scale_about(obj, center, factor):
    """Uniform (or 3-vector) scale about a world point."""
    o = obj if not isinstance(obj, str) else get(obj)
    c = Vector(center)
    if isinstance(factor, (int, float)):
        f = Vector((factor, factor, factor))
    else:
        f = Vector(factor)

    def fn(w):
        d = w - c
        return c + Vector((d.x * f.x, d.y * f.y, d.z * f.z))
    edit_world(o, fn)


def rot_mesh_about(obj, center, axis, angle):
    o = obj if not isinstance(obj, str) else get(obj)
    c = Vector(center)
    R = Matrix.Rotation(angle, 4, axis)

    def fn(w):
        return c + (R @ (w - c))
    edit_world(o, fn)


def delete_faces(obj, pred):
    """pred(center_world, normal_world, area) -> bool. Removes matched faces + loose verts."""
    o = obj if not isinstance(obj, str) else get(obj)
    me = o.data
    mw = o.matrix_world
    rot = mw.to_3x3()
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.normal_update()
    kill = []
    for f in bm.faces:
        c = mw @ f.calc_center_median()
        n = (rot @ f.normal).normalized()
        if pred(c, n, f.calc_area()):
            kill.append(f)
    if not kill:
        bm.free()
        return 0
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context="VERTS")
    bm.to_mesh(me)
    bm.free()
    me.update()
    return len(kill)


def components(o):
    """Return list of dicts {faces:[face indices], verts:[vert indices], bmin, bmax} in world space."""
    me = o.data
    mw = o.matrix_world
    n = len(me.vertices)
    parent = list(range(n))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    for e in me.edges:
        union(e.vertices[0], e.vertices[1])
    groups = {}
    for i in range(n):
        groups.setdefault(find(i), []).append(i)
    out = []
    wco = [mw @ v.co for v in me.vertices]
    for r, vids in groups.items():
        xs = [wco[i].x for i in vids]; ys = [wco[i].y for i in vids]; zs = [wco[i].z for i in vids]
        out.append(dict(verts=vids,
                        bmin=Vector((min(xs), min(ys), min(zs))),
                        bmax=Vector((max(xs), max(ys), max(zs)))))
    return out


def select_component_verts(o, bmin, bmax, tol=0.004):
    """Vertex indices of components whose bbox lies inside [bmin-tol, bmax+tol]."""
    bn = Vector(bmin); bx = Vector(bmax)
    sel = []
    for c in components(o):
        if all(c["bmin"][k] >= bn[k] - tol and c["bmax"][k] <= bx[k] + tol for k in range(3)):
            sel.extend(c["verts"])
    return sel


def edit_verts(o, vids, fn):
    me = o.data
    mw = o.matrix_world.copy()
    mwi = mw.inverted()
    for i in vids:
        v = me.vertices[i]
        w = mw @ v.co
        v.co = mwi @ fn(w.copy())
    me.update()


def _clear_custom_normals(me):
    for nm in ("custom_normal",):
        a = me.attributes.get(nm)
        if a is not None:
            try:
                me.attributes.remove(a)
            except Exception:
                pass


def bevel_plain_box(o, offset=0.003, angle_deg=40.0, segs=1):
    """Weld + bevel a plain 12-tri axis box.  Returns True if beveled."""
    me = o.data
    if tri_count(o) != 12:
        return False
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-5)
    if len(bm.verts) != 8:
        bm.free()
        return False
    bm.normal_update()
    ang = math.radians(angle_deg)
    edges = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > ang
             and e.calc_length() > offset * 2.5]
    if len(edges) < 6:
        bm.free()
        return False
    res = bmesh.ops.bevel(bm, geom=edges, offset=offset, offset_type="OFFSET", segments=segs,
                          profile=0.5, affect="EDGES", clamp_overlap=True)
    newf = set(res["faces"])
    for f in bm.faces:
        f.smooth = f in newf
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    _clear_custom_normals(me)
    me.update()
    # bmesh bevel leaves interpolated UVs on the new bevel faces that depend on
    # memory order; re-project deterministically with the material tile size.
    if me.uv_layers:
        mname = me.materials[0].name.split(".")[0] if me.materials else ""
        tl = TILES.get(mname, 1.0)
        uvl = me.uv_layers.active or me.uv_layers[0]
        mw = o.matrix_world
        rot = mw.to_3x3()
        for p in me.polygons:
            n = rot @ p.normal
            ax = max(range(3), key=lambda k: abs(n[k]))
            for li in p.loop_indices:
                w = mw @ me.vertices[me.loops[li].vertex_index].co
                if ax == 0:
                    u, v = w.y, w.z
                elif ax == 1:
                    u, v = w.x, w.z
                else:
                    u, v = w.x, w.y
                uvl.data[li].uv = (u / tl, v / tl)
    return True


def bevel_pass(min_dim=0.018, max_offset=0.0035, angle_deg=40.0, only=None, skip=(),
               skip_mats=("hub_screen", "a4_decal", "sign_panel")):
    """Chamfer every plain 12-tri box (min local bbox dim >= min_dim) in the scene."""
    min_dim = float(os.environ.get("RSB_BEVEL_MIN", min_dim))
    max_offset = float(os.environ.get("RSB_BEVEL_OFF", max_offset))
    done = []
    for o in mesh_objects():
        if only is not None and o.name not in only:
            continue
        if o.name in skip:
            continue
        if any((m and m.name.split(".")[0] in skip_mats) for m in o.data.materials):
            continue
        if tri_count(o) != 12:
            continue
        mn, mx = bbox_world(o)
        md = min(mx.x - mn.x, mx.y - mn.y, mx.z - mn.z)
        if md < min_dim:
            continue
        off = min(max_offset, 0.22 * md)
        if bevel_plain_box(o, offset=off, angle_deg=angle_deg):
            done.append((o.name, round(off, 4)))
    return done


def _ensure_uv(me):
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    return me.uv_layers.active


def _uv_box_project(me, tile, origin=(0, 0, 0)):
    uvl = _ensure_uv(me)
    ox, oy, oz = origin
    for p in me.polygons:
        n = p.normal
        ax = max(range(3), key=lambda k: abs(n[k]))
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            x = co.x + ox; y = co.y + oy; z = co.z + oz
            if ax == 0:
                u, v = y, z
            elif ax == 1:
                u, v = x, z
            else:
                u, v = x, y
            uvl.data[li].uv = (u / tile, v / tile)


def _new_mesh_obj(name, me, mat_name, parent, center):
    o = bpy.data.objects.new(name, me)
    mat = bpy.data.materials.get(mat_name)
    if mat is None:
        raise KeyError("material not found: " + mat_name)
    me.materials.append(mat)
    bpy.context.scene.collection.objects.link(o)
    o.parent = parent
    o.location = center
    return o


def add_box(name, size, center, mat_name, bevel=0.0025, rotz=0.0, parent=None, tile=None, segs=1):
    """New beveled box object (uses an existing material; UV projected so the
    exporter never splits the material)."""
    sx, sy, sz = size
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= sx; v.co.y *= sy; v.co.z *= sz
    if bevel > 0:
        bm.normal_update()
        edges = [e for e in bm.edges if e.calc_face_angle(0.0) > math.radians(40)]
        res = bmesh.ops.bevel(bm, geom=edges, offset=bevel, offset_type="OFFSET", segments=segs,
                              profile=0.5, affect="EDGES", clamp_overlap=True)
        newf = set(res["faces"])
        for f in bm.faces:
            f.smooth = f in newf
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    tl = tile if tile is not None else TILES.get(mat_name, 1.0)
    _uv_box_project(me, tl, origin=center)
    if rotz:
        R = Matrix.Rotation(rotz, 4, "Z")
        me.transform(R)
    parent = parent or root_empty()
    return _new_mesh_obj(name, me, mat_name, parent, center)


def add_cyl(name, r, depth, center, mat_name, axis="Z", verts=16, bevel=0.0015,
            parent=None, tile=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=verts,
                          radius1=r, radius2=r, depth=depth)
    bm.normal_update()
    newf = set()
    if bevel > 0:
        rims = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(50)]
        res = bmesh.ops.bevel(bm, geom=rims, offset=bevel, offset_type="OFFSET", segments=1,
                              profile=0.5, affect="EDGES", clamp_overlap=True)
        newf = set(res["faces"])
        bm.normal_update()
    for f in bm.faces:
        if f in newf:
            f.smooth = True
        elif abs(f.normal.z) < 0.5:
            f.smooth = True
        else:
            f.smooth = False
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if axis == "X":
        me.transform(Matrix.Rotation(math.pi / 2, 4, "Y"))
    elif axis == "Y":
        me.transform(Matrix.Rotation(math.pi / 2, 4, "X"))
    tl = tile if tile is not None else TILES.get(mat_name, 1.0)
    _uv_box_project(me, tl, origin=center)
    parent = parent or root_empty()
    return _new_mesh_obj(name, me, mat_name, parent, center)


def export(path):
    bpy.ops.export_scene.gltf(
        filepath=path, export_format="GLB", export_apply=False, export_yup=True,
        export_normals=True, export_texcoords=True, export_materials="EXPORT",
        export_image_format="AUTO", export_cameras=False, export_lights=False,
        export_extras=True)


def cli_paths():
    import sys
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if len(a) < 2:
        raise SystemExit("usage: -- <input.glb> <output.glb>")
    return os.path.abspath(a[0]), os.path.abspath(a[1])


def replace_rod(o, p0, p1, r, verts=8, tile=None):
    """Rebuild object o's mesh as a capped cylinder between world points p0, p1.
    Keeps object transform (node parity) and material slots."""
    from mathutils import Quaternion
    p0 = Vector(p0); p1 = Vector(p1)
    d = p1 - p0
    L = d.length
    mid = (p0 + p1) / 2.0
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=verts,
                          radius1=r, radius2=r, depth=L)
    bm.normal_update()
    newf = set()
    rims = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(50)]
    if rims:
        res = bmesh.ops.bevel(bm, geom=rims, offset=min(0.0015, r * 0.2), offset_type="OFFSET",
                              segments=1, profile=0.5, affect="EDGES", clamp_overlap=True)
        newf = set(res["faces"])
        bm.normal_update()
    for f in bm.faces:
        f.smooth = (f in newf) or (abs(f.normal.z) < 0.5)
    # orient local +Z along d, translate mid
    q = Vector((0, 0, 1)).rotation_difference(d.normalized())
    R = q.to_matrix().to_4x4()
    T = Matrix.Translation(mid)
    bm.transform(T @ R)
    me_new = bpy.data.meshes.new(o.name + "_tmp")
    bm.to_mesh(me_new)
    bm.free()
    mat_names = [m.name for m in o.data.materials]
    mat = o.data.materials[0] if o.data.materials else None
    mwn = (T @ R)
    mwi = o.matrix_world.inverted()
    # move world-space verts into o's local space
    for v in me_new.vertices:
        v.co = mwi @ v.co
    # UVs in world space via box projection
    tl = tile if tile is not None else TILES.get(mat.name.split(".")[0], 1.0) if mat else 1.0
    if mat is not None:
        me_new.materials.append(mat)
    uvl = me_new.uv_layers.new(name="UVMap")
    for pl in me_new.polygons:
        n = pl.normal
        ax = max(range(3), key=lambda k: abs(n[k]))
        for li in pl.loop_indices:
            co = mwn @ me_new.vertices[me_new.loops[li].vertex_index].co
            if ax == 0:
                u, v = co.y, co.z
            elif ax == 1:
                u, v = co.x, co.z
            else:
                u, v = co.x, co.y
            uvl.data[li].uv = (u / tl, v / tl)
    old_me = o.data
    o.data = me_new
    me_new.name = o.name
    if old_me.users == 0:
        bpy.data.meshes.remove(old_me)
    return o
