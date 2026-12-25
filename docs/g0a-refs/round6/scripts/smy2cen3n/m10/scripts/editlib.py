# Shared helpers for WP-R10 fixes: GLB import/export, world-space component analysis, vertex edits.
import bpy, bmesh, math
from mathutils import Vector

def reset_import(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)

def export_glb(path):
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_yup=True, export_apply=True)

def obj(name):
    return bpy.data.objects[name]

def components(o, pos_eps=5):
    """Position-welded connected components of a mesh object. Returns world-space bbox etc."""
    me = o.data
    Mw = o.matrix_world
    co = [Mw @ v.co for v in me.vertices]
    poskey = {}
    vid = []
    for p in co:
        k = (round(p.x, pos_eps), round(p.y, pos_eps), round(p.z, pos_eps))
        vid.append(poskey.setdefault(k, len(poskey)))
    parent = list(range(len(poskey)))
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    for poly in me.polygons:
        r0 = find(vid[poly.vertices[0]])
        for vi in poly.vertices[1:]:
            r = find(vid[vi])
            if r != r0: parent[r] = r0
    comps = {}
    for pi, poly in enumerate(me.polygons):
        r = find(vid[poly.vertices[0]])
        comps.setdefault(r, []).append(pi)
    mats = [s.material.name if s.material else None for s in o.material_slots]
    out = []
    for r, pids in comps.items():
        vids = set()
        matset = set()
        area = 0.0
        for pi in pids:
            p = me.polygons[pi]
            vids.update(p.vertices)
            matset.add(mats[p.material_index] if p.material_index < len(mats) else None)
            area += p.area
        pts = [co[i] for i in vids]
        mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        out.append(dict(root=r, pids=pids, vids=vids, mn=mn, mx=mx, area=area,
                        mats=matset, npoly=len(pids)))
    return out

def comp_one(o, pred, label, expect=None):
    cs = [c for c in components(o) if pred(c)]
    print("SELECT", label, "->", len(cs), [(tuple(round(v,4) for v in c['mn']), tuple(round(v,4) for v in c['mx']), c['npoly']) for c in cs][:6])
    if expect is not None:
        assert len(cs) == expect, (label, len(cs), expect)
    return cs

def move_verts_world(o, vids, fn):
    me = o.data
    Mw = o.matrix_world
    Minv = Mw.inverted()
    for i in vids:
        w = Mw @ me.vertices[i].co
        w2 = fn(w)
        me.vertices[i].co = Minv @ w2
    me.update()

def comp_vids(cs):
    s = set()
    for c in cs: s.update(c['vids'])
    return s

def read_corner_normals(me):
    arr = [0.0] * (len(me.loops) * 3)
    me.corner_normals.foreach_get('vector', arr)
    return [tuple(arr[i*3:i*3+3]) for i in range(len(me.loops))]

def set_custom_normals(me, normals):
    me.normals_split_custom_set(normals)
