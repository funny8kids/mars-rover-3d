import bpy, bmesh, sys
argv = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=argv[0])
o = bpy.data.objects[argv[1]]
bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
for e in bm.edges:
    if len(e.link_faces) != 2:
        a, b = e.verts[0].co, e.verts[1].co
        print('edge', len(e.link_faces), tuple(round(x,3) for x in a), tuple(round(x,3) for x in b))
