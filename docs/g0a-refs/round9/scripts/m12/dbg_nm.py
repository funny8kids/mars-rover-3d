import bpy, bmesh, sys, os, math
from mathutils import Vector
GLB = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
for o in bpy.data.objects:
    if o.type != 'MESH':
        continue
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.00197)
    bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    for e in bm.edges:
        if len(e.link_faces) > 2:
            print("NM", o.name, [tuple(round(c, 3) for c in v.co) for v in e.verts], 'faces', len(e.link_faces),
                  [[tuple(round(c, 3) for c in v.co) for v in f.verts] for f in e.link_faces][:4])
    bm.free()
