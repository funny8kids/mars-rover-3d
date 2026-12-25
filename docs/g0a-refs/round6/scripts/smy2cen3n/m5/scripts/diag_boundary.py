# List welded boundary / non-manifold edges per object in a GLB (same weld as m2 audit: max(1e-5, size*2e-5))
# Usage: blender --background --python diag_boundary.py -- <glb> [objfilter]
import bpy, bmesh, sys, os
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
GLB = argv[0]
FILT = argv[1] if len(argv) > 1 else None
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
mns = Vector((1e9,) * 3); mxs = Vector((-1e9,) * 3)
for o in meshes:
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        for i in range(3):
            mns[i] = min(mns[i], w[i]); mxs[i] = max(mxs[i], w[i])
size = max((mxs - mns)[i] for i in range(3))
weld_eps = max(1e-5, size * 2e-5)
print("size", round(size, 3), "weld_eps", round(weld_eps, 6))
for o in meshes:
    if FILT and FILT not in o.name:
        continue
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.transform(o.matrix_world)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=weld_eps)
    bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    bnd = [e for e in bm.edges if len(e.link_faces) == 1]
    nm = [e for e in bm.edges if len(e.link_faces) > 2]
    if bnd or nm:
        print("%-24s bnd=%d nm=%d" % (o.name, len(bnd), len(nm)))
        for e in (bnd + nm)[:14]:
            a, b = e.verts[0].co, e.verts[1].co
            print("    (%.4f,%.4f,%.4f)->(%.4f,%.4f,%.4f) nf=%d" % (a.x, a.y, a.z, b.x, b.y, b.z, len(e.link_faces)))
    bm.free()
