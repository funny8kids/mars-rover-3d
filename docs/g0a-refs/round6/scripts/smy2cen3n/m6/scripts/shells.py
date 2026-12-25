"""Dump connected shells (bbox, tri count, material) for named objects of a GLB."""
import bpy, sys, os, json
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
GLB = os.path.abspath(argv[0])
NAMES = argv[1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
bpy.context.view_layer.update()
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
for o in meshes:
    if NAMES and o.name not in NAMES:
        continue
    me = o.data
    mw = o.matrix_world
    vs = [mw @ v.co for v in me.vertices]
    # union-find over welded vertex positions (m2 weld_eps)
    mns0 = Vector((1e9,) * 3); mxs0 = Vector((-1e9,) * 3)
    for v in vs:
        for k in range(3):
            mns0[k] = min(mns0[k], v[k]); mxs0[k] = max(mxs0[k], v[k])
    size0 = max(mxs0[k] - mns0[k] for k in range(3))
    eps = max(1e-5, size0 * 2e-5)
    key = {}
    vmap = []
    for v in vs:
        k = (round(v.x / eps), round(v.y / eps), round(v.z / eps))
        vmap.append(key.setdefault(k, len(key)))
    p = list(range(len(key)))
    def find(a):
        while p[a] != a:
            p[a] = p[p[a]]; a = p[a]
        return a
    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            p[ra] = rb
    for poly in me.polygons:
        ids = [vmap[i] for i in poly.vertices]
        for i in range(1, len(ids)):
            union(ids[0], ids[i])
    comps = {}
    for poly in me.polygons:
        comps.setdefault(find(vmap[poly.vertices[0]]), []).append(poly.index)
    print("=== OBJECT", o.name, "verts", len(vs), "polys", len(me.polygons), "shells", len(comps))
    rows = []
    for r, polys in comps.items():
        mn = [1e9] * 3; mx = [-1e9] * 3
        mats = set()
        for pi in polys:
            poly = me.polygons[pi]
            mats.add(poly.material_index)
            for vi in poly.vertices:
                v = vs[vi]
                for k in range(3):
                    mn[k] = min(mn[k], v[k]); mx[k] = max(mx[k], v[k])
        rows.append((mn, mx, len(polys), sorted(mats)))
    rows.sort(key=lambda r: (round(r[0][2], 1), round(r[0][0], 1), round(r[0][1], 1), round(r[0][2], 2)))
    for i, (mn, mx, n, mats) in enumerate(rows):
        print("  #%d tris=%4d mats=%s min=(%.3f,%.3f,%.3f) max=(%.3f,%.3f,%.3f) size=(%.3f,%.3f,%.3f)" % (
            i, n, mats, *mn, *mx, mx[0]-mn[0], mx[1]-mn[1], mx[2]-mn[2]))
