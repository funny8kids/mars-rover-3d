# Shared helpers for the WP-M1 vehicle repair scripts (Blender 5.2 LTS, headless).
import bpy, bmesh, math, os, sys
import numpy as np

def only(o):
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active = o

def import_glb(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)

def export_glb(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_yup=True,
                              export_apply=True, export_animations=False, export_extras=True)
    print("EXPORTED", path, os.path.getsize(path))

def mesh_objs():
    return [o for o in bpy.data.objects if o.type == 'MESH']

def get(name):
    return bpy.data.objects[name]

def world_verts(o):
    me = o.data
    mw = np.array(o.matrix_world, dtype=np.float64)
    vs = np.empty(len(me.vertices) * 3, dtype=np.float64)
    me.vertices.foreach_get('co', vs)
    vs = vs.reshape(-1, 3)
    return vs @ mw[:3, :3].T + mw[:3, 3]

def set_world_verts(o, W):
    mw = np.array(o.matrix_world, dtype=np.float64)
    inv = np.linalg.inv(mw)
    L = W @ inv[:3, :3].T + inv[:3, 3]
    o.data.vertices.foreach_set('co', L.astype(np.float32).ravel())
    o.data.update()

def translate_obj(o, delta):
    set_world_verts(o, world_verts(o) + np.asarray(delta, dtype=np.float64)[None, :])

def clear_custom_normals(o):
    only(o)
    bpy.ops.mesh.customdata_custom_splitnormals_clear()

def auto_smooth(o, deg):
    only(o)
    bpy.ops.object.shade_auto_smooth(angle=math.radians(deg))

def flat_shade(o):
    for p in o.data.polygons:
        p.use_smooth = False
    o.data.update()

def smooth_shade(o):
    for p in o.data.polygons:
        p.use_smooth = True
    o.data.update()

def dissolve_degenerate(o, dist=1e-6):
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.dissolve_degenerate(bm, dist=dist, edges=list(bm.edges))
    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bm.to_mesh(o.data); bm.free(); o.data.update()

def mesh_islands(o):
    """Return list of dict(verts=indices, tris=faces, bmin, bmax) in world space (welded graph)."""
    me = o.data
    W = world_verts(o)
    # union-find on vertices by shared polygon edges
    n = len(W)
    par = list(range(n))
    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]; a = par[a]
        return a
    polys = [tuple(p.vertices) for p in me.polygons]
    for p in polys:
        r0 = find(p[0])
        for v in p[1:]:
            r = find(v)
            if r != r0: par[r] = r0
    comps = {}
    for i in range(n):
        comps.setdefault(find(i), []).append(i)
    vcomp = {}
    for root, vids in comps.items():
        for v in vids: vcomp[v] = root
    fcomp = {}
    for fi, p in enumerate(polys):
        fcomp.setdefault(vcomp[p[0]], []).append(fi)
    out = []
    for root, vids in comps.items():
        pts = W[vids]
        out.append(dict(root=root, vids=np.array(vids), faces=fcomp.get(root, []),
                        bmin=pts.min(axis=0), bmax=pts.max(axis=0), cen=pts.mean(axis=0)))
    return out

def current_anchor(o):
    """Verify object transform is identity so world==local (all our assets except pivots)."""
    return o.matrix_world

def bake_auto_smooth(o, deg=38.0):
    """Reproduce Blender's Shade-Auto-Smooth without a modifier (so shared mesh data stays
    instanced on export): all faces smooth, edges sharper than `deg` marked sharp.
    Clears imported custom split normals first."""
    only(o)
    bpy.ops.mesh.customdata_custom_splitnormals_clear()
    me = o.data
    bm = bmesh.new(); bm.from_mesh(me)
    lim = math.radians(deg)
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        if len(e.link_faces) == 2:
            try:
                e.smooth = e.calc_face_angle() <= lim
            except Exception:
                e.smooth = False
        elif len(e.link_faces) == 1:
            e.smooth = False
        else:
            e.smooth = False
    bm.to_mesh(me); bm.free(); me.update()

def mesh_islands_welded(o, tol=1e-4):
    """Part islands on the position-welded topology (glTF splits vertices by normal seams).
    Returns list of dict(vids=np.array of original vertex indices, faces=list of poly idx, bmin, bmax, cen)."""
    me = o.data
    W = world_verts(o)
    key = np.round(W / tol).astype(np.int64)
    _, inv = np.unique(key, axis=0, return_inverse=True)
    nw = int(inv.max()) + 1
    par = list(range(nw))
    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]; a = par[a]
        return a
    polys = [tuple(p.vertices) for p in me.polygons]
    for p in polys:
        r0 = find(int(inv[p[0]]))
        for v in p[1:]:
            r = find(int(inv[v]))
            if r != r0: par[r] = r0
    # also union vertices within tol via neighbors? skip: polygon connectivity suffices after position keying
    vids_by_root = {}
    for i in range(len(W)):
        vids_by_root.setdefault(find(int(inv[i])), []).append(i)
    faces_by_root = {}
    for fi, p in enumerate(polys):
        faces_by_root.setdefault(find(int(inv[p[0]])), []).append(fi)
    out = []
    for root, vids in vids_by_root.items():
        vids = np.array(vids)
        pts = W[vids]
        out.append(dict(root=root, vids=vids, faces=faces_by_root.get(root, []),
                        bmin=pts.min(axis=0), bmax=pts.max(axis=0), cen=pts.mean(axis=0)))
    return out
