"""Find negative-volume closed shells (welded per-object like m2 visual_audit)."""
import bpy, bmesh, sys, os, json
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
GLB = os.path.abspath(argv[0])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
bpy.context.view_layer.update()
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
mns = Vector((1e9,) * 3); mxs = Vector((-1e9,) * 3)
for o in meshes:
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        for i in range(3):
            mns[i] = min(mns[i], w[i]); mxs[i] = max(mxs[i], w[i])
size = max((mxs - mns)[i] for i in range(3))
weld_eps = max(1e-5, size * 2e-5)

neg = []
allv = []
for o in meshes:
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.transform(o.matrix_world)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=weld_eps)
    bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    bm.normal_update()
    visited = set()
    for f in bm.faces:
        if f.index in visited:
            continue
        stack = [f]; comp_faces = []
        visited.add(f.index); closed = True
        while stack:
            cur = stack.pop(); comp_faces.append(cur)
            for e in cur.edges:
                if len(e.link_faces) != 2:
                    closed = False
                for nf in e.link_faces:
                    if nf.index not in visited:
                        visited.add(nf.index); stack.append(nf)
        if closed and len(comp_faces) >= 4:
            vol = 0.0
            mn = [1e9] * 3; mx = [-1e9] * 3
            for cf in comp_faces:
                vs = [v.co for v in cf.verts]
                for i in range(1, len(vs) - 1):
                    vol += vs[0].dot(vs[i].cross(vs[i + 1])) / 6.0
                for v in vs:
                    for k in range(3):
                        mn[k] = min(mn[k], v[k]); mx[k] = max(mx[k], v[k])
            allv.append((vol, o.name, len(comp_faces), mn, mx))
            if vol < 0:
                neg.append((vol, o.name, len(comp_faces), [round(x, 3) for x in mn], [round(x, 3) for x in mx]))
    bm.free()
print("CLOSED_SHELLS", len(allv), "NEG", len(neg))
for r in sorted(neg):
    print("NEG", r)
# smallest positive volumes near zero too
for r in sorted(allv)[:8]:
    print("SMALL", round(r[0], 6), r[1], r[2], [round(x, 3) for x in r[3]], [round(x, 3) for x in r[4]])
