# m4 local helper around the read-only repo kit (tools/blender/rsbkit.py).
# Adds: explicit-path GLB export (never touches public/assets), mesh cleanup, tri counter.
import os, sys, math, bpy, bmesh
from mathutils import Vector
_d = os.path.dirname(os.path.abspath(__file__))
while not os.path.exists(os.path.join(_d, "tools", "blender", "rsbkit.py")):
    _d = os.path.dirname(_d)
sys.path.insert(0, os.path.join(_d, "tools", "blender"))
import rsbkit
from rsbkit import (TAU, mat, mat_pbr, img, textures, uv_cube, rbox, ball, cyl, cone, torus,
                    band, shell, limb, folds, lobes, ramp, chain, empty, parent, purge, bool_op,
                    smooth_angle, bevel, mesh_obj, solidify, join, apply_mods, compact_materials,
                    act, link)

def export_glb(root, path):
    path = os.path.abspath(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT')
    root.select_set(True)
    for o in root.children_recursive:
        if o.type in {'MESH', 'EMPTY'}:
            o.select_set(True)
    rc = bpy.ops.export_scene.gltf(filepath=path, export_format='GLB',
                                   use_selection=True, export_yup=True, export_apply=True)
    n = os.path.getsize(path) if os.path.exists(path) else -1
    print("EXPORTED", path, n, sorted(rc))
    if rc != {'FINISHED'} or n <= 0:
        raise SystemExit(1)
    return path

def trecount(o):
    return sum(max(0, len(p.vertices) - 2) for p in o.data.polygons)

def clean_mesh(o, dist=1e-5, angle_deg=66.0):
    """Weld coincident verts, triangulate (as the glTF exporter will), collapse zero-area
    slivers (dissolve the collinear vertex), drop duplicate faces, fix normals."""
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    for _ in range(24):
        bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='FIXED', ngon_method='EAR_CLIP')
        deg = [f for f in bm.faces if f.calc_area() < 1e-9]
        if not deg: break
        f = deg[0]; vs = list(f.verts); best = None
        for i, v in enumerate(vs):
            a = vs[(i + 1) % 3].co - v.co; b = vs[(i - 1) % 3].co - v.co
            if a.length < 1e-9 or b.length < 1e-9: continue
            ang = math.degrees(a.angle(b))
            if best is None or ang > best[0]: best = (ang, v)
        if best is None or best[0] < 170.0: break
        bmesh.ops.dissolve_verts(bm, verts=[best[1]])
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='FIXED', ngon_method='EAR_CLIP')
    # Auto-smooth: faces smooth, edges sharper than angle_deg marked sharp so the exporter
    # splits normals only at real creases (caps, box corners) and keeps tubes/bevels smooth.
    ang = math.radians(angle_deg)
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        if len(e.link_faces) == 2:
            try:
                e.smooth = e.calc_face_angle() <= ang
            except Exception:
                e.smooth = True
        else:
            e.smooth = False
    seen = set(); dups = []
    for f in bm.faces:
        key = tuple(sorted(v.index for v in f.verts))
        if key in seen: dups.append(f)
        else: seen.add(key)
    if dups:
        bmesh.ops.delete(bm, geom=dups, context='FACES_ONLY')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(o.data); bm.free(); o.data.update()
    return o

def seam_ring(name, c, axis, ref, R, height, thick, m=None, nseg=26, a0=0.0):
    """Closed cylindrical band (rectangular-section torus) with no duplicated seam column:
    manifold, unlike a TAU arc strip solidified across a welded seam."""
    a = Vector(axis).normalized()
    u = Vector(ref).normalized().cross(a)
    if u.length < 1e-6:
        u = Vector((1, 0, 0)) if abs(a.z) < 0.9 else Vector((0, 1, 0))
    u.normalize(); v = a.cross(u).normalized()
    c = Vector(c)
    prof = [(R, -height / 2), (R + thick, -height / 2), (R + thick, height / 2), (R, height / 2)]
    bm = bmesh.new()
    rings = []
    for i in range(nseg):
        ang = a0 + TAU * i / nseg
        rad = u * math.cos(ang) + v * math.sin(ang)
        rings.append([bm.verts.new(c + rad * p[0] + a * p[1]) for p in prof])
    for i in range(nseg):
        A = rings[i]; B = rings[(i + 1) % nseg]
        for k in range(4):
            bm.faces.new((A[k], A[(k + 1) % 4], B[(k + 1) % 4], B[k]))
    return mesh_obj(name, bm, m)

def chamfer_ring(name, c, axis, ref, R, height, thick, m=None, nseg=24, chamfer=0.35):
    """Closed cylindrical collar/flange/duct with a chamfered (rounded when smooth-shaded)
    rectangular cross-section, revolved over nseg segments without a duplicated seam column."""
    a = Vector(axis).normalized()
    u = Vector(ref).normalized().cross(a)
    if u.length < 1e-6:
        u = Vector((1, 0, 0)) if abs(a.z) < 0.9 else Vector((0, 1, 0))
    u.normalize(); v = a.cross(u).normalized()
    c = Vector(c)
    z0, z1 = -height / 2.0, height / 2.0
    r0, r1 = R, R + thick
    ch = chamfer * min(thick, height / 2.0)
    prof = [(r0, z0 + ch), (r0 + ch, z0), (r1 - ch, z0), (r1, z0 + ch),
            (r1, z1 - ch), (r1 - ch, z1), (r0 + ch, z1), (r0, z1 - ch)]
    bm = bmesh.new()
    rings = []
    for i in range(nseg):
        ang = TAU * i / nseg
        rad = u * math.cos(ang) + v * math.sin(ang)
        rings.append([bm.verts.new(c + rad * p[0] + a * p[1]) for p in prof])
    for i in range(nseg):
        A = rings[i]; B = rings[(i + 1) % nseg]
        for k in range(8):
            bm.faces.new((A[k], A[(k + 1) % 8], B[(k + 1) % 8], B[k]))
    return mesh_obj(name, bm, m)


def raw_box(name, sx, sy, sz, loc, m=None, rot=(0, 0, 0)):
    """Unbevelled box (boolean cutter stock): cube primitive, scale applied, no UV."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = act(bpy.context.object)
    o.name = name
    o.scale = (sx, sy, sz)
    o.select_set(True)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.select_set(False)
    if m:
        o.data.materials.append(m)
    return o


def deg_count(o):
    bm = bmesh.new(); bm.from_mesh(o.data)
    n = sum(1 for f in bm.faces if f.calc_area() < 1e-9)
    bm.free(); return n
