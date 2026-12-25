# Minimal Blender helpers for m13 WP-R13 rework (self-contained).
import bpy, os
from mathutils import Vector

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def import_glb(path):
    bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.context.scene.objects]

def meshes():
    return [o for o in bpy.context.scene.objects if o.type == 'MESH']

def components(o, weld=1e-4):
    """Connected components by position weld (same scheme as m9 blib.components)."""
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
    out.sort(key=lambda c: (round(c['ctr'].x, 4), round(c['ctr'].y, 4), round(c['ctr'].z, 4)))
    return out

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

def export_glb(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True,
                              export_yup=True, export_apply=True, export_materials='EXPORT')
    print('WROTE', path, os.path.getsize(path))
