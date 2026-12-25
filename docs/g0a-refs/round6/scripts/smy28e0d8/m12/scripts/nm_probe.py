import bpy, bmesh, sys, os
argv = sys.argv[sys.argv.index('--') + 1:]
path = os.path.abspath(argv[0])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=path)
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-5)
    for e in bm.edges:
        if len(e.link_faces) > 2:
            c = (e.verts[0].co + e.verts[1].co)/2
            print('NONMAN', o.name, [round(v,3) for v in c], len(e.link_faces), 'len', round(e.calc_length(),5))
    for e in bm.edges:
        if len(e.link_faces) == 1:
            c = (e.verts[0].co + e.verts[1].co)/2
            print('BOUND', o.name, [round(v,3) for v in c], 'len', round(e.calc_length(),5))
    bm.free()
