import bpy, bmesh, sys, os
argv = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(argv[0]))
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-5)
    for e in bm.edges:
        if len(e.link_faces) > 2:
            print('NM', o.name, [[round(c,4) for c in v.co] for v in e.verts], 'faces', [[round(c,3) for c in fc.calc_center_median()] for fc in e.link_faces])
    bm.free()
