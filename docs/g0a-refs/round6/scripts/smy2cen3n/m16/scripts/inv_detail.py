# Diagnostic: replicate m2 visual_audit inverted closed shell check and print details.
# Usage: blender --background --python inv_detail.py -- <glb>
import bpy, bmesh, sys
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
glb = argv[0]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
mns = Vector((1e9,) * 3); mxs = Vector((-1e9,) * 3)
for o in meshes:
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        for i in range(3):
            mns[i] = min(mns[i], w[i]); mxs[i] = max(mxs[i], w[i])
size = max((mxs - mns)[i] for i in range(3)) or 1.0
weld_eps = max(1e-5, size * 2e-5)
tot = 0
for o in meshes:
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    if weld_eps > 0:
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=weld_eps)
    bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.normal_update()
    visited = set()
    for f in bm.faces:
        if f.index in visited: continue
        stack = [f]; comp = []; visited.add(f.index); closed = True
        while stack:
            cur = stack.pop(); comp.append(cur)
            for e in cur.edges:
                if len(e.link_faces) != 2: closed = False
                for nf in e.link_faces:
                    if nf.index not in visited:
                        visited.add(nf.index); stack.append(nf)
        if closed and len(comp) >= 4:
            vol = 0.0
            for cf in comp:
                vs = [v.co for v in cf.verts]
                for i in range(1, len(vs) - 1):
                    vol += vs[0].dot(vs[i].cross(vs[i + 1])) / 6.0
            if vol < 0:
                tot += 1
                pts = [v.co for cf in comp for v in cf.verts]
                mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
                mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
                mats = sorted(set(s.material.name if s.material else '?' for s in o.material_slots))
                print('INV_SHELL obj=%s faces=%d vol=%.6f bbox=[%.3f,%.3f,%.3f]..[%.3f,%.3f,%.3f] mats=%s' % (
                    o.name, len(comp), vol, mn.x, mn.y, mn.z, mx.x, mx.y, mx.z, mats))
    bm.free()
print('INV_TOTAL', tot, 'weld_eps', weld_eps, 'size', size)
